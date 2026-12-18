"""Filmworkbench screen: run every command from a browser, with progress and live preview.

    ui/.venv/bin/python ui/server.py            then open http://127.0.0.1:8790

It runs the existing commands with their real arguments and shows their output and the project files.
It never edits a plan, a prompt or a picture.
"""
import argparse
import asyncio
import json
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

import comfy_watch  # noqa: E402
import downloads  # noqa: E402
import projects  # noqa: E402
from runner import Refused, Runner  # noqa: E402

DATA = ROOT / 'projects' / '.ui'
OPENED = DATA / 'opened.json'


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
config = dict(comfy_url='http://127.0.0.1:8188')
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
    global watch
    bus.loop = asyncio.get_running_loop()
    load_schema()
    watch = comfy_watch.ComfyWatch(config['comfy_url'], bus.emit, resolver)
    watch.start()
    threading.Thread(target=gpu_loop, daemon=True).start()
    yield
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
    return dict(argv=argv, display=display(argv, sys.executable, ROOT),
                read_only=read_only(body.get('script'), body.get('command'), body.get('values') or {}))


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
        run = runner.start(SCHEMA, script, command, values, label=body.get('label'))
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
    import shutil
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
    if a.host not in ('127.0.0.1', 'localhost', '::1'):
        print(f'WARNING: anyone who reaches {a.host}:{a.port} can run commands on this computer.', file=sys.stderr)
    import uvicorn
    print(f'Filmworkbench screen: http://{a.host}:{a.port}', flush=True)
    uvicorn.run(app, host=a.host, port=a.port, log_level='warning')


if __name__ == '__main__':
    main()
