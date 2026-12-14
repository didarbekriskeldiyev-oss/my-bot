#!/usr/bin/env python3
"""Shorten long pauses in a voice-over and write a time map.

Usage: python3 tighten_voice.py in_audio out.wav timemap.json
Pauses longer than MIN_GAP are shortened (inside a sentence to SHORT, between
sentences to LONG). timemap.json holds [old_t, new_t] breakpoints so the
renderer can move every shot / caption to the new timing.
"""
import json
import re
import subprocess
import sys
import wave

import numpy as np

MIN_GAP, SHORT, LONG, SENTENCE = 0.25, 0.12, 0.22, 0.5
SR = 48000


def silences(path):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "silencedetect=noise=-38dB:d=0.12",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", log)]
    return list(zip(st, en))


def main(src, out, tm_path):
    raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", str(SR),
                                   "-f", "s16le", "-"])
    a = np.frombuffer(raw, np.int16).astype(np.float32)
    dur = len(a) / SR
    keep, tmap = [], [[0.0, 0.0]]
    pos_old, pos_new = 0.0, 0.0
    for s, e in silences(src):
        g = e - s
        if g <= MIN_GAP:
            continue
        new_g = LONG if g >= SENTENCE else SHORT
        cut_a = s + new_g / 2  # keep first half of the new pause
        cut_b = e - new_g / 2  # ... and the last half
        keep.append((pos_old, cut_a))
        pos_new += cut_a - pos_old
        tmap.append([cut_a, pos_new])
        tmap.append([cut_b, pos_new])
        pos_old = cut_b
    keep.append((pos_old, dur))
    pos_new += dur - pos_old
    tmap.append([dur, pos_new])
    fade = int(0.008 * SR)
    parts = []
    for s, e in keep:
        seg = a[int(s * SR):int(e * SR)].copy()
        if len(seg) > 2 * fade:
            seg[:fade] *= np.linspace(0, 1, fade)
            seg[-fade:] *= np.linspace(1, 0, fade)
        parts.append(seg)
    y = np.concatenate(parts)
    with wave.open(out, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.clip(y, -32768, 32767).astype(np.int16).tobytes())
    json.dump(tmap, open(tm_path, "w"))
    print(f"{dur:.2f}s -> {len(y) / SR:.2f}s, {len(keep) - 1} pauses shortened")


if __name__ == "__main__":
    main(*sys.argv[1:4])
