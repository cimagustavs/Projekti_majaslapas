"""kagus.eu "Atjaunojam" soundtrack: 18.5 s, 120 BPM. Every sound is synthesised here, no samples.

  0.00-2.50  2011: a cheesy square-wave MIDI tune (the kind old sites autoplayed), a photo that loads in chunks, an error dunk
  2.50-2.95  the visitor swipes the site away: the tune tape-stops
  3.20-4.00  "Atjaunojam.": a pluck, a reverse swell into the scan
  4.00-7.00  the scan: a beat under a low-pass that opens as the page is rebuilt (muffled -> clear);
             every block gets its own sound (flip ticks, whoosh, crunch->bell, odometer, plucks, bloop, marimba)
  7.00       a shimmer; 8.0 the beat drops
  9-11.5     three taps, a spinner, a success chime; 11.95 the island
  12.6-13.5  a riser and an odometer into the number; 13.5 impact
  15.0       a whoosh down; 15.4 the end card chord

    python3 music.py assets/mix-raw.wav
"""
import sys
import wave

import numpy as np
from scipy import signal

SR = 48000
BPM = 120
B = 60 / BPM
S16 = B / 4
DUR = 18.5
N = int(SR * DUR)
rng = np.random.default_rng(2011)

# the same times as index.html
SWIPE, REOPEN = 2.5, 3.25
UP = dict(nav=4.0, head=4.5, img=5.0, rate=5.5, slots=5.72, cta=6.0, list=6.5)
ZOOM_OUT, DROP = 7.25, 8.0
TAP = [9.0, 10.0, 11.0]
CHECK, ISLAND, STAT, LAND, OUT, END = 11.5, 11.95, 12.6, 13.5, 15.0, 15.4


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




def square(freq, n, duty=0.5):
    f = np.broadcast_to(np.asarray(freq, float), (n,))
    ph = np.cumsum(f / SR) % 1.0
    return np.where(ph < duty, 1.0, -1.0)


def crush(x, keep=6):
    """Sample-and-hold to a lower rate and 6-bit depth: the 2011 sound card."""
    y = np.repeat(x[::keep], keep)[: len(x)]
    return np.round(y * 32) / 32


def click(f=1800, length=0.03, bright=1.0):
    n = int(length * SR)
    t = ta(n)
    return (sweep(rng.standard_normal(n), f, 'band', 2.0) * np.exp(-t * 220) * bright + sine(f * 0.6, n) * np.exp(-t * 160) * 0.35)


def pluck(m, length=0.5, bright=3000):
    n = int(length * SR)
    t = ta(n)
    x = saw(midi(m), n) * 0.6 + sine(midi(m), n) * 0.6
    return sweep(x, 300 + bright * np.exp(-t * 14)) * np.exp(-t * 7) * np.minimum(t / 0.002, 1)


def marimba(m, length=0.6):
    n = int(length * SR)
    t = ta(n)
    f = midi(m)
    return (sine(f, n) * np.exp(-t * 9) + 0.4 * sine(f * 4, n) * np.exp(-t * 30)) * np.minimum(t / 0.001, 1)


def tapestop(x, length):
    """Play x while the 'tape' slows to a halt over `length` seconds."""
    n = int(length * SR)
    rate = np.linspace(1, 0, n) ** 1.3
    pos = np.cumsum(rate)
    pos = pos[pos < len(x) - 1]
    i = pos.astype(int)
    w = pos - i
    return (x[i] * (1 - w) + x[i + 1] * w) * np.linspace(1, 0.2, len(pos))


drums, bass_b, keys, fx = Bus(), Bus(), Bus(), Bus()

# ---------------------------------------------------------------- 0-2.5: 2011
MEL = [76, 79, 81, 79, 76, 74, 72, 74, 76, 79, 84, 83, 81, 79, 76, 79]        # 8th notes, a little cheesy
BAS = [48, 55, 52, 55, 45, 52, 48, 52]                                          # oom-pah quarters
n_tune = int(SWIPE * SR + 0.6 * SR)
tune = np.zeros(n_tune)
for i in range(int(len(tune) / SR / (B / 2)) + 1):
    m = MEL[i % len(MEL)]
    at = int(i * B / 2 * SR)
    n = int(B / 2 * SR * 0.85)
    if at + n <= len(tune):
        tune[at:at + n] += square(midi(m) * 1.004, n, 0.25) * np.exp(-ta(n) * 3) * 0.25
for i in range(int(len(tune) / SR / B) + 1):
    at = int(i * B * SR)
    n = int(B * SR * 0.7)
    if at + n <= len(tune):
        tune[at:at + n] += square(midi(BAS[i % len(BAS)]), n) * np.exp(-ta(n) * 5) * 0.22
tune = crush(sweep(tune, 5000), 6)
cut = int(SWIPE * SR)
keys.add(tune[:cut], 0.0, 0.55)
keys.add(tapestop(tune[cut:], 0.45), SWIPE, 0.55)
for k, at in enumerate((0.35, 0.75, 1.15, 1.55)):                              # the photo loads in chunks...
    fx.add(crush(click(900 + 150 * k, 0.05), 8), at, 0.5)
n = int(0.35 * SR)
fx.add((sine(196, n) + 0.6 * sine(147, n)) * np.exp(-ta(n) * 9) * 0.6, 1.9, 0.6)   # ...and fails: the error dunk
fx.add(noise_sweep(0.4, 600, 3000, 1.2, 0.7) * np.hanning(int(0.4 * SR)), SWIPE + 0.05, 0.3)   # the swipe

# ---------------------------------------------------------------- 3.2-4: "Atjaunojam."
keys.add(pluck(72, 0.8), 3.22, 0.35)
keys.add(pluck(79, 0.8), 3.34, 0.25)
n = int(0.75 * SR)
rev_ = (sweep(rng.standard_normal(n), 6000, 'high') * np.linspace(0, 1, n) ** 3)
fx.add(rev_, REOPEN, 0.28)
fx.add(noise_sweep(0.4, 400, 2500, 1.2, 1.0) * np.hanning(int(0.4 * SR)), REOPEN, 0.2)

# ---------------------------------------------------------------- 4-8: the scan
CH = [[45, 52, 55, 60, 64], [41, 48, 52, 57, 60], [43, 50, 55, 59, 62], [48, 52, 55, 59, 64]]   # Am9 Fmaj9 G6 Cmaj7
build = Bus()
for b_ in range(8):
    t0 = 4.0 + b_ * B
    build.add(kick(0.9), t0, 0.8)
    for e in (0, 1):
        build.add(hat(), t0 + e * B / 2 + (0.03 if e else 0), 0.18 if e else 0.1, pan=0.2)
    if b_ % 2 == 1:
        build.add(clap(), t0, 0.35)
for bar in range(2):
    build.add(pad(CH[bar], 2.0, 3000, 0.05), 4.0 + bar * 2.0, 0.28)
    for st, iv in ((0, 0), (3, 12), (6, 7), (10, 12), (12, 0), (14, 7)):
        build.add(fbass(CH[bar][0] - 12 + iv, S16 * 1.6), 4.0 + bar * 2.0 + st * S16, 0.4)
i0, i1 = int(4.0 * SR), int(8.0 * SR)
cut_ = 300 * (30) ** np.clip((np.arange(N) - i0) / (i1 - i0), 0, 1) ** 1.6          # muffled -> clear as the page is rebuilt
for c in range(2):
    build.x[:, c] = sweep(build.x[:, c], cut_)
fx.x += build.x
L = 7.0 - 4.0
n = int(L * SR)
fx.add(sine(midi(84) * (1 + 0.003 * np.sin(2 * np.pi * 6 * ta(n))), n) * np.minimum(ta(n) / 0.05, 1) * np.minimum((L - ta(n)) / 0.2, 1) * 0.06, 4.0, 1.0, pan=0.3)   # the line's thin tone
for k in range(7):                                                               # nav: letters flip
    fx.add(click(2400 + 200 * k, 0.03), UP['nav'] + 0.04 * k, 0.35, pan=-0.3 + 0.1 * k)
fx.add(noise_sweep(0.45, 300, 5000, 1.4, 1.2) * np.hanning(int(0.45 * SR)), UP['head'] - 0.05, 0.3)   # headline: whoosh + tom
n = int(0.3 * SR)
drums.add(sine(110 * (1 + 0.6 * np.exp(-ta(n) * 25)), n) * np.exp(-ta(n) * 10), UP['head'] + 0.05, 0.4)
n = int(0.35 * SR)
fx.add(crush(rng.standard_normal(n), 10) * np.exp(-ta(n) * 9) * 0.5, UP['img'] + 0.05, 0.35)          # photo: crunch...
keys.add(bell(91, 1.2, 1.0), UP['img'] + 0.45, 0.25)                                                  # ...then clean
for k in range(16):                                                              # rating: an odometer, slowing down
    fx.add(click(3000, 0.02), UP['rate'] + 0.6 * (k / 16) ** 1.8, 0.25, pan=0.25)
for k, m in enumerate((72, 76, 79, 83)):                                        # slots: four plucks up
    keys.add(pluck(m, 0.4), UP['slots'] + 0.06 * k, 0.28, pan=-0.2 + 0.13 * k)
n = int(0.3 * SR)
fx.add(sine(300 * 3 ** np.clip(ta(n) / 0.12, 0, 1), n) * np.exp(-ta(n) * 9) * 0.6, UP['cta'], 0.45)   # button: a bloop
for k, m in enumerate((84, 79, 76)):                                            # prices: marimba down
    keys.add(marimba(m), UP['list'] + 0.1 * k, 0.35)
for k, m in enumerate((88, 91, 96)):                                            # the sheen
    keys.add(bell(m, 1.0, 0.6), 7.0 + 0.07 * k, 0.12, pan=-0.3 + 0.3 * k)
fx.add(noise_sweep(0.75, 500, 6000, 1.3, 1.3) * np.hanning(int(0.75 * SR)), ZOOM_OUT, 0.25)

# ---------------------------------------------------------------- 8-15: the beat
PROG = [(8.0, CH[0]), (10.0, CH[1]), (12.0, CH[2]), (14.0, CH[3])]
KICK = [0, 4, 8, 12]
for t0, ch in PROG:
    steps = 16 if t0 < 14 else 16
    for st in KICK:
        if t0 + st * S16 < OUT:
            drums.add(kick(), t0 + st * S16, 0.9)
    for st in (4, 12):
        if t0 + st * S16 < OUT:
            drums.add(clap(), t0 + st * S16, 0.45)
    for st in range(16):
        if t0 + st * S16 < OUT:
            drums.add(hat(open_=(st % 4 == 2)), t0 + st * S16 + (0.03 if st % 2 else 0), 0.16 if st % 2 else 0.09, pan=0.25)
    for st, iv in ((0, 0), (3, 12), (6, 7), (8, 0), (10, 12), (11, 10), (14, 7)):
        if t0 + st * S16 < OUT:
            bass_b.add(fbass(ch[0] - 12 + iv, S16 * 1.6), t0 + st * S16, 0.42)
    keys.add(pad(ch, 2.2 if t0 < 14 else 1.1, 1800, 0.03), t0, 0.2)
    for st in (2, 7, 10):
        if t0 + st * S16 < OUT:
            keys.add(stab([m + 12 for m in ch[1:]]), t0 + st * S16, 0.4, pan=-0.2)
fx.add(boom(1.6), DROP, 0.45)
drums.add(kick(1.2), DROP, 0.6)
for k, at in enumerate(TAP):                                                    # taps, each a different chord tone
    fx.add(click(1400, 0.04), at, 0.6)
    keys.add(pluck([76, 79, 84][k], 0.6, 4500), at + 0.01, 0.3)
fx.add(noise_sweep(0.4, 300, 2000, 1.2, 0.8) * np.hanning(int(0.4 * SR)), TAP[0] + 0.1, 0.25)   # the sheet slides up
for k in range(6):                                                              # spinner
    fx.add(click(4200, 0.015), TAP[2] + 0.3 + 0.033 * k, 0.15)
for k, m in enumerate((84, 88, 91, 96)):                                        # success
    keys.add(bell(m, 1.4, 0.9), CHECK + 0.06 * k, 0.22)
fx.add(noise_sweep(0.5, 200, 1500, 1.0, 1.0) * np.hanning(int(0.5 * SR)), ISLAND, 0.2)
bass_b.add(sub(36, 0.6), ISLAND, 0.3)

# ---------------------------------------------------------------- 12.6-15: the number
rl = LAND - STAT
fx.add(noise_sweep(rl, 300, 7000, 1.5, 1.8) * np.linspace(0, 1, int(rl * SR)) ** 2, STAT, 0.3)
for k in range(14):
    fx.add(click(2600, 0.02), 12.9 + 0.6 * (k / 14) ** 1.6, 0.3)
fx.add(boom(1.4), LAND, 0.5)
drums.add(kick(1.2), LAND, 0.5)
keys.add(bell(91, 1.6, 1.2), LAND, 0.2)
n = int(0.25 * SR)
fx.add(sweep(rng.standard_normal(n), 2500, 'band', 1.0) * np.exp(-ta(n) * 14), 13.85, 0.2)   # the strike-through

# ---------------------------------------------------------------- 15-18.5: out, end card
fx.add(noise_sweep(0.5, 3000, 200, 1.2, 0.8) * np.hanning(int(0.5 * SR)), OUT, 0.3)
keys.add(pad([48, 55, 59, 62, 64, 67], 3.2, 3200, 0.01), END, 0.45)
bass_b.add(fbass(36, 1.4), END, 0.5)
drums.add(kick(1.1), END, 0.7)
fx.add(boom(2.4), END, 0.35)
for k, m in enumerate((79, 84, 88)):
    keys.add(bell(m, 2.0, 0.9), END + 0.75 + 0.12 * k, 0.14)


# ---------------------------------------------------------------- mix
def sidechain(x, depth=0.4, rel=0.15):
    env = np.zeros(N)
    hits = [t0 + st * S16 for t0, _ in PROG for st in KICK if t0 + st * S16 < OUT] + [END, LAND]
    for at in hits:
        i = int(at * SR)
        m = min(N - i, int(0.5 * SR))
        env[i:i + m] = np.maximum(env[i:i + m], np.exp(-ta(m) / rel))
    return x * (1 - depth * env)[:, None]


keys.x = sidechain(verb(keys.x, IR_BIG, 0.22))
bass_b.x = sidechain(bass_b.x, 0.25, 0.08)
drums.x = verb(drums.x, IR_ROOM, 0.1)
fx.x = verb(fx.x, IR_ROOM, 0.15)
mix = drums.x + bass_b.x + keys.x + fx.x
fade = np.ones(N)
fade[-int(0.6 * SR):] = np.linspace(1, 0, int(0.6 * SR)) ** 2
mix *= fade[:, None]
mix = mix / np.abs(mix).max() * 0.89
out = sys.argv[1] if len(sys.argv) > 1 else 'mix.wav'
with wave.open(out, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
print('wrote', out)
