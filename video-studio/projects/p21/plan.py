"""p21: neck stiffness — symptoms, «1 курс кешенді ем», Asyl Ine advantages, discount CTA. Speaker IMG_2964 (with spine model),
IMG_2969 black screen = ЗКТ, speaker IMG_2970. No B-roll sent -> animations. Writes ../../src/edit/p21.json."""
import json, re, difflib, pathlib, subprocess
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent.parent / 'tools'))
from script_ops import last_take_opcodes, note, junk_between, clamp, report, drop_retakes, JUNK, spread

HERE = pathlib.Path(__file__).parent
PUB = HERE / '../../public'
GAP_CUT, PAD_IN, PAD_OUT = 0.45, 0.18, 0.25   # wider: never clip a word start/end (user 2026-11-30)
INTRO = 0.0
SKIP_OLD = {}   # manual retake windows from the old (inaccurate) Whisper timings
SKIP = {}   # 2026-11-30: retakes are found automatically (tools/script_ops.drop_retakes + words not in the script)
CLIPS = [
    ('IMG_2964', 'onscreen', 'voice_IMG_2964', 'Мойныңызды қозғалта алмай қалсаңыз, қараңыз!', (0, 99)),
    ('IMG_2969', 'voiceover', 'voice_IMG_2969',
     'Мойныңызды оңға-солға бұра алмайсыз ба? Басыңызды төмен немесе жоғары еңкейткенде ауырсынасыз ба? Иық пен жауырын тұсы ауыра ма? '
     'Қолыңыз ұйып, басыңыз жиі ауыра ма? Осындай белгілермен келген пациенттерімізге бар болғаны бір курс кешенді емнің көмегімен '
     'оң нәтижеге қол жеткізуге мүмкіндік бердік. «Asyl Ine» медициналық орталығында 20 жылдық тәжірибесі бар мамандар, '
     'алты кезеңнен тұратын кешенді ем, уақыт пен қаражатты үнемдеу, ең бастысы, ем қабылдаған пациенттерімізге нәтижелі ем.', (1.5, 38.0)),
    ('IMG_2970', 'onscreen', 'voice_IMG_2970',
     'Осылай аз уақытта емнен айығып кеткіңіз келсе, «Asyl Ine» медициналық орталығында кешенді емге арнайы жеңілдіктер жүруде. '
     'Толығырақ ақпарат алу үшін осы нөмірге байланысуларыңызға болады.', (0, 99)),
]
ALIAS = {'asyl': 'асыл', 'ine': 'үйне', 'мойныңызды': 'мойыныңызды', 'бұра': 'бұралмайсыз', 'алмайсыз': 'бұралмайсыз'}
EMPH = {'қозғалта': 'box', 'қараңыз': 'pop', 'оңғасолға': 'accent', 'еңкейткенде': 'accent', 'жауырын': 'box', 'ұйып': 'box',
        'бір': 'pop', 'курс': 'box', 'оң': 'accent', 'нәтижеге': 'box', 'asyl': 'box', 'ine': 'box', '20': 'pop', 'жылдық': 'box',
        'алты': 'box', 'үнемдеу': 'accent', 'нәтижелі': 'box', 'жеңілдіктер': 'box', 'нөмірге': 'accent'}
PUNCH = {'толығырақ', 'кешенді'}
INSERTS = {}
VO = {'IMG_2969': [('мойныңызды', 'bg:green', 0.0, 0), ('asyl', 'lib2/B22', 0.0, 0), ('20', 'lib2/B29', 0.0, 0),
                   ('алты', 'lib2/B25', 0.0, 0), ('уақыт', 'lib2/B24', 0.0, 0), ('бастысы', 'lib2/B28', 0.0, 0), ('нәтижелі', 'lib2/B31', 0.0, 0)]}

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
T = INTRO; zoom_flip = False; allw = {}
# silent opening: the script's first lines were not recorded -> shown as animated text over the green background

for idx, (cid, mode, voice, script, win) in enumerate(CLIPS):
    words = words_for(cid, script, win)
    runs, cur = [], [words[0]]
    for p, w in zip(words, words[1:]):
        if w['start'] - p['end'] > GAP_CUT or junk_between(cid, p['end'], w['start']): runs.append(cur); cur = []
        cur.append(w)
    runs.append(cur)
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
                if on is None: on = ['lib2/B02', 0.0, 0]
                src, s0 = (on[0] if on[0].startswith('bg:') else on[0] + '.mp4'), on[1]; bl = on[2] if len(on) > 2 else 0
                if not src.startswith('bg:'): s0 = min(s0, max(0, clip_len(src) - (x1 - x0) - 0.05))
                vid = {'src': src, 'from': round(s0, 3), 'zoom': [1.1, 1.14] if bl else [1.0, 1.06], 'blur': bl}
                on[1] = s0 + (x1 - x0)
            else:
                z = 1.14 if zoom_flip else 1.0; zoom_flip = not zoom_flip
                vid = {'src': f'p21/{cid}.mp4', 'from': round(x0, 3), 'zoom': [z, z + 0.02]}
            spec['segs'].append({'at': round(T, 3), 'dur': round(x1 - x0, 3), 'voice': {'src': f'p21/{voice}.wav', 'from': round(x0, 3)},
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
for p, q in zip(spec['phrases'], spec['phrases'][1:]): p['end'] = q['start']
spec['phrases'][-1]['end'] = spec['phrases'][-1]['words'][-1]['end'] + 0.5

def at(i, prefix, n=1, exact=False):
    hit = [w['os'] for w in allw[i] if (norm(w['text']) == prefix if exact else norm(w['text']).startswith(prefix))]
    return round(hit[n - 1], 3)
def end_of(i): return round(allw[i][-1]['oe'], 3)

H, Z, E = 0, 1, 2
spec['titles'] = [
    dict(start=0.0, end=end_of(H), bold='МОЙЫН', italic='қозғалмай ма?', y=0.14),
    dict(start=at(E, 'осылай'), end=at(E, 'кешенді') - 0.05, bold='ТЕЗ', italic='айығу', y=0.14),
    dict(start=at(E, 'кешенді'), end=at(E, 'толығырақ') - 0.05, bold='ЖЕҢІЛДІКТЕР', italic='кешенді емге', icon=True, y=0.14),
    dict(start=at(E, 'толығырақ'), end=end_of(E), bold='+7 (700) 616-30-00', italic='', y=0.14),
]
spec['bodymaps'] = [dict(start=at(Z, 'мойныңызды') - 0.05, end=at(Z, 'қолыңыз') - 0.05, bold='БЕЛГІЛЕРІ', italic='', zones=[
    dict(zone='neck', at=at(Z, 'мойныңызды'), label='Мойын бұрылмайды'), dict(zone='head', at=at(Z, 'басыңызды'), label='Еңкейгенде ауырады'),
    dict(zone='shoulders', at=at(Z, 'иық', exact=True), label='Иық пен жауырын')])]
spec['lists'] = [
    dict(start=at(Z, 'қолыңыз') - 0.05, end=at(Z, 'осындай') - 0.05, bold='ТАҒЫ', italic='белгілер', icon='warn', items=[
        dict(text='Қол ұйиды', at=at(Z, 'ұйып')), dict(text='Бас жиі ауырады', at=at(Z, 'басыңыз', 2))]),
    dict(start=at(Z, 'asyl') - 0.05, end=end_of(Z) + 0.15, bold='Asyl Ine', italic='артықшылықтары', icon='num', items=[
        dict(text='20 жылдық тәжірибелі мамандар', at=at(Z, '20')), dict(text='6 кезеңді кешенді ем', at=at(Z, 'алты')),
        dict(text='Уақыт пен қаражат үнемі', at=at(Z, 'уақыт')), dict(text='Нәтижелі ем', at=at(Z, 'нәтижелі'))]),
]
spec['adv'] = [dict(start=at(Z, 'осындай') - 0.05, end=at(Z, 'asyl') - 0.05, num='', big='1', unit='курс', title='КЕШЕНДІ', italic='ем',
                    line='Осындай белгілермен келген пациенттерге оң нәтиже')]
spec['slams'] = [dict(start=at(H, 'қараңыз'), end=end_of(H) + 0.1, text='ҚАРАҢЫЗ!')]
starts = [t['start'] for t in spec['titles'][1:]] + [x['start'] for x in spec['lists']] + [x['start'] for x in spec['bodymaps']]
pops = [it['at'] for l in spec['lists'] for it in l['items']] + [z['at'] for z in spec['bodymaps'][0]['zones']]
hits = [x['start'] for x in spec['slams']] + [x['start'] for x in spec['adv']]
spec['sfx'] = [{'src': 'sfx/soft_whoosh.wav', 'at': round(max(0, s - 0.2), 3), 'volume': 0.5} for s in starts] + \
              [{'src': 'sfx/soft_pop.wav', 'at': round(p, 3), 'volume': 0.5} for p in pops] + \
              [{'src': 'sfx/soft_chime.wav', 'at': round(h, 3), 'volume': 0.5} for h in hits]
end_at = round(T + 0.3, 3)
spec['endCard'] = {'at': end_at, 'brand': 'Asyl Ine', 'tagline': 'ШЫҒЫС МЕДИЦИНАСЫ ОРТАЛЫҒЫ',
                   'line': 'Кешенді емге жеңілдік · +7 (700) 616-30-00', 'wish': 'Деніңіз сау болсын!', 'logo': True}
spec['duration'] = round(end_at + 3.0, 3)
iv = []
for ws in allw.values():
    for w in ws:
        a0, b0 = w['os'] - 0.08, w['oe'] + 0.12
        if iv and a0 - iv[-1][1] < 0.35: iv[-1][1] = max(iv[-1][1], b0)
        else: iv.append([a0, b0])
spec['music'] = {'src': 'p21/music_calm.wav', 'volume': 0.26, 'duckTo': 0.33, 'duck': [[round(a, 3), round(b, 3)] for a, b in iv]}
spec['v2'] = True
report(HERE / 'script_check.txt')   # script vs recording: cut repeats, words not said
import sys; sys.path.insert(0, str(HERE / '../../tools')); from add_under import add_under; add_under(spec, 'p21')   # stock footage behind animations
json.dump(spec, open(HERE / '../../src/edit/p21.json', 'w'), ensure_ascii=False, indent=1)
print(f"segs {len(spec['segs'])}, duration {spec['duration']:.1f}s, end card at {end_at}")
for g in spec['segs']:
    print('%6.2f %5.2f %-22s from %5.2f' % (g['at'], g['dur'], g['video']['src'], g['video']['from']))
for p in spec['phrases']: print('%6.2f' % p['start'], ' '.join(w['text'] for w in p['words']))
