"""kagus.eu "Popkorns" reel soundtrack: 15 s, 120 BPM, C major. Every sound is synthesised here, no samples.

  0.00-4.72  the microwave hums; kernels pop inside the bag, sparse then faster; a thump on every second
  4.72-5.00  the hum cuts: silence
  5.00       the bag bursts: big pop, the beat drops (kick, claps, funk bass, stabs, popcorn as percussion)
  6.00-9.00  five notifications, each a pop and a bright pling
  9.50-12.0  the popcorn gathers: riser, snare roll
  12.0       the popcorn becomes the kagus logo: the microwave's "ding", impact, the last chord rings out

    python3 music.py assets/mix-raw.wav
"""
import sys
import wave

import numpy as np
from scipy import signal

SR = 48000
BPM = 120
B = 60 / BPM            # 0.5 s
S16 = B / 4
BAR = 4 * B             # 2 s
DUR = 15.0
N = int(SR * DUR)
rng = np.random.default_rng(505)

POP = 5.0
DING = 12.0
HUM_END = 4.72
# kernels popping inside the bag before the burst; index.html twitches the bag on the same times
PRE_POPS = [1.1, 1.9, 2.55, 3.0, 3.32, 3.58, 3.78, 3.94, 4.07, 4.18, 4.28, 4.36, 4.43, 4.5, 4.56, 4.61, 4.66]
CARDS = [6.0, 6.75, 7.5, 8.25, 9.0]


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



# ---------------------------------------------------------------- new instruments
def popcorn(muffled=False, size=1.0):
    """One kernel popping: a sharp crack (band noise, ~1 ms attack) on a short low thump.
    Muffled = heard through the bag and the closed door."""
    n = int(0.09 * SR)
    t = ta(n)
    f = 1600 + 1800 * rng.random()
    crack = sweep(rng.standard_normal(n), f, 'band', 0.9) * np.exp(-t * (95 + 40 * rng.random()))
    thump = sine(150 + 90 * rng.random() + 200 * np.exp(-t * 60), n) * np.exp(-t * 45) * 0.7
    x = (crack + thump) * np.minimum(t / 0.0008, 1) * size
    if muffled:
        x = sweep(x, 1100) * 1.8
    return x


def hum(length):
    """Magnetron buzz (100 Hz with harmonics, slight wobble) plus the fan."""
    n = int(length * SR)
    t = ta(n)
    wob = 1 + 0.004 * np.sin(2 * np.pi * 0.8 * t)
    buzz = sum(sine(100 * k * wob, n) / k ** 1.3 for k in range(1, 9))
    buzz = sweep(np.tanh(buzz * 1.4), 900) * (0.85 + 0.15 * np.sin(2 * np.pi * 3.3 * t))
    fan = sweep(rng.standard_normal(n), 420, 'band', 0.6) * 0.5
    return buzz * 0.5 + fan


def ding():
    """The microwave's 'ding': a struck bell, two inharmonic partials, long ring."""
    n = int(2.8 * SR)
    t = ta(n)
    f = 1568.0
    x = sine(f, n) * np.exp(-t * 1.6) + 0.55 * sine(f * 2.76, n) * np.exp(-t * 3.2) + 0.25 * sine(f * 5.4, n) * np.exp(-t * 7)
    strike = sweep(rng.standard_normal(n), 6000, 'band', 1.5) * np.exp(-t * 400) * 0.4
    return (x + strike) * np.minimum(t / 0.0015, 1) * 0.6


def fbass(m, length):
    """Funk bass: a saw through a closing low-pass, plucky."""
    n = int(length * SR)
    t = ta(n)
    f = midi(m)
    x = 0.7 * saw(f, n) + 0.5 * sine(f, n)
    x = sweep(x, 220 + 2600 * np.exp(-t * 18), 'low', 1.4)
    return np.tanh(x * 1.6) * adsr(n, 0.003, 0.15, 0.6, 0.05)


def stab(notes, length=0.16):
    n = int(length * SR)
    t = ta(n)
    x = sum(saw(midi(m) * d, n, rng.random()) for m in notes for d in (0.996, 1.004))
    x = sweep(x, 600 + 4200 * np.exp(-t * 20)) * np.exp(-t * 14) / (2 * len(notes))
    return x


drums, bass_b, keys, fx = Bus(), Bus(), Bus(), Bus()

# ---------------------------------------------------------------- 0-5 s: the microwave runs
fx.add(hum(HUM_END) * np.minimum(ta(int(HUM_END * SR)) / 0.01, 1) * np.minimum((HUM_END - ta(int(HUM_END * SR))) / 0.02, 1), 0.0, 0.5)
for k, at in enumerate(PRE_POPS):
    fx.add(popcorn(muffled=True, size=0.7 + 0.3 * rng.random()), at, 0.75 + 0.35 * k / len(PRE_POPS), pan=rng.uniform(-0.3, 0.3))
for s in (1, 2, 3, 4):                                  # one low thump per second of the countdown, louder each time
    drums.add(kick(0.8), float(s), 0.25 + 0.12 * s)
riser = noise_sweep(HUM_END - 2.0, 250, 3200, 1.4, 1.8) * np.linspace(0, 1, int((HUM_END - 2.0) * SR)) ** 2
fx.add(riser, 2.0, 0.22)
n = int((HUM_END - 1.0) * SR)
tone = sine(110 * 2 ** (np.linspace(0, 1, n) ** 2 * 1.0), n) * np.linspace(0, 1, n) ** 3 * 0.25   # a slowly bending tension tone
fx.add(tone, 1.0, 0.5)

# ---------------------------------------------------------------- 5.0: the burst
fx.add(popcorn(size=2.6), POP, 0.9)
fx.add(boom(2.0), POP, 0.6)
crash_n = int(2.0 * SR)
fx.add(sweep(rng.standard_normal(crash_n), 4800, 'high') * np.exp(-ta(crash_n) * 2.6), POP, 0.25)
for i in range(70):                                     # the whole bag at once: a burst of pops over 0.5 s
    at = POP + 0.01 + 0.5 * rng.random() ** 1.8
    fx.add(popcorn(size=0.5 + 0.6 * rng.random()), at, 0.22, pan=rng.uniform(-0.9, 0.9))

# ---------------------------------------------------------------- 5-12 s: the beat
CMAJ9 = [48, 52, 55, 59, 62]
AM9 = [45, 48, 52, 55, 59]
FMAJ9 = [41, 45, 48, 52, 55]
G13 = [43, 47, 50, 53, 57]
PROG = [(5.0, CMAJ9, 36), (7.0, AM9, 33), (9.0, FMAJ9, 29), (11.0, G13, 31)]
KICK = [0, 6, 8, 11]
BASSLINE = [(0, 0, 3), (3, 12, 1), (6, 0, 2), (8, 7, 2), (10, 12, 1), (11, 10, 1), (13, 7, 2), (15, 12, 1)]   # (16th, interval, length)
for t0, chord, root in PROG:
    bars = 1.0 if t0 < 11 else 0.5
    steps = int(16 * bars)
    for st in KICK:
        if st < steps:
            drums.add(kick(), t0 + st * S16, 0.9)
    for st in (4, 12):
        if st < steps:
            drums.add(clap(), t0 + st * S16, 0.5)
    for st in range(steps):
        sw = 0.06 * B if st % 2 else 0
        drums.add(hat(open_=(st % 8 == 6)), t0 + st * S16 + sw, 0.22 if st % 2 else 0.12, pan=0.25)
    for st, iv, ln in BASSLINE:
        if st < steps:
            bass_b.add(fbass(root + iv, ln * S16 * 0.9), t0 + st * S16, 0.42)
    for st in (2, 7, 10, 14):                           # offbeat chord stabs
        if st < steps:
            keys.add(stab([m + 12 for m in chord[1:]]), t0 + st * S16 + 0.06 * B * (st % 2), 0.5, pan=-0.2)
    keys.add(pad(chord, 2.0 * bars + 0.3, 1400, 0.05), t0, 0.22)
    # popcorn as percussion: pops on random offbeat 16ths, thinning as the bar goes on
    for st in range(steps):
        if st % 2 and rng.random() < 0.45:
            drums.add(popcorn(size=0.5), t0 + st * S16 + 0.012, 0.18, pan=rng.uniform(-0.8, 0.8))

for i, at in enumerate(CARDS):                          # the five notifications
    fx.add(popcorn(size=1.2), at, 0.45, pan=-0.2)
    keys.add(bell(84 + [0, 4, 7, 11, 14][i], 0.9, 1.2), at + 0.01, 0.3, pan=0.2)

# ---------------------------------------------------------------- 9.5-12: the gathering, 12: the ding
rl = DING - 9.5
fx.add(noise_sweep(rl, 400, 9000, 1.6, 1.7) * np.linspace(0, 1, int(rl * SR)) ** 1.6, 9.5, 0.4)
roll = [11.0 + k * S16 for k in range(4)] + [11.5 + k * S16 / 2 for k in range(8)]
for k, at in enumerate(roll):
    drums.add(snare_hit(), at, 0.15 + 0.35 * k / len(roll))
for i in range(40):                                     # the pieces landing in place
    at = 10.2 + 1.75 * (i / 40) ** 0.8 + 0.02 * rng.random()
    fx.add(popcorn(size=0.35), at, 0.16, pan=rng.uniform(-0.6, 0.6))
fx.add(ding(), DING, 0.75)
fx.add(boom(2.6), DING, 0.45)
drums.add(kick(1.2), DING, 0.85)
keys.add(pad(CMAJ9 + [64, 67], 3.0, 3800, 0.01), DING, 0.5)
bass_b.add(fbass(36, 1.2), DING, 0.5)
keys.add(bell(91, 2.0, 1.0), DING + 3 * B, 0.12)


# ---------------------------------------------------------------- mix
def sidechain(x, depth=0.45, rel=0.15):
    env = np.zeros(N)
    hits = [t0 + st * S16 for t0, _, _ in PROG for st in KICK if st < (16 if t0 < 11 else 8)] + [DING]
    for at in hits:
        i = int(at * SR)
        m = min(N - i, int(0.5 * SR))
        env[i:i + m] = np.maximum(env[i:i + m], np.exp(-ta(m) / rel))
    return x * (1 - depth * env)[:, None]


keys.x = sidechain(verb(keys.x, IR_BIG, 0.25))
bass_b.x = sidechain(bass_b.x, 0.25, 0.08)
drums.x = verb(drums.x, IR_ROOM, 0.12)
fx.x = verb(fx.x, IR_ROOM, 0.18)
mix = drums.x + bass_b.x + keys.x + fx.x
fade = np.ones(N)
fade[-int(0.5 * SR):] = np.linspace(1, 0, int(0.5 * SR)) ** 2
mix *= fade[:, None]
mix = mix / np.abs(mix).max() * 0.89
out = sys.argv[1] if len(sys.argv) > 1 else 'mix.wav'
with wave.open(out, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
print('wrote', out)
