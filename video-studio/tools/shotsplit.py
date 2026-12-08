"""Change the B-roll shot in the middle of a segment, at a spoken word (when INSERTS / PIN cannot: the piece is too short to stand alone).
    from shotsplit import split_at
    split_at('p71', 'химиялық', 'stock/m34235')    # after build(): the shot changes when «химиялық» is said
The voice runs on unchanged (the two halves are joined), only the picture changes."""
import json, pathlib, re, subprocess
ROOT = pathlib.Path(__file__).resolve().parent.parent

def check(P):
    """Every shot must be long enough for its segment (else its last frame freezes)."""
    spec = json.load(open(ROOT / f'src/edit/{P}m.json')); bad = 0
    for x in spec['segs']:
        v = x['video']; f = ROOT / 'public' / v['src']
        n = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, text=True).stdout or 0)
        if v.get('from', 0) + x['dur'] * v.get('rate', 1) > n - 0.03: print(f"  SHORT {x['at']:6.2f}s {v['src']} needs {v.get('from', 0) + x['dur']:.2f}s, has {n:.2f}s"); bad += 1
        if v.get('rate', 1) != 1: print(f"  RATE  {x['at']:6.2f}s {v['src']} r{v['rate']}"); bad += 1
    print(f'{P}: shots ok' if not bad else f'{P}: {bad} shot problem(s)')

def _n(t): return re.sub(r'[^\w-]', '', t.lower())

def split_at(P, word, clip, nth=0, left=None):
    """left: also put this shot on the part before the word (from its start)."""
    J = ROOT / f'src/edit/{P}m.json'; spec = json.load(open(J))
    hits = [w['start'] for ph in spec['phrases'] for w in ph['words'] if _n(w['text']) == _n(word)]
    if len(hits) <= nth: raise SystemExit(f'{P}: word «{word}» not found')
    t = round(hits[nth] - 0.04, 3)
    segs = spec['segs']
    k = next(i for i, s in enumerate(segs) if s['at'] < t < s['at'] + s['dur'])
    a = segs[k]; d1 = round(t - a['at'], 3)
    if d1 < 0.8 or a['dur'] - d1 < 0.8: raise SystemExit(f'{P}: «{word}» too close to a cut ({d1:.2f}s / {a["dur"] - d1:.2f}s)')
    b = json.loads(json.dumps(a)); b['at'] = t; b['dur'] = round(a['dur'] - d1, 3); a['dur'] = d1
    if b.get('voice'): b['voice']['from'] = round(a['voice']['from'] + d1, 3)
    b['video'] = {'src': f'{clip}.mp4', 'from': 0.0, 'zoom': [1.0, 1.0], 'blur': 0}; b.pop('hard', None)
    if left: a['video'] = {'src': f'{left}.mp4', 'from': 0.0, 'zoom': [1.0, 1.0], 'blur': 0}
    segs.insert(k + 1, b); json.dump(spec, open(J, 'w'), ensure_ascii=False, indent=1)
    print(f'{P}: shot {clip} from «{word}» at {t:.2f}s')

def set_shot(P, word, clip, nth=0, frm=0.0):
    """Put another shot on the whole segment in which the word is said."""
    J = ROOT / f'src/edit/{P}m.json'; spec = json.load(open(J))
    t = [w['start'] for ph in spec['phrases'] for w in ph['words'] if _n(w['text']) == _n(word)][nth] + 0.05
    s = next(x for x in spec['segs'] if x['at'] <= t < x['at'] + x['dur'])
    s['video'] = {'src': f'{clip}.mp4', 'from': frm, 'zoom': [1.0, 1.0], 'blur': 0}
    json.dump(spec, open(J, 'w'), ensure_ascii=False, indent=1); print(f'{P}: «{word}» segment -> {clip}')

def move_cut(P, word, nth=0):
    """Move the cut before the segment holding the word to the word itself (the shot before plays on until it is said).
    Only where the voice runs on across the cut (no pause was cut out there)."""
    J = ROOT / f'src/edit/{P}m.json'; spec = json.load(open(J)); segs = spec['segs']
    t = round([w['start'] for ph in spec['phrases'] for w in ph['words'] if _n(w['text']) == _n(word)][nth] - 0.04, 3)
    k = next(i for i, x in enumerate(segs) if x['at'] <= t < x['at'] + x['dur'])
    a, b = segs[k - 1], segs[k]; d = round(t - b['at'], 3)
    if abs(a['voice']['from'] + a['dur'] - b['voice']['from']) > 0.02 or a['voice']['src'] != b['voice']['src']:
        raise SystemExit(f'{P}: the voice is cut before «{word}»')
    a['dur'] = round(a['dur'] + d, 3); b['at'] = t; b['dur'] = round(b['dur'] - d, 3); b['voice']['from'] = round(b['voice']['from'] + d, 3)
    b['video']['from'] = round(b['video'].get('from', 0) + d * 0, 3)
    json.dump(spec, open(J, 'w'), ensure_ascii=False, indent=1); print(f'{P}: cut moved to «{word}» at {t:.2f}s')

def trim_start(P, k, new_from):
    """Start segment k's voice at new_from (e.g. after a lip click); everything after it moves by the difference."""
    J = ROOT / f'src/edit/{P}m.json'; spec = json.load(open(J)); segs = spec['segs']
    s = segs[k]; d = round(new_from - s['voice']['from'], 3); t0 = s['at']
    s['voice']['from'] = new_from; s['dur'] = round(s['dur'] - d, 3)
    for x in segs[k + 1:]: x['at'] = round(x['at'] - d, 3)
    for ph in spec['phrases']:
        if ph['start'] >= t0:
            ph['start'] = round(ph['start'] - d, 3); ph['end'] = round(ph['end'] - d, 3)
            for w in ph['words']: w['start'] = round(w['start'] - d, 3); w['end'] = round(w['end'] - d, 3)
    for key in ('labels', 'sfx'):
        for x in spec.get(key, []):
            for f in ('start', 'end', 'at'):
                if f in x and x[f] > t0: x[f] = round(x[f] - d, 3)
    spec['endCard']['at'] = round(spec['endCard']['at'] - d, 3); spec['duration'] = round(spec['duration'] - d, 3)
    json.dump(spec, open(J, 'w'), ensure_ascii=False, indent=1); print(f'{P}: seg {k} voice starts at {new_from} ({-d:+.2f}s)')
