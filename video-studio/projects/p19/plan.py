"""p19: «қатып қалған иық» (frozen shoulder) — complex treatment. Speaker IMG_2951 / IMG_2958, voice-over C1 / C2 (camera on the
floor = ЗКТ). New B-roll IMG_2900/2901/2902 (max 2 uses each), IMG_2552 (1 use left). Bamboo cups and bloodletting have no footage ->
CrossSection / StageAnim. The unrecorded opening lines of the script are shown as text over a silent animated intro.
Writes ../../src/edit/p19.json."""
import json, re, difflib, pathlib, subprocess
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent.parent / 'tools'))
from script_ops import last_take_opcodes, note, junk_between, clamp, report, drop_retakes, JUNK, spread

HERE = pathlib.Path(__file__).parent
PUB = HERE / '../../public'
GAP_CUT, PAD_IN, PAD_OUT = 0.45, 0.18, 0.25   # wider: never clip a word start/end (user 2026-11-30)
INTRO = 0.0
SKIP_OLD = {'C1': [(11.3, 21.0)], 'C2': [(9.9, 21.9), (33.45, 39.05)]}   # manual retake windows from the old (inaccurate) Whisper timings
SKIP = {'C1': [(11.3, 20.45)], 'C2': [(9.5, 21.3), (31.4, 38.5)]}   # 2026-11-30, checked on the re-transcribed words: keep the LAST take
# C1: «Туйна массажы» x3 (11.8, 15.8, 20.6); C2: «Нүктеден қан алу…» x3 (9.7, 17.1, 21.4), «Оны тек… маман» x3 (31.6, 35.9, 39.4)
CLIPS = [
    ('C0', 'voiceover', 'voice_C0',
     'Иығыңыз ауырып, қолыңыз көтерілмей жүр ме? Шаш тарау, киіну, жоғарыдағы затты алу қиындап кетті ме? '
     'Түнде иығыңыздың ауырғаны ұйқыңызды бұза ма? Мұның бір себебі иық буынының қабынуы, яғни «қатып қалған иық» болуы мүмкін.', (1.1, 99)),
    ('IMG_2951', 'onscreen', 'voice_IMG_2951',
     'Бұл кезде буын қапшығы қабынып, қалыңдай түседі. Соның салдарынан иық ауырып, қолдың қозғалысы шектеледі. '
     'Бізде, яғни «Asyl Ine» медициналық орталығында дәрігердің тексеруінен кейін кешенді ем таңдалады.', (0, 99)),
    ('C1', 'voiceover', 'voice_C1',
     'Ине терапиясы. Арнайы нүктелерге жіңішке инелер қойылады. Бұл ауырсынуды жеңілдетуге көмектесуі мүмкін. '
     'Ауырсыну азайғанда қолды қозғау да жеңілдейді. Туйна массажы. Маман иық пен оның айналасына жұмсақ әсер етеді. '
     'Массаж тартылған бұлшықеттерді босаңсытуға және қозғалысты біртіндеп арттыруға бағытталған. '
     'Физиотерапия. Аппараттың электр импульстері тері арқылы әсер етеді. Бұл ауырсынуды азайтуға көмектеседі.', (0.8, 99)),
    ('C2', 'voiceover', 'voice_C2',
     'Бамбук банка. Банка тері мен жұмсақ тіндерді вакуум арқылы тартады. Сол аймақта қан айналымы уақытша күшейіп, '
     'бұлшықеттің тартылуы бәсеңдейді. Нүктеден қан алу емі. Белгілі нүктелерден аз мөлшерде қан алынады. '
     'Қытай медицинасында бұл әдіс қан мен ци айналымын жақсартады деп есептеледі. '
     'Оны тек көрсетілім болса, маман стерильді құралдармен жасайды.', (0, 99)),
    ('IMG_2958', 'onscreen', 'voice_IMG_2958',
     'Ауырсынуға төзіп жүрмеңіз. Иығыңыздың қозғалысын қалпына келтіруге бағытталған емді кеңестен бастаңыз. '
     'Жазылу үшін төмендегі нөмірге байланысуларыңызға болады.', (0, 99)),
]
ALIAS = {'шаш': 'шаштар', 'тарау': 'ау', 'жоғарыдағы': 'жоғардағы', 'asyl': 'асылын', 'ine': 'емейтсіналық', 'туйна': 'түйна', 'нүктеден': 'нүктелерден', 'бәсеңдейді': 'бәсенгетеді'}
EMPH = {'буын': 'accent', 'қапшығы': 'box', 'қабынып': 'accent', 'шектеледі': 'box', 'asyl': 'box', 'ine': 'box', 'кешенді': 'box',
        'ине': 'box', 'жіңішке': 'accent', 'туйна': 'box', 'жұмсақ': 'accent', 'босаңсытуға': 'accent', 'физиотерапия': 'box',
        'импульстері': 'accent', 'бамбук': 'box', 'вакуум': 'accent', 'қан': 'accent', 'ци': 'box', 'стерильді': 'box',
        'төзіп': 'box', 'кеңестен': 'box', 'нөмірге': 'accent'}
PUNCH = {'соның', 'бізде', 'иығыңыздың', 'жазылу'}
# B-roll (max 2 uses each; IMG_2552 one use left). 'speaker' returns to the speaker.
INSERTS = {'IMG_2951': [('бізде', 'lib2/B01', 0.0, 0), ('дәрігердің', 'speaker', 0)],
           'IMG_2958': [('иығыңыздың', 'lib2/B12', 5.0, 0), ('жазылу', 'speaker', 0)]}
VO_C1 = [('ине', 'lib2/B27', 0.0, 0), ('ауырсыну', 'lib2/B11', 0.0, 0), ('туйна', 'lib2/B13', 0.0, 0),
      ('айналасына', 'lib2/B06', 0.0, 0), ('массаж', 'lib2/B14', 0.0, 0), ('физиотерапия', 'lib2/B25', 0.0, 0), ('тері', 'lib2/B24', 0.0, 0),
      ('азайтуға', 'lib2/B26', 0.0, 0)]
VO = {'C0': [('иығыңыз', 'bg:green', 0.0, 0), ('мұның', 'lib2/B20', 0.0, 0), ('яғни', 'bg:green', 0.0, 0)], 'C1': VO_C1,
      'C2': [('бамбук', 'lib2/B09', 0.0, 0), ('сол', 'bg:green', 0.0, 0), ('қытай', 'lib2/B10', 0.3, 0), ('оны', 'lib2/B32', 0.0, 0)]}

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
                vid = {'src': f'p19/{cid}.mp4', 'from': round(x0, 3), 'zoom': [z, z + 0.02]}
            spec['segs'].append({'at': round(T, 3), 'dur': round(x1 - x0, 3), 'voice': {'src': f'p19/{voice}.wav', 'from': round(x0, 3)},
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

I, A, V1, V2, B = 0, 1, 2, 3, 4
spec['bodymaps'] = [dict(start=0.0, end=at(I, 'шаш') - 0.05, bold='ИЫҚ', italic='ауыра ма?', zones=[
    dict(zone='shoulders', at=at(I, 'иығыңыз'), label='Қол көтерілмей ме?')]),
    dict(start=at(I, 'түнде') - 0.05, end=at(I, 'мұның') - 0.05, bold='ТҮНДЕ', italic='ауыра ма?', zones=[
    dict(zone='shoulders', at=at(I, 'иығыңыздың'), label='Ұйқы бұзыла ма?')])]
spec['slams'] = [dict(start=at(I, 'қатып'), end=end_of(I) + 0.2, text='ҚАТЫП ҚАЛҒАН ИЫҚ', sub='иық буынының қабынуы')]
spec['titles'] = [
    dict(start=at(I, 'мұның') - 0.05, end=at(I, 'қатып') - 0.05, bold='СЕБЕБІ', italic='не?', y=0.3),
    dict(start=at(A, 'соның'), end=at(A, 'бізде'), bold='ҚОЗҒАЛЫС', italic='шектеледі', y=0.14),
    dict(start=at(A, 'бізде'), end=end_of(A), bold='КЕШЕНДІ', italic='ем', y=0.14),
    dict(start=at(V1, 'ине', exact=True), end=at(V1, 'туйна'), bold='ИНЕ', italic='терапиясы', num='01', y=0.12),
    dict(start=at(V1, 'туйна'), end=at(V1, 'айналасына') - 0.05, bold='ТУЙНА', italic='массажы', num='02', y=0.12),
    dict(start=at(V1, 'физиотерапия'), end=at(V1, 'азайтуға') - 0.05, bold='ФИЗИО', italic='терапия', num='03', y=0.12),
    dict(start=at(V2, 'бамбук'), end=at(V2, 'сол', exact=True) - 0.05, bold='БАМБУК', italic='банка', num='04', y=0.12),
    dict(start=at(V2, 'нүктеден'), end=end_of(V2), bold='ҚАН АЛУ', italic='нүктеден', num='05', y=0.12),
    dict(start=at(B, 'ауырсынуға'), end=at(B, 'иығыңыздың'), bold='ТӨЗІП', italic='жүрмеңіз!', y=0.14),
    dict(start=at(B, 'жазылу'), end=end_of(B), bold='+7 (700) 616-30-00', italic='', y=0.14),
]
spec['xsections'] = [dict(start=at(V2, 'сол', exact=True), end=at(V2, 'нүктеден') - 0.05, placeAt=at(V2, 'сол', exact=True) + 0.3,
                          suctionAt=at(V2, 'сол', exact=True) + 0.8, relaxAt=at(V2, 'бұлшықеттің'), bold='БАМБУК', italic='банка')]
spec['stages'] = [dict(start=at(V2, 'нүктеден') - 0.05, end=at(V2, 'қытай') - 0.05, kind='points', bold='', italic='')]
spec['lists'] = [dict(start=at(I, 'шаш') - 0.05, end=at(I, 'түнде') - 0.05, bold='ҚИЫНДАЙ', italic='ма?', icon='warn', items=[
    dict(text='Шаш тарау', at=at(I, 'шаш')), dict(text='Киіну', at=at(I, 'киіну')), dict(text='Жоғарыдағы затты алу', at=at(I, 'жоғарыдағы'))]),
    dict(start=at(V1, 'массаж', exact=True) - 0.05, end=at(V1, 'физиотерапия') - 0.05, bold='МАССАЖ', italic='пайдасы', icon='num', items=[
    dict(text='Бұлшықетті босаңсытады', at=at(V1, 'босаңсытуға')), dict(text='Қозғалысты арттырады', at=at(V1, 'қозғалысты'))]),
    dict(start=at(V1, 'азайтуға') - 0.05, end=end_of(V1) + 0.05, bold='ФИЗИО', italic='пайдасы', icon='num', items=[
    dict(text='Ауырсынуды азайтады', at=at(V1, 'азайтуға'))])]
starts = [t['start'] for t in spec['titles']] + [x['start'] for x in spec['xsections']] + [x['start'] for x in spec['stages']]
pops = [it['at'] for l in spec['lists'] for it in l['items']] + [z['at'] for z in spec['bodymaps'][0]['zones']]
hits = [x['start'] for x in spec['slams']]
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
spec['music'] = {'src': 'p19/music_calm.wav', 'volume': 0.26, 'duckTo': 0.33, 'duck': [[round(a, 3), round(b, 3)] for a, b in iv]}
spec['v2'] = True
report(HERE / 'script_check.txt')   # script vs recording: cut repeats, words not said
import sys; sys.path.insert(0, str(HERE / '../../tools')); from add_under import add_under; add_under(spec, 'p19')   # stock footage behind animations
json.dump(spec, open(HERE / '../../src/edit/p19.json', 'w'), ensure_ascii=False, indent=1)
print(f"segs {len(spec['segs'])}, duration {spec['duration']:.1f}s, end card at {end_at}")
for g in spec['segs']:
    L = 999 if g['video']['src'].startswith('bg:') else clip_len(g['video']['src']); need = g['video']['from'] + g['dur']
    print('%6.2f %5.2f %-22s from %5.2f %s' % (g['at'], g['dur'], g['video']['src'], g['video']['from'], 'TOO SHORT (%.1f)' % L if need > L - 0.03 else ''))
for p in spec['phrases']: print('%6.2f' % p['start'], ' '.join(w['text'] for w in p['words']))
