"""Filmworkbench screen: run every command from a browser, with progress and live preview.

    ui/.venv/bin/python ui/server.py            then open http://127.0.0.1:8790

It runs the existing commands with their real arguments and shows their output and the project files.
It never edits a plan, a prompt or a picture.
"""
import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import auth  # noqa: E402
import chat as chats  # noqa: E402
import comfy_watch  # noqa: E402
import downloads  # noqa: E402
import projects  # noqa: E402
from runner import Refused, Runner  # noqa: E402

DATA = ROOT / 'projects' / '.ui'
OPENED = DATA / 'opened.json'
SETTINGS = DATA / 'settings.json'

# Handoff: your own shell commands, run before and after each command that uses ComfyUI. On a computer where a
# local LLM and ComfyUI take turns on the graphics card, they hand the card over (docs/UI.md#handoff-commands).
HANDOFF_DEFAULT = dict(when='off', before=[], after=[], lock_file='')


# ============================================================================================ events
class Bus:
    """Fan events out to every open page. Previews are thinned to four a second and dropped first."""

    def __init__(self):
        self.subs = []
        self.loop = None
        self.last = {}               # kind -> latest data, sent to a page when it connects
        self.sent_preview = 0.0
        self.lock = threading.Lock()

    def emit(self, kind, data):
        with self.lock:
            if kind == 'preview':
                self.last['preview'] = data
                now = time.time()
                if now - self.sent_preview < .25:
                    return
                self.sent_preview = now
            elif kind in ('comfy', 'gpu', 'download'):
                self.last[kind] = data
        if self.loop:
            self.loop.call_soon_threadsafe(self._fanout, dict(kind=kind, data=data))

    def _fanout(self, msg):
        for q in list(self.subs):
            if q.qsize() > 500 and msg['kind'] in ('preview', 'log', 'gpu'):
                continue                       # a slow page: drop what the next message replaces anyway
            q.put_nowait(msg)


bus = Bus()
config = dict(comfy_url='http://127.0.0.1:8188', screen_url='http://127.0.0.1:8790')
runner = Runner(DATA, bus.emit)
SCHEMA = {}
watches = {}                       # run id -> downloads.Watch


def opened():
    try:
        return [p for p in json.loads(OPENED.read_text('utf8')) if Path(p).is_dir()]
    except (OSError, ValueError):
        return []


def project_folders():
    found = [str(p) for p in (ROOT / 'projects').iterdir() if p.is_dir() and not p.name.startswith('.')] \
        if (ROOT / 'projects').is_dir() else []
    return found + opened()


resolver = projects.Resolver(project_folders)
watch = None


def settings():
    try:
        saved = json.loads(SETTINGS.read_text('utf8'))
    except (OSError, ValueError):
        saved = {}
    return dict(handoff=dict(HANDOFF_DEFAULT, **(saved.get('handoff') or {})))


def uses_comfy(script, command, values):
    """Commands that render or ask the running ComfyUI. Only these get the handoff commands."""
    online = bool(values.get('online'))
    if script == 'ui/make_image.py':
        return True
    if script == 'tools/workbench.py':
        return command in ('next', 'run') or (command in ('check', 'doctor', 'setup') and online)
    if script == 'film.py':
        return values.get('command') in ('next', 'retry', 'recover') or (values.get('command') == 'check' and online)
    if script == 'render_example.py':
        return bool(values.get('run') or values.get('check'))
    if script == 'doctor.py':
        return online
    return False


def family_of(values):
    """The director family of a command: from its project, else from its --family option."""
    if values.get('project'):
        folder = Path(values['project'])
        folder = folder if folder.is_absolute() else ROOT / folder
        try:
            return json.loads((folder / 'production.json').read_text('utf8')).get('family')
        except (OSError, ValueError):
            return None
    return values.get('family')


def handoff_for(script, command, values, caller=None):
    """caller is the chat agent that asked. A local one sits on the card itself, so it counts as a local film."""
    h = settings()['handoff']
    if h['when'] == 'off' or not (h['before'] or h['after'] or h['lock_file']) or not uses_comfy(script, command, values):
        return None
    # A picture always needs the card for ComfyUI, whatever film it is for.
    if h['when'] == 'local' and not (script == 'ui/make_image.py' or caller == 'local' or family_of(values) == 'local'):
        return None
    return dict(before=list(h['before']), after=list(h['after']), lock_file=h['lock_file'])


def load_schema():
    done = subprocess.run([sys.executable, str(HERE / 'cli_schema.py')], cwd=ROOT, capture_output=True,
                          text=True, timeout=120)
    if done.returncode:
        raise RuntimeError('Cannot read the command options: ' + done.stderr[-2000:])
    SCHEMA.clear()
    SCHEMA.update(json.loads(done.stdout))


def gpu_loop():
    while True:
        bus.emit('gpu', comfy_watch.gpu_stats())
        time.sleep(3)


def _log_hook(kind, data):
    """Route the lines of a download run to its watcher."""
    if kind == 'log' and data.get('final') and data['stream'] == 'out' and data['run'] in watches:
        watches[data['run']].line(data['text'])
    bus.emit(kind, data)


runner.emit = _log_hook


def _after(run):
    w = watches.pop(run['id'], None)
    if w:
        w.finish()
    # After a command that changed a project, ask the runner where the film stands.
    if run.get('project') and not run.get('read_only') and run['script'] in ('tools/workbench.py',
                                                                                'tools/trial_report.py',
                                                                                'tools/trial_voice.py'):
        folder = Path(run['project'])
        if (folder / 'production.json').is_file():
            try:
                runner.start(SCHEMA, 'tools/workbench.py', 'status', dict(project=str(folder)), label='auto status')
            except Refused:
                pass
    bus.emit('project', dict(path=run.get('project')))


runner.on_finish.append(_after)


@asynccontextmanager
async def lifespan(_app):
    global watch, chat
    bus.loop = asyncio.get_running_loop()
    load_schema()
    watch = comfy_watch.ComfyWatch(config['comfy_url'], bus.emit, resolver)
    watch.start()
    threading.Thread(target=gpu_loop, daemon=True).start()
    chat = chats.Chat(auth.home() / 'chats', ROOT, config['screen_url'], chat_config())
    chat.listeners.append(chat_emit)
    auth.password()                                    # made on first start
    yield
    chat.close()
    watch.stop()


app = FastAPI(title='Filmworkbench', lifespan=lifespan)


@app.middleware('http')
async def same_origin(request: Request, call_next):
    """Commands run on this computer: refuse requests that another web page sends from the browser."""
    if request.method not in ('GET', 'HEAD') and request.url.path.startswith('/api/'):
        origin = request.headers.get('origin')
        host = request.headers.get('host')
        if origin and host and origin.split('://', 1)[-1] != host:
            return JSONResponse({'detail': 'Cross-site request refused'}, status_code=403)
    return await call_next(request)


# ============================================================================================ events
@app.get('/api/events')
async def events(request: Request):
    q = asyncio.Queue()
    bus.subs.append(q)

    async def gen():
        try:
            for kind in ('comfy', 'gpu', 'download', 'preview'):
                if kind in bus.last:
                    yield f"data: {json.dumps(dict(kind=kind, data=bus.last[kind]))}\n\n"
            for run in runner.active():
                yield f"data: {json.dumps(dict(kind='run', data=run))}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=15)
                    yield f'data: {json.dumps(msg, ensure_ascii=False)}\n\n'
                except asyncio.TimeoutError:
                    yield ': ping\n\n'
        finally:
            bus.subs.remove(q)

    return StreamingResponse(gen(), media_type='text/event-stream', headers={'Cache-Control': 'no-cache'})


# ============================================================================================ commands
@app.get('/api/schema')
def schema():
    return SCHEMA


@app.post('/api/schema/reload')
def schema_reload():
    load_schema()
    return SCHEMA


def _bad(exc):
    raise HTTPException(400, str(exc))


@app.post('/api/preview-command')
def preview_command(body: dict):
    """The exact command a form would run, before running it."""
    from runner import build_argv, display, read_only
    try:
        argv = build_argv(SCHEMA, body.get('script'), body.get('command'), body.get('values') or {})
    except Refused as exc:
        _bad(exc)
    values = body.get('values') or {}
    return dict(argv=argv, display=display(argv, sys.executable, ROOT),
                read_only=read_only(body.get('script'), body.get('command'), values),
                handoff=handoff_for(body.get('script'), body.get('command'), values))


@app.post('/api/run')
def run(body: dict):
    script, command, values = body.get('script'), body.get('command'), body.get('values') or {}
    watcher = None
    if script == 'setup_models.py' and (values.get('download') or values.get('verify')):
        # List the selected files first (no network), so the screen can follow each of them.
        from runner import build_argv
        try:
            argv = build_argv(SCHEMA, script, command, values)
            models = downloads.read_plan(argv, ROOT)
        except (Refused, ValueError, subprocess.SubprocessError, OSError) as exc:
            _bad(exc)
        watcher = models
    try:
        run = runner.start(SCHEMA, script, command, values, label=body.get('label'),
                           handoff=handoff_for(script, command, values, body.get('caller')))
    except Refused as exc:
        _bad(exc)
    if watcher is not None:
        w = downloads.Watch(run['id'], watcher, 'download' if values.get('download') else 'verify', bus.emit)
        watches[run['id']] = w
        w.start()
    return run


@app.post('/api/stop/{run_id}')
def stop(run_id: str, force: bool = False):
    try:
        return runner.stop(run_id, force)
    except Refused as exc:
        _bad(exc)


@app.get('/api/history')
def history(limit: int = 200):
    return runner.history(limit)


@app.get('/api/history/{run_id}')
def history_item(run_id: str, tail: Optional[int] = None):
    if run_id not in runner.runs:
        raise HTTPException(404, 'No such run')
    try:
        lines = runner.log(run_id, tail)
    except KeyError:
        lines = []
    from runner import public
    return dict(run=public(runner.runs[run_id]), log=lines)


@app.post('/api/models/plan')
def models_plan(body: dict):
    """setup_models.py without --download: the files, sizes and targets of a selection."""
    from runner import build_argv
    values = dict(body.get('values') or {}, download=False, verify=False)
    try:
        argv = build_argv(SCHEMA, 'setup_models.py', None, values)
        models = downloads.read_plan(argv, ROOT)
    except (Refused, ValueError, subprocess.SubprocessError, OSError) as exc:
        _bad(exc)
    return dict(models=models, bytes=sum(m['bytes'] for m in models))


# ============================================================================================ settings
@app.get('/api/settings')
def get_settings():
    return settings()


def require_password(request):
    if not auth.allowed(request.cookies, request.headers):
        raise HTTPException(401, 'Password needed')


@app.get('/api/auth')
def auth_state(request: Request):
    return dict(ok=auth.allowed(request.cookies, request.headers), file=str(auth.password_file()))


@app.post('/api/auth/login')
def login(body: dict):
    if not auth.same(body.get('password'), auth.password()):
        time.sleep(1)                                  # slows down guessing
        raise HTTPException(403, 'Wrong password')
    answer = JSONResponse(dict(ok=True))
    answer.set_cookie(auth.COOKIE, auth.token(), max_age=30 * 86400, httponly=True, samesite='strict', path='/')
    return answer


# ================================================================================================ chat
def chat_config():
    try:
        return json.loads((auth.home() / 'chat.json').read_text('utf8'))
    except (OSError, ValueError):
        return {}


chat_subs = []          # the browsers that are logged in and listen


def chat_emit(event):
    for q in list(chat_subs):
        if bus.loop:
            bus.loop.call_soon_threadsafe(q.put_nowait, json.dumps(event, ensure_ascii=False))


@app.get('/api/chat/state')
def chat_state(request: Request):
    require_password(request)
    return chat.state()


@app.get('/api/chat/events')
async def chat_events(request: Request):
    require_password(request)
    q = asyncio.Queue()
    chat_subs.append(q)

    async def gen():
        try:
            yield ': open\n\n'
            while not await request.is_disconnected():
                try:
                    yield f'data: {await asyncio.wait_for(q.get(), 15)}\n\n'
                except asyncio.TimeoutError:
                    yield ': still here\n\n'
        finally:
            chat_subs.remove(q)
    return StreamingResponse(gen(), media_type='text/event-stream', headers={'Cache-Control': 'no-cache'})


def _chat(request, act):
    require_password(request)
    try:
        act()
    except (ValueError, OSError) as exc:
        _bad(exc)
    return dict(ok=True)


@app.post('/api/chat/send')
def chat_send(body: dict, request: Request):
    return _chat(request, lambda: chat.send(body.get('agent'), body.get('text'), body.get('mode') or 'ask'))


@app.post('/api/chat/answer')
def chat_answer(body: dict, request: Request):
    return _chat(request, lambda: chat.answer(body.get('id'), bool(body.get('allow')), bool(body.get('always')),
                                              body.get('answers'), body.get('message') or ''))


@app.post('/api/chat/stop')
def chat_stop(body: dict, request: Request):
    if body.get('agent') not in chats.AGENTS:
        _bad('Choose claude, codex or local')
    return _chat(request, lambda: chat.stop(body['agent']))


@app.post('/api/chat/pause')
def chat_pause(body: dict, request: Request):
    if body.get('agent') not in chats.AGENTS:
        _bad('Choose claude, codex or local')
    act = chat.pause if body.get('paused') else chat.resume
    return _chat(request, lambda: act(body['agent']))


@app.post('/api/chat/reset')
def chat_reset(body: dict, request: Request):
    if body.get('agent') not in chats.AGENTS:
        _bad('Choose claude, codex or local')
    return _chat(request, lambda: chat.reset(body['agent']))


def restart_later():
    """Start the screen again with the same options, so that changes in ui/*.py take effect."""
    time.sleep(.5)
    chat.close()
    watch.stop()
    if os.name == 'nt':                  # execv on Windows breaks paths with spaces and detaches the console
        subprocess.Popen([sys.executable] + sys.argv)
        os._exit(0)
    os.execv(sys.executable, [sys.executable] + sys.argv)


@app.post('/api/restart')
def restart(request: Request):
    require_password(request)
    if runner.busy:
        _bad('A command is running. Restart the screen when it has ended.')
    if chat.busy():
        _bad('The chat is still working. Wait or press Stop first.')
    checked = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import server',
                              str(HERE)], cwd=ROOT, capture_output=True, text=True, timeout=120)
    if checked.returncode:                              # a broken change would leave no screen at all
        _bad('The screen would not start again:\n' + checked.stderr[-1500:])
    threading.Thread(target=restart_later, daemon=True).start()
    return dict(ok=True)


@app.put('/api/settings')
def put_settings(body: dict, request: Request):
    require_password(request)
    h = body.get('handoff') or {}
    if h.get('when') not in ('off', 'local', 'always'):
        _bad('when must be off, local or always')
    lists = {}
    for key in ('before', 'after'):
        items = h.get(key) or []
        if not isinstance(items, list) or not all(isinstance(x, str) for x in items):
            _bad(f'{key} must be a list of commands')
        lists[key] = [x.strip() for x in items if x.strip()]
    lock = (h.get('lock_file') or '').strip()
    if lock and not Path(lock).is_absolute():
        _bad('lock_file must be an absolute path')
    if lock and not Path(lock).parent.is_dir():
        _bad(f'The folder of {lock} does not exist')
    DATA.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(dict(handoff=dict(when=h['when'], lock_file=lock, **lists)), indent=1), 'utf8')
    return settings()


@app.post('/api/settings/test-handoff')
def test_handoff(request: Request):
    require_password(request)
    h = settings()['handoff']
    if not (h['before'] or h['after']):
        _bad('No handoff commands saved yet')
    try:
        return runner.start_handoff_test(dict(before=h['before'], after=h['after'], lock_file=h['lock_file']))
    except Refused as exc:
        _bad(exc)


# ============================================================================================ projects
def _folder(path):
    p = Path(path)
    p = (p if p.is_absolute() else ROOT / p).resolve()
    if not projects.kind_of(p):
        raise HTTPException(404, f'No Filmworkbench project in {p}')
    return p


@app.get('/api/projects')
def project_list():
    return projects.list_projects(opened())


@app.post('/api/projects/open')
def project_open(body: dict):
    p = _folder(body.get('path') or '')
    found = opened()
    if str(p) not in found and not str(p).startswith(str((ROOT / 'projects').resolve())):
        found.append(str(p))
        DATA.mkdir(parents=True, exist_ok=True)
        OPENED.write_text(json.dumps(found, indent=1), 'utf8')
    return dict(path=str(p))


def delete_project(path):
    """Delete a listed project's folder with everything in it. There is no undo."""
    p = _folder(path)
    if p not in [Path(x).resolve() for x in project_folders()]:
        raise HTTPException(403, f'{p} is not in the project list')
    if p == ROOT or p in ROOT.parents:
        _bad(f'{p} contains Filmworkbench itself')
    if runner.busy or any(r.get('project') == str(p) for r in runner.active()):
        _bad('A command is running. Delete the project when it has ended.')
    if (p / 'controller.lock').exists():
        _bad(f'Another command is working on this film. If it has ended, move {p}/controller.lock away.')
    try:
        shutil.rmtree(p)
    except OSError as exc:
        _bad(f'Could not delete {p}: {exc}')
    finally:
        remaining = [x for x in opened() if Path(x).resolve() != p]
        if OPENED.is_file():
            OPENED.write_text(json.dumps(remaining, indent=1), 'utf8')


@app.post('/api/projects/delete')
def project_delete(body: dict, request: Request):
    require_password(request)
    p = _folder(body.get('path') or '')
    if body.get('name') != p.name:
        _bad('Type the name of the project to delete it')
    if chat.busy():
        _bad('The chat is still working. Wait or press Stop first.')
    delete_project(p)
    return dict(ok=True)


@app.get('/api/project')
def project_state(path: str):
    p = _folder(path)
    running = any(r.get('project') == str(p) and not r.get('read_only') for r in runner.active())
    try:
        return projects.state(p, running)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(400, f'Cannot read {p}: {exc}')


@app.get('/api/setup')
def setup_state():
    out = projects.saved_choices()
    out['comfy_url'] = config['comfy_url']
    out['root'] = str(ROOT)
    out['python'] = sys.executable
    out['hf'] = shutil.which('hf')
    out['ffmpeg'] = shutil.which('ffmpeg')
    return out


def within(path):
    """The resolved path if it lies inside this folder or an opened project, and is no secret or tool folder."""
    p = Path(path)
    p = (p if p.is_absolute() else ROOT / p).resolve()
    roots = [ROOT.resolve()] + [Path(x).resolve() for x in opened()]
    if not any(p == r or r in p.parents for r in roots):
        return None
    if p.name.startswith('.env') or '.git' in p.parts or '.venv' in p.parts:
        return None
    return p


def allowed(path):
    p = within(path)
    return p if p and p.is_file() else None


@app.get('/api/file')
def file(path: str):
    p = allowed(path)
    if not p:
        raise HTTPException(404, 'Not available')
    return FileResponse(p)


@app.get('/api/text')
def text(path: str):
    p = allowed(path)
    if not p:
        raise HTTPException(404, 'Not available')
    return dict(path=str(p), text=p.read_text('utf8', 'replace')[:1_000_000])


@app.get('/api/folder')
def folder(path: str):
    """Pictures in an output folder, for wb_pauses.py list."""
    p = within(path)
    if not p or not p.is_dir():
        raise HTTPException(404, 'Not available')
    return sorted(str(c) for c in p.iterdir() if allowed(c))


@app.get('/api/comfy')
def comfy():
    return dict(state=watch.public() if watch else None, preview=watch.preview if watch else None)


app.mount('/', StaticFiles(directory=HERE / 'static', html=True), name='static')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--host', default='127.0.0.1', help='keep 127.0.0.1: the screen runs commands on this computer')
    parser.add_argument('--port', type=int, default=8790)
    parser.add_argument('--comfy-url', default='http://127.0.0.1:8188', help='ComfyUI address for progress and previews')
    a = parser.parse_args()
    config['comfy_url'] = a.comfy_url
    os.environ['FILMWORKBENCH_COMFY_URL'] = a.comfy_url            # for the picture script
    config['screen_url'] = f"http://{'127.0.0.1' if a.host in ('0.0.0.0', '::') else a.host}:{a.port}"
    if a.host not in ('127.0.0.1', 'localhost', '::1'):
        print(f'WARNING: anyone who reaches {a.host}:{a.port} can run Filmworkbench commands on this computer. '
              'The chat and the handoff commands ask for the password.', file=sys.stderr)
    import uvicorn
    print(f'Filmworkbench screen: http://{a.host}:{a.port}', flush=True)
    print(f'Password for the chat: the file {auth.password_file()}', flush=True)
    uvicorn.run(app, host=a.host, port=a.port, log_level='warning', timeout_graceful_shutdown=3)


if __name__ == '__main__':
    main()
