"""Cut the silence (user 2026-12-01: «сөзін бастаудан бұрын немесе аяқтағанда кесіп тастау керек, үндемей қалған жерін алып таста»).
Uses the voice energy itself (never the Whisper times), so a word is never clipped:
- every voice run starts 0.06 s before the first loud 10 ms frame and ends 0.12 s after the last one;
- inside a run, a silent stretch longer than 0.30 s is shortened to 0.14 s.
Subtitle words, music ducking and the end card are moved onto the new timeline.
    tighten(spec)  — used by tools/minimal.py"""
import json, pathlib, numpy as np, scipy.io.wavfile as wf, functools
ROOT = pathlib.Path(__file__).resolve().parent.parent
HOP = 0.01

@functools.lru_cache(None)
def loud(src):
    sr, x = wf.read(ROOT / 'public' / src); x = x.astype(np.float32); x = x.reshape(len(x), -1).mean(1)
    n = int(HOP * sr); r = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9
    db = 20 * np.log10(r / 32768)
    floor = np.percentile(db, 10)
    return db > max(floor + 14, np.percentile(db, 90) - 32)   # speech frames

def keep_parts(src, a, b, first, last, pre=0.06, post=0.12, gap=0.30, keep=0.14):
    m = loud(src); i0, i1 = int(a / HOP), int(b / HOP); seg = m[i0:i1]
    if not seg.any(): return [(a, b)]
    idx = np.flatnonzero(seg)
    s0 = (i0 + idx[0]) * HOP - pre if first else a
    s1 = (i0 + idx[-1] + 1) * HOP + post if last else b
    s0, s1 = max(a, s0), min(b, s1)
    parts, cur = [], s0
    run = np.flatnonzero(np.diff(np.r_[0, seg.astype(int), 0]))       # loud blocks: starts/ends pairs
    blocks = [((i0 + run[k]) * HOP, (i0 + run[k + 1]) * HOP) for k in range(0, len(run), 2)]
    for (e0, e1), (n0, n1) in zip(blocks, blocks[1:]):
        if n0 - e1 > gap and s0 < e1 and n0 < s1:
            parts.append((cur, e1 + keep / 2)); cur = n0 - keep / 2
    parts.append((cur, s1))
    return [(p, q) for p, q in parts if q - p > 0.04]

def tighten(spec):
    segs = spec['segs']; out, mapping, t = [], [], 0.0     # mapping: (old_start, old_end, new_start)
    for i, s in enumerate(segs):
        v = s.get('voice')
        if not v:
            mapping.append((s['at'], s['at'] + s['dur'], t)); p = dict(s, at=round(t, 3)); out.append(p); t += s['dur']; continue
        prev = segs[i - 1].get('voice') if i else None; nxt = segs[i + 1].get('voice') if i + 1 < len(segs) else None
        first = not (prev and prev['src'] == v['src'] and abs(prev['from'] + segs[i - 1]['dur'] - v['from']) < 0.02)
        last = not (nxt and nxt['src'] == v['src'] and abs(v['from'] + s['dur'] - nxt['from']) < 0.02)
        a, b = v['from'], v['from'] + s['dur']; vid0 = s['video']['from']
        for k, (p0, p1) in enumerate(keep_parts(v['src'], a, b, first, last)):
            mapping.append((s['at'] + p0 - a, s['at'] + p1 - a, t))
            p = json.loads(json.dumps(s)); p['at'] = round(t, 3); p['dur'] = round(p1 - p0, 3); p['voice']['from'] = round(p0, 3)
            speaker = p['video']['src'] == s['video']['src'] and abs(vid0 - a) < 0.05   # lip-synced shot: video follows the voice
            p['video']['from'] = round(p0 if speaker else vid0 + (p0 - a), 3)
            out.append(p); t += p1 - p0
    def remap(x):
        for o0, o1, n0 in mapping:
            if x < o1: return round(n0 + max(0.0, x - o0), 3)
        return round(t, 3)
    old_end = spec['endCard']['at']; tail = spec['duration'] - old_end
    for ph in spec['phrases']:
        for w in ph['words']: w['start'], w['end'] = remap(w['start']), max(remap(w['start']) + 0.05, remap(w['end']))
        ph['start'] = ph['words'][0]['start']
    m = spec.get('music', {})
    if m.get('duck'): m['duck'] = [[remap(a), remap(b)] for a, b in m['duck']]
    spec['segs'] = out; spec['endCard']['at'] = round(t, 3); spec['duration'] = round(t + tail, 3)
    return spec

if __name__ == '__main__':   # self-check: silence shrinks, nothing grows
    import sys
    sp = json.load(open(ROOT / f'src/edit/{sys.argv[1]}.json')); before = sp['endCard']['at']
    tighten(sp); assert sp['endCard']['at'] <= before; print(sys.argv[1], f'{before:.1f}s -> {sp["endCard"]["at"]:.1f}s')
