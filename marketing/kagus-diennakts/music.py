"""kagus.eu "Diennakts" soundtrack: 20 s, 80 BPM lo-fi. Every sound is synthesised here, no samples.

  0.0-4.4    day: an FM electric piano (Fmaj7 / Em7), soft kick, rim and a swung shaker, birds, vinyl crackle
  4.45-5.25  the shutter rolls down (slat clicks, a rumble, a clank); 5.35 the lights click off; the drums fade out
  6-12.4     night: crickets, long chords (Dm7, Cmaj7), a reverse shimmer as the booking card rises (6.6)
  7.5-12.0   seven bookings: each light drifts in on a soft whoosh and lands as one note of a rising melody
  12.4-13.4  the card sinks into the window (a falling shimmer and a soft "whoomp"); 12.9-13.6 the shutter rolls up
  13.5       morning: the beat and the birds come back; 15.87 the shop's door bell (the first guest)
  16.5       the end card: a warm Cmaj9 that rings out

    python3 music.py assets/mix-raw.wav
"""
import sys
import wave

import numpy as np
from scipy import signal

SR = 48000
BPM = 80
B = 60 / BPM          # 0.75 s
BAR = 4 * B           # 3.0 s
DUR = 20.0
N = int(SR * DUR)
rng = np.random.default_rng(2412)

# the same times as index.html
SHUT_DN, SHUT_UP = (4.45, 5.25), (12.9, 13.6)
RISE, SINK = (6.6, 7.4), (12.4, 13.4)
ORB_T = [7.5, 8.25, 9.0, 9.75, 10.5, 11.25, 12.0]
ORB_FLY = 1.2
DOOR = 13.4 + 7.9 / 3.2          # the first morning guest reaches the door
END = 16.5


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


def bell(m, length=1.4, index=2.4, ratio=3.5):
    """FM bell: a glassy, 'wet' tone. The modulation index decays faster than the note."""
    n = int(length * SR)
    t = ta(n)
    f = midi(m)
    mod = sine(f * ratio, n) * index * np.exp(-t * 6) * f * ratio
    car = sine(f + mod, n)
    return (car * np.exp(-t * 3.2) + 0.25 * sine(f * 2.0, n) * np.exp(-t * 7)) * 0.5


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



def click(f=1800, length=0.03, bright=1.0):
    n = int(length * SR)
    t = ta(n)
    return (sweep(rng.standard_normal(n), f, 'band', 2.0) * np.exp(-t * 220) * bright + sine(f * 0.6, n) * np.exp(-t * 160) * 0.35)




# ---------------------------------------------------------------- new voices
def epiano(m, length, vel=1.0):
    """FM electric piano (ratio 1 with a short metallic tine), with a slow tape wobble."""
    n = int(length * SR)
    t = ta(n)
    f = midi(m) * (1 + 0.0028 * np.sin(2 * np.pi * 0.55 * t + m))
    idx = (1.5 * vel + 0.2) * np.exp(-t * 3.2) + 0.22
    car = sine(f + sine(f, n) * idx * f, n)
    tine = sine(f * 7.0, n) * np.exp(-t * 38) * 0.1 * vel
    env = np.exp(-t * (0.9 + m / 90)) * np.minimum(t / 0.003, 1)
    rel = np.ones(n)
    k = int(0.12 * SR)
    rel[-k:] = np.linspace(1, 0, k) ** 2
    return (car * env + tine) * rel * 0.28 * vel


def chord(bus, notes, at, length, vel=1.0, strum=0.014, gain=1.0):
    for k, m in enumerate(notes):
        bus.add(epiano(m, length, vel * (0.92 + 0.08 * (k % 2))), at + k * strum, gain, pan=-0.35 + 0.7 * k / max(len(notes) - 1, 1))


def rim():
    n = int(0.09 * SR)
    t = ta(n)
    return sweep(rng.standard_normal(n), 1900, 'band', 3.0) * np.exp(-t * 90) + sine(820, n) * np.exp(-t * 120) * 0.4


def shaker():
    n = int(0.09 * SR)
    t = ta(n)
    env = np.minimum(t / 0.012, 1) * np.exp(-t * 45)
    return sweep(rng.standard_normal(n), 7000, 'high') * env


def chirp(f0, f1, length):
    n = int(length * SR)
    t = ta(n)
    f = f0 * (f1 / f0) ** (t / length)
    return sine(f, n) * np.sin(np.pi * t / length) ** 2 * (1 + 0.4 * np.sin(2 * np.pi * 38 * t))


def bird_phrase(seed):
    r = np.random.default_rng(seed)
    out = np.zeros(int(1.2 * SR))
    at = 0.0
    for _ in range(r.integers(3, 7)):
        f0 = r.uniform(2600, 4300)
        c = chirp(f0, f0 * r.uniform(0.65, 1.45), r.uniform(0.04, 0.09))
        i = int(at * SR)
        out[i:i + len(c)] += c[: len(out) - i] * r.uniform(0.5, 1.0)
        at += r.uniform(0.07, 0.15)
        if at > 1.0:
            break
    return out


def crickets(length, f=4450, period=0.48, seed=1):
    n = int(length * SR)
    t = ta(n)
    r = np.random.default_rng(seed)
    ph = (t + r.uniform(0, period)) % period
    gate = np.zeros(n)
    for k in range(3):
        g0 = k * 0.032
        w = (ph >= g0) & (ph < g0 + 0.02)
        gate[w] = np.sin(np.pi * (ph[w] - g0) / 0.02)
    return sine(f, n) * gate * (1 + 0.3 * sine(f * 2.02, n))


def rattle(length, rate0, rate1, seed):
    """A rolling shutter: slats clicking past the guide at a changing rate, over a low rumble."""
    n = int(length * SR)
    t = ta(n)
    r = np.random.default_rng(seed)
    clicks = np.zeros(n)
    at = 0.0
    while at < length:
        i = int(at * SR)
        clicks[i] += r.uniform(0.5, 1.0)
        at += 1 / (rate0 + (rate1 - rate0) * at / length) * r.uniform(0.85, 1.15)
    burst = np.exp(-ta(int(0.008 * SR)) * 600)
    exc = np.convolve(clicks, burst)[:n] * rng.standard_normal(n)
    metal = sum(sweep(exc, f, 'band', 6.0) * g for f, g in ((2300, 1.0), (3650, 0.7), (5200, 0.45)))
    rumble = sweep(rng.standard_normal(n), 260) * 1.6 * np.sin(np.pi * t / length) ** 0.5
    return (metal * 0.5 + rumble) * np.minimum(t / 0.05, 1)


def clank(length=1.0):
    n = int(length * SR)
    t = ta(n)
    ring = sum(sine(f, n) * np.exp(-t * d) * g for f, d, g in ((523, 7, 0.5), (871, 9, 0.35), (1342, 12, 0.25), (97, 10, 0.9)))
    return ring + sweep(rng.standard_normal(n), 900) * np.exp(-t * 60) * 1.5


def whoosh(length):
    n = int(length * SR)
    k = np.linspace(0, 1, n)
    x = sweep(rng.standard_normal(n), 400 * (9 ** k), 'low')
    return x * k ** 2.2 * (1 - k ** 12)


def vinyl(length):
    n = int(length * SR)
    hiss = sweep(sweep(rng.standard_normal(n), 5200), 900, 'high') * 0.05
    pops = (rng.random(n) < 7 / SR) * rng.uniform(0.3, 1.0, n)
    pops = np.convolve(pops, np.exp(-ta(int(0.002 * SR)) * 2500))[:n] * rng.standard_normal(n)
    return hiss + sweep(pops, 2400, 'high') * 0.6


# ---------------------------------------------------------------- arrangement
keys, bass_b, drums, fx, amb = Bus(), Bus(), Bus(), Bus(), Bus()
FMAJ7, EM7, DM7, CMAJ7, CMAJ9 = [53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59], [48, 55, 59, 62, 64]
ROOT = {id(FMAJ7): 41, id(EM7): 40, id(DM7): 38, id(CMAJ7): 36}

# day: comped chords (beat 1, the "and" of 2 and beat 3 1/2 feel)
for bar0, ch in ((0.0, FMAJ7), (3.0, EM7)):
    chord(keys, ch, bar0, 1.3, 1.0)
    chord(keys, ch, bar0 + 1.125, 0.55, 0.65)
    chord(keys, ch, bar0 + 1.875, 1.2, 0.8)
    bass_b.add(sub(ROOT[id(ch)], 1.0), bar0, 0.42)
    bass_b.add(sub(ROOT[id(ch)], 1.0), bar0 + 1.875, 0.36)
# night: long, soft chords
chord(keys, DM7, 6.0, 3.3, 0.6, strum=0.05)
chord(keys, CMAJ7, 9.0, 3.3, 0.6, strum=0.05)
chord(keys, FMAJ7, 12.0, 3.2, 0.68, strum=0.04)
bass_b.add(sub(38, 3.0), 6.0, 0.22)
bass_b.add(sub(36, 3.0), 9.0, 0.22)
bass_b.add(sub(41, 1.4), 13.5, 0.38)
# a quiet pad under the night
nightpad = pad([50, 57, 60, 64], 6.8, 1100, attack=1.4)
keys.add(nightpad * np.linspace(0, 1, len(nightpad))[:, None] ** 0.5, 5.8, 0.18)
# morning
chord(keys, EM7, 15.0, 1.3, 0.95)
chord(keys, EM7, 15.0 + 1.125, 0.5, 0.6)
bass_b.add(sub(40, 1.4), 15.0, 0.4)
chord(keys, CMAJ9, END, 3.5, 0.95, strum=0.03)
bass_b.add(sub(36, 3.4), END, 0.45)
keys.add(bell(84, 2.6, 1.2, 3.5), END + 0.18, 0.12, 0.3)
keys.add(bell(91, 2.6, 1.0, 3.5), END + 0.42, 0.09, -0.3)

# drums: day 0-4.4 and morning 13.5-16.5, swung 8ths
SW = 0.06
def drum_bar(bar0, gain=1.0, until=99.0):
    for at, s, g in [(0, kick(0.8), 0.55), (1.875, kick(0.7), 0.45)]:
        if bar0 + at < until:
            drums.add(sweep(s, 900), bar0 + at, g * gain)
    for b in (0.75, 2.25):
        if bar0 + b < until:
            drums.add(rim(), bar0 + b, 0.22 * gain, 0.15)
    for k in range(8):
        at = k * 0.375 + (SW if k % 2 else 0)
        if bar0 + at < until:
            drums.add(shaker(), bar0 + at, (0.09 if k % 2 else 0.06) * gain, 0.4)
drum_bar(0.0)
drum_bar(3.0, 1.0, until=4.6)
drum_bar(12.0, 1.0)
drums.x[int(12.0 * SR):int(13.5 * SR)] = 0      # the morning beat comes in on beat 3 (13.5)
drums.add(sweep(kick(0.8), 900), 13.5, 0.5)       # the morning beat enters
drum_bar(15.0, 1.0, until=END)
drums.add(sweep(kick(0.8), 900), END, 0.5)
# the day's beat fades out with the light (low-pass closes 3.8 -> 4.6)
tt = np.arange(N) / SR
dayfade = 1 - np.clip((tt - 3.9) / 0.7, 0, 1)
night = (tt > 4.6) & (tt < 13.4)
drums.x *= np.where(night, 0, np.where(tt < 5, dayfade, 1))[:, None]

# ambience
for k, at in enumerate([0.15, 1.3, 2.4, 3.3]):
    amb.add(bird_phrase(10 + k), at, 0.07, (-0.6, 0.5, -0.2, 0.7)[k])
for k, at in enumerate([13.3, 14.2, 15.3, 16.9, 18.0]):
    amb.add(bird_phrase(30 + k), at, 0.07, (0.6, -0.5, 0.3, -0.7, 0.2)[k])
for seed, pan, f, per in ((1, -0.6, 4450, 0.48), (2, 0.6, 4720, 0.55)):
    c = crickets(7.6, f, per, seed)
    env = np.minimum(ta(len(c)) / 1.2, 1) * np.minimum((7.6 - ta(len(c))) / 1.0, 1)
    amb.add(c * env, 5.4, 0.022, pan)
vin = vinyl(DUR)
amb.add(np.stack([vin, np.roll(vin, 997)], 1), 0, 0.5)

# the shutter
fx.add(rattle(SHUT_DN[1] - SHUT_DN[0], 34, 22, 5), SHUT_DN[0], 0.32, 0.1)
fx.add(clank(1.0), SHUT_DN[1] - 0.02, 0.28, 0.1)
fx.add(rattle(SHUT_UP[1] - SHUT_UP[0], 24, 36, 6), SHUT_UP[0], 0.28, 0.1)
fx.add(clank(0.6) * 0.6, SHUT_UP[1] - 0.02, 0.2, 0.1)
fx.add(click(2600, 0.04, 1.0), 5.35, 0.35, -0.2)       # lights off
fx.add(click(2600, 0.04, 1.0), 13.05, 0.3, -0.2)       # lights on

# the card rises: a reverse shimmer that ends as it settles
sh = sum(bell(m, 1.0, 1.6, 3.5) for m in (69, 76, 81, 84))
fx.add(sh[::-1] * np.linspace(0, 1, len(sh)) ** 1.5, RISE[1] - 1.0, 0.16)
# seven bookings: a soft whoosh in, one melody note each on landing
MEL = [81, 84, 86, 88, 91, 88, 93]
PAN = [-0.6, 0.6, -0.6, 0.6, -0.6, 0.6, -0.6]
for T, m, p in zip(ORB_T, MEL, PAN):
    fx.add(whoosh(ORB_FLY), T - ORB_FLY, 0.06, p)
    fx.add(bell(m, 1.8, 1.8, 3.5), T, 0.2, p * 0.3)
    fx.add(bell(m + 12, 0.6, 0.6, 1.0), T + 0.005, 0.05, p * 0.3)
# the card sinks into the window: a falling shimmer and a soft whoomp
for k, m in enumerate([93, 91, 88, 86, 84, 81, 79]):
    fx.add(bell(m, 0.9, 1.0, 3.5), SINK[0] + 0.1 + k * 0.11, 0.07 * (1 - k / 9), 0.4 - k * 0.12)
wh = sine(70 + 50 * np.exp(-ta(int(0.9 * SR)) * 6), int(0.9 * SR)) * np.exp(-ta(int(0.9 * SR)) * 4.5)
fx.add(wh, SINK[1] - 0.12, 0.35)
# the door bell
fx.add(bell(88, 1.6, 3.0, 2.76), DOOR, 0.16, 0.2)
fx.add(bell(85, 1.6, 3.0, 2.76), DOOR + 0.13, 0.12, 0.2)


# ---------------------------------------------------------------- mix
keys.x = verb(keys.x, IR_BIG, 0.26)
fx.x = verb(fx.x, IR_BIG, 0.3)
drums.x = verb(drums.x, IR_ROOM, 0.12)
amb.x = verb(amb.x, IR_ROOM, 0.2)
mix = keys.x + bass_b.x + drums.x + fx.x + amb.x
for c in range(2):
    mix[:, c] = sweep(mix[:, c], 10500)
mix = np.tanh(mix * 1.15) / 1.15
fade = np.ones(N)
fade[-int(0.9 * SR):] = np.linspace(1, 0, int(0.9 * SR)) ** 2
mix *= fade[:, None]
mix = mix / np.abs(mix).max() * 0.89
out = sys.argv[1] if len(sys.argv) > 1 else 'mix.wav'
with wave.open(out, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
print('wrote', out)
