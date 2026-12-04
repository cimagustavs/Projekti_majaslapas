"""Showreel soundtrack: 15 s, 128 BPM, F minor. Every sound is synthesised here, with no samples.

8 bars of 1.875 s, one per section of the reel:
  1 intro (filtered pad, arp opening, riser)   2 DROP: kinetic type   3 shapes   4 3D
  5 particles   6 data / UI   7 montage (16th hats, stutter)   8 impact + final chord

    python3 music.py out.wav
"""
import sys
import wave

import numpy as np
from scipy import signal

SR = 48000
BPM = 128
B = 60 / BPM            # one beat, 0.46875 s
BAR = 4 * B             # 1.875 s
DUR = 15.0
N = int(SR * DUR)
rng = np.random.default_rng(2026)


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


drums, bass, music, fx = Bus(), Bus(), Bus(), Bus()


# ---------------------------------------------------------------- instruments
def kick():
    n = int(0.45 * SR)
    t = ta(n)
    f = 46 + 130 * np.exp(-t * 32)
    body = sine(f, n) * np.exp(-t * 7.5)
    click = sweep(rng.standard_normal(n), 3500) * np.exp(-t * 300) * 0.5
    return np.tanh((body + click) * 1.6)


def clap():
    n = int(0.5 * SR)
    t = ta(n)
    env = np.zeros(n)
    for k, d in enumerate((0.0, 0.011, 0.023)):
        tt = np.clip(t - d, 0, None)
        env += (t >= d) * np.exp(-tt * (220 if k < 2 else 26))
    nz = sweep(rng.standard_normal(n), 1600, 'band', 1.4) + 0.4 * sweep(rng.standard_normal(n), 5500, 'high')
    return nz * env * 0.9


def hat(open_=False):
    n = int((0.22 if open_ else 0.06) * SR)
    t = ta(n)
    m = sum(np.sign(np.sin(2 * np.pi * f * t)) for f in (317, 540, 812, 1197, 1503, 1891)) / 6   # metallic
    nz = sweep(m * 0.6 + rng.standard_normal(n) * 0.7, 7800, 'high')
    return nz * np.exp(-t * (14 if open_ else 70))


def snare():
    n = int(0.25 * SR)
    t = ta(n)
    tone = sine(190 * (1 + 0.4 * np.exp(-t * 40)), n) * np.exp(-t * 25)
    nz = sweep(rng.standard_normal(n), 4200, 'band', 0.8) * np.exp(-t * 18)
    return tone * 0.5 + nz


def pluck(m, length=0.22, bright=5200):
    n = int(length * SR)
    t = ta(n)
    f = midi(m)
    x = 0.6 * saw(f, n) + 0.4 * saw(f * 1.004, n, 0.3)
    return sweep(x, 300 + bright * np.exp(-t * 22)) * np.exp(-t * 9)


def supersaw(notes, length, cutoff, attack=0.02, release=0.3, voices=5, spread=0.012):
    n = int(length * SR)
    L = np.zeros(n)
    R = np.zeros(n)
    for m in notes:
        f = midi(m)
        for v in range(voices):
            det = 1 + spread * (v - (voices - 1) / 2) / ((voices - 1) / 2)
            s = saw(f * det, n, rng.random())
            pan = (v / (voices - 1)) * 2 - 1
            L += s * (1 - pan) / 2
            R += s * (1 + pan) / 2
    env = adsr(n, attack, 0.4, 0.8, release)
    L = sweep(L, cutoff) * env
    R = sweep(R, cutoff) * env
    return np.stack([L, R], 1) / (len(notes) * voices) * 3


def bass_note(m, length):
    n = int(length * SR)
    t = ta(n)
    f = midi(m)
    x = saw(f, n) * 0.7 + np.sign(sine(f / 2, n)) * 0.35 + sine(f / 2, n) * 0.6
    x = sweep(x, 180 + 900 * np.exp(-t * 14))
    return np.tanh(x * 1.8) * adsr(n, 0.004, 0.2, 0.85, 0.06)


def riser(length, f0=250, f1=5000):
    n = int(length * SR)
    t = ta(n)
    k = t / length
    nz = sweep(rng.standard_normal(n), f0 * (f1 / f0) ** k, 'band', 1.6)
    tone = saw(110 * 2 ** (k * 3), n) * 0.15
    return (nz + tone) * k ** 2


def impact(length=2.4):
    n = int(length * SR)
    t = ta(n)
    boom = sine(30 + 60 * np.exp(-t * 6), n) * np.exp(-t * 2.2)
    crash = sweep(rng.standard_normal(n), 3000, 'high') * np.exp(-t * 3.2) * 0.5
    return np.tanh((boom * 1.4 + crash) * 1.3)


def reverse_crash(length):
    n = int(length * SR)
    t = ta(n)
    x = sweep(rng.standard_normal(n), 4000, 'high') * np.exp(-t * 3)
    return x[::-1] * 0.6


# ---------------------------------------------------------------- arrangement
FM9 = [53, 56, 60, 63, 67]
DB = [49, 53, 56, 60, 63]
AB = [56, 60, 63, 67]
EB = [51, 55, 58, 65]
CHORDS = [FM9, FM9, DB, AB, EB, FM9, DB, FM9]
ROOTS = [41, 41, 37, 44, 39, 41, 37, 41]


def bar_t(b, beat=0.0):
    return b * BAR + beat * B


# pads: every bar; bar 0 dark and opening, the rest open
for b in range(8):
    ch = CHORDS[b]
    if b == 6:
        for half, c2 in ((0, DB), (2, EB)):
            music.add(supersaw(c2, 2 * B + 0.3, 2600), bar_t(b, half), 0.42)
        continue
    if b == 7:
        continue
    n = int((BAR + 0.3) * SR)
    cut = np.linspace(350, 1600, n) if b == 0 else 2400 + 600 * np.sin(np.linspace(0, np.pi, n))
    music.add(supersaw(ch, BAR + 0.3, cut, attack=0.25 if b == 0 else 0.02), bar_t(b), 0.5 if b == 0 else 0.42)

# arp: 16ths over the chord, opening up in bar 0
for b in range(7):
    ch = CHORDS[b] if b != 6 else DB
    seq = ch + ch[::-1][1:-1]
    for s in range(16):
        if b == 6 and s == 8:
            seq = EB + EB[::-1][1:-1]
        m = seq[s % len(seq)] + 12
        bright = 900 + 4000 * (s / 16) if b == 0 else 5200
        gain = (0.12 + 0.18 * s / 16) if b == 0 else 0.26
        music.add(pluck(m, 0.2, bright), bar_t(b, s / 4), gain, pan=0.35 * np.sin(s * 1.7))

# drums from the drop (bar 1) to bar 7
for b in range(1, 7):
    for beat in range(4):
        last_beat_gap = (b == 5 and beat == 3)                 # a breath before the montage
        if not last_beat_gap:
            drums.add(kick(), bar_t(b, beat), 0.95)
        if beat in (1, 3) and not last_beat_gap:
            drums.add(clap(), bar_t(b, beat), 0.5)
        drums.add(hat(open_=True), bar_t(b, beat + 0.5), 0.18, pan=0.2)
        for s in (0.25, 0.75):
            drums.add(hat(), bar_t(b, beat + s), 0.12 if b < 6 else 0.2, pan=-0.25)
        if b == 6:
            drums.add(hat(), bar_t(b, beat), 0.16, pan=-0.25)
    if b in (3, 5):                                            # fills
        for s in range(4):
            drums.add(snare(), bar_t(b, 3 + s / 4), 0.18 + 0.08 * s)
# intro: a snare roll building into the drop
for s in range(8):
    drums.add(snare(), bar_t(0, 2 + s / 4), 0.05 + 0.04 * s)

# bass: offbeat 8ths plus a 16th push, sidechained by the kick below
for b in range(1, 7):
    root = ROOTS[b]
    for beat in range(4):
        if b == 6 and beat >= 2:
            root = 39
        if b == 5 and beat == 3:
            continue
        bass.add(bass_note(root, B * 0.45), bar_t(b, beat + 0.5), 0.55)
        if beat in (1, 3):
            bass.add(bass_note(root + 12, B * 0.2), bar_t(b, beat + 0.75), 0.3)

# stabs on the downbeats of the drop bars
for b in (1, 2, 3, 4, 5):
    music.add(supersaw([m + 12 for m in CHORDS[b][:3]], 0.28, 6000, attack=0.003, release=0.1), bar_t(b), 0.4)

# fx
fx.add(riser(BAR * 0.55), bar_t(0, 4) - BAR * 0.55, 0.35)
fx.add(reverse_crash(1.0), bar_t(1) - 1.0, 0.5)
fx.add(impact(), bar_t(1), 0.55)
fx.add(riser(B * 1.0, 400, 7000), bar_t(5, 3), 0.4)
fx.add(impact(1.2), bar_t(6), 0.3)
fx.add(riser(BAR, 300, 9000), bar_t(6), 0.42)
fx.add(reverse_crash(0.9), bar_t(7) - 0.9, 0.55)

# final: one impact, one big chord, one kick, then the tail
drums.add(kick(), bar_t(7), 1.0)
fx.add(impact(2.0), bar_t(7), 0.8)
music.add(supersaw([41] + [m + 12 for m in FM9], BAR, np.linspace(5200, 700, int(BAR * SR)), attack=0.004, release=0.9, voices=7), bar_t(7), 0.65)
music.add(pluck(77, 1.2, 7000), bar_t(7), 0.3)

# ---------------------------------------------------------------- sidechain, stutter, master
kicks = [bar_t(b, beat) for b in range(1, 7) for beat in range(4) if not (b == 5 and beat == 3)]
duck = np.ones(N)
t_all = ta(N)
for k in kicks:
    i = int(k * SR)
    seg = t_all[: int(0.4 * SR)]
    j = min(N, i + len(seg))
    duck[i:j] = np.minimum(duck[i:j], 1 - 0.75 * np.exp(-seg[: j - i] / 0.09))
bass.x *= duck[:, None]
music.x *= (0.35 + 0.65 * duck)[:, None]

music.x = verb(music.x, IR_BIG, 0.28)
drums.x = verb(drums.x, IR_ROOM, 0.12)
fx.x = verb(fx.x, IR_BIG, 0.3)

# ping-pong dotted-8th delay on the music bus
d = int(0.75 * B * SR)
dl = np.zeros_like(music.x)
for k in range(1, 5):
    src = music.x[: N - k * d] * (0.32 ** k)
    dl[k * d:, (k % 2)] += src[:, 0] * 0.7 + src[:, 1] * 0.3
music.x += sweep(dl[:, 0], 3500)[:, None] * np.array([1, 0]) + sweep(dl[:, 1], 3500)[:, None] * np.array([0, 1])

mix = drums.x * 0.9 + bass.x * 0.8 + music.x * 0.75 + fx.x * 0.8

# the montage's last two beats: beat-repeat of the mix, 8ths then 16ths then 32nds
for beat, div in ((2, 2), (3, 4), (3.5, 8)):
    start = bar_t(6, beat)
    length = B / div
    a = int(start * SR)
    sl = mix[a:a + int(length * SR)].copy()
    span = int((B / 2 if beat == 3.5 else B) * SR)
    k = 0
    while k * len(sl) < span:
        i = a + k * len(sl)
        n = min(len(sl), a + span - i)
        mix[i:i + n] = sl[:n] * np.linspace(1, 0.85, n)[:, None]
        k += 1

# master: high-pass, glue, soft clip, fade
for c in range(2):
    mix[:, c] = signal.sosfilt(signal.butter(2, 30, 'high', fs=SR, output='sos'), mix[:, c])
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.8) / np.tanh(1.8)
fade = int(0.35 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2


def write(path):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 0.89 * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    write(sys.argv[1])
    print('wrote', sys.argv[1])
