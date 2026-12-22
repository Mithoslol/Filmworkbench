"""Tests for wb_score.py. CPU only, about 20 seconds."""
import json, sys, tempfile, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import wb_score as S


class Strokes(unittest.TestCase):
    def test_every_stroke_lies_on_its_time_and_level(self):
        for name in ('pluck', 'pizz', 'mallet', 'bell', 'felt', 'short', 'drum', 'knock'):
            for side in (0, 1):
                s = S.Score(4, [(0, -40)], room=0); f = getattr(s, name)
                f(1., db=-20, side=side) if name in ('drum', 'knock') else f(1., 'C3', db=-20, side=side)
                x = np.abs(s.events + s.dry).max(1); hit = np.argmax(x > .5 * x.max()) / S.SR
                self.assertLess(abs(hit - 1), .002, name); self.assertAlmostEqual(20 * np.log10(x.max()), -20, delta=.1, msg=name)

    def test_render_repeats_and_follows_the_curve(self):
        s = S.Score(12, [(0, -40), (6, -40), (7, -30), (12, -30)]); s.chord(0, 12, ['G2', 'D3', 'G3'], attack=.2)
        y = s.render(); self.assertTrue((y == s.render()).all()); self.assertTrue(np.isfinite(y).all())
        self.assertAlmostEqual(S.loud(y, 8, 11) - S.loud(y, 2, 5), 10, delta=3)

    def test_rest_silences_ringing_notes_and_room(self):
        s = S.Score(8, [(0, -30)]); s.chord(0, 8, ['G2', 'D3']); s.bell(2.8, 'A4', -20); s.bell(5, 'A4', -20); before = s.render(); s.rest(3, 5); y = s.render(); k = S.SR
        self.assertEqual(np.abs(y[3 * k:5 * k]).max(), 0); self.assertTrue(np.allclose(y[:round(2.6 * k)], before[:round(2.6 * k)]))
        self.assertTrue(np.allclose(y[round(5.03 * k):], before[round(5.03 * k):])); self.assertRaises(ValueError, s.rest, 5, 4)

    def test_notes_and_bad_pulse(self):
        self.assertAlmostEqual(S.hz('A4'), 440); self.assertAlmostEqual(S.hz('Eb4'), S.hz('D#4'))
        with self.assertRaises(ValueError): S.hz('H4')
        for bad in (dict(gap=0), dict(gap=1, accent=0)):
            with self.assertRaises(ValueError): S.Score(3, [(0, -40)]).pulse(0, 2, note='C3', **bad)

    def test_true_peak_has_no_block_edges(self):
        t = np.arange(S.SR * 21) / S.SR; x = np.sin(2 * np.pi * 997 * t)[:, None].repeat(2, 1)
        self.assertAlmostEqual(S.true_peak(x), 0, delta=.05)

    def test_quiet_score_at_loud_peak_and_very_short_clip(self):
        x = np.zeros((S.SR // 5, 2), np.float32); y = np.zeros_like(x)
        i = len(x) // 2
        x[i], y[i] = S.lin(-1.25), S.lin(-65)
        self.assertEqual(S.make_room(x, y, S.true_peak(x))[1], 0)
        x[i], y[i] = S.lin(-2), S.lin(-24)
        z, cut = S.make_room(x, y, -1.5)
        self.assertGreater(cut, 0)
        self.assertLessEqual(S.true_peak(x + z), -1.45)

    def test_offset_detects_missing_or_shifted_sound_in_opposite_phase(self):
        x = np.zeros((S.SR, 2), np.float32); silence = np.zeros_like(x)
        x[1000] = [.2, -.2]
        self.assertAlmostEqual(S.offset(x, np.roll(x, S.SR // 10, axis=0)), .1)
        for a, b in ((x, silence), (silence, x), (x, x * [1, 0])):
            with self.assertRaisesRegex(ValueError, 'silence'): S.offset(a, b)


class Mix(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.d = Path(self.t.name); self.film = self.d / 'film.mp4'
        S.run('-f', 'lavfi', '-i', 'testsrc=s=160x90:r=24:d=6', '-f', 'lavfi', '-i', 'anoisesrc=d=6:a=0.05:r=48000', '-shortest', '-c:v', 'libx264', '-c:a', 'aac', self.film)

    def score(self, db=-30):
        path = self.d / f'score{db}.wav'
        s = S.Score(6, [(0, -50)]); s.chord(0, 6, ['A2', 'E3']); s.bell(3, 'A4', db=db); s.save(path); return path

    def test_mix_keeps_picture_score_and_names(self):
        w = self.score(); old = w.read_bytes(); out = self.d / 'score.mp4'; r = S.mix(self.film, w, out)
        self.assertEqual((r['problems'], r['seconds']), ([], 6.0)); self.assertEqual(json.loads((self.d / 'score.mp4.provenance/receipt.json').read_text('utf8'))['output'], S.sha(out)); self.assertEqual(w.read_bytes(), old)
        with self.assertRaisesRegex(ValueError, 'exists'): S.mix(self.film, w, out)
        with self.assertRaisesRegex(ValueError, 'exists'): S.Score(6, [(0, -50)]).save(w)
        self.assertEqual(w.read_bytes(), old)

    def test_score_length_is_checked_to_one_sample(self):
        for delta in (-2, -1, 1, 2):
            w, out = self.d / f'{delta}.wav', self.d / f'{delta}.mp4'
            S.wavfile.write(w, S.SR, np.zeros((6 * S.SR + delta, 2), np.float32))
            if abs(delta) == 1:
                self.assertEqual(S.mix(self.film, w, out)['problems'], [])
            else:
                with self.assertRaisesRegex(ValueError, 'samples'): S.mix(self.film, w, out)

    def test_loud_score_and_wrong_length_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'True peak'): S.mix(self.film, self.score(16), self.d / 'a.mp4')
        self.assertGreater(S.mix(self.film, self.score(0), self.d / 'c.mp4')['score_lowered_at_peaks_db'], 0)
        S.Score(5.92, [(0, -50)]).save(self.d / 'b.wav')
        with self.assertRaisesRegex(ValueError, 'final cut'): S.mix(self.film, self.d / 'b.wav', self.d / 'b.mp4')

    def test_covered_line_is_lowered_and_reported(self):
        j = self.d / 'lines.json'; j.write_text('[[2, 3]]', 'utf8'); s = S.Score(6, [(0, -34)]); s.chord(0, 6, ['A3', 'E4'])
        s.save(self.d / 'c.wav'); near = S.mix(self.film, self.d / 'c.wav', self.d / 'c.mp4', j)['lines_closer_than_18_db']; self.assertEqual(len(near), 1)
        s.save(self.d / 'e.wav', self.film, j); x = S.audio(self.film); self.assertGreater(S.gap(x, S.wav(self.d / 'e.wav'), 2, 3), near[0]['distance_db'] + 3)

    def test_short_or_loud_film_and_wrong_file_name(self):
        short = self.d / 'short.mp4'; S.run('-i', self.film, '-af', 'atrim=0:4', '-c:v', 'copy', short); loud = self.d / 'loud.mp4'; S.run('-i', self.film, '-af', 'volume=40dB', '-c:v', 'copy', loud)
        w = self.score()
        with self.assertRaisesRegex(ValueError, 'film sound 4'): S.mix(short, w, self.d / 's.mp4')
        clipped = self.d / 'clipped.mp4'
        S.run('-i', self.film, '-af', 'atrim=0:5.92', '-c:v', 'copy', clipped)
        with self.assertRaisesRegex(ValueError, 'film sound 5'): S.mix(clipped, w, self.d / 'short_mix.mp4')
        with self.assertRaisesRegex(ValueError, 'no room'): S.mix(loud, w, self.d / 'l.mp4')
        old = S.sha(self.film)
        with self.assertRaisesRegex(ValueError, 'wav'): S.Score(6, [(0, -50)]).save(self.film)
        self.assertEqual(S.sha(self.film), old); self.assertEqual(S.offset(np.zeros((S.SR, 2)), np.zeros((S.SR, 2))), 0)

    def test_short_words_count_and_odd_reports_do_not(self):
        j = self.d / 'w.json'; j.write_text(json.dumps(dict(segments=[dict(words=[dict(start=1.1, end=1.2), dict(start=3, end=3.04)])])), 'utf8')
        self.assertEqual(S.lines_of(j), [(1.1, 1.2), (3, 3.04)])
        for bad in ('{"text": "hello"}', '[[3, 2]]', 'null', '[0]', '{"segments":{}}', '{"transcript":null}'):
            j.write_text(bad, 'utf8'); self.assertRaises(ValueError, S.lines_of, j)
        for wrong in (dict(start=2.1, end=1.4), dict(start=.5, end=1.4), dict(start=2.1)):
            j.write_text(json.dumps(dict(segments=[dict(words=[dict(start=1, end=2), wrong])])), 'utf8')
            self.assertRaises(ValueError, S.lines_of, j)

    def test_foreign_transcript_and_silent_film(self):
        j = self.d / 't.json'; j.write_text(json.dumps(dict(file_sha='x', transcript=dict(segments=[]))), 'utf8')
        with self.assertRaisesRegex(ValueError, 'another file'): S.lines_of(j, self.film)
        mute = self.d / 'mute.mp4'; S.run('-i', self.film, '-an', '-c', 'copy', mute)
        with self.assertRaisesRegex(ValueError, 'No readable sound'): S.audio(mute)


if __name__ == '__main__': unittest.main()
