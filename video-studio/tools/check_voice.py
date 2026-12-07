"""Voice check of a minimalist edit before render (user 2026-12-02: «дауысы кесіліп әлде үнсіздік болып қалмасын»).
Builds the voice track exactly as src/edit/pNNm.json plays it and reports:
  CLIP   — a cut where the voice is loud (a word cut in the middle / its start or end clipped): RMS of the 30 ms at the cut;
  PAUSE  — a silence longer than 1.0 s anywhere (start, middle, end of the speech);
  START / END — silence before the first / after the last word.
    python tools/check_voice.py p33 [p34 ...]   (exit 1 if anything is found)"""
import json, sys, pathlib, numpy as np, scipy.io.wavfile as wf, functools
ROOT = pathlib.Path(__file__).resolve().parent.parent

@functools.lru_cache(None)
def audio(src):
    sr, x = wf.read(ROOT / 'public' / src); x = x.astype(np.float32).reshape(len(x), -1).mean(1) / 32768
    return sr, x

def db(x): return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9) if len(x) else -120

def check(p):
    s = json.load(open(ROOT / f'src/edit/{p}m.json'))
    segs = [x for x in s['segs'] if x.get('voice')]
    sr = audio(segs[0]['voice']['src'])[0]
    track, issues = [], []
    for k, x in enumerate(segs):
        r, a = audio(x['voice']['src']); f0 = int(x['voice']['from'] * r); f1 = f0 + int(x['dur'] * r)
        piece = a[f0:f1]; track.append(piece)
        prev = segs[k - 1] if k else None
        joined = prev and prev['voice']['src'] == x['voice']['src'] and abs(prev['voice']['from'] + prev['dur'] - x['voice']['from']) < 0.02
        if not joined:   # a real cut: the 30 ms on each side of it must be quiet
            w = int(0.03 * r)
            if db(a[f0:f0 + w]) > -26: issues.append(f"CLIP  {x['at']:6.2f}s start of cut {db(a[f0:f0 + w]):.0f} dB  ({x['voice']['src']} @ {x['voice']['from']:.2f})")
        nxt = segs[k + 1] if k + 1 < len(segs) else None
        joined_n = nxt and nxt['voice']['src'] == x['voice']['src'] and abs(x['voice']['from'] + x['dur'] - nxt['voice']['from']) < 0.02
        if not joined_n:
            w = int(0.03 * r)
            if db(a[f1 - w:f1]) > -26: issues.append(f"CLIP  {x['at'] + x['dur']:6.2f}s end of cut {db(a[f1 - w:f1]):.0f} dB  ({x['voice']['src']} @ {x['voice']['from'] + x['dur']:.2f})")
    v = np.concatenate(track); hop = int(0.01 * sr)
    e = np.array([db(v[i:i + hop]) for i in range(0, len(v) - hop, hop)])
    speech = e > max(np.percentile(e, 90) - 28, -45)
    idx = np.flatnonzero(speech)
    if len(idx):
        if idx[0] * 0.01 > 0.25: issues.append(f'START silence {idx[0] * 0.01:.2f}s before the first word')
        tail = (len(e) - idx[-1]) * 0.01
        if tail > 0.6: issues.append(f'END   silence {tail:.2f}s after the last word')
        run = 0
        for i in range(idx[0], idx[-1]):
            if not speech[i]: run += 1
            else:
                if run * 0.01 > 1.0: issues.append(f'PAUSE {(i - run) * 0.01:6.2f}s  {run * 0.01:.2f}s')
                run = 0
    print(f'== {p}m: {len(v) / sr:.1f}s voice, {len(issues)} issue(s)')
    for i in issues: print('  ', i)
    return issues

if __name__ == '__main__':
    bad = [i for p in sys.argv[1:] for i in check(p)]
    sys.exit(1 if bad else 0)
