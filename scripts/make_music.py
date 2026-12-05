#!/usr/bin/env python3
"""Original royalty-free background music for the posts (no samples, pure synthesis).

Usage: python3 scripts/make_music.py MOOD SECONDS OUT.wav
MOOD: calm  (soft piano-like arpeggios, slow)
      warm  (a little brighter and quicker, still gentle)
"""
import sys
import numpy as np
from scipy.io import wavfile

SR = 44100
MOODS = {
    "calm": dict(bpm=66, chords=[(57, [0, 4, 7, 12]), (53, [0, 4, 7, 12]), (48, [0, 4, 7, 12]), (55, [0, 4, 7, 11])]),
    "warm": dict(bpm=88, chords=[(60, [0, 4, 7, 12]), (57, [0, 3, 7, 12]), (53, [0, 4, 7, 12]), (55, [0, 4, 7, 12])]),
}


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def pluck(freq, dur, vel=0.5):
    t = np.arange(int(SR * dur)) / SR
    s = np.zeros_like(t)
    for k, a in enumerate([1.0, 0.45, 0.2, 0.1, 0.05], start=1):
        s += a * np.sin(2 * np.pi * freq * k * t) * np.exp(-t * (2.2 + k * 1.3))
    attack = np.minimum(t / 0.008, 1.0)
    return s * attack * vel


def pad(freqs, dur, vel=0.12):
    t = np.arange(int(SR * dur)) / SR
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.4, 0.4):
            s += np.sin(2 * np.pi * (f + det) * t)
    env = np.minimum(t / 1.2, 1.0) * np.minimum((dur - t) / 1.2, 1.0)
    return s / (2 * len(freqs)) * env * vel * 2


def add(mix, seg, j):
    if j >= len(mix):
        return
    seg = seg[: len(mix) - j]
    mix[j : j + len(seg)] += seg


def main(mood, seconds, out):
    m = MOODS[mood]
    beat = 60.0 / m["bpm"]
    total = int(SR * (seconds + 3))
    mix = np.zeros(total)
    bar = beat * 4
    n_bars = int((seconds + 3) / bar) + 1
    for b in range(n_bars):
        root, ivs = m["chords"][b % len(m["chords"])]
        start = b * bar
        add(mix, pad([midi(root - 12), midi(root - 5), midi(root + 4), midi(root + 7)], bar + 1.0), int(start * SR))
        for k, idx in enumerate([0, 1, 2, 3, 2, 1, 2, 3]):
            note = midi(root + 12 + ivs[idx])
            add(mix, pluck(note, 2.2, 0.32 if k % 4 else 0.4), int((start + k * beat / 2) * SR))
        add(mix, pluck(midi(root - 12), 3.0, 0.35), int(start * SR))
    wet = mix.copy()
    for d, g in ((0.11, 0.35), (0.19, 0.28), (0.31, 0.2), (0.47, 0.12)):
        k = int(d * SR)
        wet[k:] += mix[:-k] * g
    mix = wet[: int(SR * seconds)]
    fade = int(SR * 2.0)
    mix[-fade:] *= np.linspace(1, 0, fade)
    a = int(SR * 0.3)
    mix[:a] *= np.linspace(0, 1, a)
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.85
    wavfile.write(out, SR, (mix * 32767).astype(np.int16))


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), sys.argv[3])
