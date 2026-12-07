"""Script <-> Whisper alignment helpers shared by projects/pNN/plan.py (user rule 2026-11-30: a retake / repeated word must be
cut, keep the LAST clean take, never cut inside a word).
last_take_opcodes: difflib opcodes computed on the reversed sequences, so a repeated phrase matches its LAST occurrence.
JUNK[cid]: Whisper words that are not in the script (repeats, false starts, fillers) -> always cut out.
MISSING[cid]: script words that were never said."""
import difflib
JUNK, MISSING, EXTRA = {}, {}, {}

def last_take_opcodes(a, b):
    n, m = len(a), len(b)
    ops = difflib.SequenceMatcher(None, a[::-1], b[::-1], autojunk=False).get_opcodes()
    return sorted(((op, n - i2, n - i1, m - j2, m - j1) for op, i1, i2, j1, j2 in ops), key=lambda o: (o[3], o[1]))

def drop_retakes(cid, hw, script_norm, norm, window=20.0):
    """A retake = the speaker restarts a phrase: the same 3 words (first 4 letters each) said again within `window` s,
    while the script has that phrase only once. Everything from the first try up to the restart is cut (keep the LAST take)."""
    key = lambda ws: tuple(norm(w)[:4] for w in ws)
    tri = [tuple(x[:5] for x in script_norm[i:i + 3]) for i in range(len(script_norm) - 2)]
    like = lambda x, y: difflib.SequenceMatcher(None, x, y).ratio() >= 0.6
    in_script = lambda k: sum(all(like(a, b) for a, b in zip(k, t)) for t in tri)   # fuzzy: «мұнаны» ~ «мынаны»
    i = 0
    while i < len(hw) - 2:
        k = key(w['word'] for w in hw[i:i + 3])
        j = next((j for j in range(i + 1, len(hw) - 2) if hw[j]['start'] - hw[i]['start'] < window
                  and key(w['word'] for w in hw[j:j + 3]) == k), None)
        if j is not None and all(k) and in_script(k) <= 1:
            JUNK.setdefault(cid, []).append((hw[i]['start'], hw[j]['start'] - 0.06, 'RETAKE: ' + ' '.join(w['word'].strip() for w in hw[i:j])))
            del hw[i:j]; continue
        i += 1
    return hw

def spread(heard, written):
    """Give each written word the time of the heard word(s) it stands for (by order), so a mismatch block never
    stretches over a pause or a cut retake (spreading by time did — p19 kept a retake that way)."""
    import re
    nm = lambda w: re.sub(r'[^\wәғқңөұүһі]', '', w.lower())
    sim = lambda h, w: difflib.SequenceMatcher(None, nm(h['word'] if isinstance(h, dict) and 'word' in h else h.get('text', '')), nm(w)).ratio()
    heard = list(heard)   # a garbage tail / head that sounds like none of the written words is not part of them (p20 «таңдалады. Добр zen…»)
    while len(heard) > len(written) and max(sim(heard[-1], w) for w in written[-2:]) < 0.3: heard.pop()
    while len(heard) > len(written) and max(sim(heard[0], w) for w in written[:2]) < 0.3: heard.pop(0)
    n, m, out = len(heard), len(written), []
    if m <= n:
        for k in range(m):
            a, b = k * n // m, max(k * n // m + 1, (k + 1) * n // m)
            out.append({'text': written[k], 'start': heard[a]['start'], 'end': heard[b - 1]['end']})
    else:
        for h in range(n):
            ks = [k for k in range(m) if k * n // m == h]; d = (heard[h]['end'] - heard[h]['start']) / len(ks)
            out += [{'text': written[k], 'start': heard[h]['start'] + q * d, 'end': heard[h]['start'] + (q + 1) * d} for q, k in enumerate(ks)]
    return out

def note(cid, op, hw, sw, i1, i2, j1, j2):
    if op == 'delete': JUNK.setdefault(cid, []).append((hw[i1]['start'], hw[i2 - 1]['end'], ' '.join(w['word'].strip() for w in hw[i1:i2])))
    if op == 'insert': MISSING.setdefault(cid, []).append(' '.join(sw[j1:j2]))
    if op == 'replace' and i2 - i1 > j2 - j1 + 1:
        EXTRA.setdefault(cid, []).append(' '.join(w['word'].strip() for w in hw[i1:i2]) + '  →  ' + ' '.join(sw[j1:j2]))

def junk_between(cid, t0, t1):
    return any(t0 - 0.01 <= a and b <= t1 + 0.01 for a, b, _ in JUNK.get(cid, []))

def clamp(cid, a0, e, first_start, last_end):
    for ja, jb, _ in JUNK.get(cid, []):
        if jb <= first_start + 0.01: a0 = max(a0, jb + 0.03)
        if ja >= last_end - 0.01: e = min(e, ja - 0.03)
    return a0, e

def report(path):
    lines = []
    for cid in sorted(set(JUNK) | set(MISSING) | set(EXTRA)):
        for a, b, t in JUNK.get(cid, []): lines.append(f'{cid} CUT   {a:7.2f}-{b:7.2f}  {t}')
        for t in EXTRA.get(cid, []): lines.append(f'{cid} CHECK {t}')
        for t in MISSING.get(cid, []): lines.append(f'{cid} NOT SAID  {t}')
    open(path, 'w').write('\n'.join(lines) + '\n')
    return lines

if __name__ == '__main__':   # self-checks
    hh = [{'start': 0, 'end': 1}, {'start': 10, 'end': 11}]
    sp = spread(hh, ['a', 'b', 'c']); assert sp[0]['start'] == 0 and sp[-1]['start'] >= 10, sp   # never placed inside the 1-10 s pause
    hw = [{'word': w, 'start': t, 'end': t + 0.3} for t, w in enumerate('оны тек болса маман оны тек болса маман стерильді'.split())]
    left = drop_retakes('x', hw, 'оны тек болса маман стерильді'.split(), str.lower)
    assert [w['word'] for w in left] == 'оны тек болса маман стерильді'.split() and left[0]['start'] == 4, left
    ops = last_take_opcodes(list('abcabcd'), list('abcd'))
    eq = [o for o in ops if o[0] == 'equal']
    assert eq[0][1] == 3 and ops[0][0] == 'delete', ops
    print('ok', ops)
