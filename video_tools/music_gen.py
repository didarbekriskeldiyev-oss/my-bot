#!/usr/bin/env python3
"""Procedural royalty-free background track: bouncy house-pop, 124 BPM.

Usage: python3 music_gen.py out.wav markers.json
markers.json: {"dur": 66.4, "full_from": 11.2, "scenes": [..], "breaks": [[a, b], ..]}
Marimba hook, off-beat piano stabs, off-beat bass, four-on-the-floor drums.
"""
import json
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
BPM = 124.0
BEAT = 60.0 / BPM
rng = np.random.default_rng(21)

M = json.load(open(sys.argv[2]))
DUR = M["dur"]
FULL = M["full_from"]
SCENES = M["scenes"]
BREAKS = M["breaks"]
N = int(DUR * SR) + SR


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


# F - C - Dm - Bb  (I V vi IV in F major)
CHORDS = [[65, 69, 72], [64, 67, 72], [62, 65, 69], [62, 65, 70]]
BASS = [41, 36, 38, 34]
# two-bar marimba hook (beat offset in 16ths, scale degree index into chord+octave)
HOOK = [(0, 72), (3, 74), (6, 77), (8, 76), (10, 72), (14, 69),
        (16, 72), (19, 74), (22, 77), (24, 79), (27, 77), (30, 76)]


def filt(x, fc, kind, order=2):
    return sosfilt(butter(order, fc, kind, fs=SR, output="sos"), x)


def add(buf, sig, t):
    s = int(t * SR)
    if s < 0 or s >= len(buf):
        return
    e = min(len(buf), s + len(sig))
    buf[s:e] += sig[:e - s]


def marimba(f, dur=0.5):
    t = np.arange(int(dur * SR)) / SR
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * 9) + 0.5 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 38)
    s += 0.15 * np.sin(2 * np.pi * f * 10 * t) * np.exp(-t * 90)
    return s * np.minimum(1, t * 600)


def stab(freqs, dur=0.22):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    for f in freqs:
        for h, a in [(1, 1), (2, 0.5), (3, 0.3), (4, 0.18), (6, 0.08)]:
            s += a * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (7 + 3 * h))
    return filt(s, 3500, "low") * np.minimum(1, t * 500)


def bass(f, dur):
    t = np.arange(int(dur * SR)) / SR
    s = np.tanh(2.2 * (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t)))
    return s * np.exp(-t * 5) * np.minimum(1, t * 300)


def kick():
    t = np.arange(int(0.32 * SR)) / SR
    ph = 2 * np.pi * np.cumsum(48 + 120 * np.exp(-t * 40)) / SR
    return np.sin(ph) * np.exp(-t * 10) * 1.25


def clap():
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    e = np.exp(-t * 25)
    for k in (0.0, 0.01, 0.02):
        e = e + 0.6 * np.exp(-np.clip(t - k, 0, None) * 140) * (t >= k)
    return filt(filt(rng.standard_normal(n), 900, "high"), 5000, "low") * e * 0.38


def snap():
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    return filt(rng.standard_normal(n), 2500, "high") * np.exp(-t * 60) * 0.2


def hat(open_=False):
    n = int((0.16 if open_ else 0.04) * SR)
    t = np.arange(n) / SR
    return filt(rng.standard_normal(n), 8000, "high") * np.exp(-t * (20 if open_ else 80)) * (0.16 if open_ else 0.1)


def riser(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    noise = rng.standard_normal(n)
    seg = 2048
    for i in range(0, n, seg):
        out[i:i + seg] = filt(noise[i:i + seg], 300 + 8000 * (i / n) ** 2, "low", 1)
    return out * (t / dur) ** 2 * 0.3


def crash():
    t = np.arange(int(1.8 * SR)) / SR
    return filt(rng.standard_normal(len(t)), 5000, "high") * np.exp(-t * 2.2) * 0.22


def in_break(t):
    return any(a <= t < b for a, b in BREAKS)


def build():
    L = {k: np.zeros(N) for k in ("mar", "stab", "bass", "drums", "fx")}
    bar = 4 * BEAT
    for b in range(int(DUR / bar) + 1):
        t0 = b * bar
        ci = b % 4
        # marimba hook (every 2 bars)
        if b % 2 == 0:
            for off, note in HOOK:
                t = t0 + off * BEAT / 4
                add(L["mar"], marimba(midi(note)) * (0.9 if off % 4 == 0 else 0.7), t)
        # off-beat piano stabs
        for k in range(4):
            t = t0 + (k + 0.5) * BEAT
            if t >= 2.0 and not in_break(t):
                add(L["stab"], stab([midi(n) for n in CHORDS[ci]]), t)
        for k in range(4):
            tb = t0 + k * BEAT
            t = tb + BEAT / 2
            if t >= FULL - 2 * BEAT and not in_break(t):
                add(L["bass"], bass(midi(BASS[ci]), BEAT * 0.45) * 0.6, t)
            if in_break(tb):
                continue
            if tb >= FULL:
                add(L["drums"], kick(), tb)
                if k in (1, 3):
                    add(L["drums"], clap(), tb)
                add(L["drums"], hat(True), t)
                for q in (0.25, 0.75):
                    add(L["drums"], hat() * 0.8, tb + q * BEAT)
            elif tb >= 4.0 and k in (1, 3):
                add(L["drums"], snap(), tb)
    for s in SCENES:
        add(L["fx"], riser(1.4), s - 1.4)
        add(L["fx"], crash(), s)
        # little snare-roll fill into the scene change
        for i in range(8):
            add(L["drums"], clap() * (0.25 + i * 0.06), s - BEAT * 2 + i * BEAT / 4)
    t = np.arange(N) / SR
    pump = 1 - 0.4 * np.exp(-((t % BEAT) / BEAT) * 8) * (t >= FULL)
    intro_lp = t < FULL
    mel = L["mar"] * 0.30 + L["stab"] * 0.10
    mel_intro = filt(mel, 1500, "low")
    mel = np.where(intro_lp, mel_intro * 1.4, mel)
    mix = mel * pump + L["bass"] * 0.32 * pump + L["drums"] * 0.55 + L["fx"]
    mix *= np.clip(t / 0.8, 0, 1) * np.clip((DUR - t) / 2.5, 0, 1)
    mix = filt(mix, 30, "high")
    mix = np.tanh(mix * 1.4) / np.tanh(1.4)
    mix /= np.max(np.abs(mix)) + 1e-9
    left = mix
    right = np.roll(mix, int(0.006 * SR)) * 0.9 + mix * 0.1
    return (np.stack([left, right], 1)[: int(DUR * SR)] * 0.9 * 32767).astype(np.int16)


if __name__ == "__main__":
    data = build()
    with wave.open(sys.argv[1], "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("wrote", sys.argv[1], round(data.shape[0] / SR, 2), "s")
