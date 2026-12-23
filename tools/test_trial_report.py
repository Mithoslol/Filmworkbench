"""CPU-only tests for the supplied trial. Never start the renderer or probe a real GPU."""
import contextlib
from copy import deepcopy
from io import StringIO
from pathlib import Path
import subprocess
import tempfile
import unittest
import wave
from unittest.mock import patch

import trial_report as report
from wb_receipt import load, post, save, sha
import trial_voice
import wb_jobs
import wb_quick_hd
import workbench
import wb_setup


class TrialTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.pref = self.folder / 'preferences' / '.film-preference.json'
        self.enterContext(patch.object(report, 'PREFERENCE', self.pref))
        self.enterContext(patch.object(wb_setup, 'selected', return_value={'image_route': 'provided'}))
        self.enterContext(patch.object(wb_setup, 'inventory', return_value={'issues': []}))
        self.enterContext(patch.object(subprocess, 'check_output',
                                      side_effect=AssertionError('unexpected external command')))

    def call(self, *args):
        with contextlib.redirect_stdout(StringIO()) as output:
            report.main(list(args))
        return output.getvalue()

    def test_sizes_and_unknowns(self):
        for gpu, ram in [(4, 64), (8, 32), (10, 64), (11, 64), (12, 31), (24, 16),
                         (None, 128), (32, None), (None, None)]:
            self.assertEqual(report.trial_format(gpu, ram), '864x480')
        for gpu, ram in [(12, 32), (16, 32), (32, 128)]:
            self.assertEqual(report.trial_format(gpu, ram), '960x544')

    def test_local_probe_and_uncertain_gpu(self):
        with patch.object(subprocess, 'check_output', return_value='12282\r\n') as query, \
                patch('psutil.virtual_memory') as memory:
            memory.return_value.total = int(31.8 * 1024**3)
            self.assertIn('960x544', self.call('--detect'))
            self.assertIn('--query-gpu=memory.total', query.call_args.args[0])
            self.assertLessEqual(query.call_args.kwargs['timeout'], 5)
        for reply in ['8192\n24576\n', 'N/A', '', 'GPU error', '-1', '0']:
            with patch.object(subprocess, 'check_output', return_value=reply):
                self.assertIn('864x480', self.call('--detect', '--ram-gb', '32'))
        for error in (FileNotFoundError(), subprocess.TimeoutExpired('nvidia-smi', 5),
                      subprocess.CalledProcessError(1, 'nvidia-smi')):
            with patch.object(subprocess, 'check_output', side_effect=error):
                self.assertIsNone(report.nvidia_gb())
        with patch('psutil.virtual_memory', side_effect=OSError()):
            self.assertIn('864x480', self.call('--detect', '--nvidia-gb', '24'))
        self.assertFalse(self.pref.exists())

    def test_init_with_detection_and_overrides(self):
        for gpu, ram, size in [(8, 32, '864x480'), (12, 32, '960x544'), (16, 16, '864x480')]:
            p = self.folder / f'new trial {gpu}'
            with patch.object(report, 'ram_gb', side_effect=AssertionError('unexpected RAM query')):
                output = self.call('--init', str(p), '--family', 'local',
                                   '--nvidia-gb', str(gpu), '--ram-gb', str(ram))
            self.assertIn(size, output)
            plan = load(p / 'production.json')
            self.assertEqual((plan['family'], plan['stage'], plan['s1_format']), ('local', 1, size))
            self.assertEqual(wb_jobs.schedule(plan), [('s1', 0, 0), ('s1', 0, 1), ('s1decode', 0), ('preview',)])
            self.assertTrue(plan['voice_samples'] and plan['trial_join'])
            self.assertEqual(load(p / 'progress.json')['records'], {})
            self.assertFalse((p / 'runs').exists())
            trial = report.make.supplied()
            assets = report.make.pictures(trial)
            self.assertEqual(plan['scenes'], report.make.initial_scenes(trial))
            self.assertEqual(len(assets), 5)
            for name, source in assets.items():
                self.assertEqual(sha(p / name), sha(source))
        p = self.folder / 'detected'
        with patch.object(report, 'nvidia_gb', return_value=12), patch.object(report, 'ram_gb', return_value=32):
            self.assertIn('960x544', self.call('--init', str(p), '--family', 'claude'))
        self.assertEqual(load(p / 'production.json')['family'], 'claude')
        self.assertFalse(self.pref.exists())

    def test_refuse_overwrite_and_invalid_parameters(self):
        p = self.folder / 'reserved'
        p.mkdir()
        args = ['--init', str(p), '--family', 'codex', '--nvidia-gb', '16', '--ram-gb', '32']
        for extra in [[], ['--remember', 'quick-hd'], ['--ram-gb', '0'], ['--detect']]:
            with contextlib.redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                self.call(*args, *extra)
        self.assertEqual(list(p.iterdir()), [])
        self.assertFalse(self.pref.exists())

    def first(self, size='960x544'):
        p = self.folder / ('trial ' + size)
        with contextlib.redirect_stdout(StringIO()):
            report.prepare(p, 'codex', size)
        plan = load(p / 'production.json')
        source = p / 'first.mp4'
        source.write_bytes(b'first')
        latent = p / 'first.safetensors'
        latent.write_bytes(b'first latent')
        first = dict(file=str(source), file_sha=sha(source), latent=str(latent), latent_sha=sha(latent),
                     binding=wb_jobs.binding(p, plan, ('s1', 0, 0)), accepted={'by': 'agent'}, elapsed_s=40)
        state = dict(plan=dict(sha=sha(p / 'plan.md'), initial=plan), records={'s1-0-0': first})
        save(p / 'progress.json', state)
        return p

    @staticmethod
    def sample(*args):
        with wave.open(str(args[-1]), 'wb') as audio:
            audio.setparams((1, 2, 44100, 0, 'NONE', 'not compressed'))
            audio.writeframes(bytes(90405 * 2))
        post(args[-1], [args[args.index('-i') + 1]], args)

    def test_voice_keeps_a_documented_first_retake(self):
        p = self.first()
        plan = load(p / 'production.json')
        state = load(p / 'progress.json')
        original = deepcopy(state['records']['s1-0-0'])
        shot = plan['scenes'][0]['shots'][0]
        shot['seed'] += 10
        state['records']['s1-0-0']['binding'] = wb_jobs.binding(p, plan, ('s1', 0, 0))
        save(p / 'production.json', plan)
        save(p / 'progress.json', state)
        with self.assertRaisesRegex(ValueError, 'original attempt'):
            trial_voice.prepare(p)
        self.assertFalse((p / 'voice.wav').exists())
        state['retries'] = [{'records': {'s1-0-0': original}}]
        save(p / 'progress.json', state)
        with patch.object(trial_voice, 'ff', side_effect=self.sample), contextlib.redirect_stdout(StringIO()):
            trial_voice.prepare(p)
        after = load(p / 'production.json')
        self.assertEqual(after['scenes'][0]['shots'][0], shot)
        self.assertEqual(after['scenes'][0]['shots'][1]['voices'], ['voice.wav'])
        self.assertIn('Recorded retry', self.call(str(p)))

    def test_voice_gate_and_preparation(self):
        p = self.first()
        plan = load(p / 'production.json')
        work = ('s1', 0, 1)
        self.assertNotIn('voices', plan['scenes'][0]['shots'][1])
        self.assertFalse((p / 'voice.wav').exists())
        self.assertIn('tools/trial_voice.py', self.call(str(p)))
        with patch.object(workbench, 'doctor'), contextlib.redirect_stdout(StringIO()) as out:
            workbench.main(['check', str(p)])
        self.assertIn('8.0 seconds', out.getvalue())
        wb_jobs.voice_gate(plan, ('s1', 0, 0))
        with self.assertRaisesRegex(ValueError, 'voice'):
            wb_jobs.voice_gate(plan, work)
        before = (p / 'progress.json').read_bytes()
        with patch.object(trial_voice, 'ff', side_effect=self.sample) as ff, contextlib.redirect_stdout(StringIO()):
            trial_voice.prepare(p)
        ff.assert_called_once_with('-ss', '0', '-t', '2.05', '-i', str(p / 'first.mp4'),
                                   '-vn', '-ac', '1', '-ar', '44100', p / 'voice.wav')
        final = load(p / 'production.json')
        self.assertEqual(final['scenes'], report.make.supplied()['scenes'])
        self.assertNotIn('tools/trial_voice.py', self.call(str(p)))
        wb_jobs.voice_gate(final, work)
        self.assertEqual(wb_jobs.binding(p, final, work)['files'][-1], ['voice.wav', sha(p / 'voice.wav')])
        self.assertEqual(before, (p / 'progress.json').read_bytes())
        self.assertFalse((p / 'controller.lock').exists())
        with self.assertRaises(ValueError):
            trial_voice.prepare(p)

    def test_voice_stops_before_changing_inputs(self):
        p = self.first()
        initial = (p / 'production.json').read_bytes()
        state = load(p / 'progress.json')
        for field in ('acceptance', 'hash', 'next'):
            current = deepcopy(state)
            if field == 'acceptance':
                current['records']['s1-0-0'].pop('accepted')
            elif field == 'hash':
                current['records']['s1-0-0']['file_sha'] = 'changed'
            else:
                current['records']['s1-0-1'] = {}
            save(p / 'progress.json', current)
            with self.assertRaises(ValueError), patch.object(trial_voice, 'ff') as ff:
                trial_voice.prepare(p)
            ff.assert_not_called()
        save(p / 'progress.json', state)
        (p / 'voice.wav').write_bytes(b'existing')
        with self.assertRaisesRegex(ValueError, 'already exists'):
            trial_voice.prepare(p)
        self.assertEqual((p / 'voice.wav').read_bytes(), b'existing')
        self.assertEqual((p / 'production.json').read_bytes(), initial)
        (p / 'controller.lock').write_text('123')
        with self.assertRaises(FileExistsError):
            trial_voice.prepare(p)
        self.assertEqual((p / 'controller.lock').read_text(), '123')

    def project(self, size):
        p = self.first(size)
        with patch.object(trial_voice, 'ff', side_effect=self.sample), contextlib.redirect_stdout(StringIO()):
            trial_voice.prepare(p)
        plan = load(p / 'production.json')
        state = load(p / 'progress.json')
        records = state['records']
        path = p / 's1-0-1.mp4'
        path.write_bytes(b'fixture')
        records['s1-0-1'] = dict(file=str(path), file_sha=sha(path), accepted={'by': 'agent'},
                                 elapsed_s=60, binding=wb_jobs.binding(p, plan, ('s1', 0, 1)))
        path = p / 'complete scene.mp4'
        path.write_bytes(b'fixture')
        records['preview'] = dict(file=str(path), file_sha=sha(path), id='current', accepted={'by': 'agent'})
        save(p / 'progress.json', state)
        return p

    def test_duration_and_original_voice(self):
        for size in ('864x480', '960x544'):
            p = self.project(size)
            before = {path: sha(path) for path in p.rglob('*') if path.is_file()}
            text = self.call(str(p))
            for part in ('8.00 s of film', size, '124 + 124 - 56', '22.5 repeats', 'voice.wav matches',
                         str(p / 'first.mp4'), str(p / 's1-0-1.mp4'), str(p / 'complete scene.mp4')):
                self.assertIn(part, text)
            self.assertNotIn('22 takes', text)
            self.assertEqual(before, {path: sha(path) for path in p.rglob('*') if path.is_file()})
            (p / 'voice.wav').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 's1-0-1'):
                report.times(p)
        self.assertIn('270 min', report.estimate(300, 420, frames=(124, 124)))
        self.assertIn('192 min', report.estimate(300, 420, frames=(243, 243)))

    def test_quick_hd_requires_current_export(self):
        p = self.project('960x544')
        state = load(p / 'progress.json')
        film = state['records']['preview']
        film['elapsed_s'] = 1.5
        state['records']['s1decode-0'] = dict(elapsed_s=9, accepted={'by': 'technical'})
        path = p / 'quick-hd.mp4'
        path.write_bytes(b'quick')
        receipt = p / 'quick-hd.mp4.provenance'
        receipt.mkdir()
        save(receipt / 'receipt.json', {'inputs': {film['file']: film['file_sha']}, 'output': sha(path)})
        state['quick_hd'] = dict(source_id='current', source_sha=film['file_sha'], file=str(path),
                                 file_sha=sha(path), filter=wb_quick_hd.FILTER, elapsed_s=3.5)
        save(p / 'progress.json', state)
        output = self.call(str(p))
        self.assertIn('Quick HD: ' + str(path), output)
        self.assertIn('joint decode 9.0 s, assembly 1.5 s, Quick HD export 3.5 s', output)
        path.write_bytes(b'changed')
        self.assertNotIn(str(path), self.call(str(p)))
        self.assertNotIn('Quick HD export 3.5 s', self.call(str(p)))

    def test_retry_requires_original_binding_for_same_job(self):
        p = self.project('960x544')
        plan = load(p / 'production.json')
        state = load(p / 'progress.json')
        second = state['records']['s1-0-1']
        old = deepcopy(second)
        old.update(id='earlier', started=10, elapsed_s=190, file='earlier.mp4')
        old.pop('accepted')
        second.update(id='current', started=210)
        plan['scenes'][0]['shots'][1]['seed'] = 3213
        save(p / 'production.json', plan)
        second['binding'] = wb_jobs.binding(p, plan, ('s1', 0, 1))
        state['retries'] = [dict(note='Another take', records={'s1-0-1': old})]
        save(p / 'progress.json', state)
        self.assertIn('seed 3212 -> 3213', self.call(str(p)))
        self.assertEqual(report.times(p), [40, 60])
        for field in ('no retry', 'job', 'seed', 'file', 'files', 'time', 'id', 'prompt'):
            with self.subTest(field=field):
                changed = deepcopy(state)
                previous = changed['retries'][0]['records']['s1-0-1']
                if field == 'no retry':
                    changed.pop('retries')
                elif field == 'job':
                    changed['retries'][0]['records'] = {'s1-0-0': previous}
                elif field == 'seed':
                    previous['binding']['shot']['seed'] = 99
                elif field == 'file':
                    previous.pop('file')
                elif field == 'files':
                    previous['binding']['files'].pop()
                elif field == 'time':
                    previous['started'] = 211
                elif field == 'id':
                    previous['id'] = 'current'
                elif field == 'prompt':
                    previous['binding']['shot']['prompt'] += ' '
                save(p / 'progress.json', changed)
                with self.assertRaisesRegex(ValueError, 's1-0-1'):
                    report.times(p)
        plan['scenes'][0]['shots'][1]['prompt'] += ' '
        second['binding'] = wb_jobs.binding(p, plan, ('s1', 0, 1))
        save(p / 'production.json', plan)
        save(p / 'progress.json', state)
        with self.assertRaisesRegex(ValueError, 'match a supplied trial'):
            report.times(p)

    def test_report_skips_stale_or_missing_links(self):
        p = self.project('960x544')
        path = p / 'complete scene.mp4'
        path.write_bytes(b'changed')
        self.assertNotIn(str(path), self.call(str(p)))
        data = load(p / 'progress.json')
        del data['records']['preview']
        save(p / 'progress.json', data)
        self.assertIn('not assembled yet', self.call(str(p)))

    def test_partial_report_shows_first_clip_without_time_estimate(self):
        p = self.project('960x544')
        state = load(p / 'progress.json')
        first = state['records']['s1-0-0']
        del first['accepted']
        save(p / 'progress.json', {'records': {'s1-0-0': first}})
        output = self.call(str(p))
        self.assertIn('0/2 clips accepted', output)
        self.assertIn(first['file'], output)
        self.assertNotIn('Three minutes', output)
        with self.assertRaisesRegex(ValueError, 's1-0-0'):
            report.times(p)

    def test_video_paths_must_be_inside_project(self):
        p = self.project('960x544')
        outside = self.folder / 'other film.mp4'
        outside.write_bytes(b'fixture')
        state = load(p / 'progress.json')
        for location in (str(outside), '../other film.mp4'):
            state['records']['s1-0-1']['file'] = location
            save(p / 'progress.json', state)
            output = self.call(str(p))
            self.assertNotIn(outside.name, output)
            self.assertIn('Second clip: missing or changed', output)
            self.assertIn('Three minutes', output)

    def test_reject_modified_takes(self):
        p = self.project('960x544')
        path = p / 'progress.json'
        original = path.read_bytes()
        for field in ['shot', 'files', 's1_format', 'mode', 'binding', 'model_map', 'accepted',
                      'nan', 'negative', 'bool', 'missing']:
            with self.subTest(field=field):
                path.write_bytes(original)
                state = load(path)
                clip = state['records']['s1-0-1']
                if field == 'shot':
                    clip['binding']['shot']['seed'] += 1
                elif field == 'files':
                    clip['binding']['files'][-1][1] = 'different reference'
                elif field == 'binding':
                    del clip['binding']
                elif field == 'accepted':
                    clip['accepted'] = False
                elif field in ('nan', 'negative', 'bool'):
                    clip['elapsed_s'] = {'nan': float('nan'), 'negative': -1, 'bool': True}[field]
                elif field == 'missing':
                    del state['records']['s1-0-1']
                else:
                    clip['binding'][field] = '864x480'
                save(path, state)
                with self.assertRaisesRegex(ValueError, 's1-0-1'):
                    report.times(p)

    def test_suggestions_do_not_save(self):
        for gpu, ram, answer in [(4, 32, 'Trial only'), (8, 16, '864x480'), (12, 32, '124-frame'),
                                 (16, 64, '158-frame'), (24, 16, 'Quick HD'), (24, 32, 'Try Quality'),
                                 (32, 128, 'Try Quality'), (24, None, 'Check system RAM'),
                                 (None, 64, 'experimental')]:
            self.assertIn(answer, report.recommend(gpu, ram))
        self.assertIn('Quality to stage 2', self.call('--nvidia-gb', '16'))
        self.assertFalse(self.pref.parent.exists())
        self.call('--remember', 'quick-hd')
        self.assertIn('Quick HD', self.call())
        saved = report.PREFERENCE
        report.save(saved, {'preference': 'fast'})      # written by v0.4.9, when it meant pi-H3
        self.assertIn('pi-H3', self.call())
        self.assertIn('for new films: Fast', self.call('--remember', 'fast'))
        self.assertIn('for new films: Fast', self.call())
        self.assertIn('pi-H3', self.call('--remember', 'pi-h3'))
        self.call('--remember', 'default')
        self.assertIn('No personal default', self.call())


if __name__ == '__main__':
    unittest.main()
