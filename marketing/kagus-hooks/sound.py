"""Sound for the kagus.eu hook reels, synthesised in code (no samples, no licences).

The joke of both reels is the silence: ticks and a rising drone build for 6.8 s, then everything
stops dead where the click / the notification should come. After it, soft hits on the lines and a
small resolve on the outro.

    python3 marketing/kagus-hooks/sound.py poga out.wav
    python3 marketing/kagus-hooks/sound.py pazinojums out.wav
"""
import importlib.util
import pathlib
import sys
import wave

import numpy as np
from scipy import signal

spec = importlib.util.spec_from_file_location('ks', pathlib.Path(__file__).parent.parent / 'kagus-reel' / 'sound.py')
ks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ks)

SR = ks.SR
DUR = 15.0
N = int(SR * DUR)
COUNT_END = 6.8
rng = np.random.default_rng(3)
t_axis = ks.t_axis


def make(variant):
    mix = np.zeros((N, 2))

    def place(x, at, gain=1.0, pan=0.0):
        if x.ndim == 1:
            left, right = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
            x = np.stack([x * left, x * right], axis=1) * np.sqrt(2)
        i = int(at * SR)
        n = min(len(x), N - i)
        if n > 0:
            mix[i:i + n] += x[:n] * gain

    # ticks: slow at first, faster towards the end, like a clock running out
    t, gap = 0.25, 0.42
    while t < COUNT_END - 0.04:
        k = t / COUNT_END
        place(ks.click(2400 + 900 * k, 0.025), t, 0.18 + 0.22 * k, pan=0.15 if int(t * 10) % 2 else -0.15)
        t += gap
        gap = max(0.085, gap * 0.93)

    # drone that rises and tightens, then is cut dead at COUNT_END
    n = int(COUNT_END * SR)
    tt = t_axis(n)
    f = 55 * (1 + 0.9 * (tt / COUNT_END) ** 2)
    drone = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 2.005) / SR)
    air = ks.sweep_filter(rng.standard_normal(n), 300, 4000, 'bandpass', 1.4)
    air /= np.max(np.abs(air)) + 1e-9
    env = (tt / COUNT_END) ** 2
    place((drone * 0.6 + air * 0.5) * env, 0.0, 0.55)
    if variant == 'pazinojums':
        # the phone buzzing in short bursts before the end
        for b in np.arange(4.6, COUNT_END - 0.1, 0.75):
            m = int(0.22 * SR)
            bz = signal.sawtooth(2 * np.pi * 150 * t_axis(m)) * np.hanning(m)
            place(ks.sweep_filter(bz, 120, 400, 'low') * 0.8, b, 0.35)

    # COUNT_END to 7.4: nothing. that silence is the joke.

    # the lines: a soft low hit each, a glassy note on the accent word
    for at in (7.75, 9.65, 11.35):
        place(ks.thud(62, 0.5, 1.0), at, 0.35)
    place(ks.chime((880.0,), 0.0, 0.9), 7.8, 0.12)
    if variant == 'poga':
        place(ks.whoosh(0.5, 2500, 400, peak=0.3, q=2), 9.5, 0.3)          # the site turns to wireframe
    else:
        place(ks.whoosh(0.4, 600, 3000, peak=0.6, q=2), 9.45, 0.25)         # the ghost slot drops in
    # outro: a riser into a small resolve, then the button
    place(ks.riser(0.7, 300, 2400), 12.0, 0.3)
    place(ks.reverb(ks.thud(48, 1.0, 1.5), 1.4, wet=0.3), 12.7, 0.6)
    place(ks.chime((1046.5, 1568.0), 0.08, 1.2), 12.75, 0.22)
    place(ks.pop(820, 0.14), 13.3, 0.25)
    return mix


def write(mix, path):
    st = mix.copy()
    for c in range(2):
        st[:, c] = signal.sosfilt(signal.butter(2, 28, 'high', fs=SR, output='sos'), st[:, c])
    st = np.tanh(st / np.max(np.abs(st)) * 1.1) * 0.89
    fade = int(0.4 * SR)
    st[-fade:] *= np.linspace(1, 0, fade)[:, None]
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    variant, out = sys.argv[1], sys.argv[2]
    write(make(variant), out)
    print('wrote', out)
