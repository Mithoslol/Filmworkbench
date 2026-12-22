"""Film music calculated on the CPU: a small set of instruments, and the checked mix.

Compose in a short script per film (docs/MUSIC.md):

    import sys; sys.path.insert(0, 'tools')
    from wb_score import Score, picture
    s = Score(seconds=picture('FILM.mp4')[1], level=[(0, -60), (4, -38), (60, -34), (172, -60)])
    s.chord(0.5, 9, ['G2', 'D3', 'G3'], attack=3)
    s.pluck(12.2, 'D4', db=-26)
    s.save('projects/watch/music/score.wav')

    python tools/wb_score.py mix FILM.mp4 projects/watch/music/score.wav --out FILM_music.mp4 --report transcript.json

Times are seconds of the final cut. Notes are names such as C4, F#3 or Eb4 (A4 = 440 Hz).
Needs numpy, scipy and imageio-ffmpeg. No samples, no model, no GPU.
"""
import argparse, hashlib, json, re, subprocess, tempfile
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
import wb_receipt

SR = 48000
# Filmworkbench writes AAC. Allow one decoded AAC block and MP4 millisecond rounding.
AUDIO_TOLERANCE = 1024 + SR // 1000
STEP = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def hz(note):
    if not isinstance(note, str):
        return float(note)
    m = re.fullmatch(r'([A-G])([#b]?)(-?\d)', note)
    if not m:
        raise ValueError(f'Unknown note {note!r}. Use names such as C4, F#3 or Eb4')
    midi = 12 * (int(m[3]) + 1) + STEP[m[1]] + {'': 0, '#': 1, 'b': -1}[m[2]]
    return 440 * 2 ** ((midi - 69) / 12)


def _sos(x, kind, f, order=2):
    return signal.sosfilt(signal.butter(order, f, kind, fs=SR, output='sos'), x, axis=0)


def low(x, f): return _sos(x, 'low', f)
def high(x, f): return _sos(x, 'high', f)
def band(x, a, b, order=2): return _sos(x, 'band', [a, b], order)
def lin(db): return 10 ** (db / 20)
def pan(x, p): return x[:, None] * np.sqrt([(1 - p) / 2, (1 + p) / 2])


class Score:
    """Beds (strings, chord, air, drone) follow the `level` curve: RMS above 150 Hz in dBFS.
    Events (pluck, pizz, mallet, bell, felt, drum, knock, short) are struck at t and have their own peak level `db`
    in dBFS, before room and mix."""

    def __init__(self, seconds, level, seed=1, room=2.6):
        if not seconds > 0 or not level or room < 0: raise ValueError('Give the length of the film, a level curve and room >= 0')
        self.n = round(seconds * SR); self.level = sorted(level); self.room = room; self.rests = []
        self.rng = np.random.default_rng(seed); self.halls = [self._impulse(np.random.default_rng([seed, c])) for c in range(2)] if room else []
        self.beds = np.zeros((self.n, 2)); self.events = np.zeros((self.n, 2)); self.dry = np.zeros((self.n, 2))

    def _add(self, bus, y, t):
        i = round(t * SR)
        if i < 0: y = y[-i:]; i = 0
        k = min(self.n - i, len(y))
        if k > 0: bus[i:i + k] += y[:k]

    def _env(self, n, attack, release):
        a = min(max(1, round(attack * SR)), n // 2); b = min(max(1, round(release * SR)), n // 2)
        e = np.ones(n); e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
        return e

    def _drift(self, n, rate, amount):
        k = max(4, int(n / SR * rate) + 4)
        return 1 + amount * np.interp(np.arange(n), np.linspace(0, n, k), self.rng.normal(0, 1, k))

    # ---- beds
    def strings(self, start, end, note, v=1., side=0., bright=1500, attack=1.2, release=1.4, players=5, tremolo=0, to=None, vibrato=1.):
        """A soft string section. `to` glides to another note, `tremolo` is bow strokes per second (9 to 13)."""
        r = self.rng; n = round((end - start + release) * SR); t = np.arange(n) / SR; f0 = hz(note); out = np.zeros((n, 2))
        glide = np.ones(n) if to is None else 2 ** (np.log2(hz(to) / f0) * np.clip(t / (end - start), 0, 1) ** 1.5)
        for s in range(players):
            depth = r.uniform(5, 11) * vibrato * np.clip((t - .5) / 1.2, 0, 1)
            cent = r.normal(0, 5) + depth * np.sin(2 * np.pi * r.uniform(4.7, 5.9) * t + r.uniform(0, 6)) + 3 * (self._drift(n, 1.3, 1) - 1)
            inc = f0 * glide * 2 ** (cent / 1200) / SR; ph = (np.cumsum(inc) + r.random()) % 1; y = 2 * ph - 1
            k = ph < inc; q = ph[k] / inc[k]; y[k] -= q + q - q * q - 1          # band-limited steps
            k = ph > 1 - inc; q = (ph[k] - 1) / inc[k]; y[k] -= q * q + q + q + 1
            y += band(r.normal(0, 1, n), 900, 4200) * .05
            if tremolo: y *= .55 + .45 * np.abs(np.sin(np.pi * r.uniform(.93, 1.07) * tremolo * t + r.uniform(0, 3)))
            out += pan(y * self._drift(n, .8, .1), np.clip(side + (s / max(1, players - 1) - .5) * .5, -.95, .95))
        out = low(low(out, bright), bright * 2.2); out += .5 * band(out, 260, 330, 1) + .35 * band(out, 430, 560, 1)
        self._add(self.beds, out * self._env(n, attack, release)[:, None] * v / players ** .5 * (196 / f0) ** .12, start)

    def chord(self, start, end, notes, v=1., bright=1500, **more):
        """Several strings at once, the first note is the bass."""
        for i, (note, side) in enumerate(zip(notes, np.linspace(-.45, .45, len(notes)))):
            self.strings(start, end, note, v * (1.1 if i == 0 else .75), side, bright if i else bright * .6, **more)

    def air(self, start, end, note, v=1., side=0., attack=2., release=2.):
        """A breathy, glassy tone: noise tuned to the note. For cold, wide or unreal places."""
        n = round((end - start + release) * SR); out = np.zeros((n, 2)); f = hz(note)
        for k, a in ((1, 1.), (2, .35), (3, .15)):
            for c in range(2):
                w = signal.sosfilt(signal.butter(1, [f * k * .994, f * k * 1.006], 'band', fs=SR, output='sos'), self.rng.normal(0, 1, n))
                out[:, c] += a * w / (w.std() + 1e-9)
        self._add(self.beds, out * self._env(n, attack, release)[:, None] * v * .35 * np.sqrt([(1 - side), (1 + side)]), start)

    def drone(self, start, end, note, v=1., attack=2., release=2., beat=.35, color=.35):
        """A low synthetic tone with a slow beat of `beat` Hz."""
        n = round((end - start + release) * SR); t = np.arange(n) / SR; f = hz(note); out = np.zeros((n, 2))
        for c, d in enumerate((-beat / 2, beat / 2)):
            for k in range(1, 9): out[:, c] += color ** (k - 1) * np.sin(2 * np.pi * (f * k + d) * t + k) * self._drift(n, .4, .12)
        self._add(self.beds, out * self._env(n, attack, release)[:, None] * v * .6, start)

    # ---- events: the stroke (half of its peak) lies on t
    def _event(self, x, t, db, side, dry=False):
        a = np.abs(x); y = pan(x / a.max(), np.clip(side, -1, 1))
        self._add(self.dry if dry else self.events, y / np.sqrt((1 + abs(np.clip(side, -1, 1))) / 2) * lin(db), t - np.argmax(a >= .5 * a.max()) / SR)

    def _partials(self, seconds, f, parts, attack=.004):
        n = round(seconds * SR); t = np.arange(n) / SR; x = np.zeros(n)
        for ratio, amp, decay in parts:
            if f * ratio < 10000: x += amp * np.sin(2 * np.pi * f * ratio * t + ratio) * np.exp(-t * decay)
        return x * np.clip(t / attack, 0, 1) * np.clip((seconds - t) / .3, 0, 1), t

    def pluck(self, t, note, db=-26, side=.1, seconds=4.):
        """Harp or muted string."""
        f = hz(note); x, tt = self._partials(seconds, f, [(i * (1 + .00012 * i * i) ** .5, np.sin(np.pi * i * .23) / i ** 1.25, .75 + .5 * i + f / 900) for i in range(1, 15)])
        self._event(x + band(self.rng.normal(0, 1, len(x)), 500, 3000) * np.exp(-tt * 130) * .1, t, db, side)

    def pizz(self, t, note, db=-26, side=0.):
        """Short plucked string, dry and light. Good for comedy and tiptoeing."""
        f = hz(note); x, tt = self._partials(.9, f, [(i, 1 / i ** 1.3, 7 + 2.2 * i + f / 220) for i in range(1, 10)], .003)
        self._event(x + band(self.rng.normal(0, 1, len(x)), 300, 1800) * np.exp(-tt * 90) * .12, t, db, side)

    def mallet(self, t, note, db=-26, side=0., wood=True):
        """Marimba (wood) or vibraphone-like bar."""
        f = hz(note); d = 5.5 if wood else 1.1
        x, tt = self._partials(1.6 if wood else 5, f, [(1, 1, d), (3.93, .22, d * 3.2), (9.2, .06, d * 7)], .003)
        self._event(x if wood else x * (1 + .12 * np.sin(2 * np.pi * 4.6 * tt)), t, db, side)

    def bell(self, t, note, db=-30, side=0.):
        """Small soft bell, celesta-like."""
        x, _ = self._partials(5, hz(note), [(1, 1, 1.1), (2.0, .3, 1.9), (3.01, .12, 3.2), (5.4, .05, 6)], .003); self._event(x, t, db, side)

    def felt(self, t, note, db=-26, side=0., seconds=5.):
        """Soft, muffled piano-like tone. Simple and quiet, not a concert grand."""
        f = hz(note); parts = []
        for i in range(1, 11):
            for c in (-.6, .5): parts.append((i * (1 + .0003 * i * i) ** .5 * 2 ** (c / 1200), np.exp(-.55 * i), .45 + .32 * i + f / 700))
        x, tt = self._partials(seconds, f, parts, .009); self._event(x + low(self.rng.normal(0, 1, len(x)), 420) * np.exp(-tt * 45) * .10, t, db, side)

    def short(self, t, note, db=-22, side=0.):
        """Short bow stroke for a pulse."""
        n = round(.6 * SR); tt = np.arange(n) / SR; x = np.zeros(n)
        for c in (-6, 0, 7): x += signal.sawtooth(2 * np.pi * hz(note) * 2 ** (c / 1200) * tt + self.rng.uniform(0, 6))
        self._event(low(x, 950) * np.clip(tt / .012, 0, 1) * np.exp(-tt * 11), t, db, side)

    def drum(self, t, db=-14, pitch=60, length=.55, side=0.):
        """Low, soft drum. pitch 40 to 100 Hz."""
        n = round(2.2 * SR); tt = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(pitch * (1 + .9 * np.exp(-tt * 28))) / SR
        x = np.sin(ph) * np.exp(-tt / length * 2.2) + .45 * np.sin(1.59 * ph) * np.exp(-tt / length * 5) + .28 * np.sin(2.3 * ph) * np.exp(-tt / length * 8)
        x += low(self.rng.normal(0, 1, n), 900) * np.exp(-tt * 38) * .9; self._event(np.tanh(1.5 * x * np.clip(tt / .002, 0, 1)), t, db, side)

    def knock(self, t, db=-26, pitch=600, side=0.):
        """Dry wooden click."""
        x, tt = self._partials(.5, pitch, [(1, 1, 32), (1.73, .6, 48), (2.61, .45, 70), (4.1, .25, 110)], .001)
        self._event(x + band(self.rng.normal(0, 1, len(x)), 700, 5000) * np.exp(-tt * 170) * .9, t, db, side, True)

    def pulse(self, start, end, gap, note, db=(-26, -20), gap_end=None, play=None, accent=4):
        """Repeated strokes that can speed up (gap to gap_end) and grow (db from, to)."""
        if not (gap > 0 and (gap_end is None or gap_end > 0) and accent > 0 and end > start): raise ValueError('pulse needs end > start and positive gap, gap_end and accent')
        t, k = start, 0
        while t < end:
            u = (t - start) / (end - start); (play or self.short)(t, note, db[0] + (db[1] - db[0]) * u + (2 if k % accent == 0 else 0))
            t += gap + ((gap_end or gap) - gap) * u; k += 1

    def rest(self, start, end, fade=.4):
        """Real silence from start to end: beds, ringing notes and room have faded out by `start`. Place the next note just after `end`."""
        if not (0 <= start < end and fade > 0): raise ValueError('rest needs 0 <= start < end and a positive fade')
        self.rests.append((start, end, fade))

    # ---- result
    def _impulse(self, rng):
        n = round((self.room + .6) * SR); t = np.arange(n) / SR
        ir = rng.normal(0, 1, n) * np.exp(-t * 6 / self.room); ir = .6 * low(ir, 1500) + .4 * band(ir, 250, 4500)
        ir *= np.clip((t - .018) / .03, 0, 1); return ir / np.sqrt((ir ** 2).sum())

    def _hall(self, x):
        out = np.zeros_like(x)
        for c, ir in enumerate(self.halls): out[:, c] = signal.oaconvolve(.75 * x[:, c] + .25 * x[:, 1 - c], ir)[:self.n]
        return high(out, 140)

    def render(self):
        bed = self.beds + .5 * self._hall(self.beds); bed -= .4 * low(bed, 95)
        e = signal.sosfiltfilt(signal.butter(1, .45, 'low', fs=SR, output='sos'), (high(bed, 150) ** 2).mean(1)); e = np.sqrt(np.maximum(e, 1e-12))
        on = e[e > e.max() * .01]; t = np.arange(self.n) / SR
        if len(on):
            floor = np.percentile(on, 20) * .35
            bed *= (lin(np.interp(t, *zip(*self.level))) / np.maximum(e, floor) ** .85 / np.median(on) ** .15)[:, None]
        y = bed + self.events + .5 * self._hall(self.events) + self.dry + .3 * self._hall(self.dry)
        y = high(y, 38)
        for a, b, f in self.rests:
            gain = np.interp(t, [a - f, a, b, b + .02], [1, 0, 0, 1]); y *= (np.sin(np.pi / 2 * gain) ** 2)[:, None]
        return y * np.clip((self.n / SR - t) / .8, 0, 1)[:, None]

    def save(self, path, film=None, report=None, distance=20):
        """Write a new float WAV. With film and transcript, a passage that covers a voice is lowered slowly (ramps of about 2 s)."""
        if Path(path).suffix.lower() != '.wav': raise ValueError('Save the score as a .wav file')
        if Path(path).exists(): raise ValueError(f'{path} exists, choose a new name')
        y = self.render(); lines = lines_of(report, film) if film and report else []
        if lines:
            x = audio(film)[:self.n]; cut = np.zeros(self.n // 480 + 1)
            for a, b in lines:
                over = distance - gap(x, y, a, b)
                if over > 0:
                    i, j = max(0, int((a - 1.2) * 100)), int((b + 1.2) * 100); cut[i:j] = np.maximum(cut[i:j], min(over, 10))
            w = signal.windows.hann(201); cut = np.convolve(np.pad(cut, 100, 'edge'), w / w.sum(), 'valid')
            y *= lin(-np.interp(np.arange(self.n), np.arange(len(cut)) * 480, cut))[:, None]
            print(f'Lowered under speech: up to {cut.max():.1f} dB')
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with Path(path).open('xb') as f:
            wavfile.write(f, SR, y.astype(np.float32))
        print(f'{path}: {self.n / SR:.2f} s, peak {20 * np.log10(np.abs(y).max() + 1e-9):.1f} dBFS'); return y


def ff():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def run(*args):
    r = subprocess.run([ff(), '-nostdin', '-v', 'error', *map(str, args)], capture_output=True)
    if r.returncode: raise ValueError('ffmpeg: ' + r.stderr.decode('utf-8', 'replace').strip()[-600:])
    return r.stdout


def audio(path):
    """Film sound as stereo, placed on the film's own time line: a late start or a gap becomes silence."""
    try: raw = run('-i', path, '-map', '0:a:0', '-af', 'aresample=async=1:first_pts=0', '-ac', '2', '-ar', SR, '-f', 'f32le', '-')
    except ValueError as e: raise ValueError(f'No readable sound track in {path}. {e}') from None
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def picture(path):
    """Time and checksum of every coded video frame, and the time at which the last one ends."""
    out, base, end = [], 0, 0
    for line in run('-i', path, '-map', '0:v:0', '-c', 'copy', '-f', 'framemd5', '-').decode().splitlines():
        if line.startswith('#tb 0:'): p, q = line.split(':')[1].split('/'); base = int(p) / int(q)
        elif line and line[0] != '#': v = [e.strip() for e in line.split(',')]; out.append((round(int(v[2]) * base, 3), v[5])); end = max(end, (int(v[2]) + int(v[3])) * base)
    if not out: raise ValueError(f'No picture in {path}')
    return out, end


def lines_of(report, film=None):
    """Spoken stretches from a wb_speech.py transcript, split at pauses of half a second. A plain list of [start, end] works too."""
    d = json.loads(Path(report).read_text(encoding='utf-8'))
    if isinstance(d, list): return _checked(d)
    if not isinstance(d, dict): raise ValueError('Unknown transcript format')
    known = d.get('file_sha') or d.get('sha')
    if film and known and known != sha(film): raise ValueError('The transcript belongs to another file. Transcribe the final cut')
    transcript = d.get('transcript', d)
    segments = transcript.get('segments') if isinstance(transcript, dict) else None
    if not isinstance(segments, list): raise ValueError('Unknown transcript format. Use the report from wb_speech.py or a list of [start, end]')
    for s in segments:
        if not isinstance(s, dict) or not isinstance(s.get('words'), list) or not s['words']:
            raise ValueError('The transcript has no word times')
        if any(not isinstance(w, dict) for w in s['words']): raise ValueError('Invalid word in transcript')
    words = _checked([(w.get('start'), w.get('end')) for s in segments for w in s['words']])
    out = []
    for i, (a, b) in enumerate(words):
        if i and a < words[i - 1][0]: raise ValueError('Word times in the transcript are out of order')
        if out and a - out[-1][1] < .5: out[-1] = (out[-1][0], max(out[-1][1], b))
        else: out.append((a, b))
    return out


def _checked(lines):
    if any(not isinstance(line, (list, tuple)) or len(line) != 2 for line in lines):
        raise ValueError('Expected pairs of start and end times')
    for a, b in lines:
        if not (all(type(v) in (int, float) and np.isfinite(v) for v in (a, b)) and 0 <= a <= b):
            raise ValueError(f'Invalid time in the transcript: {a} to {b}')
    return [(a, b) for a, b in lines if b > a]


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while part := f.read(1 << 20): h.update(part)
    return h.hexdigest()


def loud(x, a, b):
    s = x[max(0, round((a - .1) * SR)):round(b * SR)]
    return 20 * np.log10(np.sqrt((high(s, 150) ** 2).mean()) + 1e-9) if len(s) > 200 else -180.


def gap(film, music, a, b):
    """Approximate distance: all film sound during the line, with its noises, against the music."""
    return loud(film, a, b) - loud(music, a, b)


def peaks(x):
    """Highest level per 10 ms, between the samples as well (four times oversampled)."""
    n = len(x); x = np.pad(x, ((400, 1300), (0, 0))); out = []
    for i in range(400, 400 + n, SR * 10):
        k = min(SR * 10, -(-(400 + n - i) // 480) * 480); y = np.abs(signal.resample_poly(x[i - 400:i + k + 400], 4, 1, axis=0)[1600:1600 + 4 * k])
        out.append(y.reshape(-1, 1920 * y.shape[1]).max(1))
    return np.concatenate(out)


def true_peak(x): return float(20 * np.log10(max(peaks(x).max(), 1e-9)))


def make_room(x, y, top):
    """Lower the score at peaks, allowing 0.05 dB above the target up to the -1 dB ceiling."""
    cut = np.zeros(-(-len(x) // 480)); w = signal.windows.hann(61); z = y
    limit = lin(min(-1., top + .05))
    for _ in range(12):
        over = peaks(x + z) > limit
        if not over.any(): break
        step = np.convolve(np.pad(over, 15), np.ones(31), 'valid') > 0; step = np.convolve(np.pad(step * 2.5, 30, 'edge'), w / w.sum(), 'valid')
        cut += np.maximum(step, 2.5 * over); z = y * lin(-np.interp(np.arange(len(y)), np.arange(len(cut)) * 480 + 240, cut))[:, None]
    return z, float(cut.max())


def wav(path):
    rate, y = wavfile.read(str(path))
    if rate != SR or y.ndim != 2 or y.shape[1] != 2: raise ValueError('The score must be a stereo WAV with 48 kHz')
    if y.dtype.kind == 'i': y = y / float(2 ** (8 * y.dtype.itemsize - 1))
    if not np.isfinite(y).all(): raise ValueError('The score contains invalid samples')
    return y.astype(np.float32)


def mix(film, score, out, report=None, script=None):
    film, out = Path(film), Path(out); log = out.with_suffix('.mix.json')
    for p in (out, log):
        if p.exists(): raise ValueError(f'{p} exists, choose a new name')
    before, length = picture(film); x, y = audio(film), wav(score); n = round(length * SR); lines = lines_of(report, film) if report else []
    if abs(len(x) - n) > AUDIO_TOLERANCE: raise ValueError(f'The picture lasts {length:.2f} s, the film sound {len(x) / SR:.2f} s. Repair the film first')
    # The uncompressed score has no codec padding. Allow only rounding to a sample.
    if abs(len(y) - n) > 1: raise ValueError(f'The picture needs {n} samples at {SR} Hz, the score has {len(y)}. Compose for the final cut')
    x, y = (np.pad(z[:n], ((0, max(0, n - len(z))), (0, 0))) for z in (x, y)); own = true_peak(x)      # film sound may end a few samples off
    if own > -1: raise ValueError(f'The film alone peaks at {own:.1f} dB, so there is no room for music. Mix with a copy of the film whose sound is {own + 1.5:.1f} dB lower')
    y, cut = make_room(x, y, max(-1.5, own)); both = (x + y).astype(np.float32); peak = true_peak(both)
    if peak > max(-1.5, own) + .05 or cut > 15: raise ValueError(f'True peak {peak:.1f} dB, the film alone {own:.1f}. Lower the loudest events of the score, not the film')
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 'mix.wav'; wavfile.write(str(t), SR, both)
        run('-i', film, '-i', t, '-map', '0:v:0', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out)
    after = audio(out); peak = true_peak(after); shift = offset(both, after); problems = []
    if picture(out)[0] != before: problems.append('picture or its timing changed')
    if abs(shift) > .002: problems.append(f'sound moved by {shift * 1000:.0f} ms')
    if abs(len(after) - n) > AUDIO_TOLERANCE: problems.append(f'sound lasts {len(after) / SR:.2f} s, picture {length:.2f} s')
    if peak > -1: problems.append(f'true peak {peak:.1f} dB after encoding')
    close = [dict(start=round(a, 2), end=round(b, 2), distance_db=round(float(g), 1)) for a, b in lines for g in [gap(x, y, a, b)] if g < 18]
    result = dict(film=str(film), film_sha=sha(film), score=str(score), out=str(out), seconds=round(length, 2), problems=problems, true_peak_db=round(peak, 1), film_true_peak_db=round(own, 1), score_lowered_at_peaks_db=round(cut, 1),
                  lines_checked=len(lines), lines_closer_than_18_db=close)
    log.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding='utf-8'); print(json.dumps(result, indent=1, ensure_ascii=False))
    if report and not lines: print('The transcript has no spoken lines.')
    if problems: raise ValueError('Do not deliver this file: ' + ', '.join(problems))
    wb_receipt.post(out, [p for p in (film, score, report, script) if p], dict(tool='wb_score mix', audio='aac 256k', result=result))
    return result


def offset(a, b):
    """Measure shift in seconds on the strongest channel. Opposite stereo phases can cancel in mono."""
    def levels(x):
        return np.array([max(abs(c.min()), abs(c.max())) for c in x.T])
    before, after = levels(a), levels(b)
    if max(before.max(), after.max()) < 1e-5: return 0.
    if before.max() < 1e-5 or np.any((before >= 1e-5) & (after < 1e-5)):
        raise ValueError('Unexpected silence before or after encoding. Do not deliver this file')
    channel = before.argmax()
    k = min(len(a), len(b)); a, b = a[:k, channel], b[:k, channel]
    w = min(k, 20 * SR); e = np.add.reduceat(a ** 2, np.arange(0, k, SR))
    i = min(max(0, int(np.argmax(e)) * SR - w // 2), k - w); c = signal.correlate(b[i:i + w], a[i:i + w], method='fft')
    m = len(c) // 2; r = min(m, SR // 4); return (int(np.argmax(c[m - r:m + r + 1])) - r) / SR


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest='do', required=True)
    m = s.add_parser('mix', help='lay the score under the unchanged film sound'); m.add_argument('film'); m.add_argument('score'); m.add_argument('--out', required=True); m.add_argument('--report', help='transcript from wb_speech.py'); m.add_argument('--script', help='the script that composed the score, for the receipt')
    a = p.parse_args(); mix(a.film, a.score, a.out, a.report, a.script)


if __name__ == '__main__': main()
