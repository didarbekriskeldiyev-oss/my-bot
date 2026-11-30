"""Put topic stock footage (public/stock, free Mixkit clips) behind white-stage animation segments, seen through a
translucent white layer (user 2026-11-30: «бролл жоқ жерлеріне анимация артына наложениямен бролл кадрлар қос»).
Each 'bg:green' segment gets the clip whose topic matches the words spoken in it (else the video's default topic).
Called from projects/pNN/plan.py right before the JSON is written: add_under(spec, 'p19')."""
import json, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOPICS = {
    'shoulder': ['m13039', 'm33744', 'm18266'], 'hair': ['m33257'], 'sleep': ['m51399', 'm51394'],
    'neck': ['m14643', 'm33026', 'm33025'], 'phone': ['m43270', 'm4915'], 'computer': ['m49479', 'm9117'],
    'back': ['m47607', 'm47606', 'm49010', 'm12866'], 'exercise': ['m42898', 'm5048'], 'leg': ['m48618'],
    'knee': ['m28823', 'm12866', 'm48618'], 'pills': ['m35881', 'm16075'], 'massage': ['m14599', 'm20904', 'm36710', 'm13059'],
    'physio': ['m13039', 'm13059', 'm18266'], 'face': ['m21495', 'm4883', 'm51171'], 'doctor': ['m46057', 'm11850', 'm12926'],
    'spine': ['m12926', 'm46057'], 'headache': ['m47583'],
}
# first matching word stem wins (Kazakh, lower case)
RULES = [('шаш', 'hair'), ('түнде', 'sleep'), ('ұйқы', 'sleep'), ('телефон', 'phone'), ('компьютер', 'computer'),
         ('пресс', 'exercise'), ('жаттығу', 'exercise'), ('дәрі', 'pills'), ('препарат', 'pills'), ('массаж', 'massage'),
         ('физио', 'physio'), ('күлімсір', 'face'), ('көз', 'face'), ('бет', 'face'), ('баспалдақ', 'knee'), ('тізе', 'knee'),
         ('аяқ', 'leg'), ('иық', 'shoulder'), ('мойын', 'neck'), ('бел', 'back'),
         ('грижа', 'back'), ('омыртқа', 'spine'), ('диск', 'spine'), ('протрузия', 'spine'), ('дәрігер', 'doctor'),
         ('тексеру', 'doctor'), ('маман', 'doctor'), ('ине', 'physio'), ('қан ал', 'physio'), ('банк', 'massage')]
DEFAULT = {'p19': 'shoulder', 'p20': 'back', 'p21': 'neck', 'p22': 'doctor', 'p23': 'massage', 'p24': 'face',
           'p25': 'shoulder', 'p26': 'knee', 'p27': 'neck'}

_len = {}
def clip_len(name):
    if name not in _len:
        _len[name] = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                           str(ROOT / f'public/stock/{name}.mp4')], capture_output=True, text=True).stdout)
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
        topic = next((tp for stem, tp in RULES if ' ' + stem in said), DEFAULT.get(proj, 'doctor'))   # stem at a word start
        clip = TOPICS[topic][turn[topic] % len(TOPICS[topic])]; turn[topic] += 1   # a new shot every ~3.5 s piece
        f0 = cursor.get(clip, 0.0)
        if f0 + s['dur'] > clip_len(clip) - 0.1: f0 = 0.0
        s['video']['under'] = {'src': f'stock/{clip}.mp4', 'from': round(f0, 3)}
        cursor[clip] = f0 + s['dur']; last = (topic, clip, b)
    return spec

if __name__ == '__main__':   # self-check on the current JSONs (no write)
    import sys
    for p in sys.argv[1:]:
        sp = add_under(json.load(open(ROOT / f'src/edit/{p}.json')), p)
        for s in sp['segs']:
            if s['video'].get('under'): print(p, f"{s['at']:6.2f} {s['dur']:5.2f}", s['video']['under'])
