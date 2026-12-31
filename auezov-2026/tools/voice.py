"""Announcer's files voice_in/NN.m4a (NN = section number) + script.txt -> build/voice.wav, build/voice.json (sentence and word times).  Run listen.py first."""
import json, pathlib, re, subprocess, difflib, bisect
import numpy as np, scipy.io.wavfile as wf
R = pathlib.Path(__file__).resolve().parent.parent; B = R / 'build'; SR = 48000
import os; DBG = os.environ.get('DBG')
LEAD, SEC, END = 2.1, .6, 3.2          # before the first word, between sections, after the last word
EXTRA = {'2': 1.9}             # more air before a section: main title
INSERT = {}    # more air before a sentence
CAP_IN, CAP_SENT = .26, .24               # longest pause left inside a sentence / between sentences
CH = 'aformat=channel_layouts=mono,highpass=f=75,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3500:t=q:w=1.2:g=2.5,equalizer=f=10000:t=h:w=4000:g=1.5,volume=18dB,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,alimiter=limit=.85:level=disabled'
norm = lambda s: re.sub(r'[^\wәғқңөұүһі]', '', s.lower())
secs = []
for ln in (R / 'script.txt').read_text(encoding='utf-8').splitlines():
    if not ln.strip() or ln[0] == '#': continue
    if ln[0] == '[': secs.append((ln.strip('[]'), [])); continue
    kk, sp, ru = ln.split('|'); secs[-1][1].append((kk, sp or kk, ru))
out = [np.zeros(int(LEAD * SR), np.float32)]; pos = LEAD; rows = []
for name, sent in secs:
    n = int(name.split()[0]); x = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', R / f'voice_in/{n:02}.m4a', '-af', CH, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']), np.float32)
    hop = 480; e = 20 * np.log10(np.sqrt((x[:len(x) // hop * hop].reshape(-1, hop) ** 2).mean(1)) + 1e-9); loud = e > np.percentile(e, 90) - 27
    # characters of the script <-> times heard by whisper
    W = json.load(open(B / f'v/{n:02}.json')); hc, ht = '', []
    for w in W:
        q = norm(w['w']); hc += q; ht += [w['s'] + (w['e'] - w['s']) * i / max(1, len(q)) for i in range(len(q))]
    sc = ''.join(norm(s[1]) for s in sent); an = [(0, W[0]['s'])]
    for a, b, l in difflib.SequenceMatcher(None, sc, hc, False).get_matching_blocks():
        if l >= 3: an += [(a + i, ht[b + i]) for i in range(l) if a + i > an[-1][0]]
    an.append((len(sc), W[-1]['e'])); ax, ay = zip(*an); at = lambda i: float(np.interp(i, ax, ay))
    ratio = difflib.SequenceMatcher(None, sc, hc, False).ratio()
    runs = []; i = 0                       # silences
    while i < len(loud):
        if not loud[i]:
            j = i
            while j < len(loud) and not loud[j]: j += 1
            runs.append((i * .01, j * .01)); i = j
        else: i += 1
    off = 0; bnd = []                       # sentence borders: the longest silence near the expected place
    print(name, [(round(a,2), round(b,2)) for a, b in runs if b - a > .15]) if DBG else None
    for s in sent[:-1]:
        off += len(norm(s[1])); t = at(off); c = [r for r in runs if r[1] - r[0] > .12 and abs((r[0] + r[1]) / 2 - t) < 1.2] or [(lambda m: (m, m + .06))((int((t - .6) * 100) + int(np.argmin(np.convolve(e[int((t - .6) * 100):int((t + .6) * 100)], np.ones(6) / 6, 'valid')))) * .01)]; bnd.append(max(c, key=lambda r: (r[1] - r[0]) - .3 * abs((r[0] + r[1]) / 2 - t)))
    talk = [(p[1], q[0]) for p, q in zip([(0, 0)] + runs, runs + [(len(x) / SR, 0)]) if q[0] - p[1] > .12]; first, last = talk[0][0], talk[-1][1]
    beg = [first] + [b[1] for b in bnd]; end = [b[0] for b in bnd] + [last]
    if rows:
        g = SEC + EXTRA.get(name.split()[0], 0); out.append(np.zeros(int(g * SR), np.float32)); pos += g
    off = 0
    for k, (s, a, b) in enumerate(zip(sent, beg, end)):
        if k: 
            g = (0 if a - end[k - 1] < .22 else min(CAP_SENT, a - end[k - 1])) + next((v for q, v in INSERT.items() if s[0].startswith(q)), 0); out.append(np.zeros(int(g * SR), np.float32)); pos += g
        gp = a - end[k - 1] if k else 1; gn = beg[k + 1] - b if k + 1 < len(beg) else 1      # never take more than half of the pause: otherwise the first sound of the next sentence is heard twice
        if gn < .22: print('  short pause %.2f after' % gn, s[1].split()[-1], '->', sent[k + 1][1].split()[0], 'out %.2f' % pos)
        a0 = max(0, a - min(.06, gp / 2)); cuts = [a0]                       # keep pieces, shorten long pauses inside
        for r in runs:
            if a < r[0] and r[1] < b and r[1] - r[0] > CAP_IN: cuts += [r[0] + CAP_IN * .6, r[1] - CAP_IN * .4]
        cuts.append(b + min(.16, gn / 2)); keep = list(zip(cuts[::2], cuts[1::2])); st = pos; mp = []
        for u, v in keep:
            y = x[int(u * SR):int(v * SR)].copy(); f = min(240, len(y) // 2); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); out.append(y); mp += [(u, pos), (v, pos + len(y) / SR)]; pos += len(y) / SR
        mx, my = zip(*mp); m = len(norm(s[1])); tm = lambda t: float(np.interp(min(max(t, a), b), mx, my))
        said = s[1]; idx = [len(norm(said[:i])) for i in range(len(said) + 1)]
        ct = [round(tm(at(off + i)), 3) for i in idx]; ct[0] = round(tm(a), 3); ct[-1] = round(tm(b), 3); ct = list(np.maximum.accumulate(ct))
        rows.append(dict(sec=name, start=round(tm(a), 3), end=round(tm(b), 3), kk=s[0], said=said, ru=s[2], at=ct)); off += m
    print(f'{ratio:.2f} {name}', [f"{b - a:.1f}" for a, b in zip(beg, end)], 'pauses', [round(b[1] - b[0], 2) for b in bnd])
out.append(np.zeros(int(END * SR), np.float32)); x = np.concatenate(out); wf.write(B / 'voice.wav', SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))
json.dump(dict(total=len(x) / SR, rows=rows), open(B / 'voice.json', 'w'), ensure_ascii=False)
print('total', round(len(x) / SR, 1), 'peak', np.abs(x).max()); [print(i, r['start'], r['end'], r['kk'][:60]) for i, r in enumerate(rows)]
