"""Minimalist Asyl Ine edit from a short project config (user 2026-12-01: every video like p19m).
projects/pNN/min.py calls build(...) and gets src/edit/pNNm.json directly:
- words aligned to the script, repeats / false starts / retakes cut (keep the LAST take) -> projects/pNN/script_check.txt;
- 'onscreen' clips: the speaker (colour-graded), B-roll only on explicit INSERTS or (auto) on middle sentences with a topic;
- 'voiceover' clips (ЗКТ): B-roll all the way, a new shot per sentence / ~3 s, chosen by the words said (TOPICS / RULES);
- subtitles only, soft crossfades, static frames, silence trimmed, denoised voice, calm music, white end card.
Never the same shot twice in one video while an unused one of the topic is left."""
import json, re, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from script_ops import last_take_opcodes, note, junk_between, clamp, report, drop_retakes, spread, JUNK, MISSING, EXTRA
import minimal as MIN

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / 'public'
GAP_CUT, PAD_IN, PAD_OUT = 1.0, 0.18, 0.25   # user 2026-12-02: a 0.5–0.7 s pause between sentences stays; only a big one is cut
norm = lambda w: re.sub(r'[^\wәғқңөұүһі]', '', w.lower())

# ---- B-roll library (checked by eye; see public/lib2/index.txt). lib2/N = the clinic's own footage, stock/m = Mixkit. ----
# No full-screen face close-ups, no African people in stock (user 2026-12-01).
TOPICS = {
    'needle': ['lib2/N13', 'lib2/N26', 'lib2/N42', 'lib2/N30', 'lib2/N44', 'lib2/N15', 'lib2/N43', 'lib2/N12'],
    'kneeneedle': ['lib2/N07', 'lib2/N72', 'lib2/N11', 'lib2/N70', 'lib2/N10', 'lib2/N05', 'lib2/N01', 'lib2/N61', 'lib2/N62'],
    'shoulderneedle': ['lib2/N34', 'lib2/N73', 'lib2/N35', 'lib2/N75', 'lib2/N76', 'lib2/N42', 'lib2/N26'],
    'footneedle': ['lib2/N47', 'lib2/N05'],
    'cupping': ['lib2/N69', 'lib2/N79', 'lib2/N45', 'lib2/N80', 'lib2/N46'],
    'bloodlet': ['lib2/N76', 'lib2/N34', 'lib2/N78', 'lib2/N07', 'lib2/N46'],                         # cup marks + needles (no bloodletting footage)
    'physio': ['lib2/N06', 'lib2/N66', 'lib2/N14', 'lib2/N10', 'lib2/N31', 'lib2/N44'],
    'massage': ['lib2/N81', 'lib2/N20', 'lib2/N21', 'lib2/N22', 'lib2/N29', 'lib2/N27', 'lib2/N28', 'lib2/N24', 'lib2/N25', 'lib2/N41'],
    'kneemassage': ['lib2/N41', 'lib2/N24', 'lib2/N25'],
    'herbs': ['lib2/N19', 'lib2/N16', 'lib2/N17', 'lib2/N18'],
    'painpills': ['stock/m48203', 'stock/m16075', 'stock/m35881', 'stock/m5697', 'stock/m16420'],
    'doctor': ['lib2/N04', 'lib2/N40', 'lib2/N50', 'lib2/N02', 'lib2/N67', 'lib2/N33'],
    'reception': ['lib2/N53', 'lib2/N56', 'lib2/N50', 'lib2/N54', 'lib2/N67', 'lib2/N49', 'lib2/N04'],
    'bp': ['lib2/N67', 'lib2/N50'],
    'kneemodel': ['lib2/N08'],
    'spine': ['lib2/N23', 'stock/m12926', 'stock/m47605', 'stock/m33027'],
    'clinic': ['lib2/N37', 'lib2/N49', 'lib2/N36', 'lib2/N38', 'lib2/N32', 'lib2/N02'],
    'treat': ['lib2/N31', 'lib2/N43', 'lib2/N22', 'lib2/N06', 'lib2/N33'],
    'shoulder': ['stock/m33744', 'stock/m33024', 'stock/m12926', 'stock/m14643'],
    'neck': ['stock/m33025', 'stock/m33024', 'stock/m5065', 'stock/m33744', 'stock/m14643'],
    'back': ['stock/m47605', 'stock/m47606', 'stock/m47607', 'stock/m49010', 'stock/m33027', 'stock/m12866'],
    'sitting': ['stock/m49479', 'stock/m12866', 'stock/m9117'],
    'lifting': ['stock/m12866', 'stock/m47606'],
    'standing': ['stock/m14615', 'stock/m33027'],
    'face': ['stock/m4573', 'stock/m33453'],
    'smile': ['stock/m33453', 'stock/m21495'],
    'hair': ['stock/m33257'], 'sleep': ['stock/m51399'],
    'phone': ['stock/m43270', 'stock/m4915', 'stock/m1711'], 'computer': ['stock/m49479', 'stock/m9117', 'stock/m4801'],
    'exercise': ['stock/m42898', 'stock/m5356', 'stock/m780'], 'press': ['stock/m42898', 'stock/m23919'],
    'running': ['stock/m32799', 'stock/m7587'], 'jumping': ['stock/m725', 'stock/m23919'],
    'swimming': ['stock/m3168', 'stock/m33192'], 'walking': ['stock/m40656', 'stock/m23410', 'stock/m32616'],
    'stairs': ['stock/m28823', 'stock/m22223', 'stock/m14615'],
    'knee': ['stock/c_knee1', 'lib2/N08', 'stock/m48618'],
    'neckspine': ['lib2/N23', 'stock/m33024', 'stock/m5065'],
    'leg': ['stock/m48618', 'stock/m48791', 'stock/m48563'],
    'fever': ['stock/m12856', 'stock/m47574'],
    'specialist': ['lib2/N04', 'lib2/N10', 'lib2/N40', 'lib2/N11', 'lib2/N50', 'lib2/N35', 'lib2/N13', 'lib2/N67', 'lib2/N72', 'lib2/N02', 'lib2/N33', 'lib2/N22'],
    'pulse': ['lib2/N50', 'lib2/N67', 'lib2/N04', 'lib2/N40'],
    'stroke': ['lib2/N63', 'lib2/N52', 'lib2/N70'],
    'walk': ['stock/m32616', 'stock/m23410', 'stock/m40656'],
    'headache': ['stock/m48991', 'stock/m9012', 'stock/m11634', 'stock/m48029', 'stock/m27832', 'stock/m49225', 'stock/m6162', 'stock/m4573'],
}
SHAKY = {'lib2/N39', 'lib2/N03', 'lib2/N68', 'lib2/N71'}   # seated patients (user: no «отырған пациент» shots)
RULES = [  # first stem found at a word start wins: named treatment > doctor > medicine > activity > body part
    ('тамыр', 'pulse'), ('инсульт', 'stroke'), ('нүктелі массаж', 'massage'), ('қан қысым', 'bp'), ('шығыс медицина', 'clinic'), ('консультация', 'doctor'), ('шағым', 'doctor'),
    ('алғаш', 'reception'), ('алғашқы қабылдау', 'reception'), ('қабылдаймыз', 'reception'), ('мигрень', 'headache'), ('бас ауру', 'headache'), ('басыңыз', 'headache'),
    ('туйна', 'massage'), ('массаж', 'massage'), ('ине', 'needle'), ('инелер', 'needle'), ('тоқ', 'needle'),
    ('бамбук', 'cupping'), ('банк', 'cupping'), ('вакуум', 'cupping'), ('қан ал', 'bloodlet'), ('нүктеден', 'bloodlet'), ('нүктеге', 'bloodlet'), ('нүктелерге', 'needle'),
    ('физио', 'physio'), ('аппарат', 'physio'), ('импульс', 'physio'), ('электр', 'physio'),
    ('дәрігер', 'doctor'), ('басатын', 'painpills'), ('дәрі ішіп', 'painpills'), ('шөп', 'herbs'), ('препарат', 'herbs'), ('дәрі ', 'herbs'), ('дәрілер', 'herbs'),
    ('май немесе витамин', 'kneemodel'), ('шеміршек', 'kneemodel'),
    ('дәрігер', 'doctor'), ('тексер', 'doctor'), ('маман', 'doctor'), ('диагноз', 'doctor'), ('кеңестен', 'doctor'), ('кеңесін', 'doctor'), ('қарал', 'doctor'),
    ('бөліп', 'clinic'), ('төле', 'clinic'), ('пайызсыз', 'clinic'), ('бағасы', 'clinic'), ('бағамен', 'clinic'), ('бағалар', 'clinic'), ('кабинет', 'clinic'), ('мекенжай', 'clinic'),
    ('кешенді', 'treat'), ('комплекс', 'treat'), ('нәтиже', 'treat'), ('емде', 'treat'),
    ('температура', 'fever'), ('қышыма', 'fever'), ('тері ауру', 'fever'),
    ('телефон', 'phone'), ('компьютер', 'computer'), ('пресс', 'press'), ('резеңке', 'exercise'), ('жаттығу', 'exercise'),
    ('жүгір', 'running'), ('секір', 'jumping'), ('жүзу', 'swimming'), ('турник', 'exercise'), ('жаяу', 'walking'),
    ('ауыр зат', 'lifting'), ('ауыр жұмыс', 'lifting'), ('көтермеу', 'lifting'), ('отыр', 'sitting'), ('қозғалыссыз', 'sitting'),
    ('ұзақ тұру', 'standing'), ('дене қалп', 'sitting'),
    ('басыңыз жиі', 'headache'), ('шаш', 'hair'), ('түнде', 'sleep'), ('ұйқы', 'sleep'),
    ('күлімсір', 'smile'), ('көзді', 'face'), ('көзіңіз', 'face'), ('бет ', 'face'), ('беттің', 'face'), ('бетіңіз', 'face'), ('бет жүйке', 'face'),
    ('баспалдақ', 'stairs'), ('тізе', 'knee'), ('ұю', 'leg'), ('ұйи', 'leg'), ('ұйы', 'leg'), ('жансыз', 'leg'), ('шаншу', 'leg'),
    ('аяқ', 'leg'), ('иық', 'shoulder'), ('жауырын', 'shoulder'), ('қолыңыз', 'shoulder'), ('қолды', 'shoulder'), ('қолдың', 'shoulder'), ('қолға', 'shoulder'),
    ('мойын', 'neck'), ('мойн', 'neck'), ('бел ', 'back'), ('белі', 'back'), ('беліңіз', 'back'), ('белд', 'back'), ('белге', 'back'), ('белден', 'back'), ('арқа', 'back'), ('бұлшықет', 'back'),
    ('грыжа', 'spine'), ('грижа', 'spine'), ('жарық', 'spine'), ('омыртқа', 'spine'), ('диск', 'spine'), ('протрузия', 'spine'),
    ('asyl', 'clinic'), ('орталы', 'clinic')]

_len = {}
import functools, numpy as np, scipy.io.wavfile as wf
@functools.lru_cache(None)
def _db(src):
    sr, x = wf.read(PUB / src); x = x.astype(np.float32).reshape(len(x), -1).mean(1); n = int(0.01 * sr)
    return 20 * np.log10(np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) / 32768 + 1e-9)
def media_len(P, cid, mode):
    """Shortest of the clip's voice and (for a speaker shot) its video."""
    n = [float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of',
         'csv=p=0', str(PUB / f'{P}/voice_{cid}.wav')], capture_output=True, text=True).stdout)]
    if mode == 'onscreen': n += [clip_len(f'{P}/{cid}'), clip_len(f'{P}/{cid}_cc') if (PUB / f'{P}/{cid}_cc.mp4').exists() else 99]
    return min(n)
def quiet(src, lo, hi):
    """The quietest 10 ms frame between lo and hi (seconds)."""
    d = _db(src.replace('.wav', '_nr.wav') if (PUB / src.replace('.wav', '_nr.wav')).exists() else src)
    i0, i1 = max(0, int(lo / 0.01)), min(len(d), int(hi / 0.01) + 1)
    if i1 <= i0: return max(0.0, (lo + hi) / 2)
    return (i0 + int(np.argmin(d[i0:i1]))) * 0.01 + 0.005
def clip_len(name):
    if name not in _len:
        _len[name] = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                           str(PUB / f'{name}.mp4')], capture_output=True, text=True).stdout)
    return _len[name]

def topic_of(text, swap):
    """The topic of the FIRST keyword said in the piece («ине терапиясы, массаж» -> needle); rule order breaks ties."""
    said = ' ' + re.sub(r'[^\wәғқңөұүһі ]', ' ', text.lower()) + ' '
    hits = [(said.find(' ' + stem), k, tp) for k, (stem, tp) in enumerate(RULES) if ' ' + stem in said]
    if not hits: return None
    clinic = [h for h in hits if any(c.startswith('lib2/') for c in TOPICS.get(h[2], [])[:1])]
    t = min(clinic or hits)[2]
    return swap.get(t, t)

class Picker:
    """Shots of a topic in turn; an unused shot first, then the one used least; a long clip continues where it stopped."""
    def __init__(self): self.used, self.cursor = {}, {}
    def take(self, topic, need, avoid=()):
        cands = [c for c in TOPICS.get(topic, []) if c not in SHAKY and (PUB / f'{c}.mp4').exists()]
        order = TOPICS.get(topic, [])
        cands.sort(key=lambda c: (c in avoid, self.used.get(c, 0), order.index(c)))
        for c in cands:
            f0 = self.cursor.get(c, 0.0)
            if clip_len(c) - f0 < need + 0.4: f0 = 0.0
            if clip_len(c) - f0 >= need + 0.4:
                self.used[c] = self.used.get(c, 0) + 1; self.cursor[c] = f0 + need
                return c, f0
        if cands:
            c = max(cands, key=clip_len); self.used[c] = self.used.get(c, 0) + 1; self.cursor[c] = need
            return c, 0.0
        return None, 0.0

def words_for(P, cid, script, win, SKIP, ALIAS):
    hw = [w for s in json.load(open(ROOT / f'projects/{P}/audio/w16_{cid}.json'))['segments'] for w in s['words']]
    hw = [w for w in hw if win[0] <= w['start'] < win[1] and not any(a <= w['start'] < b for a, b in SKIP.get(cid, []))]
    sw = re.split(r'[ \t\n]+', script.replace('—', ' ').replace('–', ' ').strip())   # a no-break space keeps two words as one («тарай\u00a0ма?»)
    hw = drop_retakes(cid, hw, [norm(ALIAS.get(norm(w), w)) for w in sw], norm)
    a = [norm(w['word']) for w in hw]; b = [norm(ALIAS.get(norm(w), w)) for w in sw]
    out = []
    for op, i1, i2, j1, j2 in last_take_opcodes(a, b):
        if op != 'delete': note(cid, op, hw, sw, i1, i2, j1, j2)
        if op == 'delete':
            if out and '-' in out[-1]['text']: out[-1]['end'] = max(out[-1]['end'], hw[i2 - 1]['end'])
            else: note(cid, op, hw, sw, i1, i2, j1, j2)
            continue
        if op == 'equal':
            out += [{'text': sw[j1 + k], 'start': hw[i1 + k]['start'], 'end': hw[i1 + k]['end']} for k in range(j2 - j1)]; continue
        if i2 - i1 > j2 - j1:   # more heard than written: split words («Баспалдақ пен») or a stumble + the clean take («Артрот кі… Артроз»)
            import difflib
            sim = lambda x, y: difflib.SequenceMatcher(None, x, y).ratio()
            while i2 - i1 > j2 - j1 and max(sim(a[i2 - 1], y) for y in b[j1:j2]) < 0.3: i2 -= 1   # garbage tail is not a take
            same = difflib.SequenceMatcher(None, ''.join(a[i1:i2]), ''.join(b[j1:j2])).ratio() >= 0.75
            k = i2 - (j2 - j1)
            repeat = i2 - i1 > j2 - j1 and max(sim(a[i], a[k]) for i in range(i1, k)) >= 0.5   # «Артрот кі… Артроз», «Бек… бет»
            if not same and repeat:
                JUNK.setdefault(cid, []).append((hw[i1]['start'], hw[k - 1]['end'], 'STUMBLE: ' + ' '.join(w['word'].strip() for w in hw[i1:k])))
                out += spread(hw[k:i2], sw[j1:j2]); continue
        if i2 > i1: out += spread(hw[i1:i2], sw[j1:j2]); continue
        # script words never said: not shown (the subtitle follows the recording)
    out.sort(key=lambda w: w['start'])
    for w, nx in zip(out, out[1:]): w['end'] = min(w['end'], nx['start'])
    return out

def chunk(words):
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if w['text'].startswith('«') and not w['text'].endswith('»'): continue
        if re.search(r'[.,!?:;»]$', w['text']) or len(cur) >= 3 or sum(len(x['text']) for x in cur) >= 22:
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    merged = []
    for g in groups:
        if merged and len(g) == 1 and len(merged[-1]) <= 3 and not re.search(r'[.!?]$', merged[-1][-1]['text']) \
                and sum(len(x['text']) for x in merged[-1] + g) <= 30:
            merged[-1] = merged[-1] + g
        else: merged.append(g)
    return merged

def sentences(run):
    out, cur = [], []
    for w in run:
        cur.append(w)
        if re.search(r'[.!?;:]$', w['text'].rstrip('»')): out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def build(P, CLIPS, SKIP=None, ALIAS=None, INSERTS=None, PIN=None, SWAP=None, DEFAULT='doctor', AUTO_ONSCREEN=True,
          PHONE_LINE='Жазылу үшін: +7 (700) 616-30-00', REPLACE=None, END_CARD=True):
    """CLIPS: [(cid, 'onscreen'|'voiceover', script, (from, to))]. INSERTS[cid] = [(word, 'lib2/N..'|'speaker')] for onscreen.
    PIN[cid] = [(word, clip)] forces a shot from that word on (voiceover). SWAP = topic -> topic for this video.
    REPLACE = {'spoken word': 'subtitle text'} (e.g. the old phone number -> the new one)."""
    SKIP, ALIAS, INSERTS, PIN, SWAP, REPLACE = SKIP or {}, ALIAS or {}, INSERTS or {}, PIN or {}, SWAP or {}, REPLACE or {}
    JUNK.clear(); MISSING.clear(); EXTRA.clear()
    spec = {'fps': 30, 'segs': [], 'phrases': [], 'titles': [], 'sfx': []}
    pick = Picker(); T = 0.0; allw = []; last_clip = [None]; carry = [None]; note_kept = []

    def broll(topic, need):
        c, f0 = pick.take(topic or DEFAULT, need, avoid=(last_clip[0],))
        if c is None: c, f0 = pick.take(DEFAULT, need, avoid=(last_clip[0],))
        last_clip[0] = c
        return {'src': f'{c}.mp4', 'from': round(f0, 3), 'zoom': [1.0, 1.0], 'blur': 0}, c

    for c in CLIPS:
        cid, mode, script, win = (c[0], c[1], c[3], c[4]) if len(c) == 5 else c
        words = words_for(P, cid, script, win, SKIP, ALIAS)
        if not words: continue
        # a short «junk» glued to a word with no pause around it is a word Whisper split («бұл|шықеттерінің», «Баспалдақ|пен»):
        # cutting it would clip the word -> keep the sound
        d = _db(f'{P}/voice_{cid}_nr.wav' if (PUB / f'{P}/voice_{cid}_nr.wav').exists() else f'{P}/voice_{cid}.wav')
        gap_q = lambda t: d[max(0, int((t - 0.12) / 0.01)):int((t + 0.12) / 0.01) + 1].min() if len(d) else -99
        keep = []
        for ja, jb, jt in JUNK.get(cid, []):
            if jb - ja < 0.6 and not jt.startswith('RETAKE') and (gap_q(ja) > -40 or gap_q(jb) > -40):
                note_kept.append(f'{cid} KEPT (no pause, part of a word) {ja:.2f}-{jb:.2f} {jt}'); continue
            keep.append((ja, jb, jt))
        JUNK[cid] = keep
        runs, cur = [], [words[0]]
        for p, w in zip(words, words[1:]):
            if w['start'] - p['end'] > GAP_CUT or junk_between(cid, p['end'], w['start']): runs.append(cur); cur = []
            cur.append(w)
        runs.append(cur)
        sents_all = sentences(words)   # by punctuation over the whole clip (a pause inside a sentence is not a new one)
        trig = {norm(k): v for k, v in INSERTS.get(cid, [])}
        pins = {norm(k): v for k, v in PIN.get(cid, [])}
        on = None
        for run in runs:
            a0, e = max(win[0], run[0]['start'] - PAD_IN), min(run[-1]['end'] + PAD_OUT, win[1] if win[1] < 99 else 1e9)
            a0, e = clamp(cid, a0, e, run[0]['start'], run[-1]['end'])
            # a cut lands on the quietest 10 ms near it, never inside a sound (user: «дауысы кесілмесін»)
            a0 = quiet(f'{P}/voice_{cid}.wav', a0 - 0.12, min(a0 + 0.12, run[0]['start'] - 0.02))
            e = quiet(f'{P}/voice_{cid}.wav', max(e - 0.12, run[-1]['end'] + 0.02), e + 0.12)
            e = min(e, media_len(P, cid, mode) - 0.04)   # never past the end of the clip (else its last frame freezes)
            # pieces: per sentence; voiceover sentences longer than ~3.4 s split at a comma / word
            pieces = []
            for s in sentences(run):
                st = max(a0, s[0]['start'] - 0.04) if pieces else a0
                if mode == 'voiceover':
                    cur_s = [s[0]]
                    for w in s[1:]:
                        if w['start'] - cur_s[0]['start'] > 3.4 or (re.search(r'[,]$', cur_s[-1]['text']) and w['start'] - cur_s[0]['start'] > 1.8):
                            pieces.append(cur_s); cur_s = []
                        cur_s.append(w)
                    pieces.append(cur_s)
                else:   # onscreen: a sentence is one piece, cut again at an INSERTS word (the shot changes on that word)
                    cur_s = [s[0]]
                    for w in s[1:]:
                        if norm(w['text']) in trig and cur_s: pieces.append(cur_s); cur_s = []
                        cur_s.append(w)
                    pieces.append(cur_s)
            for k in range(len(pieces) - 1, 0, -1):   # no shot shorter than ~1.2 s: a short tail joins the piece before
                if pieces[k][-1]['end'] - pieces[k][0]['start'] < 1.0: pieces[k - 1] += pieces.pop(k)
            vsrc = f'{P}/voice_{cid}.wav'
            # piece edges: a pause between two pieces is cut out (each side ends / starts on the quietest frame)
            spans = []
            for k, p in enumerate(pieces):
                st = a0 if k == 0 else None; en = e if k == len(pieces) - 1 else None
                if k and p[0]['start'] - pieces[k - 1][-1]['end'] > 1.0:   # a big pause: ~0.5 s of it stays
                    st = quiet(vsrc, p[0]['start'] - 0.32, p[0]['start'] - 0.18)
                elif k: st = max(a0, p[0]['start'] - 0.04)
                spans.append([st, en])
            for k in range(len(pieces) - 1):
                nxt0 = pieces[k + 1][0]['start']; end_w = pieces[k][-1]['end']
                spans[k][1] = quiet(vsrc, end_w + 0.2, min(end_w + 0.35, nxt0 - 0.4)) if nxt0 - end_w > 1.0 else spans[k + 1][0]
            def use(c, d):   # continue a chosen shot where it stopped (a shot shorter than the piece -> a topic shot instead)
                if clip_len(c) < d + 0.3:
                    return broll(DEFAULT, d)[0]
                f0 = pick.cursor.get(c, 0.0)
                if clip_len(c) - f0 < d + 0.4: f0 = 0.0
                pick.cursor[c] = f0 + d; pick.used[c] = pick.used.get(c, 0) + 1; last_clip[0] = c
                return {'src': f'{c}.mp4', 'from': round(f0, 3), 'zoom': [1.0, 1.0], 'blur': 0}
            piece_at = []
            for k, p in enumerate(pieces):
                x0, x1 = spans[k]; piece_at.append(T)
                if x1 - x0 < 0.05: continue
                text = ' '.join(w['text'] for w in p)
                hit = next((v for w in p for kk, v in trig.items() if norm(w['text']) == kk), None)
                pin = next((v for w in p for kk, v in pins.items() if norm(w['text']) == kk), None)
                kind = 'speaker'
                if mode == 'onscreen':
                    if hit: on = hit
                    sent_i = next((i for i, s in enumerate(sents_all) if any(w is p[0] for w in s)), -1)
                    auto = AUTO_ONSCREEN and not trig and 0 < sent_i < len(sents_all) - 1 and topic_of(text, SWAP) and x1 - x0 >= 1.2
                    if on and on != 'speaker': kind = 'fixed'
                    elif auto: kind = 'topic'
                else: kind = 'fixed' if pin else 'topic'
                if kind == 'speaker':
                    parts = [(x0, x1, None)]
                else:   # a B-roll piece over ~4.2 s gets a second shot from the middle word on
                    mid = [w for w in p if x0 + 1.6 < w['start'] - 0.04 < x1 - 1.6]
                    if x1 - x0 > 4.2 and mid and kind == 'topic':
                        m = min(mid, key=lambda w: abs(w['start'] - (x0 + x1) / 2))['start'] - 0.04
                        parts = [(x0, m, [w for w in p if w['start'] < m]), (m, x1, [w for w in p if w['start'] >= m])]
                    else: parts = [(x0, x1, p)]
                    if kind == 'topic':   # the topic's shots are short (bamboo cups 2.5-3 s): one more cut, never slow motion
                        tp0 = topic_of(text, SWAP) or DEFAULT
                        longest = max([clip_len(c) for c in TOPICS.get(tp0, []) if (PUB / f'{c}.mp4').exists()] or [99])
                        out = []
                        for y0, y1, pw in parts:
                            mid = [w for w in pw[1:] if y0 + 1.0 < w['start'] - 0.04 < y1 - 1.0]
                            if y1 - y0 > longest - 0.4 and mid:
                                m = min(mid, key=lambda w: abs(w['start'] - (y0 + y1) / 2))['start'] - 0.04
                                out += [(y0, m, [w for w in pw if w['start'] < m]), (m, y1, [w for w in pw if w['start'] >= m])]
                            else: out.append((y0, y1, pw))
                        parts = out
                for y0, y1, pw in parts:
                    if kind == 'speaker':
                        vid = {'src': f'{P}/{cid}.mp4', 'from': round(y0, 3), 'zoom': [1.0, 1.0]}; last_clip[0] = None
                    elif kind == 'fixed':
                        vid = use(on if mode == 'onscreen' else pin, y1 - y0)
                    elif k == 0 and carry[0] and spec['segs'] and spec['segs'][-1]['video']['src'] == f'{carry[0]}.mp4':
                        vid = use(carry[0], y1 - y0)       # the same sentence goes on after a pause: same shot
                    else:
                        tp = topic_of(' '.join(w['text'] for w in pw), SWAP) or topic_of(text, SWAP)
                        vid, _ = broll(tp, y1 - y0)
                    spec['segs'].append({'at': round(T, 3), 'dur': round(y1 - y0, 3),
                                         'voice': {'src': f'{P}/voice_{cid}.wav', 'from': round(y0, 3)}, 'video': vid})
                    T += y1 - y0
                ends = bool(re.search(r'[.!?;:]$', p[-1]['text'].rstrip('»')))
                carry[0] = None if ends or kind == 'speaker' else vid['src'][:-4]
            for w in run:   # word times on the edit timeline, piece by piece (pauses between pieces are gone)
                best = None
                for (x0, x1), t0 in zip(spans, piece_at):
                    if x0 is None or x1 is None: continue
                    if w['start'] >= x0 - 0.05 or best is None: best = (x0, x1, t0)
                x0, x1, t0 = best   # a word past its piece's cut end (a stretched last word) stays inside that piece
                st = min(max(0.0, w['start'] - x0), max(0.0, x1 - x0 - 0.12))
                w['os'], w['oe'] = t0 + st, t0 + max(st + 0.05, min(x1, w['end']) - x0)
        for g in chunk(words):
            ws = []
            for w in g:
                txt = w['text'].strip('«»').rstrip('.,:;').replace('»', '')
                txt = REPLACE.get(txt, txt)
                ws.append({'text': txt, 'start': round(w['os'], 3), 'end': round(w['oe'], 3)})
            spec['phrases'].append({'start': ws[0]['start'], 'end': None, 'words': ws, 'dot': g[-1]['text'].rstrip('»').endswith('.')})
        allw += words
    for p, q in zip(spec['phrases'], spec['phrases'][1:]): p['end'] = q['start']
    spec['phrases'][-1]['end'] = spec['phrases'][-1]['words'][-1]['end'] + 0.5
    end_at = round(T + 0.3, 3)
    spec['endCard'] = {'at': end_at, 'brand': 'Asyl Ine', 'tagline': 'ШЫҒЫС МЕДИЦИНАСЫ ОРТАЛЫҒЫ', 'line': PHONE_LINE,
                       'wish': 'Деніңіз сау болсын!', 'logo': True}
    spec['duration'] = round(end_at + 3.0, 3)
    iv = []
    for w in sorted(allw, key=lambda w: w['os']):
        a0, b0 = w['os'] - 0.08, w['oe'] + 0.12
        if iv and a0 - iv[-1][1] < 0.35: iv[-1][1] = max(iv[-1][1], b0)
        else: iv.append([a0, b0])
    spec['music'] = {'src': f'{P}/music_calm.wav', 'volume': 0.26, 'duckTo': 0.33, 'duck': [[round(a, 3), round(b, 3)] for a, b in iv]}
    spec['v2'] = True
    lines = report(ROOT / f'projects/{P}/script_check.txt')
    spec = MIN.minimal(spec)
    for a, b in zip(spec['segs'], spec['segs'][1:]):   # a shot that ends with its clip: hard cut to the next (no fade over a frozen frame)
        v = a['video']; name = v['src'][:-4]
        if (PUB / v['src']).exists() and v['from'] + a['dur'] * v.get('rate', 1) > clip_len(name) - 0.32: b['hard'] = True
    ph = spec['phrases']   # tighten moves the words: a phrase must end where the next one starts (else the old one stays on)
    for p in ph: p['start'] = p['words'][0]['start']
    for p, q in zip(ph, ph[1:]): p['end'] = q['start']
    ph[-1]['end'] = ph[-1]['words'][-1]['end'] + 0.5
    if not END_CARD:   # stories (user 2026-12-07): no Asyl Ine card at the end — the video ends right after the last word
        last = spec['segs'][-1]; v = last['video']
        room = clip_len(v['src'][:-4]) - (v['from'] + last['dur'] * v.get('rate', 1)) if (PUB / v['src']).exists() else 0.3
        spec['duration'] = round(spec['endCard']['at'] + max(0.0, min(0.3, room - 0.05)), 3)   # a short tail, never past the clip (no frozen frame)
        spec['endCard']['at'] = spec['duration'] + 60
    music(P, spec['duration'])
    json.dump(spec, open(ROOT / f'src/edit/{P}m.json', 'w'), ensure_ascii=False, indent=1)
    used = sorted({s['video']['src'] for s in spec['segs'] if s['video']['src'].startswith(('lib2/', 'stock/'))})
    spk = sum(s['dur'] for s in spec['segs'] if not s['video']['src'].startswith(('lib2/', 'stock/')))
    print(f"{P}m: {len(spec['segs'])} segs, {spec['endCard']['at']:.1f} s + end card, speaker {spk:.1f} s, B-roll {len(used)} shots")
    for l in lines + note_kept: print('  ', l)
    return spec

def music(P, secs):
    out = PUB / P / 'music_calm.wav'
    if out.exists() and float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(out)],
                                             capture_output=True, text=True).stdout) >= secs: return
    tmp = f'/tmp/music_{P}.wav'
    subprocess.run(['/opt/video-env/bin/python', str(ROOT / 'tools/make_music.py'), tmp, str(secs + 2), '84'], check=True, capture_output=True)
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', tmp, '-af', 'equalizer=f=500:t=q:w=1.2:g=-5,equalizer=f=1500:t=q:w=1.2:g=-6,'
                    'equalizer=f=3000:t=q:w=1.4:g=-4', str(out)], check=True)
