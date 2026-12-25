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
    "sponge": mix(
        *(tone(240 + i % 4 * 70, 620 + i * 60, 0.09, 30, i * 0.06) for i in range(9))
    ),
    "critter": mix(tone(700, 1150, 0.11, 18), tone(900, 1500, 0.13, 16, 0.12)),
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
