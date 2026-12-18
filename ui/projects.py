"""Read Filmworkbench projects for the screen. Nothing here writes to a project.

The job list comes from the runner's own schedule (tools/wb_jobs.py), so the screen shows the same
order as the commands.
"""
import contextlib
import io
import json
import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

PICTURES = ('.png', '.jpg', '.jpeg', '.webp')
SOUNDS = ('.wav', '.mp3', '.flac', '.m4a')
JOB_NAMES = {
    's1': 'Stage 1 clip', 's1decode': 'Joint decode (trial)', 'preview': 'Stage 1 film',
    's2': 'Stage 2 refine', 'decode': 'Joint decode', 'master': '1080p master',
    'uhd': '4K refine', 'uhddec': '4K decode window', 'final4k': '4K film', 'fast': 'Fast clip',
}


def _load(path):
    from wb_receipt import load
    return load(path)


def _quiet(fn, *args):
    """Run a tools function. Some print warnings; the screen shows errors, not their chatter."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return fn(*args)


def _text(path, limit=400_000):
    try:
        return path.read_text('utf8', 'replace')[:limit]
    except OSError:
        return None


def kind_of(p):
    if (p / 'production.json').is_file():
        return 'workbench'
    if (p / 'film.json').is_file():
        return 'recipe'
    return None


# ====================================================================================== workbench
_HD_CACHE = {}


def quick_hd(p, st):
    """wb_quick_hd.current hashes the export. Do that again only when a file changed."""
    import wb_quick_hd
    hd = st.get('quick_hd')
    if not hd:
        return None
    marks = []
    for name in (hd.get('file'), str(p / 'progress.json')):
        try:
            info = os.stat(name)
            marks.append((info.st_size, info.st_mtime_ns))
        except (OSError, TypeError):
            marks.append(None)
    key = (str(p), tuple(marks))
    if key not in _HD_CACHE:
        _HD_CACHE.clear()
        _HD_CACHE[key] = wb_quick_hd.current(st)
    return _HD_CACHE[key]


def job_status(p, record, running):
    if record is None:
        return 'waiting'
    if record.get('accepted'):
        return 'accepted'
    if 'file' in record:
        return 'review'
    run = p / 'runs' / record.get('id', '-')
    if (run / 'graph.json').is_file() and not (run / 'submission.json').exists() and not running:
        return 'unconfirmed'
    if record.get('failure') or record.get('render_failed'):
        return 'failed'
    return 'rendering' if running else 'started'


def workbench_state(p, running=False):
    """Everything the project screen shows. running: a command works on this project right now."""
    p = Path(p).resolve()
    import wb_jobs
    import workbench
    plan = _load(p / 'production.json')
    st = _load(p / 'progress.json') if (p / 'progress.json').is_file() else dict(records={})
    records = st.get('records', {})
    out = dict(kind='workbench', path=str(p), name=p.name, plan=plan, errors=[])
    try:
        jobs = _quiet(wb_jobs.schedule, plan)
    except Exception as exc:  # the plan is not complete yet: show why, as the runner would
        jobs = []
        out['errors'].append(f'Schedule: {exc}')
    try:
        out['target'] = wb_jobs.target(plan) if plan.get('mode') == 'quality' else None
    except ValueError as exc:
        out['target'] = None
        out['errors'].append(str(exc))
    out['stage'] = st.get('stage')
    out['stage_names'] = {str(k): v[1] for k, v in workbench.STAGES.items()}
    out['dims'] = None
    if plan.get('mode') == 'quality':
        try:
            out['dims'] = [list(d) for d in wb_jobs.dims(plan)]
        except KeyError:
            pass
    listed = []
    first_open = None
    for job in jobs:
        name = wb_jobs.key(job)
        r = records.get(name)
        status = job_status(p, r, running)
        if first_open is None and status != 'accepted':
            first_open = name
        item = dict(key=name, type=job[0], scene=job[1] if len(job) > 1 else None,
                    shot=job[2] if len(job) > 2 else None, technical=job[0] in workbench.TECHNICAL,
                    label=JOB_NAMES.get(job[0], job[0]), status=status)
        if r:
            item.update({k: r.get(k) for k in ('id', 'file', 'latent', 'elapsed_s', 'accepted', 'failure',
                                               'render_failed', 'input_review', 'started')})
            if status == 'rendering' or status == 'started':
                item['live_s'] = time.time() - r['started'] if r.get('started') else None
        listed.append(item)
    out['jobs'] = listed
    out['next_job'] = first_open
    out['outdated'] = [k for k in records if k not in {j['key'] for j in listed}]
    out['done'] = sum(j['status'] == 'accepted' for j in listed)
    out['approved'] = st.get('plan', {}).get('review') if st.get('plan') else None
    out['plan_changed'] = False
    if st.get('plan') and (p / 'plan.md').is_file():
        from wb_receipt import sha
        out['plan_changed'] = sha(p / 'plan.md') != st['plan'].get('sha')
    out['retries'] = [dict(note=r.get('note'), jobs=list(r.get('records', {})), quick_hd=bool(r.get('quick_hd')))
                      for r in st.get('retries', [])]
    out['stages'] = st.get('stages', [])
    out['delivered'] = st.get('delivered')
    try:
        hd = quick_hd(p, st)
    except Exception:
        hd = None
    out['quick_hd'] = hd
    names = dict(workbench.STAGES.values())
    if plan.get('mode') == 'fast':
        names = {'master': 'Fast film, 1344×768'}    # a Fast film is stored as job master; it has no stages
    out['films'] = [dict(job=job, name=name, file=records[job]['file'], accepted=bool(records[job].get('accepted')))
                    for job, name in names.items() if records.get(job, {}).get('file')]
    out['started'] = st.get('started')
    out['texts'] = {name: _text(p / name) for name in ('plan.md', 'corrections.md') if (p / name).is_file()}
    out['files'] = media(p)
    out['trial'] = bool(plan.get('trial_join'))
    return out


def media(p):
    """Pictures and sounds in the project folder (inputs), newest last."""
    found = []
    for item in sorted(p.iterdir()):
        if item.is_file() and item.suffix.lower() in PICTURES + SOUNDS:
            found.append(dict(name=item.name, path=str(item), kind='picture' if item.suffix.lower() in PICTURES
                              else 'sound', size=item.stat().st_size))
    return found


# ====================================================================================== recipes
def recipe_state(p, running=False):
    p = Path(p).resolve()
    plan = _load(p / 'film.json')
    state = _load(p / 'state.json') if (p / 'state.json').is_file() else dict(jobs={})
    jobs = []
    try:
        import film
        for _, _, name in film.jobs(plan):
            item = dict(state.get('jobs', {}).get(name, {}))
            jobs.append(dict(key=name, status=item.get('status', 'pending'), video=item.get('video'),
                             note=item.get('note')))
    except Exception as exc:
        return dict(kind='recipe', path=str(p), name=p.name, plan=plan, jobs=[], errors=[str(exc)],
                    files=media(p), reviews=state.get('reviews', []))
    return dict(kind='recipe', path=str(p), name=p.name, plan=plan, jobs=jobs, errors=[], files=media(p),
                reviews=state.get('reviews', []), final=state.get('final'))


def state(p, running=False):
    k = kind_of(Path(p))
    if k == 'workbench':
        return workbench_state(p, running)
    if k == 'recipe':
        return recipe_state(p, running)
    raise FileNotFoundError(f'No Filmworkbench project in {p}')


# ====================================================================================== listing
def summary(p, running=False):
    try:
        s = state(p, running)
    except Exception as exc:
        return dict(path=str(p), name=Path(p).name, kind=kind_of(Path(p)), error=str(exc))
    plan = s['plan']
    thumb = next((f['path'] for f in s['files'] if f['kind'] == 'picture' and f['name'].startswith('opening')),
                 next((f['path'] for f in s['files'] if f['kind'] == 'picture'), None))
    try:
        changed = max((Path(p) / n).stat().st_mtime for n in ('production.json', 'progress.json', 'film.json',
                                                               'state.json') if (Path(p) / n).is_file())
    except ValueError:
        changed = None
    return dict(path=s['path'], name=s['name'], kind=s['kind'], mode=plan.get('mode'), review=plan.get('review') or
                plan.get('review_mode'), family=plan.get('family'), target=s.get('target'),
                brief=plan.get('brief') or plan.get('plan'), trial=s.get('trial', False),
                next_job=s.get('next_job'), done=s.get('done', sum(j['status'] == 'accepted' for j in s['jobs'])),
                total=len(s['jobs']), errors=s['errors'], thumb=thumb, changed=changed,
                approved=bool(s.get('approved')))


def list_projects(extra=()):
    seen, out = set(), []
    base = ROOT / 'projects'
    candidates = sorted(base.iterdir()) if base.is_dir() else []
    for p in list(candidates) + [Path(x) for x in extra]:
        p = p.resolve()
        if p in seen or not p.is_dir() or not kind_of(p):
            continue
        seen.add(p)
        out.append(summary(p))
    return out


# ====================================================================================== prompt ids
class Resolver:
    """Name the Filmworkbench job behind a ComfyUI prompt_id, from runs/<id>/submission.json."""

    def __init__(self, folders):
        self.folders = folders          # callable: project folders to search
        self.known = {}
        self.scanned = 0
        self.lock = threading.Lock()

    def __call__(self, prompt_id):
        with self.lock:
            if prompt_id not in self.known and time.time() - self.scanned > 1:
                self._scan()
            found = self.known.get(prompt_id)
        if not found:
            return None
        return dict(found, key=self._key(found))

    def _scan(self):
        self.scanned = time.time()
        for folder in self.folders():
            runs = Path(folder) / 'runs'
            if not runs.is_dir():
                continue
            for ticket in runs.glob('*/submission.json'):
                try:
                    pid = json.loads(ticket.read_text('utf8'))['prompt_id']
                except (OSError, ValueError, KeyError, TypeError):
                    continue
                if pid in self.known:
                    continue
                nodes = {}
                try:
                    graph = json.loads((ticket.parent / 'graph.json').read_text('utf8'))
                    nodes = {k: v.get('class_type') for k, v in graph.items() if isinstance(v, dict)}
                except (OSError, ValueError):
                    pass
                self.known[pid] = dict(project=str(Path(folder).resolve()), name=Path(folder).name,
                                       run=ticket.parent.name, nodes=nodes)

    @staticmethod
    def _key(found):
        try:
            records = json.loads((Path(found['project']) / 'progress.json').read_text('utf8'))['records']
        except (OSError, ValueError, KeyError):
            return None
        for name, r in records.items():
            if r.get('id') == found['run']:
                return name
        return None


# ====================================================================================== saved choices
def saved_choices():
    import wb_setup
    out = dict(setup=None, preference=None, preference_text=None)
    if Path(wb_setup.PREFERENCES).is_file():
        try:
            out['setup'] = _load(wb_setup.PREFERENCES)
        except (OSError, ValueError) as exc:
            out['setup_error'] = str(exc)
    try:
        import trial_report
        choice = _load(trial_report.PREFERENCE)['preference'] if trial_report.PREFERENCE.exists() else 'default'
        out['preference'] = choice
        out['preference_text'] = trial_report.OPTIONS.get(choice)
        out['preference_options'] = trial_report.OPTIONS
    except Exception as exc:
        out['preference_error'] = str(exc)
    out['setup_path'] = str(wb_setup.PREFERENCES)
    return out
