"""p23: «Клиенттердің топ-5 сұрағы» — questions (voice over black / blurred clips) shown as question cards, answers by the doctor.
Q4 answer (complex treatment stages) is fully animated (user request): StageAnim needle/massage/physio/points, CrossSection bamboo,
plus a silent stage-6 card (additional treatment + herbal remedy were in the script but not recorded).
Unused: IMG_2973 (0.5 s slip). Writes ../../src/edit/p23.json."""
import json, re, difflib, pathlib, subprocess
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent.parent / 'tools'))
from script_ops import last_take_opcodes, note, junk_between, clamp, report, drop_retakes, JUNK, spread

HERE = pathlib.Path(__file__).parent
PUB = HERE / '../../public'
GAP_CUT, PAD_IN, PAD_OUT = 0.45, 0.18, 0.25   # wider: never clip a word start/end (user 2026-11-30)
SKIP_OLD = {}   # manual retake windows from the old (inaccurate) Whisper timings
SKIP = {}   # 2026-11-30: retakes are found automatically (tools/script_ops.drop_retakes + words not in the script)
HOLD = {'IMG_2985b': 3.2}   # silent animated card for stage 6 (not recorded)
CLIPS = [
    ('IMG_2971', 'onscreen', 'voice_IMG_2971', 'Клиенттеріміздің қоятын топ-5 сұрақтарына жауап берейін.', (0, 99)),
    ('IMG_2972', 'voiceover', 'voice_IMG_2972', 'Массаждан кейін дене ауыруы мүмкін бе?', (0, 99)),
    ('IMG_2974', 'onscreen', 'voice_IMG_2974', 'Иә, мүмкін.', (0, 99)),
    ('IMG_2975', 'voiceover', 'voice_IMG_2975', 'Қандай жағдайда массаж жасатуға болмайды?', (0, 99)),
    ('IMG_2976', 'onscreen', 'voice_IMG_2976', 'Дене температурасы болған кезде және де денеде түрлі қышыма аурулары болған кезде.', (0, 99)),
    ('IMG_2977', 'voiceover', 'voice_IMG_2977', 'Массаждан кейін бірден жаттығуға баруға бола ма?', (0, 99)),
    ('IMG_2982', 'onscreen', 'voice_IMG_2982', 'Жоқ, болмайды, себебі дене қызып тұрады, ал дене қызғанда барлық клеткалар ашылады.', (0, 99)),
    ('IMG_2983', 'voiceover', 'voice_IMG_2983', 'Комплекс ем қанша кезеңнен тұрады?', (0, 99)),
    ('IMG_2985a', 'voiceover', 'voice_IMG_2985a',
     'Негізгі алты кезеңнен тұрады. Тоқпен ине терапиясы, арнайы аппарат арқылы электр тогын қолдану. Емдік массаж, тізе аймағына массаж жасау. '
     'Физиотерапия, тізе буынына арналған физиотерапиялық процедура.', (0, 99)),
    ('IMG_2985b', 'voiceover', 'voice_IMG_2985b',
     'Бамбук банкілері. Аяқтың төменгі бөлігіне арнайы бамбук банкілерін қою. Арнайы нүктеден қан алу. Арнайы нүктеге бағытталған емдік процедура.', (0, 99)),
    ('IMG_2986', 'voiceover', 'voice_IMG_2986', 'Емді бөліп төлеуге бола ма?', (0, 99)),
    ('IMG_2987', 'onscreen', 'voice_IMG_2987',
     'Иә, бөліп төлеуге болады. Қазір «Asyl Ine» медициналық орталығында 0-0-24, яғни 24 айға пайызсыз бөліп төлеу мүмкіндігі қарастырылған. '
     'Сол себепті мүмкіндігіңізді жіберіп алмай, тез арада ем қабылдаңыз.', (0, 99)),
]
ALIAS = {'asyl': 'асылы', 'ine': 'немені', 'комплекс': 'комплексем', 'ем': 'ем', 'клиенттеріміздің': 'клиенттеріміздің', 'топ5': 'топ'}
EMPH = {'топ5': 'box', 'ауыруы': 'accent', 'мүмкін': 'box', 'болмайды': 'box', 'температурасы': 'accent', 'қышыма': 'accent',
        'жаттығуға': 'accent', 'жоқ': 'pop', 'қызып': 'box', 'клеткалар': 'accent', 'алты': 'box', 'тоқпен': 'box', 'массаж': 'accent',
        'физиотерапия': 'box', 'бамбук': 'box', 'қан': 'accent', 'бөліп': 'box', '0024': 'box', 'пайызсыз': 'accent', 'asyl': 'box', 'ine': 'box'}
PUNCH = {'себебі', 'ал', 'қазір', 'сол'}
INSERTS = {}
VO = {k: [] for k in ['IMG_2972', 'IMG_2975', 'IMG_2977', 'IMG_2983', 'IMG_2985a', 'IMG_2985b', 'IMG_2986']}
for k in VO: VO[k] = [('__first__', 'bg:green', 0.0, 0)]

norm = lambda w: re.sub(r'[^\wәғқңөұүһі]', '', w.lower())
_len = {}
def clip_len(src):
    if src not in _len:
        _len[src] = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(PUB / src)],
                                         capture_output=True, text=True).stdout)
    return _len[src]

def words_for(cid, script, win):
    hw = [w for s in json.load(open(HERE / f'audio/w16_{cid}.json'))['segments'] for w in s['words']]
    hw = [w for w in hw if win[0] <= w['start'] < win[1] and not any(a <= w['start'] < b for a, b in SKIP.get(cid, []))]
    hw = drop_retakes(cid, hw, [norm(ALIAS.get(norm(w), w)) for w in script.replace('—', ' ').split()], norm)   # restarted phrase -> keep last take
    sw = script.replace('—', ' ').split()
    a = [norm(w['word']) for w in hw]; b = [norm(ALIAS.get(norm(w), w)) for w in sw]
    out = []
    for op, i1, i2, j1, j2 in last_take_opcodes(a, b):   # a retake matches its LAST take
        if op != 'delete': note(cid, op, hw, sw, i1, i2, j1, j2)
        if op == 'delete':
            # a hyphenated script word («Иық-жауырын», «бір-екі») matches only Whisper's first part: keep the rest of its sound
            if out and '-' in out[-1]['text']: out[-1]['end'] = max(out[-1]['end'], hw[i2 - 1]['end'])
            else: note(cid, op, hw, sw, i1, i2, j1, j2)   # repeat / false start / filler -> cut out
            continue
        if op == 'equal':
            out += [{'text': sw[j1 + k], 'start': hw[i1 + k]['start'], 'end': hw[i1 + k]['end']} for k in range(j2 - j1)]; continue
        if i2 > i1: out += spread(hw[i1:i2], sw[j1:j2]); continue   # words sit on the heard words, never across a pause
        t0 = hw[i1]['start'] if i2 > i1 else (out[-1]['end'] if out else hw[0]['start'])
        t1 = hw[i2 - 1]['end'] if i2 > i1 else t0 + 0.25 * (j2 - j1)
        lens = [len(b[j]) + 1 for j in range(j1, j2)]; acc = t0
        for k in range(j2 - j1):
            d = (t1 - t0) * lens[k] / sum(lens); out.append({'text': sw[j1 + k], 'start': acc, 'end': acc + d}); acc += d
    for w, nx in zip(out, out[1:]): w['end'] = min(w['end'], nx['start'])
    for w in out: w['end'] = min(w['end'], win[1])
    return out

def chunk(words):
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if w['text'].startswith('«') and not w['text'].endswith('»'): continue
        if re.search(r'[.,!?»]$', w['text']) or len(cur) >= 3 or sum(len(x['text']) for x in cur) >= 22:
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    merged = []
    for g in groups:
        if merged and len(g) == 1 and len(merged[-1]) <= 3 and not re.search(r'[.!?]$', merged[-1][-1]['text']) \
                and sum(len(x['text']) for x in merged[-1] + g) <= 30:
            merged[-1] = merged[-1] + g
        else: merged.append(g)
    return merged

spec = {'fps': 30, 'segs': [], 'phrases': [], 'titles': [], 'sfx': [], 'lists': [], 'icons': [], 'stats': []}
T = 0.0; zoom_flip = False; allw = {}; holds = {}
for idx, (cid, mode, voice, script, win) in enumerate(CLIPS):
    words = words_for(cid, script, win)
    runs, cur = [], [words[0]]
    for p, w in zip(words, words[1:]):
        if w['start'] - p['end'] > GAP_CUT or junk_between(cid, p['end'], w['start']): runs.append(cur); cur = []
        cur.append(w)
    runs.append(cur)
    if mode == 'voiceover': words[0]['__bg'] = True
    trig = {k: v for k, *v in (INSERTS.get(cid, []) if mode == 'onscreen' else VO.get(cid, []))}
    on = None
    for run in runs:
        a0, e = max(win[0], run[0]['start'] - PAD_IN), min(run[-1]['end'] + PAD_OUT, win[1] if win[1] < 99 else 1e9)
        a0, e = clamp(cid, a0, e, run[0]['start'], run[-1]['end'])   # padding never reaches into a cut repeat
        raw = [w['start'] - 0.04 for w in run if norm(w['text']) in trig]
        if mode == 'onscreen':
            raw += [nx['start'] - 0.04 for w, nx in zip(run, run[1:]) if re.search(r'[,.!?]$', w['text'])]
            raw += [w['start'] - 0.04 for w in run if norm(w['text']) in PUNCH]
        cuts = [a0]
        for c in sorted(raw):
            if c - cuts[-1] >= 0.6 and e - c >= 0.5: cuts.append(c)
        cuts.append(e)
        for x0, x1 in zip(cuts, cuts[1:]):
            flash = False
            for w in run:
                k = norm(w['text'])
                if x0 - 0.7 <= w['start'] < x1 - 0.3 and trig.get(k):
                    on = list(trig[k]); trig[k] = None; flash = True; break
            if on and on[0] == 'speaker': on = None
            if mode == 'voiceover' or on:
                if on is None: on = ['bg:green', 0.0, 0]
                src, s0 = (on[0] if on[0].startswith('bg:') else on[0] + '.mp4'), on[1]; bl = on[2] if len(on) > 2 else 0
                if not src.startswith('bg:'): s0 = min(s0, max(0, clip_len(src) - (x1 - x0) - 0.05))
                vid = {'src': src, 'from': round(s0, 3), 'zoom': [1.1, 1.14] if bl else [1.0, 1.06], 'blur': bl}
                on[1] = s0 + (x1 - x0)
            else:
                z = 1.14 if zoom_flip else 1.0; zoom_flip = not zoom_flip
                vid = {'src': f'p23/{cid}.mp4', 'from': round(x0, 3), 'zoom': [z, z + 0.02]}
            spec['segs'].append({'at': round(T, 3), 'dur': round(x1 - x0, 3), 'voice': {'src': f'p23/{voice}.wav', 'from': round(x0, 3)},
                                 'video': vid, **({'flash': True} if flash or (x0 == cuts[0] and run is runs[0]) else {})})
            T += x1 - x0
        for w in run: w['os'], w['oe'] = w['start'] + T - e, w['end'] + T - e
    for g in chunk(words):
        ws = []
        for w in g:
            txt = w['text'].strip('«»').rstrip('.,:').replace('»', '')
            st = EMPH.get(norm(txt))
            ws.append({'text': txt, 'start': round(w['os'], 3), 'end': round(w['oe'], 3), **({'style': st} if st else {})})
        spec['phrases'].append({'start': ws[0]['start'], 'end': None, 'words': ws, 'dot': g[-1]['text'].rstrip('»').endswith('.')})
    allw[idx] = words
    if cid in HOLD:   # silent green pause after a question: room for the Instagram poll sticker
        spec['segs'].append({'at': round(T, 3), 'dur': HOLD[cid], 'video': {'src': 'bg:green', 'from': 0, 'zoom': [1.0, 1.0], 'blur': 0}, 'flash': True})
        holds[cid] = (round(T, 3), round(T + HOLD[cid], 3)); T += HOLD[cid]
for p, q in zip(spec['phrases'], spec['phrases'][1:]): p['end'] = q['start']
spec['phrases'][-1]['end'] = spec['phrases'][-1]['words'][-1]['end'] + 0.5

def at(i, prefix, n=1, exact=False):
    hit = [w['os'] for w in allw[i] if (norm(w['text']) == prefix if exact else norm(w['text']).startswith(prefix))]
    return round(hit[n - 1], 3)
def end_of(i): return round(allw[i][-1]['oe'], 3)
def start_of(i): return round(allw[i][0]['os'] - 0.06, 3)

I, Q1, A1, Q2, A2, Q3, A3, Q4, A4a, A4b, Q5, A5 = range(12)
QS = [(Q1, A1, 'Массаждан кейін дене ауыруы мүмкін бе?'), (Q2, A2, 'Қандай жағдайда массаж жасатуға болмайды?'),
      (Q3, A3, 'Массаждан кейін бірден жаттығуға баруға бола ма?'), (Q4, A4a, 'Кешенді ем қанша кезеңнен тұрады?'),
      (Q5, A5, 'Емді бөліп төлеуге бола ма?')]
spec['adv'] = [dict(start=start_of(q), end=start_of(a) - 0.02, num=f'Сұрақ {k + 1} / 5', title='СҰРАҚ', italic=f'№{k + 1}', line=txt)
               for k, (q, a, txt) in enumerate(QS)]
spec['adv'].append(dict(start=start_of(A4a), end=at(A4a, 'тоқпен') - 0.05, num='Комплекс ем', big='6', unit='кезең', title='НЕГІЗГІ', italic='кезеңдер', line=''))
spec['titles'] = [
    dict(start=0.0, end=end_of(I), bold='ТОП-5', italic='сұрақ', y=0.14),
    dict(start=at(A3, 'себебі'), end=end_of(A3), bold='ДЕНЕ', italic='қызып тұрады', y=0.14),
    dict(start=at(A4a, 'тоқпен'), end=at(A4a, 'емдік') - 0.05, bold='ТОҚ + ИНЕ', italic='терапиясы', num='01', y=0.12),
    dict(start=at(A4a, 'емдік'), end=at(A4a, 'физиотерапия') - 0.05, bold='ЕМДІК', italic='массаж', num='02', y=0.12),
    dict(start=at(A4a, 'физиотерапия'), end=end_of(A4a), bold='ФИЗИО', italic='терапия', num='03', y=0.12),
    dict(start=at(A4b, 'нүктеден') - 0.6, end=end_of(A4b), bold='ҚАН АЛУ', italic='нүктеден', num='05', y=0.12),
    dict(start=holds['IMG_2985b'][0], end=holds['IMG_2985b'][1], bold='ҚОСЫМША', italic='ем + шөп дәрісі', num='06', y=0.12),
    dict(start=at(A5, 'сол'), end=end_of(A5), bold='ТЕЗ АРАДА', italic='ем қабылдаңыз', y=0.14),
]
spec['slams'] = [dict(start=at(A1, 'иә'), end=end_of(A1) + 0.3, text='ИӘ, МҮМКІН'),
                 dict(start=at(A3, 'жоқ'), end=at(A3, 'себебі') - 0.05, text='ЖОҚ!', sub='бірден болмайды')]
spec['lists'] = [dict(start=start_of(A2) + 0.1, end=end_of(A2) + 0.1, bold='БОЛМАЙДЫ', italic='', icon='warn', items=[
    dict(text='Дене қызуы болғанда', at=at(A2, 'дене')), dict(text='Қышыма, тері аурулары', at=at(A2, 'денеде'))])]
spec['stages'] = [
    dict(start=at(A4a, 'тоқпен') - 0.05, end=at(A4a, 'емдік') - 0.05, kind='needle', bold='', italic=''),
    dict(start=at(A4a, 'емдік') - 0.05, end=at(A4a, 'физиотерапия') - 0.05, kind='massage', bold='', italic=''),
    dict(start=at(A4a, 'физиотерапия') - 0.05, end=end_of(A4a) + 0.05, kind='physio', bold='', italic=''),
    dict(start=at(A4b, 'нүктеден') - 0.65, end=end_of(A4b) + 0.05, kind='points', bold='', italic=''),
    dict(start=holds['IMG_2985b'][0], end=holds['IMG_2985b'][1], kind='meds', bold='', italic='', herbsAt=holds['IMG_2985b'][0] + 1.2),
]
spec['xsections'] = [dict(start=start_of(A4b), end=at(A4b, 'нүктеден') - 0.65, placeAt=start_of(A4b) + 0.3,
                          suctionAt=at(A4b, 'аяқтың'), bold='БАМБУК', italic='банкілері')]
spec['kaspi'] = [dict(start=at(A5, '0024') - 0.12, end=at(A5, 'сол') - 0.05, numbersAt=at(A5, '0024'),
                      darkAt=at(A5, '24', exact=True), zeroAt=at(A5, 'пайызсыз'))]
starts = [t['start'] for t in spec['titles'][1:]] + [x['start'] for x in spec['lists']] + [x['start'] for x in spec['stages']]
pops = [it['at'] for l in spec['lists'] for it in l['items']]
hits = [x['start'] for x in spec['adv']] + [x['start'] for x in spec['slams']] + [spec['kaspi'][0]['start']]
spec['sfx'] = [{'src': 'sfx/soft_whoosh.wav', 'at': round(max(0, s - 0.2), 3), 'volume': 0.5} for s in starts] + \
              [{'src': 'sfx/soft_pop.wav', 'at': round(p, 3), 'volume': 0.5} for p in pops] + \
              [{'src': 'sfx/soft_chime.wav', 'at': round(h, 3), 'volume': 0.5} for h in hits]
end_at = round(T + 0.3, 3)
spec['endCard'] = {'at': end_at, 'brand': 'Asyl Ine', 'tagline': 'ШЫҒЫС МЕДИЦИНАСЫ ОРТАЛЫҒЫ',
                   'line': '24 айға пайызсыз бөліп төлеу', 'wish': 'Деніңіз сау болсын!', 'logo': True, 'kaspi': True}
spec['duration'] = round(end_at + 3.0, 3)
iv = []
for ws in allw.values():
    for w in ws:
        a0, b0 = w['os'] - 0.08, w['oe'] + 0.12
        if iv and a0 - iv[-1][1] < 0.35: iv[-1][1] = max(iv[-1][1], b0)
        else: iv.append([a0, b0])
spec['music'] = {'src': 'p23/music_calm.wav', 'volume': 0.26, 'duckTo': 0.33, 'duck': [[round(a, 3), round(b, 3)] for a, b in iv]}
spec['v2'] = True
report(HERE / 'script_check.txt')   # script vs recording: cut repeats, words not said
import sys; sys.path.insert(0, str(HERE / '../../tools')); from add_under import add_under; add_under(spec, 'p23')   # stock footage behind animations
json.dump(spec, open(HERE / '../../src/edit/p23.json', 'w'), ensure_ascii=False, indent=1)
print(f"segs {len(spec['segs'])}, duration {spec['duration']:.1f}s, end card at {end_at}, holds {holds}")
for g in spec['segs']: print('%6.2f %5.2f %-22s from %5.2f' % (g['at'], g['dur'], g['video']['src'], g['video']['from']))
for p in spec['phrases']: print('%6.2f' % p['start'], ' '.join(w['text'] for w in p['words']))
