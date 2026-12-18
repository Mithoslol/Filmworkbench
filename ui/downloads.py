"""Show the progress of setup_models.py --download and --verify without changing it.

setup_models.py prints one JSON line per model when that model is finished. While a model downloads,
the progress is read from disk: hf writes into <cache>/<id>/ (partial data under
.cache/huggingface/download/*.incomplete), then setup_models.py copies the file to its target.
"""
import json
import subprocess
import threading
import time
from pathlib import Path

DONE = ('downloaded and verified', 'already verified', 'verified')


def parse_line(text):
    """A model line of setup_models.py, or None for any other output."""
    text = text.strip()
    if not text.startswith('{'):
        return None
    try:
        item = json.loads(text)
    except ValueError:
        return None
    return item if isinstance(item, dict) and 'id' in item and 'status' in item else None


def plan_argv(argv):
    """The same selection without --download or --verify: setup_models.py then only lists the files."""
    return [a for a in argv if a not in ('--download', '--verify')]


def read_plan(argv, cwd, timeout=120):
    """Run the listing (no network, no download) and return its models."""
    done = subprocess.run(plan_argv(argv), cwd=cwd, capture_output=True, text=True, timeout=timeout,
                          stdin=subprocess.DEVNULL)
    models = [m for m in map(parse_line, done.stdout.splitlines()) if m]
    if done.returncode and not models:
        raise ValueError((done.stderr or done.stdout).strip()[-2000:] or f'setup_models.py ended with {done.returncode}')
    return [model_from(m) for m in models]


def model_from(item):
    argv = item.get('command_argv') or []
    staging = remote = None
    if '--local-dir' in argv:
        staging = argv[argv.index('--local-dir') + 1]
    if len(argv) > 3:
        remote = argv[3]
    return dict(id=item['id'], file=item.get('file'), bytes=int(item.get('bytes') or 0),
                target=item.get('target'), source=item.get('source'), staging=staging, remote=remote,
                status=item.get('status'))


def _size(path):
    try:
        return Path(path).stat().st_size
    except (OSError, TypeError):
        return None


def measure(model):
    """(phase, bytes on disk) of one model that is not finished yet."""
    size = model['bytes']
    target = _size(model.get('target'))
    if target is not None:
        return ('copying', target) if target < size else ('checking', size)
    staging = Path(model['staging']) if model.get('staging') else None
    got = 0
    if staging:
        final = _size(staging / model['remote']) if model.get('remote') else None
        if final is not None and final >= size:
            return 'checking', size
        got = final or 0
        partial = staging / '.cache' / 'huggingface' / 'download'
        if partial.is_dir():
            for item in partial.rglob('*.incomplete'):
                got = max(got, _size(item) or 0)
    return 'downloading', min(got, size)


class Watch:
    """Follow one setup_models.py run. mode is 'download' or 'verify'."""

    def __init__(self, run_id, models, mode, emit, interval=1.0):
        self.run_id, self.mode, self.emit, self.interval = run_id, mode, emit, interval
        self.models = [dict(m, result=None, reason=None) for m in models]
        self.samples = {}         # id -> [(time, bytes)]
        self.failed = False
        self.ended = False
        self.stop_event = threading.Event()

    def line(self, text):
        item = parse_line(text)
        if not item:
            return
        for m in self.models:
            if m['id'] == item['id']:
                m['result'] = item['status']
                m['reason'] = item.get('reason')
                if item['status'] not in DONE:
                    self.failed = True
        self.publish()

    def snapshot(self, now=None):
        now = time.time() if now is None else now
        rows, active_seen = [], False
        total = sum(m['bytes'] for m in self.models)
        have = speed_total = 0
        for m in self.models:
            row = dict(id=m['id'], file=m['file'], bytes=m['bytes'], target=m['target'])
            if m['result']:
                ok = m['result'] in DONE
                row.update(phase='done' if ok else 'failed', status=m['result'], reason=m['reason'],
                           got=m['bytes'] if ok else 0)
            elif self.failed or self.ended:
                row.update(phase='not started' if self.failed else 'stopped', got=0)
            elif self.mode == 'verify':
                row.update(phase='checking' if not active_seen else 'waiting', got=0)
                active_seen = True
            else:
                phase, got = measure(m)
                if active_seen:
                    phase = 'waiting'
                active_seen = True
                row.update(phase=phase, got=got)
                samples = self.samples.setdefault(m['id'], [])
                samples.append((now, got))
                while len(samples) > 2 and now - samples[0][0] > 10:
                    samples.pop(0)
                speed = 0.0
                if len(samples) > 1 and samples[-1][0] > samples[0][0]:
                    speed = max(0.0, (samples[-1][1] - samples[0][1]) / (samples[-1][0] - samples[0][0]))
                row['speed'] = speed
                if phase in ('downloading', 'copying') and speed > 0:
                    row['eta'] = (m['bytes'] - got) / speed
                if phase == 'downloading':
                    speed_total = speed
            row['percent'] = round(100 * row['got'] / m['bytes'], 1) if m['bytes'] else 0
            have += row['got']
            rows.append(row)
        out = dict(run=self.run_id, mode=self.mode, models=rows, bytes=total, got=have,
                   percent=round(100 * have / total, 1) if total else 0, ended=self.ended)
        if speed_total > 0:
            out['speed'] = speed_total
            out['eta'] = (total - have) / speed_total
        return out

    def publish(self):
        self.emit('download', self.snapshot())

    def loop(self):
        while not self.stop_event.wait(self.interval):
            self.publish()

    def start(self):
        threading.Thread(target=self.loop, daemon=True).start()
        self.publish()

    def finish(self):
        self.ended = True
        self.stop_event.set()
        self.publish()
