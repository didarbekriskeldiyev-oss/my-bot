"""Cut the silence (user 2026-12-01: «сөзін бастаудан бұрын немесе аяқтағанда кесіп тастау керек, үндемей қалған жерін алып таста»).
Uses the voice energy itself (never the Whisper times), so a word is never clipped:
- every voice run starts 0.06 s before the first loud 10 ms frame and ends 0.12 s after the last one;
- inside a run, only a silence longer than 1.0 s is shortened, to 0.5 s (user 2026-12-02: a 0.5–0.7 s pause between sentences stays).
Subtitle words, music ducking and the end card are moved onto the new timeline.
    tighten(spec)  — used by tools/minimal.py"""
import json, pathlib, numpy as np, scipy.io.wavfile as wf, functools
ROOT = pathlib.Path(__file__).resolve().parent.parent
HOP = 0.01

@functools.lru_cache(None)
def loud(src, strict=False):
    sr, x = wf.read(ROOT / 'public' / src); x = x.astype(np.float32); x = x.reshape(len(x), -1).mean(1)
    n = int(HOP * sr); r = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9
    db = 20 * np.log10(r / 32768)
    floor = np.percentile(db, 10)
    if strict: return db > max(floor + 14, np.percentile(db, 90) - 22)   # edges: a breath / click is not speech
    return db > max(floor + 14, np.percentile(db, 90) - 32)   # speech frames

def keep_parts(src, a, b, first, last, pre=0.15, post=0.25, gap=1.0, keep=0.5):
    m = loud(src); i0, i1 = int(a / HOP), int(b / HOP); seg = m[i0:i1]
    if not seg.any(): return [(a, b)]
    st = loud(src, True)[i0:i1]
    # an edge is where speech really starts / ends: 80 ms of continuous strict-loud frames (a click or a breath is shorter)
    sm = np.convolve(st.astype(int), np.ones(8, int), 'valid') >= 8
    idx = np.flatnonzero(sm) if sm.any() else (np.flatnonzero(st) if st.any() else np.flatnonzero(seg))
    if sm.any():   # then back / forward over the softer frames that touch it (a soft «с», «ш» attack or a fading «ма?»)
        lo, hi = idx[0], idx[-1] + 7
        while lo > 0 and seg[lo - 1]: lo -= 1
        while hi < len(seg) - 1 and seg[hi + 1]: hi += 1
        idx = np.r_[lo, hi]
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
        speaker = abs(vid0 - a) < 0.05 and not s['video']['src'].startswith(('lib2/', 'stock/'))   # lip-synced shot
        # speaker: only a real pause (> 0.6 s) is shortened, a short breath stays (no jump cut every word — user: «қатулар, лагтар»)
        parts = keep_parts(v['src'], a, b, first, last, gap=1.0, keep=0.5)
        played = 0.0
        for k, (p0, p1) in enumerate(parts):
            mapping.append((s['at'] + p0 - a, s['at'] + p1 - a, t))
            p = json.loads(json.dumps(s)); p['at'] = round(t, 3); p['dur'] = round(p1 - p0, 3); p['voice']['from'] = round(p0, 3)
            # B-roll plays on without a jump where the silence was cut
            p['video']['from'] = round(p0 if speaker else vid0 + played, 3)
            out.append(p); t += p1 - p0; played += p1 - p0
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
