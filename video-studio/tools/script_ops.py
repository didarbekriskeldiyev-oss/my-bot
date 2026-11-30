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

if __name__ == '__main__':   # self-check: a retake keeps its last take
    ops = last_take_opcodes(list('abcabcd'), list('abcd'))
    eq = [o for o in ops if o[0] == 'equal']
    assert eq[0][1] == 3 and ops[0][0] == 'delete', ops
    print('ok', ops)
