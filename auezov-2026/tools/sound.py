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
        p = int(SR / hz(m + det)); b = rng.uniform(-1, 1, p); b = lp(np.tile(b, 3), 5200)[p:2 * p]; x = np.zeros(n); x[:p] = b; a = np.zeros(p + 2); a[0] = 1; a[p] = -.5 * .996; a[p + 1] = -.5 * .996; y = ss.lfilter([1], a, x); out += np.interp(np.arange(n) * hz(m + det) * (p + .5) / SR, np.arange(n), y, right=0)      # exact pitch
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
# --- score: cheerful D major, 120 beats a minute: strummed strings, bouncing bass, claps, bells with a whistled tune; a tone higher in the finale
BEAT = .5; BAR = 4 * BEAT; prog = [[50, 62, 66, 69], [45, 61, 64, 69], [47, 62, 66, 71], [43, 62, 67, 71]]; prog2 = [[43, 62, 67, 71], [45, 61, 64, 69], [50, 62, 66, 69], [50, 62, 66, 69]]
fin = rows[39]['start']; ttl = rows[3]['end'] + .15; nat = rows[13]['end'] + .15
def level(t):          # grows through the film, breathes for the live sound of children
    if t < ttl: return .45 + .25 * t / ttl
    if nat - .5 < t < rows[14]['start'] - 1.6: return .4
    if t < fin: return .7 + .15 * (t - ttl) / (fin - ttl)
    return 1.
def bell(m, d=.9): t = np.arange(int(d * SR)) / SR; f = hz(m); return ((np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * 3.0 * f * t) * np.exp(-t * 9) + .2 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t * 22)) * np.exp(-t * 5.5) * np.minimum(1, t * 900)).astype(np.float32)
def whistle(m, d):
    n = int(d * SR); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(hz(m) * (1 + .006 * np.sin(2 * np.pi * 5.6 * t) * np.clip(t * 5 - .4, 0, 1) - .03 * np.exp(-t * 45))) / SR; return ((np.sin(ph) + .08 * np.sin(2 * ph) + lp(rng.standard_normal(n), [1500, 5000], k='band') * .05) * env(n, .025, .06)).astype(np.float32)
def bass(m, d): n = int(d * SR); t = np.arange(n) / SR; f = hz(m); return ((np.sin(2 * np.pi * f * t) + .45 * np.sin(4 * np.pi * f * t) * np.exp(-t * 7) + .2 * np.sin(6 * np.pi * f * t) * np.exp(-t * 12)) * np.exp(-t * 3.5) * env(n, .004, .04)).astype(np.float32)
def clap():
    n = int(.24 * SR); o = np.zeros(n, np.float32)
    for dt in (0, .011, .021): j = int(dt * SR); t = np.arange(n - j) / SR; o[j:] += (lp(rng.standard_normal(n - j), [900, 4500], k='band') * np.exp(-t * (30 if dt > .02 else 130))).astype(np.float32)
    return o
CL = [clap() for _ in range(4)]; q = np.arange(int(.06 * SR)) / SR; SHK = (lp(rng.standard_normal(len(q)), 5500, k='high') * np.sin(np.pi * q / .06) ** 2).astype(np.float32); _m = {}
def once(f, *a):
    k_ = (f.__name__, *a)
    if k_ not in _m: _m[k_] = f(*a)
    return _m[k_]
# tune: (eighth, note, length in eighths) for four bars; two answers
tune = [[(0, 78, 1), (1, 78, 1), (2, 81, 2), (4, 78, 1), (5, 76, 1), (6, 74, 2)], [(0, 76, 1), (1, 76, 1), (2, 78, 1), (3, 76, 2), (6, 73, 1), (7, 76, 1)], [(0, 78, 1), (1, 78, 1), (2, 81, 2), (4, 83, 1), (5, 81, 1), (6, 78, 2)], [(0, 79, 1), (1, 78, 1), (2, 76, 1), (3, 74, 3), (7, 76, 1)]]
tune2 = [[(0, 83, 2), (2, 81, 1), (3, 79, 2), (5, 79, 1), (6, 81, 2)], [(0, 81, 2), (2, 79, 1), (3, 76, 2), (5, 76, 1), (6, 79, 2)], [(0, 78, 1), (1, 81, 1), (2, 78, 1), (3, 76, 1), (4, 74, 2), (6, 78, 2)], [(0, 74, 3), (4, 69, 1), (5, 71, 1), (6, 74, 1), (7, 76, 1)]]
STRUM = [(0, 1, 1), (2, .8, 1), (3, .55, -1), (5, .7, -1), (6, .8, 1), (7, .5, -1)]      # down . down-up . up down-up
k = 0; t = 0.
while t < D - .6:
    lv = level(t); part = (k // 8) % 4; pr = prog2 if part == 3 else prog; ch = pr[k % 4]; up = 2 if t >= fin - .1 else 0; last = t > D - 2.2 * BAR
    if last: ch = prog[0]
    ch = [m + up for m in ch]
    for e, g_, dr in STRUM if not last else [(0, 1.2, 1)]:
        for i, m in enumerate((ch[1:] + [ch[1] + 12])[::dr]): add(mus, P(m), t + e * BEAT / 2 + i * .011 + rng.uniform(0, .004), .30 * g_ * (.6 + .4 * lv), .3 + .1 * i)
    if last: [add(mus, once(bell, m + 12), t + i * .07, .16) for i, m in enumerate(ch[1:] + [ch[1] + 12])]; add(mus, once(bass, ch[0] - 12, 1.8), t, .5); add(mus, KD, t, .6); add(mus, CL[0], t, .3); break
    add(mus, strings([m for m in ch[1:]], BAR + .4, 2600), t - .1, .10 * lv)
    for e, m in ((0, 0), (3, 0), (4, 7), (6, 0), (7, 12 if k % 2 else 7)): add(mus, once(bass, ch[0] - (12 if ch[0] > 46 else 0) + m, .28), t + e * BEAT / 2, .42 * lv)
    if lv > .42:
        for x in range(8): add(mus, SHK, t + x * BEAT / 2, (.10 if x % 2 else .06) * lv, .65)
        for x in range(4):
            if x % 2 == 0 or lv > .6: add(mus, KD, t + x * BEAT, (.55 if x % 2 == 0 else .3) * lv)
            if x % 2: add(mus, CL[(k + x) % 4], t + x * BEAT, .30 * lv, .42)
        if k % 8 == 7:
            for i in range(4): add(mus, CL[i], t + (3 + i / 4) * BEAT, .2 * lv * (.6 + i * .15), .35 + .1 * i); add(mus, TOM, t + (3 + i / 4) * BEAT, .2 * lv)
        if part:
            for e, m, l in (tune2 if part == 3 else tune)[k % 4]:
                if part != 2 or lv > .95: add(mus, whistle(m + up, l * BEAT / 2 * .92), t + e * BEAT / 2, .13 * lv, .58)
                if part != 1: add(mus, once(bell, m + up), t + e * BEAT / 2, .15 * lv, .4)
        elif k % 2: [add(mus, once(bell, ch[1 + i] + 12), t + (5 + i) * BEAT / 2, .10 * lv, .4 + .1 * i) for i in range(3)]
    t += BAR; k += 1
rv = rng.standard_normal((int(1.8 * SR), 2)) * np.exp(-np.arange(int(1.8 * SR)) / SR * 3.4)[:, None]; rv = lp(rv, 4200); rv /= np.sqrt((rv ** 2).sum(0))
mus += .14 * np.stack([ss.fftconvolve(mus[:, i], rv[:, i])[:N] for i in (0, 1)], 1).astype(np.float32)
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
mus *= vr * 10 ** (-7 / 20) / rms(mus.mean(1), m0); g = 1 - talk * (1 - 10 ** (-9 / 20)); mus *= g[:, None]; mus *= (1 + .8 * np.clip((np.arange(N) / SR - rows[-1]['end']) / .8, 0, 1))[:, None].astype(np.float32)      # last bars open up
fade = np.clip((D - np.arange(N) / SR) / 1.6, 0, 1)[:, None].astype(np.float32); fg = (1 - .45 * talk)[:, None]
mix = v[:, None] + (mus + fx * fg * .9 + fs * .35) * fade
print('music under voice', round(20 * np.log10(rms(mus.mean(1), m1) / vr), 1), 'dB, in pauses', round(20 * np.log10(rms(mus.mean(1), m0) / vr), 1), 'dB; peak', np.abs(mix).max())
wf.write(B / 'mix_raw.wav', SR, (mix / np.abs(mix).max() * .95 * 32767).astype(np.int16))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', B / 'mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '48000', B / 'mix.wav'], check=True)
