#!/usr/bin/env python3
"""Shorten long pauses in a voice-over and write a time map.

Usage: python3 tighten_voice.py in_audio out.wav timemap.json [whisper_words.json]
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

MIN_GAP, SHORT, LONG, SENTENCE = 0.15, 0.07, 0.12, 0.45
TEMPO = 1.10  # pitch-preserving speed-up of the whole voice (atempo)
TAIL = 0.65  # share of the kept pause placed after the word end, so soft word endings ring out
SR = 48000


def _detect(path, noise, d):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", f"silencedetect=noise={noise}dB:d={d}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", log)]
    return list(zip(st, en))


def silences(path, bounds=None, ends=()):
    """Clean silences (-44 dB), plus noisier pauses (-38 dB, >= 0.3 s) that hold a word boundary."""
    out = [(s, e, True) for s, e in _detect(path, -44, 0.12)]
    if bounds is not None:
        for s, e in _detect(path, -38, 0.2):
            # the pause must start right after a recognised word end
            if not any(s - 0.15 <= x <= s + 0.10 for x in ends):
                continue
            inner = [o for o in out if o[0] < e and s < o[1]]
            for o in inner:
                out.remove(o)
            # widen to the noisier pause, keeping a little extra of the word's soft ending
            out.append((min([s + 0.04] + [o[0] for o in inner]), max([e] + [o[1] for o in inner]), False))
    return sorted(out)


def word_boundaries(path):
    """Midpoints between consecutive recognised words, and word end times (whisper JSON)."""
    words = [w for seg in json.load(open(path)) for w in seg["words"]]
    mids = [(a["e"] + b["s"]) / 2 for a, b in zip(words, words[1:])] + [words[-1]["e"]]
    return mids, [w["e"] for w in words]


def main(src, out, tm_path, words_json=None):
    bounds, ends = word_boundaries(words_json) if words_json else (None, ())
    raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", str(SR),
                                   "-f", "s16le", "-"])
    a = np.frombuffer(raw, np.int16).astype(np.float32)
    dur = len(a) / SR
    keep, tmap = [], [[0.0, 0.0]]
    pos_old, pos_new = 0.0, 0.0
    for s, e, _ in silences(src, bounds, ends):
        g = e - s
        if g <= MIN_GAP:
            continue
        # short gaps are cut only between words, never inside a word
        # short gaps are cut only near a word boundary, never inside a word
        if bounds is not None and g < 0.3 and not any(s - 0.15 <= b <= e + 0.15 for b in bounds):
            continue
        new_g = LONG if g >= SENTENCE else SHORT
        cut_a = s + new_g * TAIL  # keep the end of the previous word plus its decay
        cut_b = e - new_g * (1 - TAIL)
        keep.append((pos_old, cut_a))
        pos_new += cut_a - pos_old
        tmap.append([cut_a, pos_new])
        tmap.append([cut_b, pos_new])
        pos_old = cut_b
    keep.append((pos_old, dur))
    pos_new += dur - pos_old
    tmap.append([dur, pos_new])
    fade = int(0.012 * SR)
    parts = []
    for s, e in keep:
        seg = a[int(s * SR):int(e * SR)].copy()
        if len(seg) > 2 * fade:
            seg[:fade] *= np.linspace(0, 1, fade)
            seg[-fade:] *= np.linspace(1, 0, fade)
        parts.append(seg)
    y = np.concatenate(parts)
    if TEMPO != 1.0:
        y = np.frombuffer(subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
             "-af", f"atempo={TEMPO}", "-f", "s16le", "-"],
            input=np.clip(y, -32768, 32767).astype(np.int16).tobytes(), capture_output=True, check=True).stdout,
            np.int16).astype(np.float32)
        tmap = [[o, n / TEMPO] for o, n in tmap]
    with wave.open(out, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.clip(y, -32768, 32767).astype(np.int16).tobytes())
    json.dump(tmap, open(tm_path, "w"))
    print(f"{dur:.2f}s -> {len(y) / SR:.2f}s, {len(keep) - 1} pauses shortened")


if __name__ == "__main__":
    main(*sys.argv[1:5])
