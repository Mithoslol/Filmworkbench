"""Production-length lists, tiny synthetic sources. No ComfyUI or GPU."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import wb_backend as backend
import wb_pauses as pauses
from wb_receipt import load, sha


class LongForm(unittest.TestCase):
    def test_long_paths_and_credit_across_batches(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'preview.mp4'
            files = [Path('long path ' * 35) / f'{i}.mp4' for i in range(660)]
            counts = [187] * len(files)
            with patch.object(backend, 'ff') as ff, patch.object(backend, 'post'):
                backend.concat(files, counts, out, credit=True)
            inputs = []
            for call in ff.call_args_list[:-1]:
                cmd = subprocess.list2cmdline(list(map(str, call.args)))
                self.assertLess(len(cmd.encode('utf-16-le')) // 2, 32000)
                inputs.extend(call.args[i+1] for i, x in enumerate(call.args) if x == '-i')
            self.assertEqual(inputs, files)
            self.assertEqual(sum('MiniMax H3' in str(c) for c in ff.call_args_list), 1)
            self.assertIn('copy', ff.call_args.args)
            self.assertIn('aac', ff.call_args.args)

    def test_dialogue_free_act(self):
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / 'test.mp4'
            film.write_bytes(b'fixture')
            out = Path(tmp) / 'pages'
            with patch.object(pauses, 'read', return_value=range(900*24)), \
                 patch.object(pauses, 'hard_cuts', return_value=[]), patch.object(pauses, 'ff') as ff:
                pauses.listing(film, {'transcript': {'segments': []}}, out)
            gap, = load(out / 'pauses.json')['pauses']
            self.assertEqual(gap['seconds'], 900)
            self.assertEqual(gap['sheet'], gap['pages'][0]['sheet'])
            self.assertEqual([p['first_picture'] for p in gap['pages']], list(range(0, 900, 32)))
            self.assertEqual(sum(float(c.args[3]) for c in ff.call_args_list), 900)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'needs FFmpeg')
    def test_picture_audio_and_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first, last = root / 'first clip.mp4', root / 'last.mp4'
            for path, colour, frequency in ((first, 'red', 600), (last, 'blue', 1200)):
                subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-f', 'lavfi', '-i',
                                f'color={colour}:s=160x96:r=24:d=0.5', '-f', 'lavfi', '-i',
                                f'sine=f={frequency}:r=48000:d=0.5', '-c:v', 'libx264', '-ac', '2', '-c:a', 'aac', path], check=True)
            files = [first] * 64 + [last]
            for audio in (True, False):
                out = root / f'film{audio}.mp4'
                backend.concat(files, [7]*65, out, audio=audio, scale='crop=144:80', credit=True)
                backend.probe(out, 455, 144, 80, audio=audio)
                def decode(*args):
                    return subprocess.check_output(['ffmpeg', '-v', 'error', '-i', out, *args, '-'])
                rgb = decode('-vf', 'crop=8:8:0:0,scale=1:1', '-pix_fmt', 'rgb24', '-f', 'rawvideo')
                pixels = np.frombuffer(rgb, np.uint8).reshape(-1, 3)
                np.testing.assert_array_equal(pixels[:, 0] > pixels[:, 2], np.arange(455) < 448)
                manifest = out.with_suffix('.parts') / 'list.ffconcat'
                receipt = load(Path(str(out)+'.provenance') / 'receipt.json')
                self.assertEqual(receipt['inputs'][str(manifest)], sha(manifest))
                self.assertEqual(len(load(Path(str(manifest)+'.provenance') / 'receipt.json')['inputs']), 2)
                if audio:
                    samples = np.frombuffer(decode('-ac', '1', '-ar', '48000', '-f', 'f32le'), np.float32)
                    self.assertLessEqual(abs(len(samples)-455*2000), 1024)
                    for frame, freq in ((444, 600), (449, 1200)):
                        wave = samples[frame*2000:frame*2000+4800]
                        self.assertEqual(np.abs(np.fft.rfft(wave)).argmax()*10, freq)


if __name__ == '__main__':
    unittest.main()
