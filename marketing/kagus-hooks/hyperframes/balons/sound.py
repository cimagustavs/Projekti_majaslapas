"""Sound for the "Balons" hook reel (16 s), synthesised in code like ../../sound.py.

Eight breaths of air and stretching rubber, ticks and a rising drone, then dead silence at 7.0 s
when nothing pops. Soft hits on the lines, a riser into the jab, and a real bang at the pop.

    python3 sound.py out.wav
"""
import importlib.util
import pathlib
import sys
import wave

import numpy as np
from scipy import signal

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ks', HERE.parent.parent.parent / 'kagus-reel' / 'sound.py')
ks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ks)

SR = ks.SR
DUR = 16.0
N = int(SR * DUR)
COUNT_END, JAB, POP = 7.0, 13.18, 13.3
BREATH = COUNT_END / 8
rng = np.random.default_rng(11)
t_axis = ks.t_axis


def make():
    mix = np.zeros((N, 2))

    def place(x, at, gain=1.0, pan=0.0):
        if x.ndim == 1:
            left, right = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
            x = np.stack([x * left, x * right], axis=1) * np.sqrt(2)
        i = int(at * SR)
        n = min(len(x), N - i)
        if n > 0:
            mix[i:i + n] += x[:n] * gain

    # eight breaths: a push of air and a thin rubber squeak that climbs as the balloon fills
    for k in range(8):
        at, length = k * BREATH, BREATH * 0.68
        n = int(length * SR)
        tt = t_axis(n)
        e = np.sin(np.pi * np.clip(tt / length, 0, 1)) ** 1.5
        air = ks.sweep_filter(rng.standard_normal(n), 700 + 120 * k, 2600 + 300 * k, 'bandpass', 1.1)
        air = air / (np.max(np.abs(air)) + 1e-9) * e
        f = (420 + 70 * k) * (1 + 0.35 * tt / length) + 9 * np.sin(2 * np.pi * 23 * tt)
        squeak = np.sin(2 * np.pi * np.cumsum(f) / SR) * e * (0.15 + 0.05 * k)
        place(air * 0.35 + squeak * 0.25, at, 0.16 + 0.03 * k)

    # ticks speeding up, a drone rising; both cut dead at COUNT_END
    t, gap = 0.2, 0.42
    while t < COUNT_END - 0.04:
        kk = t / COUNT_END
        place(ks.click(2400 + 900 * kk, 0.025), t, 0.08 + 0.1 * kk, pan=0.15 if int(t * 10) % 2 else -0.15)
        t += gap
        gap = max(0.085, gap * 0.93)
    n = int(COUNT_END * SR)
    tt = t_axis(n)
    f = 55 * (1 + 0.9 * (tt / COUNT_END) ** 2)
    drone = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 2.005) / SR)
    place(drone * 0.6 * (tt / COUNT_END) ** 2, 0.0, 0.22)

    # quiet room tone after the silence, so the gaps between lines are not dead air
    n = int((POP - 7.4) * SR)
    room = ks.sweep_filter(rng.standard_normal(n), 300, 300, 'low', 0.7)
    room = room / np.max(np.abs(room)) * np.minimum(1, ks.t_axis(n) / 1.5)
    place(room, 7.4, 0.012)

    # the lines
    for at in (7.75, 9.65, 11.65):
        place(ks.thud(62, 0.5, 1.0), at, 0.2)
    place(ks.chime((880.0,), 0.0, 0.9), 7.8, 0.1)

    # the jab and the bang
    place(ks.riser(0.9, 300, 3000), POP - 0.9, 0.14)
    n = int(0.6 * SR)
    tt = t_axis(n)
    crack = rng.standard_normal(n) * np.exp(-tt * 55)
    crack = ks.sweep_filter(crack, 9000, 1200, 'low', 0.7) * 1.4 + rng.standard_normal(n) * np.exp(-tt * 140) * 0.6
    body = np.sin(2 * np.pi * 70 * tt * (1 - 0.3 * tt)) * np.exp(-tt * 9)
    bang = crack + body * 0.9
    place(ks.reverb(bang / np.max(np.abs(bang)), 1.2, wet=0.25), POP, 1.0)
    place(ks.thud(48, 0.9, 1.4), POP, 0.6)
    # outro
    place(ks.chime((1046.5, 1568.0), 0.08, 1.2), POP + 0.12, 0.08)
    place(ks.pop(820, 0.14), POP + 0.32, 0.1)
    return mix


def write(mix, path):
    st = mix.copy()
    for c in range(2):
        st[:, c] = signal.sosfilt(signal.butter(2, 28, 'high', fs=SR, output='sos'), st[:, c])
    st = np.tanh(st / np.max(np.abs(st)) * 1.6) / np.tanh(1.6) * 0.89
    fade = int(0.4 * SR)
    st[-fade:] *= np.linspace(1, 0, fade)[:, None]
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    write(make(), sys.argv[1])
    print('wrote', sys.argv[1])
