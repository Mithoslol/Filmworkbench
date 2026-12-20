"""Run the existing Filmworkbench commands, one changing command at a time, and stream their output.

The argv is built from the argparse schema of the script (ui/cli_schema.py), never from a shell string.
"""
import codecs
import json
import os
import signal
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Refused(ValueError):
    """A command that cannot be built or started. The message goes to the user as it is."""


def _number(value, cast, flag):
    try:
        return str(cast(value))
    except (TypeError, ValueError):
        raise Refused(f'{flag} needs a number, not {value!r}') from None


def build_argv(schema, script, command, values, python=sys.executable, root=ROOT):
    """Turn form values into the argument list of one script.

    values: {dest: value}. None or a missing key leaves the argument out. An empty string for an
    option passes it with an empty value (--llm-server= forgets the saved server). A flag is true or false.
    """
    if script not in schema:
        raise Refused(f'Unknown script {script}')
    spec = schema[script]
    head = []
    if spec['commands']:
        if command not in spec['commands']:
            raise Refused(f'{script} has no command {command!r}')
        head.append(command)
        spec = spec['commands'][command]
    elif command:
        raise Refused(f'{script} takes no subcommand')
    known = {a['dest'] for a in spec['args']}
    unknown = set(values) - known
    if unknown:
        raise Refused('Unknown arguments: ' + ', '.join(sorted(unknown)))
    positionals, options, used = [], [], {}
    for arg in spec['args']:
        value = values.get(arg['dest'])
        given = value not in (None, False, []) and not (arg['positional'] and value == '')
        if not given:
            if arg['required']:
                raise Refused(f"{arg['flag'] or arg['dest']} is required")
            continue
        if arg['group'] is not None:
            used.setdefault(arg['group'], []).append(arg['flag'] or arg['dest'])
        name = arg['flag']
        items = value if isinstance(value, list) else [value]
        if arg['kind'] in ('list', 'append') and not isinstance(value, list):
            items = [value]
        for item in items:
            if arg['kind'] == 'flag':
                continue
            if not isinstance(item, (str, int, float)) or isinstance(item, bool):
                raise Refused(f'{name or arg["dest"]}: unexpected value {item!r}')
            if '\0' in str(item):
                raise Refused('Values cannot contain NUL characters')
            if arg['choices'] and str(item) not in arg['choices']:
                raise Refused(f"{name or arg['dest']} must be one of {', '.join(arg['choices'])}")
        if arg['positional']:
            text = str(value)
            if text.startswith('-'):
                raise Refused(f"{arg['dest']} cannot start with '-'")
            positionals.append(text)
        elif arg['kind'] == 'flag':
            if value is not True:
                raise Refused(f'{name} is a switch: true or false')
            options.append(name)
        elif arg['kind'] == 'list':
            options.append(name)
            for item in items:
                if str(item).startswith('-'):
                    raise Refused(f"{name} values cannot start with '-'")
                options.append(str(item))
        else:
            cast = {'int': int, 'float': float}.get(arg['kind'])
            for item in items:
                text = _number(item, cast, name) if cast else str(item)
                options.append(f'{name}={text}')    # = keeps values that start with '-' and empty values intact
    for flags in used.values():
        if len(flags) > 1:
            raise Refused('Use only one of ' + ', '.join(flags))
    # Positionals first: after a list option argparse would read them as further list items.
    return [python, '-u', str(Path(root) / script), *head, *positionals, *options]


def read_only(script, command, values):
    """Commands that change nothing and use no GPU. They may run beside a changing command."""
    if script == 'tools/workbench.py':
        return command == 'status'
    if script == 'tools/trial_report.py':
        return not values.get('init') and not values.get('remember')
    if script == 'film.py':
        return values.get('command') == 'status'
    if script == 'doctor.py':
        return not values.get('report')
    return False


def project_of(script, command, values):
    """The project folder a command works on, if any."""
    if script == 'tools/trial_report.py' and values.get('init'):
        return str(values['init'])
    if values.get('project') and script in ('tools/workbench.py', 'tools/trial_report.py',
                                            'tools/trial_voice.py', 'film.py'):
        return str(values['project'])
    return None


class Lines:
    """Split a byte stream into lines. A carriage return replaces the line (progress bars)."""

    def __init__(self, emit):
        self.emit = emit                     # emit(text, final)
        self.decoder = codecs.getincrementaldecoder('utf-8')('replace')
        self.part = ''

    def feed(self, data):
        text = self.part + self.decoder.decode(data)
        self.part = ''
        start = 0
        for i, ch in enumerate(text):
            if ch == '\n':
                self.emit(text[start:i].rstrip('\r'), True)
                start = i + 1
            elif ch == '\r' and i + 1 < len(text) and text[i + 1] != '\n':
                if i > start:
                    self.emit(text[start:i], False)
                start = i + 1
        self.part = text[start:]
        if self.part.endswith('\r'):        # wait: \r\n is a normal line end
            return
        if self.part and len(self.part) > 4096:
            self.emit(self.part, False)
            self.part = ''

    def close(self):
        rest = self.part + self.decoder.decode(b'', final=True)
        if rest.rstrip('\r'):
            self.emit(rest.rstrip('\r'), True)
        self.part = ''


class Runner:
    def __init__(self, data_dir, emit, python=sys.executable, root=ROOT):
        self.data = Path(data_dir)
        (self.data / 'runs').mkdir(parents=True, exist_ok=True)
        self.emit = emit                      # emit(kind, data)
        self.python = python
        self.root = Path(root)
        self.lock = threading.Lock()
        self.runs = {}                        # id -> run dict (without the log)
        self.logs = {}                        # id -> list of [stream, text] for running commands
        self.busy = None                      # id of the changing command
        self.on_finish = []
        self._load()

    # ------------------------------------------------------------------ history
    def _load(self):
        path = self.data / 'history.jsonl'
        if not path.is_file():
            return
        for line in path.read_text('utf8', 'replace').splitlines():
            try:
                run = json.loads(line)
                self.runs[run['id']] = run
            except (ValueError, KeyError):
                continue
        for run in self.runs.values():
            if run.get('status') == 'running':  # the screen stopped while it ran: the process is gone with it
                run['status'] = 'unknown'

    def _store(self, run):
        with open(self.data / 'history.jsonl', 'a', encoding='utf8') as out:
            out.write(json.dumps(run, ensure_ascii=False) + '\n')

    def history(self, limit=200):
        # public(): a running command holds its process object, which can't be sent to the browser
        return [public(r) for r in sorted(list(self.runs.values()), key=lambda r: r['started'], reverse=True)[:limit]]

    def log(self, run_id, tail=None):
        if run_id in self.logs:
            lines = [text for _, text in self.logs[run_id]]
        else:
            path = self.data / 'runs' / f'{run_id}.log'
            if not path.is_file() or run_id not in self.runs:
                raise KeyError(run_id)
            lines = path.read_text('utf8', 'replace').splitlines()
        return lines[-tail:] if tail else lines

    # ------------------------------------------------------------------ running
    def start(self, schema, script, command, values, label=None, env=None, handoff=None):
        """handoff (optional): {before: [shell commands], after: [...], lock_file: path or ''}. Your own commands,
        run around this one, for example to hand the graphics card from a local LLM to ComfyUI."""
        argv = build_argv(schema, script, command, values, self.python, self.root)
        ro = read_only(script, command, values)
        project = project_of(script, command, values)
        if project:
            project = Path(project)
            project = str((project if project.is_absolute() else self.root / project).resolve())
        run = dict(id=uuid.uuid4().hex[:12], script=script, command=command, values=values,
                   argv=argv, display=display(argv, self.python, self.root), label=label or '',
                   project=project, read_only=ro, handoff=handoff or None,
                   started=time.time(), ended=None, status='running', code=None, pid=None, step='start')
        with self.lock:
            if not ro and self.busy:
                other = self.runs[self.busy]
                raise Refused(f"Another command is still running: {other['display']}. "
                              'Only one command that renders or changes a project runs at a time.')
            self.runs[run['id']] = run
            self.logs[run['id']] = []
            if not ro:
                self.busy = run['id']
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', **(env or {}))
        self.emit('run', public(run))
        threading.Thread(target=self._execute, args=(run, env), daemon=True).start()
        return public(run)

    def start_handoff_test(self, handoff):
        """Run only the handoff commands, to try them out."""
        with self.lock:
            if self.busy:
                raise Refused(f"Another command is still running: {self.runs[self.busy]['display']}.")
            run = dict(id=uuid.uuid4().hex[:12], script='handoff', command=None, values={}, argv=None,
                       display='handoff commands (test)', label='handoff test', project=None, read_only=False,
                       handoff=handoff, started=time.time(), ended=None, status='running', code=None, pid=None,
                       step='start')
            self.runs[run['id']] = run
            self.logs[run['id']] = []
            self.busy = run['id']
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
        self.emit('run', public(run))
        threading.Thread(target=self._execute, args=(run, env), daemon=True).start()
        return public(run)

    def _spawn(self, run, cmd, env, shell=False):
        kwargs = {}
        if os.name == 'nt':
            kwargs['creationflags'] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs['start_new_session'] = True     # its own group: Stop reaches hf and ffmpeg too
        with self.lock:
            if run.get('stop_requested'):
                return None
            proc = subprocess.Popen(cmd, cwd=self.root, env=env, stdin=subprocess.DEVNULL, shell=shell,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs)
            run['_proc'] = proc
            run['pid'] = proc.pid
        return proc

    def _execute(self, run, env):
        out = open(self.data / 'runs' / f"{run['id']}.log", 'w', encoding='utf8')
        lock = threading.Lock()
        buf = self.logs[run['id']]

        def make(stream):
            state = {'open': False}       # the last line of this stream is an unfinished progress line

            def emit(text, final):
                with lock:
                    if state['open'] and buf and buf[-1][0] == stream:
                        buf[-1] = [stream, text]
                        replace = True
                    else:
                        buf.append([stream, text])
                        replace = False
                    state['open'] = not final
                    if final:
                        out.write(text + '\n')
                        out.flush()
                    if len(buf) > 20000:
                        del buf[:5000]
                self.emit('log', dict(run=run['id'], stream=stream, text=text, replace=replace, final=final))
            return Lines(emit)

        def note(text):
            lines = make('note')
            lines.feed((text + '\n').encode())

        def follow(proc):
            def pump(pipe, stream):
                lines = make(stream)
                reader = getattr(pipe, 'read1', pipe.read)
                while True:
                    data = reader(65536)
                    if not data:
                        break
                    lines.feed(data)
                lines.close()
            threads = [threading.Thread(target=pump, args=(proc.stdout, 'out'), daemon=True),
                       threading.Thread(target=pump, args=(proc.stderr, 'err'), daemon=True)]
            for t in threads:
                t.start()
            code = proc.wait()
            for t in threads:
                t.join(10)
            for pipe in (proc.stdout, proc.stderr):
                pipe.close()
            return code

        def step(name):
            run['step'] = name
            self.emit('run', public(run))

        handoff = run.get('handoff') or {}
        held = None
        code, failure = None, None
        try:
            if handoff.get('lock_file'):
                import fcntl
                held = open(handoff['lock_file'], 'a')
                note(f"[handoff] holding {handoff['lock_file']} until the command has ended")
                fcntl.flock(held, fcntl.LOCK_EX)
            for shell in handoff.get('before') or []:
                step('handoff before')
                note(f'[handoff] $ {shell}')
                proc = self._spawn(run, shell, env, shell=True)
                if proc is None:
                    break
                hook = follow(proc)
                if hook:
                    failure = (f'The handoff command ended with {hook}: {shell}. The film command did not run. '
                               'Check the handoff settings, or run the command again.')
                    note('[handoff] ' + failure)
                    code = hook
                    break
            if failure is None and run['argv'] is None:      # a test of the handoff commands alone
                code = 0
            elif failure is None:
                step('command')
                proc = self._spawn(run, run['argv'], env)
                code = follow(proc) if proc else None
            for shell in handoff.get('after') or []:
                step('handoff after')
                note(f'[handoff] $ {shell}')
                proc = self._spawn(run, shell, env, shell=True) if not run.get('stop_requested') else None
                if proc and follow(proc):
                    note('[handoff] This command after the run failed. The film command itself is not affected.')
        except Exception as exc:  # report it in the run, never lose the run
            failure = failure or f'{type(exc).__name__}: {exc}'
            note('[screen] ' + failure)
        finally:
            if held:
                held.close()                   # closing the file releases the lock
            out.close()
        with self.lock:
            run['code'] = code
            run['ended'] = time.time()
            run['failure'] = failure
            run['status'] = 'stopped' if run.get('stop_requested') else ('ok' if code == 0 and not failure else 'failed')
            if self.busy == run['id']:
                self.busy = None
            run.pop('_proc', None)
            self._store(public(run))
            self.logs.pop(run['id'], None)
        self.emit('run', public(run))
        for hook in self.on_finish:
            try:
                hook(public(run))
            except Exception as exc:  # a hook must not take the runner down
                print('on_finish failed:', exc, file=sys.stderr)

    def stop(self, run_id, force=False):
        """Ctrl+C for the command and everything it started. force kills it."""
        with self.lock:
            run = self.runs.get(run_id)
            if not run or run['status'] != 'running':
                raise Refused('That command is not running.')
            run['stop_requested'] = True
            proc = run.get('_proc')
        if proc is None or proc.poll() is not None:
            return public(run)                # between steps: nothing further starts
        if os.name == 'nt':
            proc.send_signal(signal.CTRL_BREAK_EVENT if not force else signal.SIGTERM)
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL if force else signal.SIGINT)
            except ProcessLookupError:
                pass
        return public(run)

    def active(self):
        return [public(r) for r in self.runs.values() if r['status'] == 'running']

    def wait(self, run_id, timeout=None):
        """For tests and internal follow-ups: block until the run has ended."""
        deadline = None if timeout is None else time.time() + timeout
        while self.runs[run_id]['status'] == 'running':
            if deadline and time.time() > deadline:
                raise TimeoutError(run_id)
            time.sleep(.05)
        return public(self.runs[run_id])


def public(run):
    return {k: v for k, v in run.items() if not k.startswith('_')}


def display(argv, python, root):
    """The command as a person would type it in the Filmworkbench folder."""
    import shlex
    rest = list(argv)
    if rest[:2] == [python, '-u']:
        rest = ['python'] + rest[2:]
    prefix = str(Path(root)) + os.sep

    def short(token):
        # Paths inside the Filmworkbench folder are shown relative to it; the command runs from there.
        flag, eq, value = token.partition('=') if token.startswith('--') else ('', '', token)
        if value.startswith(prefix):
            value = Path(value).relative_to(root).as_posix()
        return flag + eq + value
    return ' '.join(shlex.quote(short(a)) for a in rest)
