"""Prepare one stage 1 trial or report its two accepted jobs. Never starts a render."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.trial import make

from wb_receipt import load, save, sha


PREFERENCE = ROOT / 'projects' / '.film-preference.json'
OPTIONS = {
    'default': 'No personal default. Quality to stage 2 is the usual choice.',
    'quality': 'Quality: refine the same takes to 1080p (stage 2).',
    'quick-hd': 'Quick HD: stop after stage 1 and export an enlarged 1080p copy.',
    'fast': 'Fast: one pass at 1344x768, same models. No upgrade to stages 2 or 3.',
    'pi-h3': 'pi-H3: the older fast mode with its own models. No voice samples, no stages 2 or 3.',
}
# Up to v0.4.9 a saved "fast" meant pi-H3. Whoever chose that keeps it.
SAVED = {'fast': 'fast-v1'}
READ = {'fast': 'pi-h3', 'fast-v1': 'fast'}
SMALL, STANDARD = '864x480', '960x544'


def nvidia_gb():
    """Installed memory of a single GPU. Never sum cards or guess the active one."""
    try:
        rows = subprocess.check_output(
            ['nvidia-smi', '--query-gpu=memory.total', '--format=csv,noheader,nounits'],
            text=True, timeout=5, stderr=subprocess.DEVNULL,
        ).strip().splitlines()
        if len(rows) == 1 and rows[0].strip().isdigit():
            return round(int(rows[0]) / 1024) or None
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def ram_gb():
    try:
        import psutil
    except ImportError:
        return None
    try:
        return round(psutil.virtual_memory().total / 1024**3) or None
    except (OSError, NotImplementedError, psutil.Error):
        return None


def trial_format(gpu, ram):
    return STANDARD if (gpu or 0) >= 12 and (ram or 0) >= 32 else SMALL


def describe(gpu, ram):
    fmt = trial_format(gpu, ram)
    print(f'NVIDIA VRAM: {gpu or "unknown"} GiB, system RAM: {ram or "unknown"} GiB '
          f'(rounded totals). Stage 1 trial: {fmt}.')
    if gpu is None or ram is None:
        print('Hardware unclear. The smaller size is a precaution. Check compatibility before rendering.')
    elif gpu < 8 or ram < 16:
        print('Below the tested memory range. A successful render is uncertain.')
    return fmt


def prepare(project, family, fmt):
    if project.exists():
        raise ValueError(f'{project} already exists. Use an unused folder.')
    make.pictures(make.supplied())
    import workbench
    # Use the normal setup checks and init defaults. Its final template instruction
    # becomes obsolete immediately because make.fill completes those files.
    output = StringIO()
    try:
        with redirect_stdout(output):
            workbench.main(['init', str(project), '--family', family, '--stage', '1',
                            '--s1-format', fmt, '--brief', 'Hardware trial'])
    except Exception:
        print(output.getvalue(), file=sys.stderr, end='')
        raise
    make.fill(project)
    print(f'Prepared {project.resolve()} for stage 1 only. No approval or rendering performed.')
    print('Review the plan and run the usual setup checks before rendering.')


def recommend(gpu, ram):
    """Optional advice about a future film. Does not change the trial target."""
    if gpu is None:
        return 'Check the GPU first. See docs/OTHER_HARDWARE.md for experimental options.'
    if gpu < 8 or (ram is not None and ram < 16):
        return 'Trial only to start. Below 8 GB NVIDIA VRAM or 16 GB RAM we have no memory test.'
    if gpu < 12:
        return ('Try 864x480. If the trial works, use Quick HD with --stage 1 --s1-format 864x480. '
                'Stage 2 stalled in our 8 GB simulation.')
    if gpu < 24:
        frames = 124 if gpu < 16 else 158
        return (f'Try Quick HD first. For later Quality, consider {frames}-frame clips. '
                'Stage 2 stalled with 243-frame clips in our 12 and 16 GB simulations. '
                'Check dialogue timing and free RAM per scene before filming.')
    if ram is None:
        return 'Check system RAM before choosing Quality. Add --ram-gb with the installed size.'
    if ram < 32:
        return 'Try Quick HD first. For later Quality, check free RAM per scene before filming.'
    return 'Try Quality to stage 2. Check free RAM for every scene before filming.'


# Canonical digest of the original two 243-frame shots, including prompts and picture names.
LEGACY_SCENES = '9803bdcbf671be0a8fe9d0378f4a390e745813d5166e3efce8ce9d245d20f6b2'


def trial_for(scenes):
    if not isinstance(scenes, list) or len(scenes) != 1 or len(scenes[0].get('shots', [])) != 2:
        raise ValueError('Expected two connected clips in one scene.')
    shots = scenes[0]['shots']
    if any(type(shot.get('seed')) is not int or shot['seed'] < 0 for shot in shots):
        raise ValueError('Expected a nonnegative integer seed for each clip.')
    trial = make.supplied()
    for template in (trial['scenes'], make.initial_scenes(trial)):
        normalized = [dict(shot, seed=ref['seed']) for shot, ref in zip(shots, template[0]['shots'])]
        if [dict(scenes[0], shots=normalized)] == template:
            return dict(trial, scenes=template)
    legacy = [dict(scenes[0], shots=[dict(shot, seed=1101+i) for i, shot in enumerate(shots)])]
    data = json.dumps(legacy, sort_keys=True, separators=(',', ':')).encode()
    if hashlib.sha256(data).hexdigest() == LEGACY_SCENES:
        return dict(scenes=legacy, pictures={**trial['pictures'], 'opening.png': '64dc39479791b8e6.png'})
    raise ValueError('The shots do not match a supplied trial.')


def original_attempt(state, job, record, original):
    """A retry note alone cannot establish that the original inputs were rendered."""
    expected = dict(record.get('binding') or {}, shot=original)
    for retry in state.get('retries', []):
        old = retry.get('records', {}).get(job, {})
        if (old.get('file') and old.get('binding') == expected
                and (not old.get('id') or old['id'] != record.get('id'))
                and ('started' not in old or 'started' not in record or old['started'] < record['started'])):
            return True
    return False


def measured(project, *, allow_pending=False):
    plan = load(project / 'production.json')
    fmt = plan.get('s1_format')
    if plan.get('mode') != 'quality' or fmt not in (SMALL, STANDARD):
        raise ValueError('Use the supplied trial at 864x480 or 960x544.')
    trial = trial_for(plan.get('scenes'))
    scene = plan['scenes'][0]
    digests = {name: sha(path) for name, path in make.pictures(trial).items()}
    images = [[name, digests[name]] for name in [scene['image'], *scene.get('refs', [])]]
    state = load(project / 'progress.json')
    records = state['records']
    seconds, notes = [], []
    for i, shot in enumerate(scene['shots']):
        job = f's1-0-{i}'
        record = records.get(job, {})
        accepted = record.get('accepted')
        if i and record.get('file') and shot['frames'] == 124 and not shot.get('voices'):
            raise ValueError('A finished continuation requires the supplied voice reference.')
        original = trial['scenes'][0]['shots'][i]
        if shot['seed'] != original['seed']:
            if not original_attempt(state, job, record, original):
                raise ValueError(f'No matching original attempt for the changed seed of {job}.')
            notes.append(f"Recorded retry for {job}: seed {original['seed']} -> {shot['seed']}. "
                         'The earlier attempt is excluded from the estimate.')
        if allow_pending and not accepted and not record.get('file'):
            continue
        if not record.get('file') or (not accepted and not allow_pending):
            raise ValueError(f'No accepted clip for {job}. Check the project status first.')
        files = images + [[name, sha(checked_path(project, name, '.wav'))] for name in shot.get('voices', [])]
        binding = record.get('binding')
        if (not isinstance(binding, dict) or binding.get('mode') != 'quality'
                or binding.get('s1_format') != fmt or binding.get('shot') != shot
                or type(binding['shot']['seed']) is not int
                or binding.get('files') != files or binding.get('model_map', {}) != plan.get('models', {})):
            raise ValueError(f'Inputs for {job} do not match the trial at {fmt} '
                             '(864x480 and 960x544 cannot be mixed).')
        if shot.get('voices'):
            notes.append(f'Voice reference for {job}: voice.wav matches the recorded SHA-256.')
        if not accepted:
            continue
        elapsed = record.get('elapsed_s')
        if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed <= 0:
            raise ValueError(f'Missing or invalid elapsed time for {job}.')
        seconds.append(elapsed)
    if len(seconds) == 1 and 's1-0-1' not in records and scene['shots'][1]['frames'] == 124:
        if not scene['shots'][1].get('voices'):
            notes.append('If the first line is clean, prepare the sample with python tools/trial_voice.py PROJECT.')
        else:
            notes.append('Listen to voice.wav before starting the second clip.')
    return seconds, fmt, [shot['frames'] for shot in scene['shots']], state, notes


def times(project):
    return measured(project)[0]


def checked_path(project, name, suffix):
    root = project.resolve()
    path = (root / name).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() != suffix or not path.is_file():
        raise ValueError('Missing or unexpected trial file.')
    return path


def show_files(project, state):
    records = state['records']
    extra = []

    def timing(label, record):
        elapsed = record.get('elapsed_s')
        if type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed > 0:
            extra.append(f'{label} {elapsed:.1f} s')

    decode = records.get('s1decode-0', {})
    if decode.get('accepted'):
        timing('joint decode', decode)
    for key, label in (('s1-0-0', 'First clip'), ('s1-0-1', 'Second clip'), ('preview', 'Complete scene')):
        record = records.get(key, {})
        if not record.get('file'):
            print(f'{label}: not assembled yet.' if key == 'preview' else f'{label}: not rendered yet.')
            continue
        try:
            path = checked_path(project, record['file'], '.mp4')
            if not record.get('file_sha') or sha(path) != record['file_sha']:
                raise ValueError('Unexpected file hash.')
        except (OSError, ValueError, TypeError, RuntimeError):
            print(f'{label}: missing or changed. Check project status.')
            continue
        print(f'{label}: {path}')
        if key == 'preview':
            timing('assembly', record)
    import wb_quick_hd
    if 'quick_hd' in state:
        try:
            path = checked_path(project, state['quick_hd']['file'], '.mp4')
            if not wb_quick_hd.current(state):
                raise ValueError('Export no longer matches the accepted film.')
        except (ValueError, KeyError, TypeError, OSError, RuntimeError):
            print('Quick HD: missing or changed. Check project status.')
        else:
            print(f'Quick HD: {path}')
            timing('Quick HD export', state['quick_hd'])
    if extra:
        print('Additional trial time:', ', '.join(extra))


def estimate(first, second, fmt=STANDARD, frames=(124, 124)):
    # A continuation reuses the last 56 frames of the previous shot at 24 fps.
    visible = (sum(frames) - 56) / 24
    minutes = (first + second) / 60
    projection = minutes * 180 / visible
    lines = [
        f'Trial at {fmt}: first clip {first:.1f} s, continuation {second:.1f} s, '
        f'{minutes:.1f} min combined for {visible:.2f} s of film ({frames[0]} + {frames[1]} - 56 frames).',
        f'Three minutes at this size and the same mix of clip lengths and joins: about '
        f'{projection:.0f} min of stage 1 rendering before retries.',
    ]
    if tuple(frames) == (124, 124):
        lines.append('This extrapolates 22.5 repeats of an eight-second scene. Long takes may cost less per second.')
    if tuple(frames) == (243, 243):
        per_take = minutes / 2
        lines += [
            'Separate planning example using the take counts from one three-minute film:',
            f'  22 takes, one per clip: {22 * per_take:.0f} min of rendering.',
            f'  32 takes, including 10 retries: {32 * per_take:.0f} min of rendering.',
            f'  Adding 73 min of other work from that film: about {(32 * per_take + 73) / 60:.1f} h to stage 1.',
        ]
    lines += [
        'Job times can include loading, waits and interruptions. Only the two accepted takes count.',
        'Different scenes or clip lengths can change the estimate. Setup, review, joint decoding, Quick HD and stages 2 and 3 are extra.',
    ]
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('project', nargs='?', type=Path, help='list available trial videos and report accepted jobs')
    actions.add_argument('--init', type=Path, metavar='PROJECT', help='prepare a new stage 1 trial after setup')
    actions.add_argument('--detect', action='store_true', help='show the local trial size without creating files')
    actions.add_argument('--remember', choices=OPTIONS, help='explicitly save a preference for future films')
    parser.add_argument('--family', choices=('codex', 'claude', 'local'), help='agent running --init')
    parser.add_argument('--nvidia-gb', type=int, help='override the NVIDIA VRAM total in whole GiB')
    parser.add_argument('--ram-gb', type=int, help='override the system RAM total in whole GiB')
    args = parser.parse_args(argv)
    if bool(args.init) != bool(args.family):
        parser.error('Use --init PROJECT and --family together.')
    gpu, ram = args.nvidia_gb, args.ram_gb
    if any(n is not None and n <= 0 for n in (gpu, ram)):
        parser.error('Memory sizes must be positive.')
    try:
        if args.init or args.detect:
            fmt = describe(nvidia_gb() if gpu is None else gpu, ram_gb() if ram is None else ram)
            if args.init:
                prepare(args.init, args.family, fmt)
            return
        if args.project:
            seconds, fmt, frames, state, notes = measured(args.project, allow_pending=True)
            if len(seconds) == 2:
                print(estimate(*seconds, fmt, frames))
            else:
                print(f'Trial at {fmt}: {len(seconds)}/2 clips accepted. Estimate available after both reviews.')
            for note in notes:
                print(note)
            show_files(args.project, state)
        if args.remember:
            PREFERENCE.parent.mkdir(exist_ok=True)
            save(PREFERENCE, {'preference': SAVED.get(args.remember, args.remember)})
        if not args.project:
            choice = load(PREFERENCE)['preference'] if PREFERENCE.exists() else 'default'
            print('Agent preference for new films:', OPTIONS[READ.get(choice, choice)])
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(f'Cannot process the trial: {exc}')
    if gpu or ram:
        print('Hardware suggestion:', recommend(gpu, ram))


if __name__ == '__main__':
    main()
