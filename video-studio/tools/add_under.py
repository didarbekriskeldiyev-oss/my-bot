"""Fill the former animation segments with topic B-roll, full screen (user 2026-11-30: «анимацияларды алып таста,
тек бролл видеолар қалсын; бет десе беті ауырып тұрған…»). Drawn animation panels are removed from the spec.
Each 'bg:green' segment gets the clip whose topic matches the words spoken in it (else the video's default topic).
Called from projects/pNN/plan.py right before the JSON is written: add_under(spec, 'p19')."""
import json, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
# Each topic: clips checked by eye (contact sheet) to show exactly that thing. 'stock/m…' = free Mixkit clips,
# 'lib2/B…' = the clinic's own footage (treatments are always shown with the clinic's own shots).
TOPICS = {
    'face': ['stock/m33453', 'stock/m33227'],                                 # checking the face in a mirror / touching the cheek
    'smile': ['stock/m33227', 'stock/m33453'],
    'nape': ['stock/m33744', 'stock/m33025', 'stock/m14643'],                 # hand on the back of the neck
    'neck': ['stock/m14643', 'stock/m33026', 'stock/m33744', 'stock/m33025'],
    'shoulder': ['stock/m33744', 'stock/m33026', 'stock/m14643'],            # a person in pain holding the shoulder/neck; shortcut: exact shoulder-pain clip via Pexels/own footage
    'hair': ['stock/m33257'], 'sleep': ['stock/m51399', 'stock/m51394'],
    'phone': ['stock/m43270', 'stock/m4915'], 'computer': ['stock/m49479', 'stock/m9117'],
    'back': ['stock/m47607', 'stock/m47606', 'stock/m49010', 'stock/m33747'], 'exercise': ['stock/m42898', 'stock/m5048'],
    'leg': ['stock/m48618'], 'knee': ['stock/c_knee1', 'stock/m28823', 'stock/c_knee1'],   # c_knee1 = coverr.co woman holding a painful knee
    'pills': ['lib2/B15', 'lib2/B16', 'stock/m35881'],
    'massage': ['lib2/B04', 'lib2/B06', 'lib2/B14', 'lib2/B29', 'lib2/B18'], 'needle': ['lib2/B11', 'lib2/B12', 'lib2/B27', 'lib2/B31'],
    'kneeneedle': ['lib2/B07', 'lib2/B08'], 'cupping': ['lib2/B09', 'lib2/B11'], 'physio': ['lib2/B24', 'lib2/B25', 'lib2/B26'],
    'doctor': ['lib2/B28', 'lib2/B19', 'lib2/B20'], 'spine': ['lib2/B19', 'lib2/B20'], 'clinic': ['lib2/B01', 'lib2/B02', 'lib2/B22'],
    'headache': ['stock/m47583'], 'treat': ['lib2/B26', 'lib2/B13', 'lib2/B31', 'lib2/B22'],
}
# first matching word stem (at a word start) wins — body parts before treatments, specific before general
RULES = [  # order matters: named treatment > doctor > medicine > body part. Stems must start a word.
         ('массаж', 'massage'), ('туйна', 'massage'), ('ине', 'needle'), ('тоқ', 'needle'), ('банк', 'cupping'),
         ('бамбук', 'cupping'), ('қан ал', 'cupping'), ('нүкте', 'cupping'), ('физио', 'physio'), ('аппарат', 'physio'),
         ('дәрігер', 'doctor'), ('тексеру', 'doctor'), ('маман', 'doctor'), ('диагноз', 'doctor'),
         ('дәрі ', 'pills'), ('дәрілер', 'pills'), ('шөп', 'pills'), ('препарат', 'pills'),
         ('бөліп', 'clinic'), ('төле', 'clinic'), ('кешенді', 'treat'), ('комплекс', 'treat'), ('құрам', 'treat'), ('нәтиже', 'treat'),
         ('басыңыз жиі', 'headache'), ('шаш', 'hair'), ('түнде', 'sleep'), ('ұйқы', 'sleep'), ('телефон', 'phone'), ('компьютер', 'computer'),
         ('пресс', 'exercise'), ('жаттығу', 'exercise'), ('жүгір', 'exercise'),
         ('желке', 'nape'), ('күлімсір', 'smile'), ('көз', 'face'), ('бет ', 'face'), ('беттің', 'face'), ('бетіңіз', 'face'),
         ('баспалдақ', 'knee'), ('тізе', 'knee'), ('аяқ', 'leg'), ('иық', 'shoulder'), ('жауырын', 'shoulder'),
         ('мойын', 'neck'), ('мойн', 'neck'), ('бел ', 'back'), ('белі', 'back'), ('белд', 'back'), ('арқа', 'back'),
         ('грижа', 'spine'), ('жарық', 'spine'), ('омыртқа', 'spine'), ('диск', 'spine'), ('протрузия', 'spine'),
         ('asyl', 'clinic'), ('орталы', 'clinic')]
DEFAULT = {'p19': 'shoulder', 'p20': 'back', 'p21': 'neck', 'p22': 'clinic', 'p23': 'massage', 'p24': 'face',
           'p25': 'shoulder', 'p26': 'knee', 'p27': 'neck'}

_len = {}
def clip_len(name):
    if name not in _len:
        _len[name] = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                           str(ROOT / f'public/{name}.mp4')], capture_output=True, text=True).stdout)
    return _len[name]

def split_long(spec, most=3.6):
    """Cut long white-stage segments into ~3.5 s pieces so the footage behind can change with the words (voice stays seamless)."""
    out = []
    for s in spec['segs']:
        if s['video']['src'] != 'bg:green' or s['dur'] <= most * 1.4: out.append(s); continue
        n = round(s['dur'] / most); d = s['dur'] / n
        for k in range(n):
            p = json.loads(json.dumps(s)); p['at'] = round(s['at'] + k * d, 3); p['dur'] = round(d if k < n - 1 else s['dur'] - (n - 1) * round(d, 3), 3)
            if p.get('voice'): p['voice']['from'] = round(s['voice']['from'] + k * d, 3)
            if k: p.pop('flash', None)
            out.append(p)
    spec['segs'] = out

def add_under(spec, proj):
    split_long(spec)
    words = [(w['start'], w['text'].lower()) for ph in spec['phrases'] for w in ph['words']]
    turn = {k: 0 for k in TOPICS}; cursor = {}; last = None
    for s in spec['segs']:
        if s['video']['src'] != 'bg:green': continue
        a, b = s['at'], s['at'] + s['dur']
        said = ' ' + ' '.join(t for st, t in words if a - 0.2 <= st < b)
        said += ' '
        topic = next((tp for stem, tp in RULES if ' ' + stem in said), None)   # stem at a word start
        if topic is None: topic = last[0] if last and abs(last[2] - a) < 0.05 else DEFAULT.get(proj, 'doctor')   # same sentence goes on
        if topic == 'needle' and proj == 'p26': topic = 'kneeneedle'   # the knee video shows needles in the knee
        clip = TOPICS[topic][turn[topic] % len(TOPICS[topic])]; turn[topic] += 1   # a new shot every ~3.5 s piece
        f0 = cursor.get(clip, 0.0)
        if f0 + s['dur'] > clip_len(clip) - 0.1: f0 = 0.0
        # user 2026-11-30: no drawn animations any more — the footage itself fills the screen
        s['video'] = {'src': f'{clip}.mp4', 'from': round(f0, 3), 'zoom': [1.0, 1.06], 'blur': 0}
        s['topic'] = topic
        cursor[clip] = f0 + s['dur']; last = (topic, clip, b)
    for k in ('bodymaps', 'faces', 'spines', 'stages', 'xsections', 'exercises'): spec.pop(k, None)
    return no_freeze(spec)

if __name__ == '__main__':   # self-check on the current JSONs (no write)
    import sys
    for p in sys.argv[1:]:
        sp = add_under(json.load(open(ROOT / f'src/edit/{p}.json')), p)
        for s in sp['segs']:
            if s.get('topic'): print(p, f"{s['at']:6.2f} {s['dur']:5.2f}", s['topic'], s['video']['src'])

# ---- no frozen B-roll (user 2026-12-01: «бролл кадрлар қатып қалмау керек») ----
SHAKY = {'lib2/B10', 'lib2/B32'}   # handheld, visibly shaking (phase-correlation 2–3.5 px); stabilising made it worse
SAME = [['lib2/B11', 'lib2/B12', 'lib2/B27', 'lib2/B31', 'lib2/B26'], ['lib2/B07', 'lib2/B08'], ['lib2/B09', 'lib2/B10'],
        ['lib2/B04', 'lib2/B06', 'lib2/B13', 'lib2/B14', 'lib2/B17', 'lib2/B18', 'lib2/B29'], ['lib2/B24', 'lib2/B25', 'lib2/B26'],
        ['lib2/B19', 'lib2/B20'], ['lib2/B28', 'lib2/B17'], ['lib2/B01', 'lib2/B02', 'lib2/B03', 'lib2/B22'], ['lib2/B15', 'lib2/B16'],
        ['lib2/B28', 'lib2/B30', 'lib2/B29']] + list(TOPICS.values())
SAME = [[c for c in g if c not in SHAKY] for g in SAME]   # never continue onto a shaky clip
TAIL = 0.35   # a shot also plays under the next one's crossfade

def no_freeze(spec):
    """A shot never runs past the end of its clip: up to 40 % short -> play it slower; more -> continue with a sibling shot."""
    out = []
    for s in spec['segs']:
        v = s['video']; src = v['src']
        if src.startswith('bg:') or not src.startswith(('lib2/', 'stock/')): out.append(s); continue   # speaker: never slowed (lip sync)
        name = src[:-4]; avail = clip_len(name) - v['from']; need = s['dur'] + TAIL
        if avail >= need: out.append(s); continue
        sib = next((g for g in SAME if name in g and len(g) > 1), None)
        if sib is None:   # slow motion judders (repeated frames) — only when there is no sibling shot to continue with
            v['rate'] = round(max(0.75, min(1.0, avail / need)), 3); out.append(s); continue
        t, k = 0.0, sib.index(name)
        while t < s['dur'] - 0.05:
            clip = sib[k % len(sib)] if t else name; f0 = v['from'] if not t else 0.0
            d = min(s['dur'] - t, max(0.8, clip_len(clip) - f0 - TAIL))
            p = json.loads(json.dumps(s)); p['at'] = round(s['at'] + t, 3); p['dur'] = round(d, 3)
            p['video'] = dict(v, src=f'{clip}.mp4', **{'from': f0}); p['video'].pop('rate', None)
            if p.get('voice'): p['voice']['from'] = round(s['voice']['from'] + t, 3)
            if t: p.pop('flash', None)
            if clip_len(clip) - f0 < d + TAIL: p['video']['rate'] = round(max(0.5, (clip_len(clip) - f0) / (d + TAIL)), 3)
            out.append(p); t += d; k += 1
    spec['segs'] = out
    return spec
