"""Tests of the Filmworkbench screen. No GPU, no ComfyUI, no network.

    ui/.venv/bin/python -m unittest discover -s ui
"""
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import cli_schema  # noqa: E402
import comfy_watch  # noqa: E402
import downloads  # noqa: E402
import projects  # noqa: E402
from runner import Lines, Refused, Runner, build_argv, display, read_only  # noqa: E402

SCHEMA = json.loads(subprocess.run([sys.executable, str(HERE / 'cli_schema.py')], cwd=ROOT, capture_output=True,
                                   text=True, check=True, timeout=120).stdout)


def help_flags(script, command=None):
    argv = [sys.executable, str(ROOT / script)] + ([command] if command else []) + ['--help']
    text = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=60).stdout
    return set(re.findall(r'(?<![\w-])(--[a-z0-9][a-z0-9-]*)', text)) - {'--help'}


class SchemaCoversEveryOption(unittest.TestCase):
    def test_every_script_option_and_subcommand(self):
        self.assertEqual(set(SCHEMA), set(cli_schema.SCRIPTS))
        for script, spec in SCHEMA.items():
            commands = spec['commands'] or {None: spec}
            if spec['commands']:
                text = subprocess.run([sys.executable, str(ROOT / script), '--help'], cwd=ROOT, capture_output=True,
                                      text=True, timeout=60).stdout
                listed = set(re.search(r'\{([^}]*)\}', text).group(1).split(','))
                self.assertEqual(listed, set(spec['commands']), script)
            for command, sub in commands.items():
                with self.subTest(script=script, command=command):
                    flags = {a['flag'] for a in sub['args'] if a['flag']}
                    self.assertEqual(flags, help_flags(script, command))

    def test_workbench_matches_its_parser(self):
        setup = {a['dest']: a for a in SCHEMA['tools/workbench.py']['commands']['setup']['args']}
        self.assertEqual(setup['fast_route']['choices'], ['standard', 'obvpm', 'int8-sm86', 'int8-sm89'])
        self.assertEqual(setup['llm_sleeps']['kind'], 'flag')
        init = {a['dest']: a for a in SCHEMA['tools/workbench.py']['commands']['init']['args']}
        self.assertTrue(init['brief']['required'] and init['project']['positional'])
        models = {a['dest']: a for a in SCHEMA['setup_models.py']['args']}
        self.assertEqual(models['model_root']['kind'], 'append')
        self.assertEqual(models['download']['group'], models['verify']['group'])


class Argv(unittest.TestCase):
    def build(self, script, command, values):
        return build_argv(SCHEMA, script, command, values, python='py')[2:]

    def test_values_are_passed_without_a_shell(self):
        argv = self.build('tools/workbench.py', 'retry', dict(project='projects/a b', job='s1-0-0',
                                                               note='-seed 4; rm -rf / "quoted"'))
        self.assertEqual(argv, [str(ROOT / 'tools/workbench.py'), 'retry', 'projects/a b', '--note=-seed 4; rm -rf / "quoted"',
                                '--job=s1-0-0'])

    def test_empty_value_forgets_llm_server(self):
        argv = self.build('tools/workbench.py', 'setup', dict(llm_server='', llm_sleeps=False))
        self.assertEqual(argv[-1], '--llm-server=')
        self.assertNotIn('--llm-sleeps', argv)

    def test_lists_flags_and_appends(self):
        argv = self.build('film.py', None, dict(command='init', project='p', recipes=['K1', 'K3'], online=True))
        self.assertEqual(argv[1:], ['init', 'p', '--recipes', 'K1', 'K3', '--online'])
        argv = self.build('setup_models.py', None, dict(comfy_root='/c', model_root=['loras=/x', 'vae=/y']))
        self.assertEqual(argv[1:], ['--comfy-root=/c', '--model-root=loras=/x', '--model-root=vae=/y'])

    def test_refusals(self):
        cases = [
            ('tools/workbench.py', 'init', dict(project='p')),                       # --brief missing
            ('tools/workbench.py', 'status', dict(project='-x')),                    # positional as option
            ('tools/workbench.py', 'setup', dict(mode='slow')),                      # not a choice
            ('tools/workbench.py', 'setup', dict(colour='red')),                     # unknown argument
            ('tools/workbench.py', 'stage', dict(project='p', to='two')),            # not a number
            ('tools/workbench.py', 'nonsense', {}),
            ('setup_models.py', None, dict(comfy_root='/c', download=True, verify=True)),
            ('tools/trial_report.py', None, dict(detect=True, remember='quality')),
        ]
        for script, command, values in cases:
            with self.subTest(values=values), self.assertRaises(Refused):
                self.build(script, command, values)

    def test_read_only_commands(self):
        self.assertTrue(read_only('tools/workbench.py', 'status', {}))
        self.assertFalse(read_only('tools/workbench.py', 'next', {}))
        self.assertTrue(read_only('tools/trial_report.py', None, dict(detect=True)))
        self.assertFalse(read_only('tools/trial_report.py', None, dict(init='p', family='claude')))

    def test_display_is_relative_and_quoted(self):
        argv = build_argv(SCHEMA, 'tools/workbench.py', 'status', dict(project=str(ROOT / 'projects' / 'a b')), python='py')
        self.assertEqual(display(argv, 'py', ROOT), "python tools/workbench.py status 'projects/a b'")


class LineSplitting(unittest.TestCase):
    def collect(self, chunks):
        got = []
        lines = Lines(lambda text, final: got.append((text, final)))
        for c in chunks:
            lines.feed(c)
        lines.close()
        return got

    def test_carriage_return_replaces_the_line(self):
        self.assertEqual(self.collect([b'\r 10%\r 50%', b'\r100%\n', b'done\n']),
                         [(' 10%', False), (' 50%', False), ('100%', True), ('done', True)])

    def test_windows_line_end_split_across_reads(self):
        self.assertEqual(self.collect([b'one\r', b'\ntwo\xc3', b'\xa9\n', b'tail']),
                         [('one', True), ('two\u00e9', True), ('tail', True)])


SLOW = textwrap.dedent('''
    import sys, time
    from pathlib import Path
    print('started', flush=True)
    try:
        for i in range(3):
            sys.stderr.write(f'\\r{i}/3'); sys.stderr.flush(); time.sleep(.05)
        sys.stderr.write('\\n')
        time.sleep(30)
    finally:
        Path(sys.argv[1]).write_text('cleaned up')
''')


class RunnerBehaviour(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / 'slow.py').write_text(SLOW)
        (self.tmp / 'quick.py').write_text('print("hello")\n')
        (self.tmp / 'tools').symlink_to(ROOT / 'tools')
        arg = dict(dest='marker', flag=None, positional=True, kind='path', choices=None, required=True,
                   optional_positional=False, default=None, help='', metavar=None, group=None)
        self.schema = {'slow.py': dict(commands={}, args=[arg]), 'quick.py': dict(commands={}, args=[]),
                       'tools/workbench.py': SCHEMA['tools/workbench.py']}
        self.events = []
        self.runner = Runner(self.tmp / 'data', lambda k, d: self.events.append((k, d)), root=self.tmp)

    def test_one_changing_command_and_stop_cleans_up(self):
        marker = self.tmp / 'marker.txt'
        run = self.runner.start(self.schema, 'slow.py', None, dict(marker=str(marker)))
        deadline = time.time() + 10
        while not any(k == 'log' and d['text'] == 'started' for k, d in self.events) and time.time() < deadline:
            time.sleep(.05)
        with self.assertRaises(Refused):
            self.runner.start(self.schema, 'quick.py', None, {})
        time.sleep(.4)
        self.runner.stop(run['id'])
        done = self.runner.wait(run['id'], 15)
        self.assertEqual(done['status'], 'stopped')
        self.assertEqual(marker.read_text(), 'cleaned up')        # Ctrl+C let its finally run
        log = self.runner.log(run['id'])
        self.assertIn('started', log)
        self.assertIn('2/3', log)                                  # the progress line, once
        self.assertNotIn('0/3', log)
        replaced = [d for k, d in self.events if k == 'log' and d['stream'] == 'err' and d['replace']]
        self.assertTrue(replaced)
        later = self.runner.start(self.schema, 'quick.py', None, {})
        self.assertEqual(self.runner.wait(later['id'], 15)['status'], 'ok')
        history = (self.tmp / 'data' / 'history.jsonl').read_text().splitlines()
        self.assertEqual(len(history), 2)

    def test_read_only_runs_beside_a_changing_command(self):
        run = self.runner.start(self.schema, 'slow.py', None, dict(marker=str(self.tmp / 'm')))
        status = self.runner.start(self.schema, 'tools/workbench.py', 'status', dict(project=str(self.tmp)))
        self.runner.wait(status['id'], 30)
        self.runner.stop(run['id'], force=True)
        self.assertEqual(self.runner.wait(run['id'], 15)['status'], 'stopped')


class Handoff(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / 'film.py').write_text('import sys; print("film ran", flush=True); sys.exit(int(sys.argv[1]))\n')
        arg = dict(dest='code', flag=None, positional=True, kind='text', choices=None, required=True,
                   optional_positional=False, default=None, help='', metavar=None, group=None)
        self.schema = {'film.py': dict(commands={}, args=[arg])}
        self.runner = Runner(self.tmp / 'data', lambda k, d: None, root=self.tmp)

    def run_with(self, code, handoff):
        run = self.runner.start(self.schema, 'film.py', None, dict(code=code), handoff=handoff)
        return self.runner.wait(run['id'], 30), self.runner.log(run['id'])

    def test_before_command_after_in_order_with_lock(self):
        lock = self.tmp / 'gpu.lock'
        probe = f"{sys.executable} -c \"import fcntl,sys; f=open('{lock}'); " \
                "fcntl.flock(f, fcntl.LOCK_EX|fcntl.LOCK_NB)\" 2>/dev/null && echo free || echo held"
        done, log = self.run_with('0', dict(before=['echo first', probe], after=['echo last'], lock_file=str(lock)))
        self.assertEqual(done['status'], 'ok')
        text = [l for l in log if not l.startswith('[handoff]')]
        self.assertEqual(text, ['first', 'held', 'film ran', 'last'])

    def test_history_of_a_running_command_is_json(self):
        import json, time
        run = self.runner.start(self.schema, 'film.py', None, dict(code='0'),
                                handoff=dict(before=[f'{sys.executable} -c "import time; time.sleep(1)"'], after=[], lock_file=''))
        deadline = time.time() + 10
        while '_proc' not in self.runner.runs[run['id']] and time.time() < deadline:
            time.sleep(.02)
        json.dumps(self.runner.history())
        self.runner.wait(run['id'], 30)

    def test_failed_before_command_stops_the_film_command(self):
        done, log = self.run_with('0', dict(before=['exit 3'], after=['echo after'], lock_file=''))
        self.assertEqual((done['status'], done['code']), ('failed', 3))
        self.assertNotIn('film ran', log)
        self.assertIn('handoff command ended with 3', done['failure'])
        self.assertIn('after', log)

    def test_failed_after_command_keeps_the_result(self):
        done, _ = self.run_with('0', dict(before=[], after=['exit 1'], lock_file=''))
        self.assertEqual(done['status'], 'ok')
        done, _ = self.run_with('2', None)
        self.assertEqual(done['status'], 'failed')

    def test_which_commands_get_it(self):
        try:
            import server
        except ImportError as exc:
            self.skipTest(f'server needs fastapi: {exc}')
        uses = server.uses_comfy
        self.assertTrue(uses('tools/workbench.py', 'next', {}))
        self.assertTrue(uses('tools/workbench.py', 'check', dict(online=True)))
        self.assertFalse(uses('tools/workbench.py', 'check', {}))
        self.assertFalse(uses('tools/workbench.py', 'accept', {}))
        self.assertTrue(uses('film.py', None, dict(command='next')))
        self.assertFalse(uses('setup_models.py', None, dict(download=True)))
        saved = server.settings
        try:
            server.settings = lambda: dict(handoff=dict(when='local', before=['true'], after=[], lock_file=''))
            self.assertIsNone(server.handoff_for('tools/workbench.py', 'doctor', dict(online=True, family='claude')))
            self.assertEqual(server.handoff_for('tools/workbench.py', 'doctor', dict(online=True, family='local'))['before'], ['true'])
            server.settings = lambda: dict(handoff=dict(when='always', before=['true'], after=[], lock_file=''))
            self.assertIsNotNone(server.handoff_for('tools/workbench.py', 'run', dict(project='/nowhere')))
            self.assertIsNone(server.handoff_for('tools/workbench.py', 'status', dict(project='/nowhere')))
        finally:
            server.settings = saved


class ComfyEnd(unittest.TestCase):
    def test_empty_queue_ends_a_job_that_announces_no_end(self):
        import json
        from comfy_watch import ComfyWatch
        watch = ComfyWatch('http://127.0.0.1:8188', lambda k, d: None)
        def send(kind, **data):
            watch.handle(json.dumps(dict(type=kind, data=data)))
        send('progress', prompt_id='p', node='1', value=1, max=2)
        send('status', status=dict(exec_info=dict(queue_remaining=1)))
        self.assertFalse(watch.public().get('finished'))
        send('status', status=dict(exec_info=dict(queue_remaining=0)))
        self.assertEqual(watch.public()['finished'], 'finished')


FAKE_CLAUDE = """
import json, sys, os
def say(**e): print(json.dumps(e), flush=True)
for line in sys.stdin:
    m = json.loads(line)
    if m['type'] == 'user':
        say(type='system', subtype='init', session_id='s-1')
        say(type='stream_event', event=dict(type='content_block_start', content_block=dict(type='text')))
        say(type='stream_event', event=dict(type='content_block_delta', delta=dict(type='text_delta', text='I will ')))
        say(type='stream_event', event=dict(type='content_block_delta', delta=dict(type='text_delta', text='run it.')))
        say(type='stream_event', event=dict(type='content_block_stop'))
        say(type='assistant', message=dict(content=[dict(type='tool_use', id='t1', name='Bash', input=dict(command='touch x'))]))
        say(type='control_request', request_id='r1', request=dict(subtype='can_use_tool', tool_name='Bash',
            input=dict(command='touch x'), permission_suggestions=[dict(type='addRules', destination='localSettings')]))
    elif m['type'] == 'control_response':
        r = m['response']['response']
        kept = [x['destination'] for x in r.get('updatedPermissions', [])]
        say(type='user', message=dict(content=[dict(type='tool_result', tool_use_id='t1',
            content=f"{r['behavior']} {kept} {os.environ.get('FILMWORKBENCH_CHAT_AGENT')} {os.environ.get('ANTHROPIC_BASE_URL')}",
            is_error=r['behavior'] != 'allow')]))
        say(type='result', subtype='success', session_id='s-1', is_error=False, result='done')
"""

FAKE_CODEX = """
import json, sys
def say(**e): print(json.dumps(e), flush=True)
text = sys.stdin.read()
say(type='thread.started', thread_id='th-1')
say(type='item.completed', item=dict(id='1', type='agent_message', text=' '.join(sys.argv[1:])))
say(type='turn.completed')
"""


@unittest.skipIf(os.name == 'nt', 'the stand-in programs are scripts with a #! line')
class ChatAgents(unittest.TestCase):
    def setUp(self):
        import chat
        self.tmp = Path(tempfile.mkdtemp())
        for name, code in (('claude', FAKE_CLAUDE), ('codex', FAKE_CODEX)):
            (self.tmp / name).write_text(f'#!{sys.executable}\n{code}')
            (self.tmp / name).chmod(0o755)
        (self.tmp / 'key').write_text('k\n')
        self.config = dict(claude_bin=str(self.tmp / 'claude'), codex_bin=str(self.tmp / 'codex'),
                           local_key_file=str(self.tmp / 'key'), local_url='http://127.0.0.1:1')
        self.module = chat
        self.chat = chat.Chat(self.tmp / 'data', self.tmp, 'http://screen', self.config)
        self.addCleanup(self.chat.close)

    def wait(self, check):
        import time
        deadline = time.time() + 20
        while not check():
            self.assertLess(time.time(), deadline, self.chat.state())
            time.sleep(.02)

    def items(self, agent, kind):
        return [i for i in self.chat.state()['talks'][agent]['items'] if i['kind'] == kind]

    def turn(self, agent, allow, always=False):
        self.chat.send(agent, 'go')
        self.wait(lambda: self.chat.pending)
        with self.assertRaises(ValueError):
            self.chat.send(agent, 'again')            # one turn at a time
        self.chat.answer('r1', allow, always)
        self.wait(lambda: not self.chat.busy())
        return self.items(agent, 'tool')[-1]

    def test_text_permission_and_memory(self):
        tool = self.turn('claude', allow=True)
        self.assertEqual(self.items('claude', 'text')[0]['text'], 'I will run it.')
        self.assertEqual((tool['status'], tool['output']), ('ok', 'allow [] claude None'))
        self.chat.reset('claude')
        self.assertEqual(self.items('claude', 'tool'), [])
        self.assertEqual(self.turn('claude', allow=False)['status'], 'failed')

    def test_local_model_goes_to_its_server_and_allow_stays_in_the_chat(self):
        tool = self.turn('local', allow=True, always=True)
        self.assertEqual(tool['output'], "allow ['session'] local http://127.0.0.1:1")
        again = self.module.Chat(self.tmp / 'data', self.tmp, 'http://screen', self.config)
        self.assertEqual(again.talks['local']['session'], 's-1')

    def test_a_local_server_without_a_key(self):
        chat = self.module.Chat(self.tmp / 'other', self.tmp, 'http://screen', dict(self.config, local_key_file=''))
        self.assertEqual(chat.local_token(), 'no-key')
        self.assertIsNone(chat.missing('local'))
        chat.config['local_key_file'] = str(self.tmp / 'nowhere')
        self.assertIn('nowhere', chat.missing('local'))

    def test_codex_reads_only_unless_changes_are_allowed(self):
        self.chat.send('codex', 'look')
        self.wait(lambda: not self.chat.busy())
        self.assertIn('--sandbox read-only', self.items('codex', 'text')[-1]['text'])
        self.chat.send('codex', 'change', 'write')
        self.wait(lambda: not self.chat.busy())
        said = self.items('codex', 'text')[-1]['text']
        self.assertIn('resume', said)
        self.assertIn('sandbox_mode="workspace-write"', said)
        self.assertTrue(said.endswith('th-1 -'), said)


FAKE_AUTO = """
import json, sys
def say(**e): print(json.dumps(e), flush=True)
n, task = 0, ''
def act():
    say(type='assistant', message=dict(content=[dict(type='tool_use', id=f't{n}', name='Bash', input={})]))
    tool, data = 'Bash', dict(command='git push origin main' if task == 'push' else 'touch x')
    if task == 'question':
        tool, data = 'AskUserQuestion', dict(questions=[])
    say(type='control_request', request_id=f'r{n}', request=dict(subtype='can_use_tool', tool_name=tool, input=data))
for line in sys.stdin:
    m = json.loads(line)
    if m['type'] == 'user':
        n += 1
        if not m['message']['content'].startswith('Continue'):
            task = m['message']['content']
        act()
    elif m['type'] == 'control_response':
        r = m['response']['response']
        say(type='user', message=dict(content=[dict(type='tool_result', tool_use_id=f't{n}',
            content=r['behavior'] + ' ' + r.get('message', ''))]))
        say(type='result', subtype='success', is_error=False,
            result='all made' + chr(10) + 'DONE' if n > 1 else 'one step made')
"""


@unittest.skipIf(os.name == 'nt', 'the stand-in program is a script with a #! line')
class Autonomous(unittest.TestCase):
    def setUp(self):
        import chat
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / 'claude').write_text(f'#!{sys.executable}\n{FAKE_AUTO}')
        (self.tmp / 'claude').chmod(0o755)
        self.module = chat
        self.chat = chat.Chat(self.tmp / 'data', self.tmp, 'http://screen', dict(claude_bin=str(self.tmp / 'claude')))
        self.addCleanup(self.chat.close)

    wait = ChatAgents.wait

    def items(self, kind):
        return [i for i in self.chat.state()['talks']['claude']['items'] if i['kind'] == kind]

    def finished(self):
        self.wait(lambda: any(n['text'] == 'Autonomous: finished.' for n in self.items('note')))

    def test_it_allows_and_goes_on_until_done(self):
        self.chat.send('claude', 'go', 'auto')
        self.finished()
        self.assertEqual([t['output'] for t in self.items('tool')], ['allow ', 'allow '])
        self.assertFalse(self.chat.busy() or self.chat.pending)
        self.assertEqual(sum(n['text'].startswith('Continue') for n in self.items('note')), 1)

    def test_a_push_is_still_asked(self):
        self.chat.send('claude', 'push', 'auto')
        self.wait(lambda: self.chat.pending)
        self.assertIn('publishes', self.chat.pending['r1']['why'])

    def test_questions_are_left_to_the_agent(self):
        self.chat.send('claude', 'question', 'auto')
        self.finished()
        self.assertIn('deny Autonomous mode', self.items('tool')[0]['output'])

    def test_switching_from_ask_to_autonomous_in_one_conversation(self):
        self.chat.send('claude', 'go')
        self.wait(lambda: self.chat.pending)
        self.chat.answer('r1', True)
        self.wait(lambda: not self.chat.busy())
        self.chat.send('claude', 'go', 'auto')        # a new process, so that it gets the autonomous prompt
        self.finished()

    def paused_before_the_first_action(self):
        import time
        real = self.chat._claude_event

        def pause_first(agent, event):                # the person presses Pause while the agent is thinking
            if event['type'] == 'control_request':
                self.chat.pause(agent)
                self.chat._claude_event = real
            real(agent, event)
        self.chat._claude_event = pause_first
        self.chat.send('claude', 'go', 'auto')
        self.wait(lambda: self.chat.held['claude'])
        time.sleep(.2)
        self.assertEqual(self.items('tool')[0]['status'], 'running')

    def test_pause_holds_and_resume_goes_on(self):
        self.paused_before_the_first_action()
        self.chat.resume('claude')
        self.finished()
        self.assertEqual(self.items('tool')[0]['output'], 'allow ')

    def test_words_while_paused_replace_the_action(self):
        self.paused_before_the_first_action()
        self.chat.send('claude', 'use blue', 'auto')
        self.finished()
        self.assertIn('deny The person paused you and says: use blue', self.items('tool')[0]['output'])

    def test_what_is_still_asked(self):
        ask = lambda command: self.module.must_ask('Bash', dict(command=command), self.tmp)
        screen = "python ui/screen_run.py tools/workbench.py accept --values '%s'"
        for command in ('python tools/workbench.py accept p --by user', screen % '{"by": "user"}', 'pip install x',
                        'sudo apt-get -y install x', 'python setup_models.py --download', 'hf download a/b',
                        screen % '{"download": true}', 'git -C x push', 'gh pr create', 'systemctl restart comfyui',
                        'kill 12', 'rm -rf /etc/x', 'rm ~/notes'):
            self.assertIsNotNone(ask(command), command)
        for command in ('ls -l', 'pip list', 'git commit -m x', 'rm -rf projects/a', f'rm {self.tmp}/a',
                        screen % '{"by": "local/1"}', screen % '{"prompt": "no time to kill \\"here\\""}'):
            self.assertIsNone(ask(command), command)
        self.assertIsNone(self.module.must_ask('Write', dict(file_path='projects/a/plan.md'), self.tmp))
        self.assertIsNotNone(self.module.must_ask('Write', dict(file_path='/etc/passwd'), self.tmp))


class PasswordAndPictures(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        old = os.environ.get('FILMWORKBENCH_SCREEN_HOME')
        os.environ['FILMWORKBENCH_SCREEN_HOME'] = str(self.tmp)
        self.addCleanup(lambda: os.environ.pop('FILMWORKBENCH_SCREEN_HOME') if old is None
                        else os.environ.__setitem__('FILMWORKBENCH_SCREEN_HOME', old))

    def test_password(self):
        import auth
        word = auth.password()
        self.assertGreaterEqual(len(word), 20)
        if os.name != 'nt':
            self.assertEqual(auth.password_file().stat().st_mode & 0o777, 0o600)
        self.assertTrue(auth.allowed({}, {'x-screen-password': word}))
        self.assertTrue(auth.allowed({auth.COOKIE: auth.token()}, {}))
        self.assertFalse(auth.allowed({auth.COOKIE: 'x'}, {'x-screen-password': 'x'}))
        self.assertFalse(auth.allowed({}, {}))

    def test_delete_a_listed_project(self):
        try:
            import server
        except ImportError as exc:
            self.skipTest(f'server needs fastapi: {exc}')
        from types import SimpleNamespace
        from fastapi import HTTPException
        tmp = Path(tempfile.mkdtemp()).resolve()
        film, unlisted = tmp / 'film', tmp / 'unlisted'
        for folder in (film, unlisted):
            folder.mkdir()
            (folder / 'production.json').write_text('{}')
        saved = server.OPENED, server.runner
        server.OPENED = tmp / 'opened.json'
        server.OPENED.write_text(json.dumps([str(film)]))
        server.runner = SimpleNamespace(busy=None, active=lambda: [])
        try:
            with self.assertRaises(HTTPException) as caught:
                server.project_delete(dict(path=str(film), name='film'), SimpleNamespace(cookies={}, headers={}))
            self.assertEqual(caught.exception.status_code, 401)
            with self.assertRaises(HTTPException):
                server.delete_project(unlisted)
            (film / 'controller.lock').write_text('1')
            with self.assertRaises(HTTPException):
                server.delete_project(film)
            self.assertTrue(film.is_dir())
            (film / 'controller.lock').unlink()
            server.delete_project(film)
            self.assertFalse(film.exists())
            self.assertTrue(unlisted.is_dir())
            self.assertEqual(json.loads(server.OPENED.read_text()), [])
        finally:
            server.OPENED, server.runner = saved

    def test_handoff_commands_need_it(self):
        try:
            import server
        except ImportError as exc:
            self.skipTest(f'server needs fastapi: {exc}')
        from types import SimpleNamespace
        from fastapi import HTTPException
        nobody = SimpleNamespace(cookies={}, headers={})
        for call in (lambda: server.put_settings({}, nobody), lambda: server.test_handoff(nobody),
                     lambda: server.chat_send({}, nobody), lambda: server.restart(nobody),
                     lambda: server.chat_state(nobody)):
            with self.assertRaises(HTTPException) as caught:
                call()
            self.assertEqual(caught.exception.status_code, 401)

    def test_picture_handoff_and_files(self):
        import make_image
        with self.assertRaises(ValueError):
            make_image.target('/etc/x.png')
        with self.assertRaises(ValueError):
            make_image.target('README.md')
        self.assertEqual(make_image.pick_model(None, ['a', 'qwen-image-2.1-UC.safetensors']), 'qwen-image-2.1-UC.safetensors')
        self.assertEqual(make_image.pick_turbo(None, ['x.safetensors', 'a/Qwen-Image-2.1-turbo.safetensors']),
                         'a/Qwen-Image-2.1-turbo.safetensors')
        with self.assertRaises(ValueError):
            make_image.pick_turbo(None, ['qwen-edit-turbo.safetensors'])
        job = make_image.graph('p', 'm', 't', 'v', 1, 64, 64, 8, 'lora', ['a.png', 'b.png'])
        self.assertEqual(job['5']['inputs']['images.image_2'], ['22', 0])
        self.assertEqual(job['4']['inputs']['model'], ['10', 0])
        try:
            import server
        except ImportError as exc:
            self.skipTest(f'server needs fastapi: {exc}')
        saved = server.settings
        server.settings = lambda: dict(handoff=dict(when='local', before=['true'], after=[], lock_file=''))
        try:
            self.assertIsNotNone(server.handoff_for('ui/make_image.py', None, {}))
            values = dict(online=True, family='claude')
            self.assertIsNone(server.handoff_for('tools/workbench.py', 'doctor', values))
            self.assertIsNotNone(server.handoff_for('tools/workbench.py', 'doctor', values, 'local'))
        finally:
            server.settings = saved


class DownloadProgress(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.models = [
            dict(id='a', file='a.safetensors', bytes=1000, target=str(self.tmp / 'models' / 'a.safetensors'),
                 staging=str(self.tmp / 'cache' / 'a'), remote='sub/a.safetensors', source=''),
            dict(id='b', file='b.safetensors', bytes=3000, target=str(self.tmp / 'models' / 'b.safetensors'),
                 staging=str(self.tmp / 'cache' / 'b'), remote='b.safetensors', source=''),
        ]
        self.events = []

    def test_growing_partial_file_gives_percent_speed_and_eta(self):
        w = downloads.Watch('r', self.models, 'download', lambda k, d: self.events.append(d))
        partial = Path(self.models[0]['staging']) / '.cache' / 'huggingface' / 'download' / 'sub'
        partial.mkdir(parents=True)
        (partial / 'a.safetensors.123.incomplete').write_bytes(b'x' * 200)
        first = w.snapshot(now=100.0)
        self.assertEqual(first['models'][0]['phase'], 'downloading')
        self.assertEqual(first['models'][0]['percent'], 20.0)
        self.assertEqual(first['models'][1]['phase'], 'waiting')
        (partial / 'a.safetensors.123.incomplete').write_bytes(b'x' * 600)
        second = w.snapshot(now=102.0)
        row = second['models'][0]
        self.assertEqual(row['speed'], 200.0)
        self.assertEqual(row['eta'], 2.0)
        self.assertEqual(second['got'], 600)
        self.assertEqual(second['eta'], (4000 - 600) / 200)

    def test_finished_lines_copy_and_failure(self):
        w = downloads.Watch('r', self.models, 'download', lambda k, d: self.events.append(d))
        final = Path(self.models[0]['staging']) / 'sub' / 'a.safetensors'
        final.parent.mkdir(parents=True)
        final.write_bytes(b'x' * 1000)
        self.assertEqual(w.snapshot()['models'][0]['phase'], 'checking')
        target = Path(self.models[0]['target'])
        target.parent.mkdir(parents=True)
        target.write_bytes(b'x' * 400)
        self.assertEqual(w.snapshot()['models'][0]['phase'], 'copying')
        w.line(json.dumps(dict(id='a', status='downloaded and verified')))
        self.assertEqual(self.events[-1]['models'][0]['phase'], 'done')
        self.assertEqual(self.events[-1]['models'][1]['phase'], 'downloading')
        w.line(json.dumps(dict(id='b', status='failed', reason='Download size or SHA-256 mismatch')))
        last = self.events[-1]['models'][1]
        self.assertEqual((last['phase'], last['reason']), ('failed', 'Download size or SHA-256 mismatch'))
        self.assertIsNone(downloads.parse_line('Install Hugging Face CLI first'))

    def test_listing_comes_from_setup_models(self):
        comfy = self.tmp / 'comfy'
        (comfy / 'models').mkdir(parents=True)
        argv = build_argv(SCHEMA, 'setup_models.py', None, dict(comfy_root=str(comfy), all=True, download=True))
        models = downloads.read_plan(argv, ROOT)
        self.assertEqual(len(models), 7)
        self.assertAlmostEqual(sum(m['bytes'] for m in models) / 1e9, 54.5, delta=.1)
        self.assertTrue(all(m['staging'].startswith(str(comfy)) and m['remote'] for m in models))
        self.assertFalse(any((comfy / 'models').rglob('*')))         # listing only, nothing written


class ProjectState(unittest.TestCase):
    def setUp(self):
        self.p = Path(tempfile.mkdtemp()) / 'film'
        self.p.mkdir()
        (self.p / 'opening.png').write_bytes(b'png')
        (self.p / 'plan.md').write_text('A plan.')
        shot = dict(prompt='p', frames=124, seed=1)
        plan = dict(brief='b', mode='quality', family='claude', review='autonomous', stage=1, s1_format='960x544',
                    scenes=[dict(image='opening.png', refs=[], shots=[shot, dict(shot, seed=2)])])
        (self.p / 'production.json').write_text(json.dumps(plan))
        clip = self.p / 'runs' / 'r0' / 'render.mp4'
        clip.parent.mkdir(parents=True)
        clip.write_bytes(b'mp4')
        (self.p / 'runs' / 'r1').mkdir()
        (self.p / 'runs' / 'r1' / 'graph.json').write_text('{}')
        self.records = {
            's1-0-0': dict(id='r0', file=str(clip), accepted=dict(by='claude/r1', note='ok')),
            's1-0-1': dict(id='r1', started=time.time()),
        }
        self.save()

    def save(self):
        (self.p / 'progress.json').write_text(json.dumps(dict(started=1, records=self.records)))

    def test_states_follow_the_records(self):
        s = projects.workbench_state(self.p)
        self.assertEqual([j['key'] for j in s['jobs']], ['s1-0-0', 's1-0-1', 'preview'])
        self.assertEqual([j['status'] for j in s['jobs']], ['accepted', 'unconfirmed', 'waiting'])
        self.assertEqual(s['next_job'], 's1-0-1')
        self.assertEqual(s['done'], 1)
        self.assertEqual(projects.workbench_state(self.p, running=True)['jobs'][1]['status'], 'rendering')
        (self.p / 'runs' / 'r1' / 'submission.json').write_text('{"prompt_id": "x"}')
        self.records['s1-0-1'].update(failure='CUDA error', render_failed=True)
        self.save()
        self.assertEqual(projects.workbench_state(self.p)['jobs'][1]['status'], 'failed')
        self.records['s1-0-1'] = dict(id='r1', file=str(self.p / 'runs' / 'r0' / 'render.mp4'))
        self.save()
        self.assertEqual(projects.workbench_state(self.p)['jobs'][1]['status'], 'review')

    def test_schedule_errors_are_shown(self):
        plan = json.loads((self.p / 'production.json').read_text())
        plan['scenes'][0]['shots'][0]['frames'] = 100
        (self.p / 'production.json').write_text(json.dumps(plan))
        s = projects.workbench_state(self.p)
        self.assertEqual(s['jobs'], [])
        self.assertIn('17k+5', s['errors'][0])

    def test_prompt_ids_name_the_job(self):
        (self.p / 'runs' / 'r1' / 'submission.json').write_text('{"prompt_id": "abc"}')
        (self.p / 'runs' / 'r1' / 'graph.json').write_text('{"8": {"class_type": "KSampler"}}')
        found = projects.Resolver(lambda: [str(self.p)])('abc')
        self.assertEqual((found['key'], found['nodes']['8']), ('s1-0-1', 'KSampler'))


class ComfyMessages(unittest.TestCase):
    def test_progress_and_preview(self):
        events = []
        w = comfy_watch.ComfyWatch('http://127.0.0.1:8188', lambda k, d: events.append((k, d)),
                                   resolve=lambda pid: dict(name='film', key='s1-0-0', nodes={'5': 'Sampler'}))
        self.assertTrue(w.ws_url().startswith('ws://127.0.0.1:8188/ws?clientId='))
        w.handle(json.dumps(dict(type='execution_start', data=dict(prompt_id='p1'))))
        w.handle(json.dumps(dict(type='executing', data=dict(prompt_id='p1', node='5'))))
        w.handle(json.dumps(dict(type='progress', data=dict(prompt_id='p1', node='5', value=3, max=8))))
        state = events[-1][1]
        self.assertEqual((state['job']['key'], state['node_type'], state['value'], state['max']), ('s1-0-0', 'Sampler', 3, 8))
        w.handle(struct.pack('>II', 1, 1) + b'\xff\xd8jpeg')
        kind, preview = events[-1]
        self.assertEqual((kind, preview['mime'], preview['job']['key']), ('preview', 'image/jpeg', 's1-0-0'))
        meta = json.dumps(dict(node_id='5', image_type='image/png')).encode()
        w.handle(struct.pack('>II', 4, len(meta)) + meta + b'png')
        self.assertEqual(events[-1][1]['mime'], 'image/png')
        w.handle(json.dumps(dict(type='executing', data=dict(prompt_id='p1', node=None))))
        self.assertEqual(events[-1][1]['finished'], 'finished')


class ServerFiles(unittest.TestCase):
    def test_files_outside_or_secret_are_refused(self):
        try:
            import server
        except ImportError as exc:
            self.skipTest(f'server needs fastapi: {exc}')
        self.assertIsNotNone(server.allowed(ROOT / 'README.md'))
        self.assertIsNone(server.allowed('/etc/passwd'))
        self.assertIsNone(server.allowed(ROOT / 'projects' / '..' / '..' / 'outside'))
        self.assertIsNone(server.within(ROOT / '.env'))
        self.assertIsNone(server.within(ROOT / '.git' / 'config'))


if __name__ == '__main__':
    unittest.main()
