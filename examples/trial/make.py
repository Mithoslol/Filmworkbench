"""Fill a new quality project with the supplied eight-second trial."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def supplied():
    return json.loads((HERE / 'trial.json').read_text('utf-8-sig'))


def initial_scenes(trial):
    """The continuation remains a dialogue shot, so voice_gate stops next until it has a sample."""
    scenes = deepcopy(trial['scenes'])
    second = scenes[0]['shots'][1]
    second.pop('voices')
    prompt = second['prompt']
    line = prompt[prompt.index('<d>'):prompt.index('</d>') + 4]
    second['prompt'] = ('Pending trial continuation. After accepting the first clip, run '
                        'python tools/trial_voice.py PROJECT to prepare this line: ' + line)
    return scenes


def pictures(trial):
    files = {}
    for name, file in trial['pictures'].items():
        if Path(name).name != name or Path(file).name != file or not name.endswith('.png'):
            raise ValueError('Trial pictures must use plain PNG file names.')
        source = ROOT / 'assets' / file
        if not source.is_file():
            raise ValueError(f'Missing trial picture {file}.')
        files[name] = source
    return files


def fill(project):
    trial = supplied()
    assets = pictures(trial)
    plan = json.loads((project / 'production.json').read_text('utf-8-sig'))
    if plan.get('mode') != 'quality' or plan.get('stage') != 1:
        raise ValueError('Use a new quality project with --stage 1 for the trial.')
    if (any(shot['prompt'].strip() for scene in plan['scenes'] for shot in scene['shots'])
            or any((project / name).exists() for name in ['plan.md', 'voice.wav', *assets])):
        raise ValueError('This project already has trial inputs. Use an unused folder.')
    for name, source in assets.items():
        shutil.copyfile(source, project / name)
    plan.update(voice_samples=True, trial_join=True, scenes=initial_scenes(trial))
    (project / 'production.json').write_text(json.dumps(plan, indent=2) + '\n', 'utf-8')
    (project / 'plan.md').write_text(trial['plan'] + '\n', 'utf-8')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python examples/trial/make.py projects/trial')
    try:
        fill(Path(sys.argv[1]))
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f'Cannot fill trial: {exc}')
