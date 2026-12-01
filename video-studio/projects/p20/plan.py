"""p20: «грижа туралы жалған кеңестер» — myths vs facts. Speaker IMG_2960a/2960b/2962/2963, IMG_2961 black screen = ЗКТ.
No B-roll sent -> the voice-over runs on animations (spine disc, factor list, warning signs). Retakes and filler cut.
Writes ../../src/edit/p20.json."""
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
    ('IMG_2960a', 'onscreen', 'voice_IMG_2960a',
     'Мынаны жасасаң грижаң пайда болмайды. Ал мынаны жасасаң грижаңнан айырыласың. Осындай кеңестерге сене бермеңіз. '
     'Бұл медициналық тұрғыдан қате түсінік.', (0, 99)),
    ('IMG_2960b', 'onscreen', 'voice_IMG_2960b',
     'Ауыр зат көтермесең грижа пайда болмайды дейді. Алайда грижа тек ауыр зат көтеруден пайда болмайды. '
     'Оған әсер ететін бірнеше фактор бар.', (0, 99)),
    ('IMG_2961', 'voiceover', 'voice_IMG_2961',
     'Күн сайын пресс жасап, белді созсаң грижадан құтыласың дейді. Бірақ кез келген жаттығу барлығына бірдей пайдалы емес. '
     'Кейбір қозғалыстар ауырсынуды күшейтуі мүмкін. Омыртқааралық грижаның пайда болуына омыртқа дискілерінің тозуы, '
     'жас ерекшелігі, генетикалық бейімділік және де басқа да факторлар әсер етеді. Сондықтан әр адамның жағдайын жеке бағалау қажет. '
     'Егер беліңіз ұзақ уақыт ауырса, ауырсыну аяғыңызға дейін тараса, аяқтарыңыз ұйып немесе әлсіздік пайда болса, '
     'дәрігерге қаралуды кейінге қалдырмаңыз.', (3.0, 99)),
    ('IMG_2962', 'voiceover', 'voice_IMG_2962',
     'Біздің «Asyl Ine» медициналық орталығы омыртқа және буын ауруларына бағытталған кешенді емдеу әдістерін қолданады. '
     'Атап айтқанда физиотерапия, ине терапиясы, массаж және басқа да емдеу процедуралары бар. '
     'Емдеу бағдарламасы дәрігердің тексеруінен кейін жеке таңдалады.', (0, 99)),
    ('IMG_2963', 'onscreen', 'voice_IMG_2963',
     'Ең бастысы, интернеттегі жалған ақпараттарға сеніп, өз бетіңізше емделмеңіз. '
     'Толық ақпарат білу үшін астындағы нөмірге байланысуларыңызға болады.', (0, 99)),
]
ALIAS = {'asyl': 'асылыне', 'ine': 'медициналық', 'мынаны': 'мұнаны', 'жасасаң': 'жасасан', 'грижаң': 'ғрижан'}
EMPH = {'грижаң': 'box', 'сене': 'accent', 'қате': 'box', 'ауыр': 'accent', 'бірнеше': 'box', 'пресс': 'accent', 'бірдей': 'box',
        'күшейтуі': 'accent', 'тозуы': 'box', 'генетикалық': 'accent', 'жеке': 'box', 'аяғыңызға': 'accent', 'әлсіздік': 'box',
        'дәрігерге': 'box', 'asyl': 'box', 'ine': 'box', 'кешенді': 'box', 'физиотерапия': 'accent', 'массаж': 'accent',
        'жалған': 'box', 'емделмеңіз': 'accent'}
PUNCH = {'ал', 'осындай', 'бұл', 'алайда', 'оған', 'атап', 'емдеу', 'толық'}
INSERTS = {}
VO = {'IMG_2961': [('күн', 'bg:green', 0.0, 0), ('тозуы', 'lib2/B19', 0.0, 0), ('генетикалық', 'lib2/B20', 0.0, 0),
                   ('сондықтан', 'lib2/B32', 0.0, 0), ('егер', 'bg:green', 0.0, 0)],
      'IMG_2962': [('біздің', 'lib2/B01', 0.0, 0), ('омыртқа', 'lib2/B02', 0.0, 0), ('кешенді', 'lib2/B31', 0.0, 0),
                   ('физиотерапия', 'lib2/B25', 0.0, 0), ('ине', 'lib2/B07', 5.0, 0), ('массаж', 'lib2/B18', 0.0, 0),
                   ('бағдарламасы', 'lib2/B03', 0.0, 0)]}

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
                vid = {'src': f'p20/{cid}.mp4', 'from': round(x0, 3), 'zoom': [z, z + 0.02]}
            spec['segs'].append({'at': round(T, 3), 'dur': round(x1 - x0, 3), 'voice': {'src': f'p20/{voice}.wav', 'from': round(x0, 3)},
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

M1, M2, Z, C, E = 0, 1, 2, 3, 4
spec['titles'] = [
    dict(start=0.0, end=at(M1, 'осындай') - 0.05, bold='ГРИЖА', italic='туралы кеңестер', y=0.14),
    dict(start=at(M1, 'осындай'), end=at(M1, 'бұл', exact=True) - 0.05, bold='СЕНЕ', italic='бермеңіз!', y=0.14),
    dict(start=at(M2, 'ауыр'), end=at(M2, 'алайда') - 0.05, bold='МИФ №1', italic='ауыр зат', y=0.14),
    dict(start=at(M2, 'алайда'), end=end_of(M2), bold='ШЫН МӘНІНДЕ', italic='бірнеше фактор', y=0.14),
    dict(start=at(Z, 'күн'), end=at(Z, 'бірақ') - 0.05, bold='МИФ №2', italic='пресс пен созу', y=0.3),
    dict(start=at(Z, 'сондықтан'), end=at(Z, 'егер') - 0.05, bold='ЖЕКЕ', italic='бағалау қажет', y=0.14),
    dict(start=at(C, 'біздің'), end=at(C, 'атап') - 0.05, bold='КЕШЕНДІ', italic='ем', y=0.14),
    dict(start=at(C, 'бағдарламасы') - 0.1, end=end_of(C), bold='ЖЕКЕ', italic='бағдарлама', y=0.14),
    dict(start=at(E, 'толық'), end=end_of(E), bold='+7 (700) 616-30-00', italic='', y=0.14),
]
spec['slams'] = [dict(start=at(M1, 'бұл', exact=True), end=end_of(M1) + 0.1, text='ҚАТЕ ТҮСІНІК', sub='медициналық тұрғыдан'),
                 dict(start=at(Z, 'бірақ'), end=at(Z, 'омыртқааралық') - 0.05, text='БАРЛЫҒЫНА ЕМЕС', sub='әр жаттығу пайдалы емес'),
                 dict(start=at(E, 'ең', exact=True), end=at(E, 'толық') - 0.05, text='ӨЗ БЕТІҢІЗШЕ', sub='емделмеңіз!')]
spec['adv'] = []
spec['spines'] = [dict(start=at(Z, 'омыртқааралық') - 0.05, end=at(Z, 'дискілерінің') + 0.3, bold='ОМЫРТҚААРАЛЫҚ', italic='грижа',
                       painAt=at(Z, 'омыртқааралық') + 0.2, herniaAt=at(Z, 'грижаның'))]
spec['lists'] = [
    dict(start=at(Z, 'дискілерінің') + 0.3, end=at(Z, 'сондықтан') - 0.05, bold='СЕБЕПТЕРІ', italic='', icon='num', items=[
        dict(text='Дискілердің тозуы', at=at(Z, 'тозуы')), dict(text='Жас ерекшелігі', at=at(Z, 'жас', exact=True)),
        dict(text='Генетикалық бейімділік', at=at(Z, 'генетикалық')), dict(text='Басқа факторлар', at=at(Z, 'факторлар'))]),
    dict(start=at(Z, 'егер') - 0.05, end=end_of(Z) + 0.15, bold='ДӘРІГЕРГЕ', italic='қаралыңыз', icon='warn', items=[
        dict(text='Бел ұзақ ауырса', at=at(Z, 'беліңіз')), dict(text='Ауырсыну аяққа тараса', at=at(Z, 'ауырсыну', 1, exact=True)),
        dict(text='Аяқ ұйыса', at=at(Z, 'аяқтарыңыз')), dict(text='Әлсіздік пайда болса', at=at(Z, 'әлсіздік'))]),
    dict(start=at(C, 'атап') - 0.05, end=at(C, 'бағдарламасы') - 0.1, bold='ЕМ', italic='түрлері', icon='num', items=[
        dict(text='Физиотерапия', at=at(C, 'физиотерапия')), dict(text='Ине терапиясы', at=at(C, 'ине', exact=True)),
        dict(text='Массаж', at=at(C, 'массаж')), dict(text='Басқа процедуралар', at=at(C, 'басқа'))]),
]
starts = [t['start'] for t in spec['titles']] + [x['start'] for x in spec['lists']] + [x['start'] for x in spec['spines']]
pops = [it['at'] for l in spec['lists'] for it in l['items']]
hits = [x['start'] for x in spec['slams']] + [x['start'] for x in spec['adv']] + [spec['spines'][0]['herniaAt']]
spec['sfx'] = [{'src': 'sfx/soft_whoosh.wav', 'at': round(max(0, s - 0.2), 3), 'volume': 0.5} for s in starts] + \
              [{'src': 'sfx/soft_pop.wav', 'at': round(p, 3), 'volume': 0.5} for p in pops] + \
              [{'src': 'sfx/soft_chime.wav', 'at': round(h, 3), 'volume': 0.5} for h in hits]
end_at = round(T + 0.3, 3)
spec['endCard'] = {'at': end_at, 'brand': 'Asyl Ine', 'tagline': 'ШЫҒЫС МЕДИЦИНАСЫ ОРТАЛЫҒЫ',
                   'line': 'Жазылу үшін: +7 (700) 616-30-00', 'wish': 'Деніңіз сау болсын!', 'logo': True}
spec['duration'] = round(end_at + 3.0, 3)
iv = []
for ws in allw.values():
    for w in ws:
        a0, b0 = w['os'] - 0.08, w['oe'] + 0.12
        if iv and a0 - iv[-1][1] < 0.35: iv[-1][1] = max(iv[-1][1], b0)
        else: iv.append([a0, b0])
spec['music'] = {'src': 'p20/music_calm.wav', 'volume': 0.26, 'duckTo': 0.33, 'duck': [[round(a, 3), round(b, 3)] for a, b in iv]}
spec['v2'] = True
report(HERE / 'script_check.txt')   # script vs recording: cut repeats, words not said
import sys; sys.path.insert(0, str(HERE / '../../tools')); from add_under import add_under; add_under(spec, 'p20')   # stock footage behind animations
json.dump(spec, open(HERE / '../../src/edit/p20.json', 'w'), ensure_ascii=False, indent=1)
print(f"segs {len(spec['segs'])}, duration {spec['duration']:.1f}s, end card at {end_at}")
for g in spec['segs']:
    print('%6.2f %5.2f %-22s from %5.2f' % (g['at'], g['dur'], g['video']['src'], g['video']['from']))
for p in spec['phrases']: print('%6.2f' % p['start'], ' '.join(w['text'] for w in p['words']))
