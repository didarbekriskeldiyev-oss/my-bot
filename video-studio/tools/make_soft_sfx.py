"""Soft, quiet SFX for the v2 look (user 2026-11-30: «қатты болмасын, жұмсақ сфх»). Writes public/sfx/*.wav.
soft_whoosh — airy filtered-noise swell; soft_pop — rounded wooden tick; soft_chime — gentle two-note bell (replaces impact)."""
import numpy as np, scipy.io.wavfile as wf, scipy.signal as sg, pathlib
SR = 48000; OUT = pathlib.Path(__file__).resolve().parent.parent / 'public/sfx'; OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(7)
def save(name, x, peak_db):
    x = x / np.max(np.abs(x)) * 10 ** (peak_db / 20)
    fade = np.linspace(1, 0, int(0.02 * SR)); x[-len(fade):] *= fade
    wf.write(OUT / name, SR, np.stack([x, x], 1).astype(np.float32))
t = lambda d: np.arange(int(d * SR)) / SR
# whoosh: band-passed noise, sweeping centre 500 -> 1800 Hz, sin^2 envelope, 0.5 s
d = 0.5; n = rng.standard_normal(int(d * SR)); y = np.zeros_like(n)
for k, f in enumerate(np.linspace(500, 1800, 10)):
    b, a = sg.butter(2, [f * 0.7 / (SR / 2), f * 1.3 / (SR / 2)], 'band'); part = sg.lfilter(b, a, n)
    w = np.zeros_like(n); s = k * len(n) // 10; w[s:s + len(n) // 10] = 1; y += part * np.convolve(w, np.hanning(2400), 'same')
save('soft_whoosh.wav', y * np.sin(np.pi * t(d) / d) ** 2, -16)
# pop: 0.12 s sine 900 Hz with fast pitch drop + tiny noise click, exponential decay
tt = t(0.12); f = 900 * np.exp(-tt * 12); ph = 2 * np.pi * np.cumsum(f) / SR
save('soft_pop.wav', np.sin(ph) * np.exp(-tt * 38) + 0.05 * rng.standard_normal(len(tt)) * np.exp(-tt * 400), -14)
# chime: two soft bell partials (E6 + B6), 5 ms attack, 1.1 s decay
tt = t(1.1); env = np.minimum(tt / 0.005, 1) * np.exp(-tt * 4.5)
bell = sum(a * np.sin(2 * np.pi * fr * tt) for fr, a in [(1318.5, 1), (1975.5, 0.45), (2637, 0.15)])
save('soft_chime.wav', bell * env, -16)
print('ok', sorted(p.name for p in OUT.iterdir()))
