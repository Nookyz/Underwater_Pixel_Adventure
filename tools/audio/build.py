"""Synthesizes simple sound effects.   python tools/audio/build.py"""

import wave
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[2] / "assets/audio"
RATE = 44100


def tone(start, end, length, decay, delay=0.0, harmonic=0.0):
    """Sine gliding from start to end Hz with a soft attack."""
    t = np.arange(int(RATE * length)) / RATE
    f = start + (end - start) * (t / length) ** 0.6
    phase = 2 * np.pi * np.cumsum(f) / RATE
    env = np.minimum(t / 0.004, 1) * np.exp(-t * decay)
    s = (np.sin(phase) + harmonic * np.sin(phase * 2.0)) * env
    return np.concatenate([np.zeros(int(RATE * delay)), s])


def knock(freq, length, decay, delay=0.0, seed=0):
    """Dry hit of wood or shell: a low tone with a burst of noise."""
    t = np.arange(int(RATE * length)) / RATE
    dust = np.random.default_rng(seed).normal(0, 1, t.size)
    dust = np.convolve(dust, np.ones(9) / 9, "same") * np.exp(-t * decay * 3)
    s = np.sin(2 * np.pi * freq * t * (1 - t)) * np.exp(-t * decay) + dust * 0.7
    return np.concatenate([np.zeros(int(RATE * delay)), s])


def mix(*parts):
    out = np.zeros(max(map(len, parts)))
    for p in parts:
        out[: len(p)] += p
    fade = np.linspace(1, 0, 600)
    out[-600:] *= fade
    return out / np.abs(out).max() * 0.55


SOUNDS = {
    "bubble_pop": mix(tone(320, 900, 0.10, 32)),
    "clam_open": mix(
        *(tone(180 + i * 45, 480 + i * 90, 0.12, 26, i * 0.055) for i in range(5))
    ),
    "chest_open": mix(
        knock(210, 0.2, 26), knock(130, 0.35, 14, 0.14, 1),
        *(tone(240 + i % 4 * 70, 620 + i * 60, 0.09, 30, 0.3 + i * 0.06) for i in range(9)),
    ),
    "eel": mix(knock(240, 0.12, 34), tone(150, 330, 0.45, 7, 0.10, 0.5), tone(330, 210, 0.3, 10, 0.55, 0.4)),
    "critter": mix(tone(700, 1150, 0.11, 18), tone(900, 1500, 0.13, 16, 0.12)),
    "crab": mix(*(knock(f, 0.09, 60, d, i) for i, (f, d) in enumerate(((1250, 0), (980, 0.09), (1250, 0.26), (980, 0.35))))),
    "barrel_open": mix(knock(150, 0.25, 22), knock(110, 0.3, 16, 0.12, 1), tone(200, 520, 0.12, 24, 0.24), tone(260, 640, 0.12, 24, 0.32)),
    "bell": mix(*(tone(f, f, 2.4, d, at) * a for at in (0, 0.55) for f, d, a in ((523, 1.8, 1), (1254, 3, 0.55), (1569, 4, 0.35), (2620, 7, 0.2)))),
    "octopus": mix(knock(170, 0.2, 26), *(tone(190 + i * 40, 420 + i * 70, 0.16, 16, 0.14 + i * 0.1, 0.4) for i in range(4))),
    "hermit": mix(*(knock(900 - i * 60, 0.06, 80, i * 0.05, i) for i in range(3)), knock(300, 0.14, 34, 0.17, 5)),
    "scallop": mix(knock(420, 0.12, 40), *(tone(260 + i * 60, 560 + i * 80, 0.12, 24, 0.08 + i * 0.07) for i in range(3))),
    "item_pickup": mix(
        *(tone(f, f, 0.6, 7, i * 0.075, 0.25) for i, f in enumerate((659, 880, 1109, 1319)))
    ),
}

for name, samples in SOUNDS.items():
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((samples * 32767).astype("<i2").tobytes())
