"""Synthesizes simple sound effects.   python tools/audio/build.py"""

import math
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


def underwater(length=12):
    """Low murmur of the sea. Built from whole waves, so its end meets its start without a seam."""
    n = RATE * length
    freq = np.fft.rfftfreq(n, 1 / RATE)
    level = np.where(freq > 25, 1 / np.maximum(freq, 25) ** 1.1, 0) / (1 + (freq / 700) ** 4)
    phase = np.random.default_rng(4).uniform(0, 2 * np.pi, freq.size)
    s = np.fft.irfft(level * np.exp(1j * phase), n)
    turn = 2 * np.pi * np.arange(n) / n
    s *= 1 + 0.22 * np.sin(turn * 2) + 0.12 * np.sin(turn * 5 + 1)  # slow swell
    return s / np.abs(s).max() * 0.55


def whale_song():
    """Far, slow calls that slide up and down, with an echo from the deep."""
    calls = (  # start, length, pitch over time
        (0.0, 2.6, (150, 210, 330, 300)), (3.1, 1.7, (310, 420, 390, 240)), (5.2, 3.2, (260, 230, 170, 120)),
    )  # fmt: skip
    dry = np.zeros(int(RATE * 12))
    for start, length, pitch in calls:
        t = np.linspace(0, 1, int(RATE * length))
        f = np.interp(t, np.linspace(0, 1, len(pitch)), pitch) * (1 + 0.012 * np.sin(2 * np.pi * 4.5 * t * length))
        turn = 2 * np.pi * np.cumsum(f) / RATE
        s = np.sin(turn) + 0.32 * np.sin(2 * turn) + 0.10 * np.sin(3 * turn)
        at = int(RATE * start)
        dry[at : at + t.size] += s * np.sin(np.pi * t) ** 1.3
    wet = dry * 0.7
    for i, delay in enumerate((0.31, 0.57, 0.93, 1.42, 2.10)):
        shift = int(RATE * delay)
        wet[shift:] += dry[:-shift] * 0.45 * 0.72**i
    return mix(wet)


def swish(length=0.38):
    """Quick rush of water."""
    n = int(RATE * length)
    freq = np.fft.rfftfreq(n, 1 / RATE)
    noise = np.fft.irfft(np.fft.rfft(np.random.default_rng(9).normal(0, 1, n)) / (1 + ((freq - 900) / 500) ** 2), n)
    return noise * np.sin(np.pi * np.linspace(0, 1, n) ** 0.5) ** 2


SOUNDS = {
    "swish": mix(swish()),
    "jellyfish": mix(*(tone(f, f * 1.01, 1.3, 3.5, i * 0.09, 0.2) for i, f in enumerate((587, 784, 988, 1175)))),
    "amphora": mix(*(tone(150 + (i * 53) % 90, 300 + i * 38, 0.13, 20, i * 0.085, 0.5) for i in range(8))),
    "shell": mix(knock(620, 0.08, 60), knock(520, 0.08, 60, 0.26, 2), tone(520, 860, 0.12, 22, 0.02) * 0.6),
    "underwater": underwater(),
    "whale_song": whale_song(),
    "bubbles_far": mix(*(tone(260 + (i * 97) % 220, 520 + (i * 131) % 380, 0.10, 30, 0.11 * i + 0.05 * (i % 3)) * (1 - i * 0.09) for i in range(8))),
    "bubble_pop": mix(tone(320, 900, 0.10, 32)),
    "clam_open": mix(
        *(tone(180 + i * 45, 480 + i * 90, 0.12, 26, i * 0.055) for i in range(5))
    ),
    "chest_open": mix(
        knock(210, 0.2, 26), knock(130, 0.35, 14, 0.14, 1),
        *(tone(240 + i % 4 * 70, 620 + i * 60, 0.09, 30, 0.3 + i * 0.06) for i in range(9)),
    ),
    "puff": mix(tone(170, 520, 0.22, 9, 0, 0.5), tone(420, 240, 0.5, 6, 0.75, 0.3) * 0.5),
    # the hero's voice, one sound for a few letters
    **{f"voice_{i}": mix(tone(low, high, 0.11, 24, 0, 0.35), tone(low * 1.5, high * 1.4, 0.06, 40, 0.045) * 0.4) for i, (low, high) in enumerate(((230, 410), (270, 350), (210, 460)))},
    "refuse": mix(tone(300, 235, 0.20, 9, 0, 0.45), tone(245, 175, 0.30, 8, 0.22, 0.45)),
    "vine": mix(tone(392, 394, 1.1, 5, 0, 0.35), tone(587, 588, 0.8, 7, 0.05, 0.2) * 0.4, swish(0.45) * 0.5),
    "eel": mix(knock(240, 0.12, 34), tone(150, 330, 0.45, 7, 0.10, 0.5), tone(330, 210, 0.3, 10, 0.55, 0.4)),
    "cork": mix(knock(330, 0.10, 42), tone(260, 1050, 0.09, 26, 0.01) * 1.4, *(tone(300 + i * 60, 640 + i * 90, 0.08, 30, 0.16 + i * 0.07) * 0.5 for i in range(5))),
    "paper": mix(*(np.concatenate([np.zeros(int(RATE * at)), swish(length) * power]) for at, length, power in ((0, 0.30, 0.8), (0.16, 0.42, 1.0), (0.46, 0.20, 0.5)))),
    "ink_clear": mix(*(tone(f, f * 1.02, 1.1, 4, i * 0.13, 0.2) * 0.8 for i, f in enumerate((392, 494, 587, 784))), *(tone(220 + (i * 71) % 160, 460 + i * 40, 0.09, 30, i * 0.11) * 0.5 for i in range(9))),
    "locked": mix(*(knock(f, 0.10, 55, d, i) for i, (f, d) in enumerate(((430, 0), (360, 0.11), (430, 0.22), (300, 0.36))))),
    "unlock": mix(knock(900, 0.05, 90), knock(520, 0.10, 50, 0.13, 3), tone(1320, 1320, 0.5, 9, 0.15, 0.3) * 0.35),
    "bubble_grow": mix(tone(210, 620, 0.32, 5, 0, 0.2)),
    "sand": mix(swish(0.75) * np.linspace(1, 0.4, int(RATE * 0.75)), tone(150, 70, 0.4, 9) * 0.25),
    "critter": mix(tone(700, 1150, 0.11, 18), tone(900, 1500, 0.13, 16, 0.12)),
    "crab": mix(*(knock(f, 0.09, 60, d, i) for i, (f, d) in enumerate(((1250, 0), (980, 0.09), (1250, 0.26), (980, 0.35))))),
    "barrel_open": mix(knock(150, 0.25, 22), knock(110, 0.3, 16, 0.12, 1), tone(200, 520, 0.12, 24, 0.24), tone(260, 640, 0.12, 24, 0.32)),
    "bell": mix(*(tone(f, f, 2.4, d, at) * a for at in (0, 0.55) for f, d, a in ((523, 1.8, 1), (1254, 3, 0.55), (1569, 4, 0.35), (2620, 7, 0.2)))),
    "octopus": mix(knock(170, 0.2, 26), *(tone(190 + i * 40, 420 + i * 70, 0.16, 16, 0.14 + i * 0.1, 0.4) for i in range(4))),
    "hermit": mix(*(knock(900 - i * 60, 0.06, 80, i * 0.05, i) for i in range(3)), knock(300, 0.14, 34, 0.17, 5)),
    "scallop": mix(knock(420, 0.12, 40), *(tone(260 + i * 60, 560 + i * 80, 0.12, 24, 0.08 + i * 0.07) for i in range(3))),
    "bed": mix(*(tone(150 - i * 8, 330 - i * 30, 0.22, 11, i * 0.27, 0.4) * 0.75**i for i in range(5))),
    "toy": mix(knock(210, 0.15, 30), *(tone(260, 700 - i * 70, 0.16, 12, 0.35 + i * 0.29, 0.5) * 0.8**i for i in range(6))),
    "pot": mix(*(tone(180 + (i * 67) % 150, 380 + (i * 113) % 300, 0.11, 24, i * 0.12, 0.3) for i in range(22)), *(knock(840, 0.07, 60, 0.3 + i * 0.75, i) * 0.6 for i in range(4))),
    "letter_box": mix(knock(300, 0.10, 40), knock(260, 0.10, 40, 0.13, 1), tone(180, 620, 0.16, 16, 0.55, 0.4), *(np.concatenate([np.zeros(int(RATE * at)), swish(0.3) * 0.5]) for at in (0.8, 1.4, 2.0)), tone(420, 150, 0.22, 11, 2.95, 0.5), knock(240, 0.12, 34, 3.1, 2)),
    "signpost": mix(swish(1.2) * 0.4, *(tone(300 + i % 3 * 46, 360 + i % 3 * 58, 0.13, 13, i * 0.12 + i * i * 0.012, 0.6) * 0.8**i for i in range(9)), knock(210, 0.14, 30, 2.4)),
    "shell_lamps": mix(*(tone(f, f, 1.3, 4.5, i * 0.25, 0.15) for i, f in enumerate((659, 784, 988, 1175, 1319))), *(knock(1500 - i * 60, 0.05, 90, i * 0.25, i) * 0.3 for i in range(5))),
    "cups": mix(*(tone(f, f, 0.7, 8, at, 0.15) for f, at in ((1175, 0.12), (1319, 0.29), (1480, 0.46), (1760, 0.62), (1480, 0.98), (1319, 1.15), (1175, 1.32)))),
    # a tune of our own for the musical shell: note, beat
    "music": mix(*(tone(f, f, 1.0, 4.2, beat * 0.19, 0.25) for f, beat in ((523, 0), (659, 2), (784, 3), (880, 4), (784, 6), (659, 8), (587, 10), (698, 11), (880, 12), (784, 14), (659, 16), (587, 18), (659, 20), (523, 22))), *(tone(f, f, 1.2, 3.5, beat * 0.19, 0.1) * 0.45 for f, beat in ((131, 0), (196, 4), (175, 8), (147, 12), (196, 16), (131, 22)))),
    # the school corridor; the times follow the animations
    "bell_empty": mix(*(np.concatenate([np.zeros(int(RATE * at)), swish(0.4) * 0.5 * 0.8**i]) for i, at in enumerate((0.05, 0.5, 0.97, 1.44, 1.9))), *(tone(190 - i % 2 * 30, 230 - i % 2 * 50, 0.2, 12, 0.18 + i * 0.47, 0.7) * 0.6 * 0.75**i for i in range(6))),
    "bags": mix(swish(0.4) * 0.6, *(knock(150 + i % 2 * 40, 0.14, 34, 0.62 + i * 0.62, i) * 0.7**i for i in range(5))),
    "locker_eyes": mix(knock(420, 0.10, 44), tone(230, 330, 0.3, 9, 0.06, 0.6) * 0.5, tone(520, 760, 0.12, 20, 1.55), *(tone(700, 980, 0.09, 24, at) * 0.6 for at in (2.3, 3.0)), tone(620, 900, 0.10, 18, 4.3), tone(900, 640, 0.14, 16, 4.45), knock(300, 0.16, 30, 6.0, 2)),
    "locker_bubbles": mix(knock(420, 0.10, 44), *(tone(260 + (i * 97) % 260, 560 + (i * 131) % 420, 0.10, 30, 0.12 + i * 0.088) * 0.7 for i in range(38)), knock(300, 0.16, 30, 5.1, 2)),
    "locker_tentacle": mix(knock(420, 0.10, 44), tone(150, 420, 0.4, 7, 0.95, 0.5), *(tone(300 + i % 2 * 90, 390 - i % 2 * 90, 0.2, 9, 1.65 + i * 0.35, 0.4) * 0.7 for i in range(8)), np.concatenate([np.zeros(int(RATE * 5.0)), swish(0.45) * 0.8]), knock(270, 0.2, 26, 5.45, 2)),
    "locker_sock": mix(knock(420, 0.10, 44), *(tone(330 - i * 22, 250 - i * 24, 0.5, 5, 0.75 + i * 0.75, 0.6) * 0.7 for i in range(4)), *(tone(170 + i % 3 * 30, 260 + i % 3 * 40, 0.12, 22, 1.0 + i * 0.4) * 0.4 for i in range(10)), knock(300, 0.16, 30, 6.0, 2)),
    "drawn_waves": mix(*(np.concatenate([np.zeros(int(RATE * i * 0.95)), swish(1.1) * (0.9 - i * 0.12)]) for i in range(5)), *(tone(240, 200, 0.18, 12, 0.5 + i * 0.95, 0.6) * 0.35 for i in range(5))),
    "trophies": mix(*(tone(f, f, 0.8, 7, at, 0.15) for f, at in ((880, 1.0), (1109, 1.5), (1319, 2.0))), *(tone(f, f, 0.9, 6, 3.0, 0.15) * 0.7 for f in (880, 1109, 1319)), *(tone(f, f * 1.01, 1.1, 3.5, 3.9 + i * 0.12, 0.2) * 0.7 for i, f in enumerate((988, 1319, 1661, 1976)))),
    "ball": mix(tone(180, 420, 0.2, 14, 0, 0.5), *(tone(190, 90 + i * 20, 0.16, 22, at, 0.5) * 0.85**i for i, at in enumerate((1.65, 2.75, 3.5, 4.0)))),
    "crayon": mix(tone(300, 700, 0.14, 18, 0.1), *(np.concatenate([np.zeros(int(RATE * (1.1 + i * 0.29))), swish(0.2 + i % 3 * 0.05) * (0.7 + i % 2 * 0.3)]) for i in range(12)), tone(700, 300, 0.14, 18, 4.9), *(tone(320 + i * 70, 560 + i * 90, 0.12, 18, 6.2 + i * 0.16) * 0.7 for i in range(6))),
    # the classroom
    "chart": mix(np.concatenate([np.zeros(int(RATE * 0.25)), swish(0.45)]), *(knock(520 + i * 60, 0.05, 80, 0.32 + i * 0.06, i) * 0.6 for i in range(8)), knock(240, 0.2, 28, 0.85, 2), *(np.concatenate([np.zeros(int(RATE * (1.75 + i * 0.67))), swish(0.38) * 0.6]) for i in range(4)), *(knock(300, 0.08, 50, 2.15 + i * 0.67, i) * 0.6 for i in range(4))),
    "books": mix(*(knock(230 + i % 2 * 50, 0.10, 44, 0.08 + i * 0.15, i) * 0.8 for i in range(6)), tone(420, 820, 0.35, 8, 1.05, 0.2), *(tone(780 + i * 60, 980 - i * 40, 0.09, 24, at) * 0.6 for i, at in enumerate((2.0, 2.6, 3.3))), tone(820, 400, 0.3, 8, 4.35, 0.2), knock(230, 0.14, 34, 4.6, 3)),
    "skull": mix(*(knock(f, 0.16, 38, at, i) for i, (f, at) in enumerate(((620, 0.36), (560, 0.8), (500, 1.2)))), *(tone(260, 420, 0.12, 18, at, 0.4) * 0.35 for at in (0.12, 0.55, 0.97)), tone(700, 1000, 0.11, 20, 1.95) * 0.7, tone(940, 1240, 0.12, 18, 2.9) * 0.6),
    "drawers": mix(*(part for i, at in enumerate((0.08, 0.58, 1.08, 1.58)) for part in (np.concatenate([np.zeros(int(RATE * at)), swish(0.2) * 0.6]), knock(260 - i * 18, 0.14, 34, at + 0.12, i))), *(knock(300 - i * 40, 0.16, 30, 2.7 + i * 0.03, i) * 0.8 for i in range(4)), *(knock(230 - i * 25, 0.2, 26, 3.5 + i * 0.03, i + 4) * 0.8 for i in range(4))),
    "skeleton": mix(*(tone(f, f * 1.02, 0.9, 5, 0.1 + i * 0.16, 0.2) * 0.7 for i, f in enumerate((784, 988, 1175))), *(knock(900 + i % 4 * 140, 0.05, 90, 0.8 + i * 0.21, i) * 0.7 for i in range(24)), *(np.concatenate([np.zeros(int(RATE * (0.9 + i * 1.2))), swish(1.0) * 0.6]) for i in range(4)), *(knock(480, 0.10, 50, at, 7) for at in (5.92, 6.25))),
    "seashell": mix(knock(620, 0.08, 60, 0.1), tone(420, 700, 0.12, 20, 0.35) * 0.7, *(knock(1100 + i % 2 * 160, 0.04, 100, at, i) * 0.7 for i, at in enumerate([1.25 + k * 0.1 for k in range(12)] + [3.35 + k * 0.1 for k in range(12)])), tone(640, 900, 0.10, 20, 2.95) * 0.6, knock(520, 0.10, 50, 4.85, 3)),
    # the pearl clicks into the clip of the betta girl, then she spins around twice
    "pearl_set": mix(knock(1150, 0.06, 80), knock(760, 0.08, 60, 0.05, 2), *(tone(f, f * 1.01, 0.7, 6, 0.10 + i * 0.09, 0.2) * 0.7 for i, f in enumerate((1047, 1319, 1568, 2093))), *(np.concatenate([np.zeros(int(RATE * at)), swish(0.5) * 0.6]) for at in (1.35, 1.95, 2.55))),
    # the library
    "globe": mix(swish(1.6) * 0.6, *(knock(700, 0.05, 90, 0.25 + 5.0 * (1 - (1 - i / 27) ** 0.42), i) * (0.5 + i / 54) for i in range(27)), tone(520, 660, 0.2, 14, 5.4, 0.3) * 0.4),
    "ladder": mix(*(knock(170 + i % 3 * 22, 0.09, 46, 0.3 + i * 0.105, i) * 0.55 for i in range(18)), knock(230, 0.25, 22, 2.35, 3), knock(340, 0.12, 40, 2.5, 4) * 0.6, *(knock(160 + i % 3 * 22, 0.09, 46, 3.75 + i * 0.11, i) * 0.55 for i in range(19)), knock(210, 0.25, 22, 5.95, 5)),
    "cabinet": mix(*(tone(f, f * 1.01, 2.6, 1.5, i * 0.28, 0.2) * 0.6 for i, f in enumerate((294, 440, 587, 880))), *(knock(1500, 0.03, 120, 0.4 + (i / 22) ** 1.4 * 3.0, i) * 0.5 for i in range(22)), *(knock(f, 0.09, 60, at + k * 0.09, k) * 0.9 for at in (1.95, 3.8) for k, f in enumerate((430, 360, 430, 300))), *(tone(f, f * 0.99, 1.4, 3, 5.4 + i * 0.16, 0.2) * 0.5 for i, f in enumerate((880, 587, 294)))),
    "desk_bell": mix(knock(900, 0.04, 100, 0.08), *(tone(f, f, 2.2, d, 0.2) * a for f, d, a in ((1760, 2.4, 1), (3530, 4, 0.4), (4870, 6, 0.2)))),
    "stack": mix(*(tone(200 + i % 2 * 50, 235 - i % 2 * 45, 0.3, 8, 0.4 + i * 0.62, 0.7) * min(0.25 + i * 0.12, 0.7) for i in range(6)), tone(300, 620, 0.16, 16, 3.15, 0.4), *(knock(280 - i * 40, 0.14, 34, 3.9 + i * 0.09, i) for i in range(2)), knock(190, 0.16, 30, 4.4, 4) * 0.5),
    "chair": mix(knock(170, 0.2, 28), *(tone(160 - i * 8, 340 - i * 34, 0.24, 11, 0.05 + i * 0.34, 0.5) * 0.7**i for i in range(4)), *(tone(300 + (i * 97) % 220, 600 + (i * 131) % 300, 0.09, 30, 0.25 + i * 0.17) * 0.5 for i in range(9))),
    "lamp": mix(*(knock(1300, 0.04, 110, at, i) for i, at in enumerate((0.06, 0.33, 0.6, 3.98))), *(tone(f, f, 1.2, 4, 0.66 + i * 0.07, 0.15) * 0.6 for i, f in enumerate((523, 659, 784)))),
    "flying_book": mix(swish(0.35) * 0.6, *(np.concatenate([np.zeros(int(RATE * (0.95 + i * 0.455))), swish(0.26) * (0.6 + i % 2 * 0.25)]) for i in range(8)), *(tone(f, f * 1.01, 0.9, 5, 0.9 + i * 0.5, 0.2) * 0.45 for i, f in enumerate((784, 988, 1175, 1480, 1319, 1175, 988))), knock(260, 0.12, 40, 4.85, 2)),
    # the stop of the rays
    "suitcases": mix(swish(0.3) * 0.5, *(knock(f, 0.16, 32, at, i) * a for i, (f, at, a) in enumerate(((190, 0.92, 1), (320, 1.42, 0.8), (190, 1.67, 0.6), (320, 2.17, 0.6)))), *(knock(420, 0.06, 70, 2.5 + i * 0.25, i) * 0.4 for i in range(4))),
    "timetable": mix(*(knock(780 + k * 50, 0.045, 100, (4.5 + 3 * k + 5 * n) / 12, k + 6 * n) * 0.7 for k in range(6) for n in range(4)), *(tone(f, f, 0.9, 6, 3.35 + i * 0.14, 0.2) * 0.6 for i, f in enumerate((784, 1047)))),
    "bubble_machine": mix(*(knock(900 + i % 2 * 160, 0.04, 100, 0.1 + i * 0.13, i) * 0.6 for i in range(16)), *(knock(1400 + (i * 97) % 500, 0.04, 110, 0.4 + i * 0.11, i + 20) * 0.35 for i in range(22)), tone(190, 640, 0.75, 1.5, 2.0, 0.2) * 0.6, tone(420, 900, 0.12, 24, 2.85), tone(320, 1000, 0.10, 32, 5.17)),
    "road_stones": mix(*(tone(f, f, 1.1, 4.5, 0.25 + i / 3, 0.2) for i, f in enumerate((523, 587, 659, 784, 880, 1047))), *(tone(f, f, 1.6, 3, 2.85, 0.2) * 0.6 for f in (523, 784, 1047))),
    # the market lane
    "sign_pretzel": mix(*(tone(330 - i % 2 * 60, 390 - i % 2 * 80, 0.2, 10, 0.05 + i * 0.6, 0.7) * 0.5 * 0.8**i for i in range(6)), *(knock(620, 0.05, 90, 0.25 + 2.7 * (1 - (1 - i / 16) ** 0.45), i) * 0.7 for i in range(16)), tone(520, 780, 0.2, 14, 3.0, 0.3) * 0.5),
    "sign_scissors": mix(*(part for at in (0.54, 1.04, 1.54, 2.6) for part in (np.concatenate([np.zeros(int(RATE * (at - 0.16))), swish(0.18) * 0.5]), tone(2350, 2300, 0.25, 22, at, 0.4) * 0.45, knock(1700, 0.05, 90, at, 3)))),
    "sign_teapot": mix(*(tone(260 + (i * 97) % 240, 520 + (i * 131) % 380, 0.10, 30, 0.7 + i * 0.12) * 0.7 for i in range(24)), *(knock(1250, 0.05, 90, 0.42 + i * 0.42, i) * 0.6 for i in range(8)), tone(1100, 1500, 1.3, 1.6, 1.6, 0.1) * 0.18),
    "toys": mix(*(knock(1300 + i % 2 * 200, 0.03, 120, 0.35 + i * 0.11, i) * 0.6 for i in range(18)), tone(300, 700, 0.18, 14, 2.35, 0.4), tone(300, 760, 0.18, 14, 2.93, 0.4), *(tone(700 + (i * 211) % 700, 1100 + (i * 157) % 700, 0.07, 36, 3.5 + i * 0.09) * 0.5 for i in range(22)), *(tone(f, f, 0.5, 8, 0.4 + i * 0.36, 0.2) * 0.3 for i, f in enumerate((659, 784, 880, 784, 988, 880, 784, 659, 587, 659, 784, 1047)))),
    "fruits": mix(*(tone(260 + i * 40, 520 + i * 50, 0.11, 22, 0.1 + i * 0.08, 0.4) * 0.6 for i in range(5)), *(knock(260 + i * 25, 0.09, 44, 1.0 + i * 0.08, i) * 0.5 for i in range(5)), *(tone(190, 90, 0.16, 22, at, 0.5) * a for at, a in ((1.42, 1), (2.08, 0.7), (2.5, 0.5))), tone(240, 720, 0.3, 9, 3.2, 0.4) * 0.7, knock(300, 0.10, 40, 4.67, 7)),
    "garland": mix(*(knock(900 - i * 40, 0.04, 110, (2 + 3 * i) / 12, i) * 0.6 for i in range(7)), *(tone(f, f, 1.2, 4.5, (29 + 4 * i) / 12, 0.15) for i, f in enumerate((523, 587, 659, 784, 880, 988, 1175))), *(tone(f, f, 1.6, 3, 5.25, 0.2) * 0.6 for f in (523, 784, 1175))),
    # the school bell with its clapper; the beats of `ringing_react` in school_corridor_reference.py
    "school_bell": mix(*(tone(f, f, 2.2, d, (math.pi * (i + 0.5) / 0.56) / 12) * a * 0.82**i for i in range(6) for f, d, a in ((784, 2.2, 1), (1568, 3, 0.6), (1882, 3.6, 0.45), (2352, 4.5, 0.35), (4180, 8, 0.2)))),
    "clapper_set": mix(knock(1200, 0.05, 80), knock(860, 0.07, 60, 0.12, 2), tone(1568, 1568, 0.6, 9, 0.14, 0.2) * 0.4),
    # the fry
    "fry_giggle": mix(*(tone(980 + (i * 137) % 260, 1280 + (i * 97) % 220, 0.07, 30, i * 0.085, 0.2) * (1 - i * 0.12) for i in range(6))),
    "fry_found": mix(tone(520, 1500, 0.16, 12), *(tone(f, f * 1.15, 0.12, 16, 0.2 + i * 0.1, 0.2) * 0.8 for i, f in enumerate((1047, 1319, 1568, 2093)))),
    "fry_shout": mix(*(tone(f * k, f * k * (1.12 if i % 2 else 0.94), 0.19, 7, i * 0.215 + n * 0.012, 0.45) * 0.4 for i, f in enumerate((660, 660, 784, 660, 660, 784, 660, 880, 784, 880, 988, 784, 988, 1175)) for n, k in enumerate((1, 1.19, 1.34, 1.5)))),
    # the gatekeeper in his bubble
    "snore": mix(*(tone(74 + i % 2 * 9, 88 - i % 2 * 7, 0.13, 9, i * 0.085, 0.8) * (0.4 + 0.6 * math.sin(math.pi * i / 15)) for i in range(16)), tone(330, 210, 0.8, 4, 2.0, 0.1) * 0.25),
    "bubble_wobble": mix(*(tone(240 - i * 12, 330 - i * 22, 0.26, 9, i * 0.36, 0.3) * 0.7**i for i in range(6))),
    "bubble_burst": mix(
        tone(260, 1150, 0.10, 26, 0.15) * 1.4, swish(0.5) * 0.6, *(tone(500 + (i * 97) % 400, 900 + (i * 131) % 500, 0.07, 36, 0.24 + i * 0.05) * 0.45 for i in range(9)),
        tone(150, 290, 0.32, 7, 0.34, 0.7) * 0.8, *(tone(130, 104, 0.22, 9, at, 0.8) * 0.5 for at in (1.75, 2.75)), tone(190, 90, 0.8, 3.5, 4.1, 0.5) * 0.4,
        tone(130, 520, 2.4, 0.7, 5.6, 0.25) * 0.5, *(tone(240 - i * 14, 320 - i * 24, 0.24, 9, 8.05 + i * 0.3, 0.3) * 0.5 * 0.65**i for i in range(3)),
    ),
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
