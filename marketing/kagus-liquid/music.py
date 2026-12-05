"""kagus.eu "Viens kadrs" reel soundtrack: 15 s, 96 BPM, D minor. Every sound is synthesised here, no samples.

6 bars of 2.5 s, one per stage of the single continuous shot:
  1 a drop falls and splashes (fall whistle, plip, sub, splash droplets, two word plips)
  2 the liquid becomes a phone; the beat enters        3 booking: four "bloops", one per booked slot
  4 social: 16th hats, bells climb                      5 vortex: drums thin, snare roll, riser
  6 impact as the liquid becomes the kagus logo, Dm9 rings out

Writes the stereo mix and, next to it, the stems the video analyses frame by frame:
    python3 music.py assets/mix.wav      ->  assets/mix.wav + stems/*.wav
"""
import os
import sys
import wave

import numpy as np
from scipy import signal

SR = 48000
BPM = 96
B = 60 / BPM            # one beat, 0.625 s
S16 = B / 4
BAR = 4 * B             # 2.5 s
DUR = 15.0
N = int(SR * DUR)
rng = np.random.default_rng(1996)


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def ta(n):
    return np.arange(n) / SR


# ---------------------------------------------------------------- oscillators and filters
def saw(freq, n, phase0=0.0):
    """Band-limited saw (polyBLEP). freq may be a number or an array."""
    f = np.broadcast_to(np.asarray(freq, float), (n,))
    dt = f / SR
    ph = (phase0 + np.cumsum(dt)) % 1.0
    y = 2 * ph - 1
    a = ph < dt
    x = ph[a] / dt[a]
    y[a] -= x + x - x * x - 1
    b = ph > 1 - dt
    x = (ph[b] - 1) / dt[b]
    y[b] -= x * x + x + x + 1
    return y


def sine(freq, n, phase0=0.0):
    f = np.broadcast_to(np.asarray(freq, float), (n,))
    return np.sin(2 * np.pi * (phase0 + np.cumsum(f) / SR))


def _fixed(x, fc, kind, q):
    fc = float(np.clip(fc, 20, SR * 0.45))
    if kind == 'band':
        b, a = signal.iirpeak(fc, max(q, 0.3), fs=SR)
        return signal.lfilter(b, a, x)
    return signal.sosfilt(signal.butter(2, fc, kind, fs=SR, output='sos'), x)


def sweep(x, cutoff, kind='low', q=0.707):
    """2-pole filter whose cutoff follows an array (or a number).

    A time-varying filter that swaps coefficients every few samples leaves a periodic seam (the first
    version did, and it sang at ~1.5 kHz). Here the signal runs through a bank of fixed filters a sixth
    of an octave apart and the output crossfades between the two nearest, so nothing ever jumps."""
    cut = np.clip(np.broadcast_to(np.asarray(cutoff, float), (len(x),)), 20, SR * 0.45)
    lo, hi = cut.min(), cut.max()
    if hi / lo < 1.01:
        return _fixed(x, lo, kind, q)
    grid = lo * 2 ** (np.arange(int(np.ceil(np.log2(hi / lo) * 6)) + 1) / 6)
    pos = np.clip(np.log2(cut / lo) * 6, 0, len(grid) - 1.000001)
    i0 = np.floor(pos).astype(int)
    w = pos - i0
    y = np.zeros_like(x)
    for k in np.unique(np.concatenate([i0, i0 + 1])):
        if k >= len(grid):
            continue
        m = (i0 == k) | (i0 + 1 == k)
        idx = np.flatnonzero(m)
        span = slice(max(idx.min() - 4096, 0), idx.max() + 1)      # filter only where needed (with run-in)
        f = _fixed(x[span], grid[k], kind, q)
        part = np.zeros_like(x)
        part[span] = f
        y += np.where(i0 == k, 1 - w, 0) * part + np.where(i0 + 1 == k, w, 0) * part
    return y


def adsr(n, a, d, s, r, hold=None):
    t = ta(n)
    hold = (n / SR - r) if hold is None else hold
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6)))
    rel = t > hold
    e[rel] *= np.exp(-(t[rel] - hold) / max(r / 4, 1e-6))
    return e


def reverb_ir(seconds=2.2, bright=7000):
    n = int(seconds * SR)
    t = ta(n)
    ir = rng.standard_normal((n, 2)) * np.exp(-t * 6.9 / seconds)[:, None]
    for c in range(2):
        ir[:, c] = sweep(ir[:, c], bright * np.exp(-t * 1.5) + 800)
    ir[: int(0.012 * SR)] = 0                      # pre-delay
    return ir / np.sqrt((ir ** 2).sum(0, keepdims=True))


IR_BIG = reverb_ir(2.4)
IR_ROOM = reverb_ir(0.9, 9000)


def verb(st, ir, wet):
    out = np.stack([signal.fftconvolve(st[:, 0], ir[:, 0])[: len(st)], signal.fftconvolve(st[:, 1], ir[:, 1])[: len(st)]], 1)
    return st * (1 - wet) + out * wet * 3


# ---------------------------------------------------------------- the mix
class Bus:
    def __init__(self):
        self.x = np.zeros((N, 2))

    def add(self, sig, at, gain=1.0, pan=0.0):
        if sig.ndim == 1:
            sig = np.stack([sig * np.cos((pan + 1) * np.pi / 4), sig * np.sin((pan + 1) * np.pi / 4)], 1) * np.sqrt(2)
        i = int(round(at * SR))
        if i >= N:
            return
        j = max(0, -i)
        n = min(len(sig) - j, N - max(i, 0))
        if n > 0:
            self.x[max(i, 0):max(i, 0) + n] += sig[j:j + n] * gain


class Bus:
    def __init__(self):
        self.x = np.zeros((N, 2))

    def add(self, sig, at, gain=1.0, pan=0.0):
        if sig.ndim == 1:
            sig = np.stack([sig * np.cos((pan + 1) * np.pi / 4), sig * np.sin((pan + 1) * np.pi / 4)], 1) * np.sqrt(2)
        i = int(round(at * SR))
        if i >= N:
            return
        j = max(0, -i)
        n = min(len(sig) - j, N - max(i, 0))
        if n > 0:
            self.x[max(i, 0):max(i, 0) + n] += sig[j:j + n] * gain


# one bus per stem: the video reads each of these separately
kick_b, snare_b, hat_b, bass_b, bell_b, pad_b, fx_b = (Bus() for _ in range(7))


# ---------------------------------------------------------------- instruments
def kick(depth=1.0):
    n = int(0.5 * SR)
    t = ta(n)
    f = 44 + 120 * np.exp(-t * 28)
    body = sine(f, n) * np.exp(-t * 6.5)
    click = sweep(rng.standard_normal(n), 3000) * np.exp(-t * 320) * 0.45
    return np.tanh((body * depth + click) * 1.7)


def clap():
    n = int(0.55 * SR)
    t = ta(n)
    env = np.zeros(n)
    for k, d in enumerate((0.0, 0.010, 0.021)):
        tt = np.clip(t - d, 0, None)
        env += (t >= d) * np.exp(-tt * (230 if k < 2 else 22))
    nz = sweep(rng.standard_normal(n), 1500, 'band', 1.3) + 0.35 * sweep(rng.standard_normal(n), 6000, 'high')
    return nz * env * 0.85


def snare_hit():
    n = int(0.2 * SR)
    t = ta(n)
    tone = sine(200 * (1 + 0.4 * np.exp(-t * 40)), n) * np.exp(-t * 28)
    nz = sweep(rng.standard_normal(n), 4300, 'band', 0.8) * np.exp(-t * 22)
    return tone * 0.5 + nz


def hat(open_=False):
    n = int((0.25 if open_ else 0.05) * SR)
    t = ta(n)
    m = sum(np.sign(np.sin(2 * np.pi * f * t)) for f in (331, 557, 829, 1201, 1511, 1903)) / 6
    nz = sweep(m * 0.5 + rng.standard_normal(n) * 0.7, 8200, 'high')
    return nz * np.exp(-t * (12 if open_ else 85))


def bell(m, length=1.4, index=2.4, ratio=3.5):
    """FM bell: a glassy, 'wet' tone. The modulation index decays faster than the note."""
    n = int(length * SR)
    t = ta(n)
    f = midi(m)
    mod = sine(f * ratio, n) * index * np.exp(-t * 6) * f * ratio
    car = sine(f + mod, n)
    return (car * np.exp(-t * 3.2) + 0.25 * sine(f * 2.0, n) * np.exp(-t * 7)) * 0.5


def plip(f0=700, length=0.16, rise=3.2):
    """A water drop: a sine whose pitch rises exponentially as it decays."""
    n = int(length * SR)
    t = ta(n)
    f = f0 * rise ** np.clip(t / 0.045, 0, 1.6)
    return sine(f, n) * np.exp(-t * 34) * np.minimum(t / 0.002, 1)


def sub(m, length, glide_from=None):
    n = int(length * SR)
    t = ta(n)
    f = midi(m) * np.ones(n)
    if glide_from is not None:
        f = midi(m) + (midi(glide_from) - midi(m)) * np.exp(-t * 30)
    x = sine(f, n) + 0.18 * sine(2 * f, n)
    return np.tanh(x * 1.4) * adsr(n, 0.006, 0.3, 0.85, 0.08)


def pad(notes, length, cutoff, attack=0.4):
    n = int(length * SR)
    L = np.zeros(n)
    R = np.zeros(n)
    for m in notes:
        for v in range(5):
            det = 1 + 0.009 * (v - 2) / 2
            s = saw(midi(m) * det, n, rng.random())
            p = v / 4
            L += s * (1 - p)
            R += s * p
    env = adsr(n, attack, 0.8, 0.9, 0.5)
    L = sweep(L, cutoff) * env
    R = sweep(R, cutoff) * env
    return np.stack([L, R], 1) / (len(notes) * 5) * 2.2


def noise_sweep(length, f0, f1, q=1.2, curve=2.0):
    n = int(length * SR)
    k = np.linspace(0, 1, n)
    return sweep(rng.standard_normal(n), f0 * (f1 / f0) ** (k ** curve), 'band', q)


def boom(length=2.2):
    n = int(length * SR)
    t = ta(n)
    f = 30 + 60 * np.exp(-t * 9)
    return np.tanh(sine(f, n) * np.exp(-t * 1.6) * 2.2)


def fall(length):
    """The falling drop: a quiet whistle that drops two octaves."""
    n = int(length * SR)
    k = np.linspace(0, 1, n)
    f = 2400 * (0.18) ** (k ** 1.4)
    return sine(f, n) * (k ** 1.5) * 0.25 + noise_sweep(length, 6000, 1200, 2.0, 1.0) * k ** 2 * 0.15


# ---------------------------------------------------------------- harmony
DM9 = [50, 53, 57, 60, 64]
BBM9 = [46, 50, 53, 57, 60]
GM9 = [43, 46, 50, 53, 57]
A7 = [45, 49, 52, 55, 58]
CHORDS = [DM9, DM9, BBM9, GM9, A7, DM9]
ROOTS = [38, 38, 34, 31, 33, 38]
IMPACT = 0.625          # the drop hits the "floor" on beat 2
LOGO = 5 * BAR          # 12.5 s: the liquid becomes the logo

# ---------------------------------------------------------------- bar 1: fall, splash, words
fx_b.add(fall(IMPACT), 0.0, 0.9)
fx_b.add(boom(2.4), IMPACT, 0.55)
bell_b.add(plip(520, 0.22, 3.6), IMPACT, 0.9)
fx_b.add(sweep(rng.standard_normal(int(0.35 * SR)), 2600, 'band', 0.7) * np.exp(-ta(int(0.35 * SR)) * 14), IMPACT, 0.35)
for i in range(9):                                     # the splash: droplets landing all around
    at = IMPACT + 0.08 + 0.09 * i + rng.random() * 0.05
    bell_b.add(plip(900 + 1300 * rng.random(), 0.09, 2.4), at, 0.18 + 0.1 * rng.random(), pan=rng.uniform(-0.8, 0.8))
for at, m in ((1.25, 81), (1.875, 86)):                # line 3 lands on beat 3; beat 4 rings on
    bell_b.add(bell(m, 1.6, 1.8), at, 0.32, pan=0.25 if m == 81 else -0.25)
    bell_b.add(plip(800, 0.12, 2.8), at, 0.3)
pad_b.add(pad(DM9, BAR + 0.4, 520, 0.9), 0.0, 0.55)
rev = noise_sweep(0.7, 600, 7000, 1.0, 2.2) * np.linspace(0, 1, int(0.7 * SR)) ** 2
fx_b.add(rev, BAR - 0.7, 0.35)

# ---------------------------------------------------------------- bars 2-4: the beat
KICKS = [0, 7, 10]
CLAPS = [4, 12]
for bar in (1, 2, 3):
    t0 = bar * BAR
    chord, root = CHORDS[bar], ROOTS[bar]
    pad_b.add(pad(chord, BAR + 0.5, 900 + 500 * bar), t0, 0.5)
    for st in KICKS:
        kick_b.add(kick(), t0 + st * S16, 0.95)
        nxt = [s for s in KICKS if s > st]
        ln = ((nxt[0] if nxt else 16) - st) * S16
        bass_b.add(sub(root, ln * 0.92, glide_from=root + (12 if st == 0 else 0)), t0 + st * S16, 0.6)
    for st in CLAPS:
        snare_b.add(clap(), t0 + st * S16, 0.55)
    for st in range(16):
        swing = 0.055 * B if st % 2 else 0.0
        if st % 4 == 2:
            hat_b.add(hat(open_=(st == 14 and bar == 3)), t0 + st * S16 + swing, 0.32, pan=0.3)
        elif bar == 3 or st % 2:
            hat_b.add(hat(), t0 + st * S16 + swing, 0.14 + 0.05 * (st % 2), pan=-0.3)
    # bells: an arpeggio up and down the chord, 8ths, 16ths in bar 4 (the "social" bar climbs)
    tones = chord[1:] + [chord[0] + 12, chord[2] + 12]
    seq = tones + tones[-2:0:-1]
    step = S16 if bar == 3 else 2 * S16
    for k in range(int(BAR / step)):
        m = seq[k % len(seq)] + 12
        bell_b.add(bell(m, 0.7, 1.4 + 0.6 * (bar == 3)), t0 + k * step, 0.12 + 0.03 * (k % 2 == 0), pan=0.5 * np.sin(k * 1.3))

# bar 3: four bookings, each a bright "bloop" rising through the chord
BOOKINGS = [2 * BAR + B, 2 * BAR + 2 * B, 2 * BAR + 3 * B, 2 * BAR + 3.5 * B]
for i, at in enumerate(BOOKINGS):
    bell_b.add(plip(600 * 2 ** (i * 3 / 12), 0.2, 2.6), at, 0.45)
    bell_b.add(bell(BBM9[(i + 1) % 5] + 24, 0.9, 1.0), at, 0.18)

# ---------------------------------------------------------------- bar 5: vortex
t0 = 4 * BAR
pad_b.add(pad(A7, BAR, 700), t0, 0.5)
kick_b.add(kick(), t0, 0.95)
kick_b.add(kick(), t0 + 7 * S16, 0.8)
bass_b.add(sub(33, BAR * 0.9, glide_from=45), t0, 0.55)
roll = [t0 + BAR / 2 + k * B / 2 for k in range(2)] + [t0 + 3 * B + k * S16 for k in range(2)] + \
       [t0 + 3.5 * B + k * S16 / 2 for k in range(4)] + [t0 + 3.75 * B + k * S16 / 4 for k in range(3)]
for k, at in enumerate(roll):
    snare_b.add(snare_hit(), at, 0.2 + 0.4 * k / len(roll))
riser_len = BAR - 0.12
n = int(riser_len * SR)
k = np.linspace(0, 1, n)
riser = noise_sweep(riser_len, 300, 9000, 1.6, 1.6) * k ** 1.5 * 0.6 + saw(110 * 4 ** (k ** 2), n) * k ** 2 * 0.12
fx_b.add(riser, t0, 0.5)
fx_b.add(noise_sweep(1.4, 400, 3000, 0.8, 1.0) * np.sin(np.linspace(0, np.pi, int(1.4 * SR))) ** 2, t0 + 0.4, 0.25, pan=-0.5)

# ---------------------------------------------------------------- bar 6: the logo
fx_b.add(boom(2.5), LOGO, 0.5)
kick_b.add(kick(1.2), LOGO, 1.0)
crash_n = int(2.4 * SR)
fx_b.add(sweep(rng.standard_normal(crash_n), 5200, 'high') * np.exp(-ta(crash_n) * 2.2), LOGO, 0.24)
pad_b.add(pad(DM9 + [69], 2.5, 4200, 0.005), LOGO, 0.6)
for i, m in enumerate([74, 77, 81, 84, 88]):
    bell_b.add(bell(m, 2.2, 2.0), LOGO + 0.02 + i * S16 / 2, 0.16, pan=(i - 2) * 0.3)
bass_b.add(sub(38, 2.0), LOGO, 0.6)
kick_b.add(kick(0.7), LOGO + 2 * B, 0.45)
bell_b.add(plip(1100, 0.14, 2.6), LOGO + B, 0.3)                    # kagus.eu lands
bell_b.add(bell(86, 1.6, 1.2), LOGO + 3 * B, 0.18)


# ---------------------------------------------------------------- mix
def sidechain(x, depth=0.5, rel=0.18):
    env = np.zeros(N)
    for at in [bar * BAR + st * S16 for bar in (1, 2, 3) for st in KICKS] + [4 * BAR, 4 * BAR + 7 * S16]:
        i = int(at * SR)
        m = min(N - i, int(0.6 * SR))
        env[i:i + m] = np.maximum(env[i:i + m], np.exp(-ta(m) / rel))
    return x * (1 - depth * env)[:, None]


def delay(x, d, fb=0.35, mix=0.3):
    out = x.copy()
    lag = int(d * SR)
    tap = x.copy()
    for k in range(1, 6):
        tap = np.roll(tap, lag, 0)
        tap[:lag] = 0
        tap = tap[:, ::-1] * fb                        # ping-pong
        out += tap * mix / fb
    return out


bell_b.x = delay(bell_b.x, 0.75 * B, 0.38, 0.32)
bell_b.x = verb(bell_b.x, IR_BIG, 0.3)
v = np.ones(N)                                        # the vortex bar: pad dips, then opens into the logo
a, b = int(4 * BAR * SR), int(LOGO * SR)
v[a:b] = 0.55 + 0.45 * np.linspace(0, 1, b - a) ** 3
pad_b.x *= v[:, None]
pad_b.x = sidechain(verb(pad_b.x, IR_BIG, 0.25), 0.55)
bass_b.x = sidechain(bass_b.x, 0.3, 0.1)
snare_b.x = verb(snare_b.x, IR_ROOM, 0.25)
fx_b.x = verb(fx_b.x, IR_BIG, 0.3)
hat_b.x = verb(hat_b.x, IR_ROOM, 0.15)

stems = {'kick': kick_b, 'snare': snare_b, 'hat': hat_b, 'bass': bass_b, 'bell': bell_b, 'pad': pad_b, 'fx': fx_b}
mix = sum(s.x for s in stems.values())
fade = np.ones(N)
fade[-int(0.4 * SR):] = np.linspace(1, 0, int(0.4 * SR)) ** 2
mix *= fade[:, None]
peak = np.abs(mix).max()
mix = mix / peak * 0.89


def write(path, x):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


out = sys.argv[1] if len(sys.argv) > 1 else 'mix.wav'
write(out, mix)
os.makedirs('stems', exist_ok=True)
for name, s in stems.items():
    write(f'stems/{name}.wav', s.x / peak * 0.89)
print(f'wrote {out} and {len(stems)} stems, peak normalised from {peak:.2f}')
