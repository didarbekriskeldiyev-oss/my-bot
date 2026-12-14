#!/usr/bin/env python3
"""Procedural royalty-free background track (uplifting corporate pop, 112 BPM).

Usage: python3 music_gen.py out.wav [duration_seconds]
Structure follows the reel: soft intro, full groove from 11.76 s, risers before
the graphic scenes, gentle outro.
"""
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
BPM = 112.0
BEAT = 60.0 / BPM
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 74.1
N = int(DUR * SR) + SR

rng = np.random.default_rng(11)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


# Am - F - C - G  (vi IV I V), 1 bar = 4 beats per chord
CHORDS = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
BASS = [45, 41, 48, 43]


def lp(x, fc, order=2):
    return sosfilt(butter(order, fc, "low", fs=SR, output="sos"), x)


def hp(x, fc, order=2):
    return sosfilt(butter(order, fc, "high", fs=SR, output="sos"), x)


def env_adsr(n, a, d, s, r):
    e = np.ones(n) * s
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    na = min(na, n)
    e[:na] = np.linspace(0, 1, na)
    nd = min(nd, n - na)
    e[na:na + nd] = np.linspace(1, s, nd)
    if nr > 0 and n > nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def add(buf, sig, t):
    s = int(t * SR)
    if s >= len(buf):
        return
    e = min(len(buf), s + len(sig))
    buf[s:e] += sig[:e - s]


def pluck(freq, dur=0.45):
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h, amp in [(1, 1.0), (2, 0.45), (3, 0.22), (4, 0.12), (5, 0.06)]:
        sig += amp * np.sin(2 * np.pi * freq * h * t) * np.exp(-t * (6 + 5 * h))
    return sig * np.minimum(1, t * 400)


def pad(freqs, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            ff = f * 2 ** (det / 12)
            # band-limited-ish saw: few harmonics
            for h in range(1, 7):
                sig += np.sin(2 * np.pi * ff * h * t + rng.random() * 6.28) / h
    sig = lp(sig, 1800)
    return sig * env_adsr(n, 0.35, 0.3, 0.8, 0.4)


def bass_note(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2 * t)
    sig = np.tanh(sig * 1.6)
    return sig * env_adsr(n, 0.005, 0.12, 0.6, 0.05)


def kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 50 + 110 * np.exp(-t * 35)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 9) * 1.2


def clap():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    noise = hp(lp(rng.standard_normal(n), 4000), 900)
    e = np.exp(-t * 22)
    for k in (0.0, 0.012, 0.024):
        e += 0.6 * np.exp(-np.clip(t - k, 0, None) * 120) * (t >= k)
    return noise * e * 0.35


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR)
    t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 7000) * np.exp(-t * (18 if open_ else 70)) * 0.18


def riser(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    seg = 2048
    for i in range(0, n, seg):
        fc = 400 + 7000 * (i / n) ** 2
        out[i:i + seg] = lp(noise[i:i + seg], fc, 1)
    return out * (t / dur) ** 2 * 0.35


def crash():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 5000) * np.exp(-t * 2.5) * 0.25


def build():
    mus = {k: np.zeros(N) for k in ("pad", "pluck", "bass", "drums", "fx")}
    bar = 4 * BEAT
    nbars = int(DUR / bar) + 1
    full_from = 11.76
    breaks = [(27.4, 28.5), (51.2, 52.0)]  # short breakdowns at scene changes

    def in_break(t):
        return any(a <= t < b for a, b in breaks)

    for b in range(nbars):
        t0 = b * bar
        ci = b % 4
        add(mus["pad"], pad([midi(n) for n in CHORDS[ci]], bar + 0.4), t0)
        # pluck arpeggio, 16ths
        notes = CHORDS[ci] + [CHORDS[ci][0] + 12, CHORDS[ci][1] + 12]
        pattern = [0, 2, 1, 3, 4, 2, 3, 1]
        for k in range(16):
            t = t0 + k * BEAT / 4
            if t < 2.0 and k % 2:  # sparse at start
                continue
            n = notes[pattern[k % 8]] + 12
            vel = 0.55 if k % 4 == 0 else 0.35
            add(mus["pluck"], pluck(midi(n)) * vel, t)
        for k in range(8):
            t = t0 + k * BEAT / 2
            if t < full_from - 4 * BEAT or in_break(t):
                continue
            n = BASS[ci] + (12 if k in (3, 7) else 0)
            add(mus["bass"], bass_note(midi(n), BEAT / 2 * 0.9) * 0.55, t)
        for k in range(4):
            t = t0 + k * BEAT
            if in_break(t):
                continue
            if t >= full_from:
                add(mus["drums"], kick(), t)
                if k in (1, 3):
                    add(mus["drums"], clap(), t)
            elif t >= 6.3 and k in (0, 2):
                add(mus["drums"], kick() * 0.6, t)
        for k in range(8):
            t = t0 + k * BEAT / 2
            if t >= full_from and not in_break(t):
                add(mus["drums"], hat(open_=(k % 2 == 1)), t)
    for t in [11.76, 27.65, 51.5, 68.45]:
        add(mus["fx"], riser(1.6), t - 1.6)
        add(mus["fx"], crash(), t)

    # sidechain pump on pad/pluck/bass by the kick grid
    t = np.arange(N) / SR
    phase = (t % BEAT) / BEAT
    pump = 1 - 0.45 * np.exp(-phase * 9) * (t >= full_from)
    mix = (mus["pad"] * 0.10 + mus["pluck"] * 0.22) * pump + mus["bass"] * 0.30 * pump
    mix += mus["drums"] * 0.55 + mus["fx"]
    # intro fade-in and outro fade-out
    fade_in = np.clip(t / 1.2, 0, 1)
    fade_out = np.clip((DUR - t) / 3.0, 0, 1)
    mix *= fade_in * fade_out
    mix = hp(mix, 30)
    mix = np.tanh(mix * 1.3) / np.tanh(1.3)
    mix /= np.max(np.abs(mix)) + 1e-9
    stereo = np.stack([mix, np.roll(mix, int(0.008 * SR)) * 0.96 + mix * 0.04], 1)
    return (stereo[: int(DUR * SR)] * 0.9 * 32767).astype(np.int16)


if __name__ == "__main__":
    data = build()
    with wave.open(sys.argv[1], "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("wrote", sys.argv[1], data.shape[0] / SR, "s")
