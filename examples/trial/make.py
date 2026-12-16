"""Fill a new stage 1 project with the short trial of docs/HARDWARE.md: two connected clips with dialogue, pictures from assets/."""
import json
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent

def fill(project):
    plan=json.loads((project/'production.json').read_text('utf-8'))
    trial=json.loads((HERE/'trial.json').read_text('utf-8'))
    if any(shot['prompt'].strip() for scene in plan['scenes'] for shot in scene['shots']) \
       or any((project/name).exists() for name in ['plan.md',*trial['pictures']]):
        raise SystemExit('This project already has prompts, a plan or pictures. Create a new one for the trial.')
    for name,asset in trial['pictures'].items():shutil.copyfile(HERE.parents[1]/'assets'/asset,project/name)
    plan.update(voice_samples=False,scenes=trial['scenes'])
    (project/'production.json').write_text(json.dumps(plan,indent=2)+'\n','utf-8')
    (project/'plan.md').write_text(trial['plan']+'\n','utf-8')

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: python examples/trial/make.py projects/trial')
    fill(Path(sys.argv[1]))
