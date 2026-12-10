"""Generated (royalty-free) documentary score: low strings-like pads in D minor -> D major at the end, soft pulse,
plus impact hits at given times. Usage: python music.py OUT.wav SECONDS hit1,hit2,..."""
import sys, numpy as np, scipy.io.wavfile as wf
SR = 48000; out, secs = sys.argv[1], float(sys.argv[2])
hits = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 and sys.argv[3] else []
n = int(SR * secs); t = np.arange(n) / SR; mix = np.zeros((n, 2)); rng = np.random.default_rng(3)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def add(sig, start, pan=0.5, g=1.0):
    i = int(start * SR)
    if i < 0: sig, i = sig[-i:], 0
    j = min(n, i + len(sig))
    if i >= n: return
    s = sig[:j - i] * g; mix[i:j, 0] += s * (1 - pan) ** 0.5; mix[i:j, 1] += s * pan ** 0.5
def pad(notes, dur):
    L = int(dur * SR); x = np.arange(L) / SR; s = np.zeros(L)
    for m in notes:
        for det, pan in ((-0.07, 0.3), (0.07, 0.7)):
            f = hz(m) * 2 ** (det / 12); s += np.sin(2 * np.pi * f * x + 0.3 * np.sin(2 * np.pi * 5 * x)) * 0.5
            s += 0.25 * np.sin(2 * np.pi * 2 * f * x)
    env = np.minimum(x / 1.2, 1) * np.minimum(1, (dur - x) / 1.2).clip(0)
    return s * env / len(notes)
# chord changes every ~6.4 s:  Dm  Bb  F  C  Dm  Bb  Gm  A  -> D (resolution for the finale)
prog = [[50, 57, 62, 65], [46, 53, 58, 62], [53, 57, 60, 65], [48, 55, 60, 64], [50, 57, 62, 65], [46, 53, 58, 62], [43, 55, 58, 62], [45, 52, 57, 61], [50, 57, 62, 66]]
step = secs / len(prog)
for k, ch in enumerate(prog):
    add(pad(ch, step + 1.5), k * step - 0.2 if k else 0, 0.5, 0.55)
    add(pad([ch[0] - 12], step + 1.5), k * step - 0.2 if k else 0, 0.5, 0.5)   # sub bass
# soft pulse (felt kick) every beat at 80 BPM, from 4 s
beat = 60 / 80
for b in np.arange(4.0, secs - 2.5, beat):
    L = int(0.35 * SR); x = np.arange(L) / SR
    add(np.sin(2 * np.pi * (55 + 60 * np.exp(-x * 30)) * x) * np.exp(-x * 9), b, 0.5, 0.25)
# impact hits (timeline dates): boom + noise swell
for h in hits:
    L = int(2.0 * SR); x = np.arange(L) / SR
    boom = np.sin(2 * np.pi * (38 + 90 * np.exp(-x * 12)) * x) * np.exp(-x * 2.2)
    crack = rng.standard_normal(L) * np.exp(-x * 25) * 0.25
    add(boom + crack, h, 0.5, 1.0)
    sw = int(0.8 * SR); xs = np.arange(sw) / SR
    add(rng.standard_normal(sw) * (xs / 0.8) ** 3 * 0.05, h - 0.8, 0.5, 1.0)
mix = np.tanh(mix * 1.2); mix /= np.abs(mix).max()
fade = np.minimum(1, (secs - t) / 2.0).clip(0); mix *= fade[:, None]
wf.write(out, SR, (mix * 0.9 * 32767).astype(np.int16)); print(out)
