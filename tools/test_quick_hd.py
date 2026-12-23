"""Quick HD keeps the approved preview and its normal upgrade path."""
import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave

import wb_quick_hd as hd
import wb_receipt as receipt
import workbench as wb
from test_wb_review import latents_only


class QuickHD(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.p = root / 'film with spaces'
        stack.enter_context(patch('wb_setup.apply'))
        stack.enter_context(patch('wb_setup.selected', return_value={}))
        self.job = stack.enter_context(patch.object(wb, 'run_job', side_effect=self.render))
        stack.enter_context(patch.object(hd, 'ff', side_effect=self.enlarge))
        self.probe = stack.enter_context(patch.object(hd, 'probe'))
        self.review = ['--by', 'codex/test', '--note', 'test only']

    @staticmethod
    def render(p, plan, records, job, root, out):
        film = out / 'film.mp4'
        film.write_bytes(wb.key(job).encode())
        if wb.deferred(plan, job):
            return latents_only(records, job, out, film)
        return film, film if job[0] in ('s1', 's2') else None

    @staticmethod
    def enlarge(*args):
        output = args[-1]
        output.write_bytes(b'upscaled')
        receipt.post(output, [args[1]], args)

    def cli(self, cmd, *args):
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            wb.main([cmd, str(self.p), *args])
        return log.getvalue()

    def state(self):
        return wb.load(self.p / 'progress.json')

    def start(self, *args, trial=False):
        self.cli('init', '--brief', 'test', *args)
        plan = wb.load(self.p / 'production.json')
        if trial:
            plan['trial_join'] = True
        plan['scenes'][0]['shots'] = [dict(seed=i, frames=124 if trial else 243, prompt='test') for i in range(2)]
        wb.save(self.p / 'production.json', plan)
        (self.p / 'opening.png').write_bytes(b'test')
        (self.p / 'plan.md').write_text('Test')
        self.cli('approve', *self.review)
        if plan['mode'] == 'fast':
            return
        for folder in ('input', 'output'):
            (self.p / folder).mkdir()
        for i in range(2):
            self.cli('next', '--comfy-root', str(self.p), *self.review)
            self.cli('accept', '--job', f's1-0-{i}', *self.review)
        self.cli('run', '--comfy-root', str(self.p))

    def test_trial_delivers_two_files_after_preview_review(self):
        self.start('--stage', '1', trial=True)
        self.assertNotIn('quick_hd', self.state())
        output = self.cli('accept', '--job', 'preview', *self.review)
        accepted = self.state()
        self.assertIn(accepted['records']['preview']['file'], output)
        self.assertIn(accepted['quick_hd']['file'], output)
        self.assertEqual(accepted['quick_hd']['source_sha'], accepted['records']['preview']['file_sha'])
        self.assertIn(accepted['quick_hd']['file'], self.cli('quick-hd'))
        self.probe.assert_called_once()
        self.assertEqual(self.probe.call_args.args[1:], (192, 1920, 1080))
        self.cli('retry', '--job', 's1decode-0', '--note', 'test')
        self.assertNotIn('quick_hd', self.state())

    def test_trial_export_failure_keeps_the_accepted_scene(self):
        self.start('--stage', '1', '--s1-format', '864x480', trial=True)
        self.probe.side_effect = ValueError('bad export')
        with self.assertRaisesRegex(ValueError, 'quick-hd'):
            self.cli('accept', '--job', 'preview', *self.review)
        self.assertTrue(self.state()['records']['preview']['accepted'])
        self.assertNotIn('quick_hd', self.state())
        self.probe.side_effect = None
        self.job.reset_mock()
        self.assertIn('quick-hd.mp4', self.cli('quick-hd'))
        self.job.assert_not_called()

    def test_no_automatic_export_for_ordinary_films(self):
        self.start('--stage', '1')
        self.cli('accept', '--job', 'preview', *self.review)
        self.assertNotIn('quick_hd', self.state())
        self.probe.assert_not_called()

    def test_review_and_resume(self):
        self.start('--stage', '1', '--s1-format', '864x480')
        with self.assertRaisesRegex(ValueError, 'reviewed and accepted'):
            self.cli('quick-hd')
        self.cli('accept', '--job', 'preview', *self.review)
        before = self.state()
        self.job.reset_mock()
        first = self.cli('quick-hd')
        self.assertIn('quick-hd.mp4', first)
        self.assertIn(first.strip(), self.cli('status'))
        self.assertEqual(self.cli('quick-hd'), first)
        self.probe.assert_called_once()
        self.assertEqual(self.probe.call_args.args[1:], (430, 1920, 1080))
        self.job.assert_not_called()
        for field in ('delivered', 'records', 'stage'):
            self.assertEqual(before[field], self.state()[field])
        self.cli('stage', '--to', '2')
        self.cli('run', '--comfy-root', str(self.p))
        self.assertEqual([x.args[3][0] for x in self.job.call_args_list], ['s2', 's2', 'decode', 'master'])
        self.assertEqual(first, self.cli('quick-hd'))
        for key, record in before['records'].items():
            self.assertEqual(record, self.state()['records'][key])

    def test_failure_retry_and_stale_copy(self):
        self.start()
        self.cli('accept', '--job', 'preview', *self.review)
        self.probe.side_effect = ValueError('bad audio')
        with self.assertRaisesRegex(ValueError, 'bad audio'):
            self.cli('quick-hd')
        self.assertNotIn('quick_hd', self.state())
        self.probe.side_effect = None
        first = self.cli('quick-hd')
        Path(self.state()['quick_hd']['file']).write_bytes(b'changed')
        self.assertNotIn('Quick HD', self.cli('status'))
        self.assertNotEqual(first, self.cli('quick-hd'))
        self.cli('retry', '--job', 's1-0-1', '--note', 'test')
        self.assertNotIn('quick_hd', self.state())
        self.assertIn('quick_hd', self.state()['retries'][-1])
        with self.assertRaisesRegex(ValueError, 'reviewed and accepted'):
            self.cli('quick-hd')

    def test_changed_preview(self):
        self.start()
        self.cli('accept', '--job', 'preview', *self.review)
        Path(self.state()['records']['preview']['file']).write_bytes(b'changed preview')
        with self.assertRaisesRegex(ValueError, 'Changed output'):
            self.cli('quick-hd')

    def test_bad_optional_record_does_not_break_status_or_recovery(self):
        self.start('--stage', '1')
        self.cli('accept', '--job', 'preview', *self.review)
        first = self.cli('quick-hd')
        records = self.state()['records']
        for broken in ({'file': 'orphan.mp4'}, ['invalid']):
            with self.subTest(broken=broken):
                state = self.state()
                state['quick_hd'] = broken
                wb.save(self.p / 'progress.json', state)
                status = self.cli('status')
                self.assertIn('Delivered', status)
                self.assertNotIn('Quick HD', status)
                again = self.cli('quick-hd')
                self.assertNotEqual(first, again)
                self.assertIn(again.strip(), self.cli('status'))
                self.assertEqual(records, self.state()['records'])

    def test_missing_later_output_does_not_prevent_export(self):
        self.start()
        self.cli('accept', '--job', 'preview', *self.review)
        self.cli('run', '--comfy-root', str(self.p))
        state = self.state()
        state['records']['s2-0-1']['latent'] = str(self.p / 'missing.mp4')
        wb.save(self.p / 'progress.json', state)
        self.job.reset_mock()
        self.assertIn('quick-hd.mp4', self.cli('quick-hd'))
        with self.assertRaises(FileNotFoundError):
            self.cli('run', '--comfy-root', str(self.p))
        self.job.assert_not_called()
        self.assertEqual(state['records'], self.state()['records'])

    def test_no_pi_h3_upgrade(self):
        self.start('--mode', 'pi-h3')
        with self.assertRaisesRegex(ValueError, 'quality project'):
            self.cli('quick-hd')


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'needs FFmpeg and ffprobe')
class Media(unittest.TestCase):
    def test_formats_and_original_audio(self):
        def packets(path):
            return subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                                            '-show_packets', '-show_data_hash', 'sha256',
                                            '-show_entries', 'packet=data_hash', str(path)])

        for size in ('864x480', '960x544'):
            with self.subTest(size=size), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                picture, sound, movie = root/'grey.yuv', root/'tone.wav', root/'preview.mp4'
                w, h = map(int, size.split('x'))
                picture.write_bytes(b'\x80' * (w * h * 3 // 2 * 12))
                with wave.open(str(sound), 'wb') as wav:
                    wav.setparams((2, 2, 48000, 0, 'NONE', ''))
                    wav.writeframes((b'\x00\x10' * 48 + b'\x00\xf0' * 48) * 500)
                receipt.ff('-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', size, '-r', '24',
                           '-i', picture, '-i', sound, '-c:v', 'libx264', '-c:a', 'aac', movie)
                preview = dict(accepted=True, file=str(movie), file_sha=receipt.sha(movie), id='test')
                state = dict(records=dict(preview=preview))
                state['quick_hd'] = hd.export(root, state, 12)
                result = hd.current(state)
                self.assertIsNotNone(result)
                self.assertIn(b'SHA256', packets(movie))
                self.assertEqual(packets(movie), packets(result['file']))


if __name__ == '__main__':
    unittest.main()
