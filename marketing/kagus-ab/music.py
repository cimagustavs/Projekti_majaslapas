"""kagus.eu "A vai B" soundtrack: 22 s, 120 BPM. Every sound is synthesised here, no samples. Each beat has its own sound:

  0.0        hook: an impact, a heartbeat, the clock ticking
  1.5        the split: a whoosh and two lane tones (A warm and low, B bright)
  3.0-6.5    the head fake: lush chords and a harp climbing for A, a sparkle per praise chip, a dull "bonk" for B,
             a confident stab on "Skaidrs, ka A", a riser
  6.5        the snap: a record scratch, a thud, then silence
  7.2-12.5   the race: a start beep and a driving beat; taps (A thock, B click), typing, A's loading drone,
             B's win fanfare (9.4), A's phone ringing and the busy tone (12.0)
  12.5       re-hook: the beat drops out under a riser
  14.0       the answer: one pluck per free slot
  17.0       the question turns on the viewer: a bass hit and a roulette of ticks (A low, B high)
  19.5       CTA: a resolving chord and a comment "pop"; 20.4 the brand chime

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
DUR = 22.0
N = int(SR * DUR)
rng = np.random.default_rng(2212)

# the same times as index.html
SPLIT, FAKE, CHIPS, DULL, LEAN, SNAP, GO, RS = 1.5, 3.0, [3.3, 3.9, 4.5], 4.9, 5.2, 6.5, 7.2, 7.4
A_TAP, A_LOAD, A_CALL, A_FAIL = [7.45, 10.1, 10.9], (7.55, 9.6), 11.0, 12.0
B_TAP, B_TYPE, B_WIN = [7.7, 9.15], [8.3, 8.42, 8.54, 8.66, 8.78], 9.4
REHOOK, ANSWER, SLOTS, MIRROR, CTA, BRAND = 12.5, 14.0, [14.35, 14.7, 15.05, 15.4], 17.0, 19.5, 20.4
ROUL = [17.6, 17.78, 17.94, 18.08, 18.2, 18.31, 18.42, 18.54, 18.68, 18.85, 19.05]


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



# ---------------------------------------------------------------- new voices
def tone(f, length, wave_='sine', vol=1.0):
    n = int(length * SR)
    t = ta(n)
    x = sine(f, n) if wave_ == 'sine' else np.sign(sine(f, n)) * 0.5
    edge = np.minimum(np.minimum(t / 0.004, 1), np.minimum((length - t) / 0.006, 1))
    return x * edge * vol


def heartbeat():
    n = int(0.35 * SR)
    t = ta(n)
    return np.tanh(sine(48 + 40 * np.exp(-t * 30), n) * np.exp(-t * 14) * 2.5)


def scratch(length=0.32):
    """A record scratch: band noise whose centre jerks down, up and down."""
    n = int(length * SR)
    k = np.linspace(0, 1, n)
    f = 2600 * np.where(k < 0.45, 1 - 0.8 * k / 0.45, np.where(k < 0.7, 0.2 + 1.6 * (k - 0.45), 0.6 - 0.5 * (k - 0.7) / 0.3))
    x = sweep(rng.standard_normal(n), np.clip(f, 150, 6000), 'band', 3.0)
    return x * np.minimum(k / 0.02, 1) * (1 - k) ** 0.5 * 1.6


def bonk():
    """B's 'vienkārša…': a dull, slightly sad wooden knock that bends down."""
    n = int(0.45 * SR)
    t = ta(n)
    f = 220 * (1 - 0.25 * np.minimum(t / 0.3, 1))
    return (sine(f, n) + 0.35 * sine(f * 2.01, n)) * np.exp(-t * 9) * 0.8


def stab(notes, length=0.35):
    n = int(length * SR)
    x = sum(saw(midi(m) * d, n) for m in notes for d in (0.997, 1.003)) / (len(notes) * 2)
    t = ta(n)
    return sweep(x, 900 + 5000 * np.exp(-t * 12)) * adsr(n, 0.004, 0.12, 0.5, 0.1)


def drone(length):
    """A's 'loading the experience': a low, wobbling buffer hum."""
    n = int(length * SR)
    t = ta(n)
    f = 92 * (1 + 0.03 * np.sin(2 * np.pi * 3.1 * t))
    x = saw(f, n) * 0.5 + saw(f * 1.5, n) * 0.25
    return sweep(x, 500 + 200 * np.sin(2 * np.pi * 0.7 * t)) * np.minimum(t / 0.15, 1) * np.minimum((length - t) / 0.08, 1)


def wahwah():
    """A fails: two descending 'wah' notes."""
    out = []
    for m, L in ((58, 0.32), (55, 0.6)):
        n = int(L * SR)
        t = ta(n)
        f = midi(m) * (1 - 0.06 * t / L)
        x = saw(f, n)
        x = sweep(x, 400 + 1600 * np.sin(np.pi * np.minimum(t / (L * 0.7), 1)) ** 2)
        out.append(x * adsr(n, 0.01, 0.2, 0.8, 0.1))
    return np.concatenate(out) * 0.7


# ---------------------------------------------------------------- arrangement
drums, bass_b, keys, fx = Bus(), Bus(), Bus(), Bus()

# 0.0 hook: impact, heartbeat, clock ticks, a dark bed
fx.add(boom(1.6), 0.0, 0.55)
fx.add(noise_sweep(0.5, 6000, 900, 1.0, 1.0) * np.exp(-ta(int(0.5 * SR)) * 6), 0.0, 0.25)
for at in (0.0, 0.24, 1.0, 1.24):
    drums.add(heartbeat(), at, 0.5 if at % 1 == 0 else 0.35)
for at in (0.0, 0.5, 1.0):
    fx.add(click(3200, 0.04, 1.0), at, 0.3, 0.3)
keys.add(pad([45, 52, 57, 60], 3.2, 700, attack=0.05), 0.0, 0.32)

# 1.5 split: whoosh, two lane tones; 16th hats build the tension
fx.add(noise_sweep(0.45, 500, 5000, 1.0, 1.5), SPLIT - 0.25, 0.3)
keys.add(bell(57, 1.2, 1.4, 1.0), SPLIT + 0.15, 0.32, -0.6)
fx.add(plip(1400, 0.2, 2.2), SPLIT + 0.3, 0.3, 0.6)
for k in range(12):
    drums.add(hat(), SPLIT + k * S16, 0.12 if k % 4 else 0.2, 0.2)

# 3.0-6.5 head fake: lush chords, a climbing harp for A, praise sparkles, B's bonk, a confident stab, a riser
keys.add(pad([53, 57, 60, 64, 67], 3.6, 2600, attack=0.08), FAKE, 0.75)
bass_b.add(sub(41, 3.4), FAKE, 0.3)
for k in range(7):
    drums.add(sweep(kick(0.8), 1200), FAKE + k * B, 0.3)
for k, m in enumerate([65, 69, 72, 76, 77, 81, 84, 88]):
    keys.add(pluck(m, 0.6, 4200), FAKE + k * 0.25, 0.36, -0.4 + 0.1 * k)
for at, m in zip(CHIPS, (84, 88, 91)):
    fx.add(bell(m, 1.0, 1.2, 3.5), at, 0.22, -0.5)
    fx.add(noise_sweep(0.25, 3000, 9000, 1.0, 1.0) * np.exp(-ta(int(0.25 * SR)) * 9), at, 0.07, -0.5)
fx.add(bonk(), DULL, 0.45, 0.5)
keys.add(stab([57, 60, 64, 69]), LEAN, 0.5)
keys.add(stab([57, 60, 64, 69]), LEAN + 0.75, 0.32)
fx.add(noise_sweep(1.1, 400, 7000, 1.2, 2.5) * np.linspace(0, 1, int(1.1 * SR)) ** 2, SNAP - 1.1, 0.3)
for k in range(8):
    drums.add(snare_hit(), SNAP - 1.0 + k * 0.125, 0.06 + 0.03 * k)

# 6.5 the snap: scratch, thud, silence (everything before is cut at SNAP)
SNAP_I = int(SNAP * SR)
for bus in (drums, keys, fx):
    bus.x[SNAP_I:SNAP_I + int(0.7 * SR)] *= 0
fx.add(scratch(), SNAP, 0.6)
fx.add(boom(0.9), SNAP + 0.02, 0.6)
fx.add(sweep(kick(1.2), 400), SNAP + 0.02, 0.5)

# 7.2 the race: start beep, driving beat, bass ostinato
fx.add(tone(1320, 0.18, 'square', 0.25), GO, 1.0)
RACE_END = REHOOK
t0 = GO
for beat in range(int((RACE_END - GO) / B) + 1):
    at = GO + beat * B
    if at >= RACE_END:
        break
    drums.add(kick(1.0), at, 0.5)
    if beat % 2:
        drums.add(clap(), at, 0.32, 0.1)
    for s in range(4):
        if at + s * S16 < RACE_END:
            drums.add(hat(open_=(s == 2)), at + s * S16, 0.1 if s != 2 else 0.12, 0.3)
BASS = [45, 45, 48, 45, 50, 48, 45, 43]
for k in range(int((RACE_END - GO) / (B / 2))):
    at = GO + k * B / 2
    bass_b.add(sub(BASS[k % 8], B / 2 * 0.9), at, 0.24)
keys.add(pad([57, 60, 64], RACE_END - GO, 1500, attack=0.2), GO, 0.16)
# taps: A a low thock, B a crisp click; typing ticks
for at in A_TAP:
    fx.add(click(900, 0.06, 1.2), at, 0.5, -0.55)
for at in B_TAP:
    fx.add(click(3000, 0.04, 1.0), at, 0.45, 0.55)
for at in B_TYPE:
    fx.add(click(5200, 0.02, 0.8), at, 0.22, 0.55)
fx.add(noise_sweep(0.3, 800, 3000, 1.0, 1.0) * np.exp(-ta(int(0.3 * SR)) * 7), 8.0, 0.12, 0.55)   # sheet slides up
fx.add(drone(A_LOAD[1] - A_LOAD[0]), A_LOAD[0], 0.22, -0.6)
# B wins: a bright fanfare and a lift
for k, m in enumerate([72, 76, 79, 84, 88]):
    fx.add(bell(m, 1.4, 1.6, 2.0), B_WIN + k * 0.06, 0.2, 0.55)
fx.add(boom(1.0), B_WIN, 0.3)
fx.add(noise_sweep(0.6, 2000, 9000, 1.0, 1.0) * np.exp(-ta(int(0.6 * SR)) * 4), B_WIN, 0.12, 0.6)
# A: menu swipe, the phone rings (425 Hz), no answer, busy tone, wah-wah
fx.add(noise_sweep(0.2, 600, 2500, 1.0, 1.0) * np.exp(-ta(int(0.2 * SR)) * 12), A_LOAD[1], 0.15, -0.6)
for at in (A_CALL + 0.05, A_CALL + 0.55):
    fx.add(tone(425, 0.35, 'sine', 0.5), at, 0.4, -0.6)
for k in range(3):
    fx.add(tone(425, 0.13, 'square', 0.4), A_FAIL + k * 0.24, 0.35, -0.6)
fx.add(wahwah(), A_FAIL + 0.05, 0.35, -0.4)

# 12.5 re-hook: the beat drops away, a riser and a falling whistle
fx.add(fall(0.8), REHOOK, 0.5)
fx.add(noise_sweep(1.4, 300, 6000, 1.2, 2.0) * np.linspace(0, 1, int(1.4 * SR)) ** 2, REHOOK + 0.1, 0.28)
keys.add(pad([50, 57, 60, 65], 1.6, 900, attack=0.4), REHOOK, 0.3)

# 14.0 the answer: a lighter beat, one pluck per free slot
for beat in range(6):
    at = ANSWER + beat * B
    drums.add(kick(0.8), at, 0.45 if beat % 2 == 0 else 0.3)
    drums.add(hat(), at + B / 2, 0.1, 0.3)
keys.add(pad([48, 55, 60, 64], 3.2, 2200, attack=0.2), ANSWER, 0.5)
for at, m in zip(SLOTS, (76, 79, 81, 84)):
    keys.add(pluck(m, 0.7, 5000), at, 0.55, 0.2)
    keys.add(bell(m + 12, 0.8, 0.8, 1.0), at + 0.005, 0.08, 0.2)

# 17.0 the mirror: bass hit, roulette ticks (A low left, B high right), a pause, then the answer is "?"
fx.add(boom(1.4), MIRROR, 0.55)
bass_b.add(sub(33, 1.2), MIRROR, 0.5)
keys.add(pad([45, 52, 57, 60, 64], 2.5, 1400, attack=0.4), MIRROR, 0.55)
for k in range(5):
    drums.add(heartbeat(), MIRROR + 0.5 + k * 0.5, 0.35)
for k, at in enumerate(ROUL[:-1]):
    fx.add(click(1100 if k % 2 == 0 else 2600, 0.04, 1.0), at, 0.4, -0.5 if k % 2 == 0 else 0.5)
fx.add(bell(76, 1.2, 2.0, 3.5), ROUL[-1], 0.2)
fx.add(bell(83, 1.2, 2.0, 3.5), ROUL[-1] + 0.02, 0.15)
fx.add(noise_sweep(0.9, 500, 6000, 1.0, 2.0) * np.linspace(0, 1, int(0.9 * SR)) ** 1.5, CTA - 0.9, 0.35)

# 19.5 CTA: resolving chord, comment pop; 20.4 brand chime
keys.add(pad([48, 55, 60, 64, 67, 71], 2.6, 3000, attack=0.02), CTA, 0.42)
bass_b.add(sub(36, 2.4), CTA, 0.45)
drums.add(kick(1.0), CTA, 0.55)
fx.add(plip(900, 0.18, 2.8), CTA + 0.13, 0.45)
fx.add(bell(84, 2.0, 1.4, 3.5), BRAND, 0.22)
fx.add(bell(91, 2.0, 1.2, 3.5), BRAND + 0.3, 0.16)


# ---------------------------------------------------------------- mix
keys.x = verb(keys.x, IR_BIG, 0.22)
fx.x = verb(fx.x, IR_ROOM, 0.18)
drums.x = verb(drums.x, IR_ROOM, 0.08)
mix = drums.x + bass_b.x + keys.x + fx.x
mix = np.tanh(mix * 1.1) / 1.1
fade = np.ones(N)
fade[-int(0.7 * SR):] = np.linspace(1, 0, int(0.7 * SR)) ** 2
mix *= fade[:, None]
mix = mix / np.abs(mix).max() * 0.89
out = sys.argv[1] if len(sys.argv) > 1 else 'mix.wav'
with wave.open(out, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
print('wrote', out)
