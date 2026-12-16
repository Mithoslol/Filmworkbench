"""After listening to clip one, prepare clip two only if the first 2.05 seconds contain the clean first line."""
import argparse
import os
from pathlib import Path
import subprocess
import wave

from trial_report import make, checked_path, trial_for, measured
from wb_jobs import binding, schedule, voice_gate
from wb_receipt import load, save, sha, ff
from workbench import checked


def prepare(project):
    project = project.resolve()
    lock = project / 'controller.lock'
    with lock.open('x') as out:
        out.write(str(os.getpid()))
    try:
        path = project / 'production.json'
        plan = load(path)
        state = load(project / 'progress.json')
        record = state['records'].get('s1-0-0', {})
        trial = make.supplied()
        if (plan.get('mode') != 'quality' or not plan.get('trial_join') or not plan.get('voice_samples')
                or trial_for(plan['scenes'])['scenes'] != make.initial_scenes(trial)
                or set(state['records']) != {'s1-0-0'}
                or not record.get('accepted') or sha(project / 'plan.md') != state['plan']['sha']
                or checked(project, plan, state, schedule(plan)) != ('s1', 0, 1)):
            raise ValueError('Use the supplied trial after accepting clip one and before starting clip two.')
        # A new first seed is valid only after a recorded retake of the supplied clip.
        measured(project, allow_pending=True)
        source = checked_path(project, record['file'], '.mp4')
        for name, asset in make.pictures(trial).items():
            if sha(checked_path(project, name, '.png')) != sha(asset):
                raise ValueError(f'Unexpected trial picture {name}.')
        sample = project / 'voice.wav'
        if sample.exists() or sample.is_symlink() or (project / 'voice.wav.provenance').exists():
            raise ValueError('A voice sample or its receipt already exists. Review it before continuing.')
        ff('-ss', '0', '-t', '2.05', '-i', str(source), '-vn', '-ac', '1', '-ar', '44100', sample)
        with wave.open(str(sample), 'rb') as audio:
            if (audio.getnchannels(), audio.getframerate()) != (1, 44100) or abs(audio.getnframes() - 90405) > 44:
                raise ValueError('The sample must contain 2.05 seconds of mono audio at 44100 Hz.')
        if sha(source) != record['file_sha']:
            raise ValueError('Clip one changed during extraction. Check the original before continuing.')
        plan['scenes'][0]['shots'][1] = trial['scenes'][0]['shots'][1]
        voice_gate(plan, ('s1', 0, 1))
        binding(project, plan, ('s1', 0, 1))
        save(path, plan)
        print('Listen to the sample before starting clip two:', sample)
        print('Proceed only if the complete first line is clear and no other voice is audible.')
    finally:
        lock.unlink()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    try:
        prepare(parser.parse_args().project)
    except FileExistsError:
        parser.error('Another controller is using this project. Check its status.')
    except (OSError, KeyError, TypeError, ValueError, wave.Error, EOFError, subprocess.SubprocessError) as exc:
        parser.error(f'Cannot prepare the continuation: {exc}')
