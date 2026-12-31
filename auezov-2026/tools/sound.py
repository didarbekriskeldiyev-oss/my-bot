"""Music (written here, no rights issues), effects and voice -> build/mix.wav"""
import json, subprocess, numpy as np, scipy.signal as ss, scipy.io.wavfile as wf
import plan
SR = 48000; B = plan.R / 'build'; T = plan.timeline(); D = plan.TOTAL; N = int(D * SR); rng = np.random.default_rng(5); rows = plan.rows
hz = lambda m: 440 * 2 ** ((m - 69) / 12); mus = np.zeros((N, 2), np.float32); fx = np.zeros((N, 2), np.float32); fs = np.zeros((N, 2), np.float32)
def add(bus, x, t, g=1., pan=.5):
    i = int(t * SR); x = x[max(0, -i):]; i = max(0, i); x = x[:max(0, N - i)]
    if len(x): 
        if x.ndim == 1: bus[i:i + len(x), 0] += x * g * (1 - pan) ** .5; bus[i:i + len(x), 1] += x * g * pan ** .5
        else: bus[i:i + len(x)] += x * g
def lp(x, f, o=2, k='low'): return ss.sosfilt(ss.butter(o, f, k, fs=SR, output='sos'), x, axis=0)
def env(n, a, r): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.clip((n / SR - t) / r, 0, 1)
# --- instruments
def pluck(m, d=1.6, br=.5):                       # dombra-like: two strings, short wooden attack
    n = int(d * SR); out = np.zeros(n)
    for det in (-.04, .05):
        p = int(SR / hz(m + det)); b = rng.uniform(-1, 1, p); b = lp(np.tile(b, 3), 5200)[p:2 * p]; x = np.zeros(n); x[:p] = b; a = np.zeros(p + 2); a[0] = 1; a[p] = -.5 * .996; a[p + 1] = -.5 * .996; out += ss.lfilter([1], a, x)
    c = lp(rng.standard_normal(int(.02 * SR)), 1800) * np.linspace(1, 0, int(.02 * SR)) * .5; out[:len(c)] += c; return (out * env(n, .001, .25)).astype(np.float32)
PL = {}
def P(m): PL.setdefault(m, pluck(m)); return PL[m]
def strings(ch, d, br):
    n = int(d * SR); t = np.arange(n) / SR; o = np.zeros((n, 2))
    for m in ch:
        for j, det in enumerate((-.09, -.03, .04, .1)):
            f = hz(m + det); s = ss.sawtooth(2 * np.pi * f * t + rng.uniform(0, 6) + .25 * np.sin(2 * np.pi * 5.1 * t + j)); o[:, j % 2] += s
    return (lp(o, br) * env(n, .5, .7)[:, None] / len(ch) / 4).astype(np.float32)
def drum(f=52, d=.9): t = np.arange(int(d * SR)) / SR; return (np.sin(2 * np.pi * (f * t + 2.2 * (1 - np.exp(-t * 28)))) * np.exp(-t * 6) + lp(rng.standard_normal(len(t)), 900) * np.exp(-t * 45) * .4).astype(np.float32)
KD, TOM = drum(), drum(78, .6); q = np.arange(int(.07 * SR)) / SR; HAT = (lp(rng.standard_normal(len(q)), 7000, k='high') * np.exp(-q * 70)).astype(np.float32); q = np.arange(int(.3 * SR)) / SR; CLP = (lp(rng.standard_normal(len(q)), [900, 5000], k='band') * np.exp(-q * 22)).astype(np.float32)
# --- score: D major / B minor, 100 beats a minute, chords of one bar each two
BEAT = .6; BAR = 4 * BEAT; prog = [[50, 57, 62, 66], [47, 54, 62, 66], [43, 55, 59, 62], [45, 57, 61, 64]]; prog2 = [[50, 57, 62, 66], [45, 57, 61, 64], [47, 54, 62, 66], [43, 55, 59, 62]]
fin = rows[39]['start']; ttl = rows[3]['end'] + .15; law = rows[36]['end'] + .15; nat = rows[13]['end'] + .15
def level(t):          # how much is playing: grows through the film, breathes at chapters
    if t < ttl: return .25 + .3 * t / ttl
    if nat - .5 < t < rows[14]['start'] - .6: return .3
    if t < fin: return .5 + .3 * (t - ttl) / (fin - ttl)
    return min(1, .8 + .2 * (t - fin) / 12)
mel = [[74, None, 76, 78, None, 76, 74, None], [78, None, 76, 74, None, 71, 74, None], [71, None, 74, 76, None, 74, 71, None], [73, None, 76, 78, None, 81, 78, 76]]
k = 0; t = 0.
while t < D - 1:
    lv = level(t); pr = prog if (k // 8) % 2 == 0 else prog2; ch = pr[k // 1 % 4]; last = t > D - 3 * BAR
    if last: ch = prog[0]
    add(mus, strings([m + (12 if m < 50 and i else 0) for i, m in enumerate(ch)], BAR + .7, 700 + 2300 * lv ** 1.5), t - .15, .16 + .30 * lv)
    if lv > .7: add(mus, strings([ch[2] + 12, ch[3] + 12], BAR + .7, 3800), t - .15, .10 * lv)
    x = np.arange(int((BAR + .1) * SR)) / SR; add(mus, (np.sin(2 * np.pi * hz(ch[0] - 12) * x) * env(len(x), .05, .3)).astype(np.float32), t, .16 * lv + .03)
    arp = [ch[0], ch[1], ch[2], ch[1], ch[3], ch[2], ch[1], ch[2]]
    for i, m in enumerate(arp): add(mus, P(m + 12), t + i * BEAT / 2 + rng.uniform(-.005, .005), .13 + .10 * lv, .35)
    if lv > .52 and (k // 4) % 2 == 1 or lv > .85:
        for i, m in enumerate(mel[k % 4]):
            if m: add(mus, P(m), t + i * BEAT / 2, .26 * lv, .65)
    if lv > .45 and not last:
        for b in range(4):
            add(mus, KD if b % 2 == 0 else CLP, t + b * BEAT, (.55 if b % 2 == 0 else .16) * lv)
            for h in range(2): add(mus, HAT, t + (b + h / 2) * BEAT, .07 * lv * (1 if h else .6), .6)
        if k % 4 == 3:
            for i in range(4): add(mus, TOM, t + (3 + i / 4) * BEAT, .22 * lv * (.6 + i * .13), .3 + .13 * i)
    t += BAR; k += 1
rv = rng.standard_normal((int(1.8 * SR), 2)) * np.exp(-np.arange(int(1.8 * SR)) / SR * 3.4)[:, None]; rv = lp(rv, 4200); rv /= np.sqrt((rv ** 2).sum(0))
mus += .22 * np.stack([ss.fftconvolve(mus[:, i], rv[:, i])[:N] for i in (0, 1)], 1).astype(np.float32)
# --- effects
def whoosh(d=.5, up=True):
    n = int(d * SR); x = rng.standard_normal(n); e = np.linspace(0, 1, n) ** 2 if up else np.linspace(1, 0, n) ** 2; return (ss.sosfilt(ss.butter(2, [500, 6000], 'band', fs=SR, output='sos'), x) * e * np.minimum(1, np.linspace(40, 0, n))).astype(np.float32)
def tone(f0, f1, d, dec=14): t = np.arange(int(d * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 30); return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * dec) * np.minimum(1, t * 800)).astype(np.float32)
CLICK = np.concatenate([tone(2600, 1700, .03, 120), np.zeros(int(.05 * SR), np.float32), tone(1900, 1300, .03, 140)]); POP = tone(240, 720, .16, 26); BOOM = drum(38, 2.2)
def chime(ms, g=1): 
    o = np.zeros(int(1.6 * SR), np.float32)
    for i, m in enumerate(ms): z = tone(hz(m), hz(m), 1.2, 5) + .3 * tone(hz(m + 12), hz(m + 12), 1.2, 8); j = int(i * .055 * SR); o[j:j + len(z)] += z[:len(o) - j]
    return o
for a, b, kind, s, _ in T:
    t = a / 30
    if kind == 'C':
        add(fx, whoosh(.45), t - .4, .16); add(fx, whoosh(.5, False), t + .02, .08)
        if s[:2] == 'ch' or s == 'law': add(fx, CLICK, t + .6, .35); add(fx, chime([74, 78, 81, 86]), t + .64, .07); add(fx, BOOM, t + .03, .28)
        elif s not in ('alarm',): add(fx, POP, t + .1, .2); add(fx, chime([81, 86]), t + .45, .06)
    elif kind == 'P': [add(fx, POP, t + i * .09, .09, .3 + .4 * (i % 2)) for i in range(min(4, len(s.split())))]
for x in plan.numbers():
    add(fx, whoosh(.3), x[0] - .22, .11); add(fx, POP, x[0] + .05, .2); add(fx, chime([86, 90, 93]), x[0] + .2, .05)
    for i in range(6): add(fx, tone(3200, 2400, .02, 160), x[0] + .02 + i * .045, .08)
for i in range(3):            # alarm clock
    for j in range(4): add(fx, tone(1980, 1980, .07, 8), .3 + i * .42 + j * .085, .13)
add(fx, CLICK, 1.43, .4); add(fx, BOOM, ttl + .05, .75); add(fx, chime([74, 78, 81, 86, 90]), ttl + .3, .10); add(fx, BOOM, T[-1][0] / 30 + .05, .7); add(fx, whoosh(1.2), T[-1][0] / 30 - 1.2, .2); add(fx, chime([74, 78, 81, 86, 90, 93]), T[-1][0] / 30 + 1.3, .12)
def load(n): b = subprocess.run(['ffmpeg', '-v', 'error', '-i', B / f'snd/{n}.mp3', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout; x = np.frombuffer(b, np.float32).reshape(-1, 2).copy(); return x / np.abs(x).max()
def amb(n, t0, t1, g, off=0): x = load(n)[int(off * SR):int((off + t1 - t0) * SR)]; add(fs, x * env(len(x), .4, .7)[:, None].astype(np.float32), t0, g)
ne = rows[14]['start'] - 1.5
amb(2472, .9, 9, .16); amb(2264, nat - .6, ne + .3, .5); amb(2261, nat + .3, ne + .2, .28); amb(61, nat - .3, ne + .3, .22)
# --- mix: music steps back while the voice speaks
sr, v = wf.read(B / 'voice.wav'); v = v.astype(np.float32) / 32768; v = np.pad(v, (0, max(0, N - len(v))))[:N]
talk = np.zeros(N, np.float32)
for r in rows: talk[int((r['start'] - .15) * SR):int((r['end'] + .12) * SR)] = 1
w = int(.25 * SR); talk = np.convolve(talk, np.ones(w, np.float32) / w, 'same') if N < 1 else ss.fftconvolve(talk, np.ones(w) / w, 'same').astype(np.float32)
rms = lambda x, m: np.sqrt((x[m] ** 2).mean()); m1 = talk > .9; m0 = talk < .1; vr = rms(v, m1)
mus *= vr * 10 ** (-9 / 20) / rms(mus.mean(1), m0); g = 1 - talk * (1 - 10 ** (-10 / 20)); mus *= g[:, None]; mus *= (1 + .8 * np.clip((np.arange(N) / SR - rows[-1]['end']) / .8, 0, 1))[:, None].astype(np.float32)      # last bars open up
fade = np.clip((D - np.arange(N) / SR) / 1.6, 0, 1)[:, None].astype(np.float32); fg = (1 - .45 * talk)[:, None]
mix = v[:, None] + (mus + fx * fg * .9 + fs * .35) * fade
print('music under voice', round(20 * np.log10(rms(mus.mean(1), m1) / vr), 1), 'dB, in pauses', round(20 * np.log10(rms(mus.mean(1), m0) / vr), 1), 'dB; peak', np.abs(mix).max())
wf.write(B / 'mix_raw.wav', SR, (mix / np.abs(mix).max() * .95 * 32767).astype(np.int16))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', B / 'mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '48000', B / 'mix.wav'], check=True)
