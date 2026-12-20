"""The chat window's agents: the claude program, the same program on a local model, and codex.

Each agent keeps its own conversation. claude stays running between messages and is driven over its stream-json
interface, which also asks here before it changes anything; codex runs once per message and cannot ask, so it
reads only unless the person allows changes for that message.

In autonomous mode the screen allows claude's actions itself, tells the agent to go on until it says it has
finished, and holds the next action while the person has paused it. A few things are still asked (must_ask).
"""
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path

AGENTS = ('claude', 'codex', 'local')
FORCE = getattr(signal, 'SIGKILL', signal.SIGTERM)
MODES = dict(claude=('ask', 'plan', 'auto'), local=('ask', 'plan', 'auto'), codex=('ask', 'write', 'auto'))
CONFIG = dict(local_url='http://127.0.0.1:8600', local_key_file='/etc/llm-manager/api-key', local_model='current',
              claude_bin='claude', codex_bin='codex', claude_model='', auto_turns=40)

PROMPT = """You are answering in the chat window of the Filmworkbench screen, in the person's browser. The window is
small: be brief, and say what you did and found. Ask when a decision is theirs.

The screen runs at {url}. Run every Filmworkbench command that renders or changes a project through it, so the
person sees progress and the preview, and the handoff commands run:
    {python} ui/screen_run.py SCRIPT [COMMAND] --values '{{"name": "value"}}'
It waits until the command has ended. Give that Bash call a timeout of 7200000 ms and don't run it in the background.
Pictures are made the same way, with Qwen Image 2.1:
    {python} ui/screen_run.py ui/make_image.py --values '{{"prompt": "...", "out": "projects/NAME/opening.png"}}'
    optional: "ref": ["projects/NAME/anna.png"] (the prompt names them <image1>, <image2>), "seed", "turbo": true
Then Read the picture and review it before you go on. Never start ComfyUI jobs any other way.
Show the person a file as a link: {url}/api/file?path=PATH (PATH relative to the Filmworkbench folder).
In a guided film ask the person before you record --by user.
This chat runs inside the screen server: never stop or restart it. After a change in ui/*.py ask the person to press
the ↻ button of the chat window."""

LOCAL_PROMPT = """
You are a local model. If you share the graphics card with ComfyUI, you are unloaded while a picture or a clip renders
and loaded again when it has finished. So run one render command at a time and wait for it."""


AUTO_PROMPT = """
Autonomous mode: the person is not watching. Finish the whole task by yourself. Don't ask questions and don't stop to
report: decide, say briefly what you chose, and go on. Make a new film without --guided unless the person asked to
approve it; check it with a fresh reviewer and record that with --by {family}/<reviewer-id>. Never record --by user
for something the person has not seen. Installs, downloads, pushing and a sign-off by the person still wait for them,
so avoid what you can do without. Stop on a CUDA error.
End your last message with the word DONE on its own line when the whole task is finished, or NEEDS YOU and the reason
when you can't go on without the person. Without one of them the screen tells you to continue."""

CONTINUE = ('Continue the task. If all of it is finished, say so and end with DONE. If you need the person, say why '
            'and end with NEEDS YOU.')
DECIDE = ('Autonomous mode: nobody is there to answer. Choose the best option yourself, say in one line what you chose, '
          'and go on.')

# What autonomous mode still asks about. A check of the command's words, not a sandbox.
ASKS = (
    (r'''--by[ =]+["']?user\b|"by"\s*:\s*"user"''', 'it records your own sign-off'),
    (r'''\b(pip3?|apt|apt-get|npm|pnpm|yarn|conda|uv|brew|winget)\b[^|;&\n]*\b(install|add)\b''', 'it installs software'),
    (r'''\b(wget|aria2c|huggingface-cli|hf\s+download|git\s+clone)\b|--download\b|"download"\s*:\s*true''',
     'it downloads'),
    (r'''\bgit\b[^|;&\n]*\bpush\b|\bgh\s+(pr|repo|release|gist|api|issue)\b|\b(scp|sftp)\s|\brsync\b[^\n]*\S:''',
     'it publishes or sends files elsewhere'),
    (r'''\b(systemctl|shutdown|reboot|poweroff|pkill|killall|mkfs\w*|dd\s+if=)|\bkill\s''',
     'it stops programs or changes the system'),
)


def must_ask(tool, data, root):
    """Why autonomous mode still asks the person about this call, or None."""
    data = data or {}
    root = Path(root).resolve()
    mine = (root, Path(tempfile.gettempdir()).resolve(), Path.home() / '.claude' / 'projects')

    def outside(path):
        path = Path(root, Path(path).expanduser()).resolve()
        return not any(path.is_relative_to(folder) for folder in mine)

    if tool == 'Bash':
        # the words of a picture prompt or a note are not commands
        command = re.sub(r'''"(prompt|note)"\s*:\s*"(?:\\.|[^"\\])*"''', '', str(data.get('command', '')))
        for pattern, why in ASKS:
            if re.search(pattern, command):
                return why
        for path in re.findall(r'''\brm\s+(?:-\S+\s+)*["']?((?:/|~)[^\s"';|&]*)''', command):
            if outside(path):
                return 'it deletes outside the Filmworkbench folder'
    elif tool in ('Edit', 'Write', 'MultiEdit', 'NotebookEdit'):
        if outside(str(data.get('file_path') or data.get('notebook_path') or '')):
            return 'it changes a file outside the Filmworkbench folder'
    return None


def child_env(extra=None):
    """The environment for an agent: without what marks a surrounding Claude Code session."""
    env = {k: v for k, v in os.environ.items() if k != 'CLAUDECODE' and not k.startswith('CLAUDE_CODE_')}
    env.update(extra or {})
    return env


def python_name():
    """How an agent calls Python here. Many Linux systems have only python3."""
    return 'python' if shutil.which('python') else 'python3'


def short(value, limit=4000):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + f'\n… ({len(text) - limit} more characters)'


def summary(tool, data):
    """One line that says what a tool call does."""
    data = data or {}
    for key in ('command', 'file_path', 'path', 'pattern', 'url', 'query', 'description', 'prompt', 'plan'):
        if data.get(key):
            return short(str(data[key]), 600)
    return short(data, 600)


class Chat:
    def __init__(self, data_dir, root, screen_url, config=None):
        self.data = Path(data_dir)
        self.data.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.root = Path(root)
        self.url = screen_url
        self.config = dict(CONFIG, **(config or {}))
        self.lock = threading.RLock()
        self.listeners = []                      # functions that receive every event
        self.talks = {a: dict(session=None, items=[], busy=False, mode='ask', **self._fresh()) for a in AGENTS}
        self.held = {a: [] for a in AGENTS}      # agent -> what waits while the person has paused it
        self.procs = {}                          # agent -> Popen
        self.pending = {}                        # request id -> what claude asks
        self._open = {}                          # agent -> the text item that is streaming
        self._load()

    # ------------------------------------------------------------------ state
    @staticmethod
    def _fresh():
        """What one autonomous run counts. waiting: it would go on, but is paused. said: the turn's last words."""
        return dict(paused=False, waiting=False, nudges=0, idle=0, tools=0, said='')

    def _load(self):
        try:
            saved = json.loads((self.data / 'chat.json').read_text('utf8'))
        except (OSError, ValueError):
            return
        for agent, talk in saved.items():
            if agent in self.talks:
                self.talks[agent].update(session=talk.get('session'), items=talk.get('items') or [])
                for item in self.talks[agent]['items']:
                    if item.get('status') == 'running':
                        item['status'] = 'unknown'

    def _save(self):
        with self.lock:
            text = json.dumps({a: dict(session=t['session'], items=t['items']) for a, t in self.talks.items()},
                              ensure_ascii=False)
            temp = self.data / 'chat.json.tmp'
            temp.write_text(text, 'utf8')
            os.chmod(temp, 0o600)
            os.replace(temp, self.data / 'chat.json')

    def state(self):
        with self.lock:
            return dict(talks={a: dict(items=list(t['items']), busy=t['busy'], mode=t['mode'], paused=t['paused'])
                               for a, t in self.talks.items()},
                        pending=list(self.pending.values()), modes=MODES,
                        ready={a: self.missing(a) for a in AGENTS})

    def local_token(self):
        """The key for the local model server. Many need none: then a placeholder, which the claude program wants."""
        path = self.config['local_key_file']
        if path:
            path = Path(path).expanduser()
            if path.is_file():
                return path.read_text().strip()
            if self.config['local_key_file'] != CONFIG['local_key_file']:
                raise OSError(f'No key file at {path} (chat.json: local_key_file)')
        return 'no-key'

    def missing(self, agent):
        """Why this agent can't be used, or None."""
        name = self.config['codex_bin' if agent == 'codex' else 'claude_bin']
        if not shutil.which(name):
            return f'The program {name} is not installed.'
        if agent == 'local':
            try:
                self.local_token()
            except OSError as exc:
                return f'The key for the local model can\'t be read: {exc}'
        return None

    def busy(self):
        with self.lock:
            return any(t['busy'] for t in self.talks.values())

    def emit(self, event):
        for listener in list(self.listeners):
            try:
                listener(event)
            except Exception:
                pass

    def _add(self, agent, kind, **more):
        item = dict(id=uuid.uuid4().hex[:10], kind=kind, at=time.time(), **more)
        with self.lock:
            items = self.talks[agent]['items']
            items.append(item)
            del items[:-600]
            if kind == 'tool':
                self.talks[agent]['tools'] += 1
        self.emit(dict(type='item', agent=agent, item=item))
        return item

    def _changed(self, agent, item):
        self.emit(dict(type='item', agent=agent, item=item))

    def _busy(self, agent, value):
        with self.lock:
            self.talks[agent]['busy'] = value
        self.emit(dict(type='busy', agent=agent, busy=value))

    def _end_turn(self, agent):
        self._open.pop(agent, None)
        with self.lock:
            self.held[agent] = []
            for key in [k for k, v in self.pending.items() if v['agent'] == agent]:
                del self.pending[key]
                self.emit(dict(type='answered', id=key))
            for item in self.talks[agent]['items']:
                if item.get('status') == 'running':
                    item['status'] = 'unknown'
                    self._changed(agent, item)
        self._busy(agent, False)
        self._save()

    # ------------------------------------------------------------------ what the person does
    def send(self, agent, text, mode='ask'):
        if agent not in AGENTS:
            raise ValueError('Choose claude, codex or local')
        if mode not in MODES[agent]:
            raise ValueError(f'{agent} has the modes ' + ', '.join(MODES[agent]))
        text = (text or '').strip()
        if not text:
            raise ValueError('Write a message first')
        why = self.missing(agent)
        if why:
            raise ValueError(why)
        with self.lock:
            talk = self.talks[agent]
            steer = talk['busy'] and talk['paused'] and self.held[agent]
            if talk['busy'] and not steer:
                raise ValueError(f'{agent} has not reached its next step yet. Send again in a moment, or press Stop.'
                                 if talk['paused'] else f'{agent} is still working. Wait, or press Pause or Stop.')
            if not steer:
                talk.update(self._fresh(), busy=True)
        self._add(agent, 'user', text=text)
        if steer:                                 # paused before an action: the words go to it instead
            self._release(agent, f'The person paused you and says: {text}\nDo what they say, then go on.')
            return
        self._turn(agent, text, mode)

    def _turn(self, agent, text, mode):
        """One turn of the agent. The talk is already marked busy."""
        self.talks[agent].update(tools=0, said='')
        self.emit(dict(type='busy', agent=agent, busy=True))
        try:
            if agent == 'codex':
                self._codex(text, mode)
            else:
                self._claude_send(agent, text, mode)
        except (OSError, ValueError) as exc:
            self._add(agent, 'error', text=f'{agent} did not start: {exc}')
            self._end_turn(agent)
        self._tell(agent)

    def _tell(self, agent):
        talk = self.talks[agent]
        self.emit(dict(type='run', agent=agent, mode=talk['mode'], paused=talk['paused']))

    def pause(self, agent):
        """Autonomous mode only: what is running finishes, nothing new starts."""
        with self.lock:
            talk = self.talks[agent]
            if talk['mode'] != 'auto' or talk['paused']:
                return
            if not talk['busy']:
                return
            talk['paused'] = True
        self._tell(agent)
        self._add(agent, 'note', text='Paused: what is running finishes, nothing new starts.' if agent != 'codex' else
                  'Paused: codex finishes this turn and does not start another.')

    def resume(self, agent):
        with self.lock:
            talk = self.talks[agent]
            if not talk['paused']:
                return
            talk['paused'] = False
            carry = talk['waiting'] and not talk['busy']
            talk['waiting'] = False
        self._tell(agent)
        self._add(agent, 'note', text='Resumed.')
        if carry:
            self._go_on(agent)
        else:
            self._release(agent)

    def _release(self, agent, instead=None):
        """Answer what was held: allow it, or turn it down with what the person said."""
        with self.lock:
            held, self.held[agent] = self.held[agent], []
            if instead is not None:
                self.talks[agent]['paused'] = False
        if instead is not None:
            self._tell(agent)
        for asked in held:
            response = dict(behavior='allow', updatedInput=asked['input']) if instead is None else \
                dict(behavior='deny', message=instead)
            try:
                self._respond(agent, asked['id'], response)
            except (OSError, ValueError) as exc:
                self._add(agent, 'error', text=str(exc))

    def _respond(self, agent, request_id, response):
        self._write(agent, dict(type='control_response',
                                response=dict(subtype='success', request_id=request_id, response=response)))

    def _carry_on(self, agent):
        """After an autonomous turn that ended well: go on, unless it is finished or goes nowhere."""
        with self.lock:
            talk = self.talks[agent]
            if talk['mode'] != 'auto' or talk['busy']:
                return
            last = (talk['said'].strip().splitlines() or [''])[-1]
            talk['idle'] = 0 if talk['tools'] else talk['idle'] + 1
        if re.search(r'\bNEEDS YOU\b', talk['said']):
            why = 'it needs you.'
        elif re.search(r'\bDONE\b', last):
            why = 'finished.'
        elif talk['idle'] >= 2:
            why = 'stopped after two answers without any action.'
        elif talk['nudges'] >= self.config['auto_turns']:
            why = f"stopped after {talk['nudges']} continuations. Send a message to go on."
        elif talk['paused']:
            talk['waiting'] = True
            return
        else:
            self._go_on(agent)
            return
        talk['paused'] = False
        self._tell(agent)
        self._add(agent, 'note', text=f'Autonomous: {why}')
        self._save()

    def _go_on(self, agent):
        with self.lock:
            talk = self.talks[agent]
            if talk['busy']:
                return
            talk['busy'] = True
            talk['nudges'] += 1
        self._add(agent, 'note', text=f"Continue (automatic, {talk['nudges']}).")
        self._turn(agent, CONTINUE, 'auto')

    def answer(self, request_id, allow, always=False, answers=None, message=''):
        with self.lock:
            asked = self.pending.pop(request_id, None)
        if not asked:
            raise ValueError('That question is not open any more')
        agent, tool, data = asked['agent'], asked['tool'], asked['input']
        if allow:
            if tool == 'AskUserQuestion':
                data = dict(data, answers=answers or {})
            response = dict(behavior='allow', updatedInput=data)
            if always and asked['suggestions']:
                response['updatedPermissions'] = [dict(s, destination='session') for s in asked['suggestions']]
            if tool == 'ExitPlanMode':
                self.talks[agent]['mode'] = 'ask'
                self.emit(dict(type='mode', agent=agent, mode='ask'))
        else:
            response = dict(behavior='deny', message=message.strip() or 'The person said no.')
        self._respond(agent, request_id, response)
        self.emit(dict(type='answered', id=request_id))
        if tool == 'AskUserQuestion' and allow:
            said = '; '.join(f'{q}: {a}' for q, a in (answers or {}).items())
        else:
            said = ('Allowed' + (' for this chat' if always else '') if allow else 'Denied') + f': {summary(tool, data)}'
            if not allow and message.strip():
                said += f' — {message.strip()}'
        self._add(agent, 'note', text=said)

    def stop(self, agent):
        with self.lock:
            proc = self.procs.get(agent)
            busy = self.talks[agent]['busy']
            self.talks[agent].update(paused=False, waiting=False)
            self.held[agent] = []
        self._tell(agent)
        if not proc or not busy:
            return
        self._add(agent, 'note', text='Stopped by you.')
        proc.stopped = True
        if agent == 'codex':
            self._kill(agent, signal.SIGINT)
            return
        try:
            self._write(agent, dict(type='control_request', request_id=uuid.uuid4().hex,
                                    request=dict(subtype='interrupt')))
        except (OSError, ValueError):
            self._kill(agent, FORCE)
            return

        def make_sure():
            if self.talks[agent]['busy'] and self.procs.get(agent) is proc:
                self._kill(agent, FORCE)            # its reader then ends the turn
        timer = threading.Timer(8, make_sure)
        timer.daemon = True
        timer.start()

    def reset(self, agent):
        """A new conversation."""
        self._kill(agent)
        with self.lock:
            self.talks[agent].update(self._fresh(), session=None, items=[], busy=False)
        self._end_turn(agent)
        self.emit(dict(type='reset', agent=agent))

    def close(self):
        for agent in AGENTS:
            self._kill(agent)
        self._save()

    # ------------------------------------------------------------------ processes
    def _popen(self, agent, argv, env):
        proc = subprocess.Popen(argv, cwd=self.root, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace',
                                start_new_session=os.name != 'nt')
        with self.lock:
            self.procs[agent] = proc
        proc.errors_seen = []
        proc.stopped = proc.failed = False

        def drain():
            for line in proc.stderr:
                proc.errors_seen = (proc.errors_seen + [line.rstrip()])[-30:]
        proc.drain = threading.Thread(target=drain, daemon=True)
        proc.drain.start()
        return proc

    def _kill(self, agent, sig=None):
        with self.lock:
            proc = self.procs.get(agent)
            if sig is None:
                self.procs.pop(agent, None)       # its reader then stays silent
        if not proc or proc.poll() is not None:
            return
        try:
            if os.name == 'nt':
                proc.terminate()
            else:
                os.killpg(proc.pid, sig or signal.SIGTERM)
        except ProcessLookupError:
            pass

    def _write(self, agent, obj):
        proc = self.procs.get(agent)
        if not proc or proc.poll() is not None:
            raise ValueError(f'{agent} is not running any more')
        proc.stdin.write(json.dumps(obj, ensure_ascii=False) + '\n')
        proc.stdin.flush()

    def _follow(self, agent, proc, handle):
        def read():
            try:
                lines(proc)
            finally:                              # the pipes are ours to close, however the agent ended
                proc.wait()
                proc.drain.join(5)
                for pipe in (proc.stdin, proc.stdout, proc.stderr):
                    try:
                        pipe.close()
                    except OSError:
                        pass

        def lines(proc):
            for line in proc.stdout:
                if self.procs.get(agent) is not proc:
                    return                        # reset or replaced
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                try:
                    handle(event)
                except Exception as exc:         # one odd message must not end the chat
                    self._add(agent, 'error', text=f'Could not read a message of {agent}: {exc}')
            code = proc.wait()
            proc.drain.join(5)
            if self.procs.get(agent) is not proc:
                return
            with self.lock:
                self.procs.pop(agent, None)
            if self.talks[agent]['busy']:
                items = self.talks[agent]['items']
                if code and not proc.stopped and not (items and items[-1]['kind'] == 'error'):
                    self._add(agent, 'error', text=self._explain(agent, '\n'.join(proc.errors_seen[-8:]), code))
                self._end_turn(agent)
                if agent == 'codex' and not code and not proc.stopped and not proc.failed:
                    self._carry_on(agent)
        threading.Thread(target=read, daemon=True).start()

    def _explain(self, agent, text, code=None):
        message = text.strip() or f'{agent} ended with code {code}.'
        if 'Not logged in' in message or '401' in message or 'Missing bearer' in message:
            fix = 'codex login' if agent == 'codex' else 'claude, then /login'
            message += f'\nTo fix: run "{fix}" once in a terminal on this computer.'
        elif 'No conversation found' in message:
            self.talks[agent]['session'] = None
            message += '\nTo fix: send the message again; it starts a new conversation.'
        elif agent == 'local' and any(w in message for w in ('ECONNREFUSED', 'Connection error', '409', '503', '504')):
            message += f"\nTo fix: check the local model server at {self.config['local_url']}."
        return message

    # ------------------------------------------------------------------ claude, and claude on a local model
    def _claude_argv(self, agent, mode, session):
        url = self.url
        prompt = PROMPT.format(url=url, python=python_name()) + (LOCAL_PROMPT if agent == 'local' else '')
        if mode == 'auto':
            prompt += AUTO_PROMPT.format(family=agent)
        argv = [shutil.which(self.config['claude_bin']) or self.config['claude_bin'], '-p',
                '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose',
                '--include-partial-messages', '--permission-mode', 'plan' if mode == 'plan' else 'default',
                '--permission-prompt-tool', 'stdio', '--append-system-prompt', prompt]
        model = self.config['local_model'] if agent == 'local' else self.config['claude_model']
        if model:
            argv += ['--model', model]
        if session:
            argv += ['--resume', session]
        return argv

    def _agent_env(self, agent):
        env = dict(FILMWORKBENCH_SCREEN_URL=self.url, FILMWORKBENCH_CHAT_AGENT=agent,
                   BASH_MAX_TIMEOUT_MS='7200000')          # a render command runs as long as the render
        if agent == 'local':
            model = self.config['local_model']
            env.update(ANTHROPIC_BASE_URL=self.config['local_url'],
                       ANTHROPIC_AUTH_TOKEN=self.local_token(),
                       ANTHROPIC_DEFAULT_HAIKU_MODEL=model, ANTHROPIC_SMALL_FAST_MODEL=model,
                       ANTHROPIC_DEFAULT_SONNET_MODEL=model, ANTHROPIC_DEFAULT_OPUS_MODEL=model,
                       CLAUDE_CODE_SUBAGENT_MODEL=model,   # reviewers too, whatever model they ask for
                       API_TIMEOUT_MS='3600000',           # a request waits while ComfyUI has the card
                       DISABLE_NONESSENTIAL_TRAFFIC='1')
        out = child_env(env)
        if agent == 'local':
            out.pop('ANTHROPIC_API_KEY', None)
        return out

    def _claude_send(self, agent, text, mode):
        talk = self.talks[agent]
        proc = self.procs.get(agent)
        if proc and (proc.poll() is not None or talk['mode'] != mode):
            self._kill(agent)
            proc = None
        talk['mode'] = mode
        if not proc:
            proc = self._popen(agent, self._claude_argv(agent, mode, talk['session']), self._agent_env(agent))
            self._follow(agent, proc, lambda event: self._claude_event(agent, event))
        proc.stopped = False                      # an earlier Stop is over
        self._write(agent, dict(type='user', message=dict(role='user', content=text), parent_tool_use_id=None))

    def _claude_event(self, agent, event):
        kind = event.get('type')
        talk = self.talks[agent]
        if event.get('session_id') and kind in ('system', 'result'):
            talk['session'] = event['session_id']
        if kind == 'stream_event':
            if event.get('parent_tool_use_id'):
                return                            # a helper agent's own text
            inner = event.get('event') or {}
            if inner.get('type') == 'content_block_start' and inner['content_block'].get('type') == 'text':
                self._open[agent] = self._add(agent, 'text', text='')
            elif inner.get('type') == 'content_block_delta' and inner['delta'].get('type') == 'text_delta':
                item = self._open.get(agent)
                if item:
                    item['text'] += inner['delta']['text']
                    self.emit(dict(type='delta', agent=agent, id=item['id'], text=inner['delta']['text']))
            elif inner.get('type') == 'content_block_stop' and self._open.pop(agent, None):
                self._save()
        elif kind == 'assistant':
            for block in (event.get('message') or {}).get('content') or []:
                if block.get('type') == 'tool_use' and block.get('name') != 'AskUserQuestion':
                    self._add(agent, 'tool', name=block.get('name'), call=block.get('id'), status='running',
                              text=summary(block.get('name'), block.get('input')), output='')
        elif kind == 'user':
            content = (event.get('message') or {}).get('content')
            for block in content if isinstance(content, list) else []:
                if block.get('type') != 'tool_result':
                    continue
                out = block.get('content')
                if isinstance(out, list):
                    out = '\n'.join(p.get('text', '[picture]') for p in out if isinstance(p, dict))
                for item in reversed(talk['items']):
                    if item.get('call') == block.get('tool_use_id'):
                        item.update(status='failed' if block.get('is_error') else 'ok', output=short(out or ''))
                        self._changed(agent, item)
                        break
        elif kind == 'control_request':
            request = event.get('request') or {}
            if request.get('subtype') != 'can_use_tool':
                self._write(agent, dict(type='control_response', response=dict(
                    subtype='error', request_id=event['request_id'], error='Not supported by this chat')))
                return
            asked = dict(id=event['request_id'], agent=agent, tool=request.get('tool_name'),
                         input=request.get('input') or {}, suggestions=request.get('permission_suggestions') or [],
                         text=summary(request.get('tool_name'), request.get('input')))
            if talk['mode'] == 'auto':
                if asked['tool'] == 'AskUserQuestion':
                    self._respond(agent, asked['id'], dict(behavior='deny', message=DECIDE))
                    return
                why = must_ask(asked['tool'], asked['input'], self.root)
                if why:
                    asked['why'] = f'Autonomous mode still asks, because {why}.'
                else:
                    with self.lock:
                        held = talk['paused']
                        if held:
                            self.held[agent].append(asked)
                    if held:
                        self._add(agent, 'note', text=f"Waiting before: {asked['text']}")
                    else:
                        self._respond(agent, asked['id'], dict(behavior='allow', updatedInput=asked['input']))
                    return
            with self.lock:
                self.pending[asked['id']] = asked
            self.emit(dict(type='ask', ask=asked))
        elif kind == 'control_cancel_request':
            with self.lock:
                self.pending.pop(event.get('request_id'), None)
            self.emit(dict(type='answered', id=event.get('request_id')))
        elif kind == 'result':
            if event.get('is_error'):
                why = event.get('result') or '; '.join(event.get('errors') or []) or event.get('subtype', 'error')
                if event.get('subtype') != 'error_during_execution':
                    self._add(agent, 'error', text=self._explain(agent, str(why)))
            talk['said'] = str(event.get('result') or '')
            stopped = getattr(self.procs.get(agent), 'stopped', False)
            self._end_turn(agent)
            if not event.get('is_error') and not stopped:
                self._carry_on(agent)

    # ------------------------------------------------------------------ codex
    def _codex(self, text, mode):
        talk = self.talks['codex']
        talk['mode'] = mode
        changes = mode in ('write', 'auto')
        sandbox = 'workspace-write' if changes else 'read-only'
        argv = [shutil.which(self.config['codex_bin']) or self.config['codex_bin'], 'exec']
        if talk['session']:
            argv += ['resume', '--json', '-c', f'sandbox_mode="{sandbox}"']
        else:
            argv += ['--json', '--sandbox', sandbox, '-C', str(self.root)]
            note = PROMPT.format(url=self.url, python=python_name())
            if not changes:
                note += '\nYou can only read in this conversation turn. For changes the person picks "allow changes".'
            text = f'{note}\nRead CLAUDE.md first.\n\nThe person writes:\n{text}'
        if mode == 'auto' and text != CONTINUE:
            text = f"{AUTO_PROMPT.format(family='codex')}\n\n{text}"
        if changes:
            argv += ['-c', 'sandbox_workspace_write.network_access=true']    # screen_run.py needs the screen
        argv += [talk['session'], '-'] if talk['session'] else ['-']
        proc = self._popen('codex', argv, self._agent_env('codex'))
        self._follow('codex', proc, self._codex_event)
        proc.stdin.write(text)
        proc.stdin.close()

    def _codex_event(self, event):
        kind = event.get('type')
        talk = self.talks['codex']
        if kind == 'thread.started':
            talk['session'] = event.get('thread_id')
        elif kind in ('item.started', 'item.updated', 'item.completed'):
            got = event.get('item') or {}
            what, done = got.get('type'), kind == 'item.completed'
            if what == 'agent_message':
                if done:
                    talk['said'] = got.get('text', '')
                    self._add('codex', 'text', text=talk['said'])
                return
            if what == 'command_execution':
                name, line, out = 'Bash', got.get('command', ''), got.get('aggregated_output', '')
                failed = done and got.get('exit_code') not in (0, None)
            elif what == 'file_change':
                name, out, failed = 'Edit', '', got.get('status') == 'failed'
                line = ', '.join(c.get('path', '') for c in got.get('changes') or [])
            elif what == 'error':
                if done and not got.get('message', '').startswith('Falling back'):
                    self._add('codex', 'note', text=got.get('message', ''))
                return
            else:
                return
            call = f"{talk['session']}:{got.get('id')}"
            item = next((i for i in reversed(talk['items']) if i.get('call') == call and i.get('status') == 'running'), None)
            if item is None:
                item = self._add('codex', 'tool', name=name, call=call, status='running', text=short(line, 600), output='')
            item.update(text=short(line, 600), output=short(out or ''))
            if done:
                item['status'] = 'failed' if failed else 'ok'
            self._changed('codex', item)
        elif kind in ('turn.failed', 'error'):
            why = (event.get('error') or {}).get('message') or event.get('message') or 'codex failed'
            if why.startswith('Reconnecting'):
                return                                # codex retries by itself; the last error says why
            if proc := self.procs.get('codex'):
                proc.failed = True
            last = talk['items'][-1] if talk['items'] else {}
            said = self._explain('codex', why)
            if last.get('text') != said:
                self._add('codex', 'error', text=said)
        elif kind == 'turn.completed':
            self._save()
