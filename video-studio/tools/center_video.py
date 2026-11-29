"""Build one animated leisure-centre promo (Medeu district): text -> Kazakh computer voice -> scene timings -> render.

    python tools/center_video.py projects/centers/centers.json alatau [--render OUT.mp4]

Script follows the account's own reels: name -> direction -> clubs -> participants -> address -> leader -> invitation.
Writes public/centers/<slug>/{voice,music}.wav and src/center/<slug>.json (the Remotion props).
"""
import argparse, json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from tts_kk import num_kk  # noqa: E402

BACK = set('аоұыя'); FRONT = set('әөүіеэиу')
def harmony_back(word):
    for c in reversed(word):
        if c in BACK: return True
        if c in FRONT: return False
    return True

def dative(word):   # 95 -> тоқсан беске; 120 -> жүз жиырмаға
    last = word[-1]; back = harmony_back(word)
    if last in 'пкқтсшфхцч': return word + ('қа' if back else 'ке')
    return word + ('ға' if back else 'ге')

def num_dative(n):
    w = num_kk(n)
    return dative(w), f'{n}-{"ке" if dative(w).endswith("ке") else "ге" if dative(w).endswith("ге") else "қа" if dative(w).endswith("қа") else "ға"}'

def join_and(items):
    return items[0] if len(items) == 1 else ', '.join(items[:-1]) + ' және ' + items[-1]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('data'); ap.add_argument('slug'); ap.add_argument('--render', default='')
    a = ap.parse_args()
    c = next(x for x in json.load(open(a.data))['centers'] if x['slug'] == a.slug)
    say = c.get('say_name', c['name'])
    sport = c['kind'] == 'sport'
    # items: (spoken text, caption text, scene template). Only facts we have: a missing field is left out, never invented.
    I = [(f'Медеу ауданындағы «{say}» демалыс орталығы.', f'Медеу ауданындағы «{c["name"]}» демалыс орталығы', dict(type='name'))]
    tag = c.get('tag') or f'{"Спорттық" if sport else "Шығармашылық"} бағыттағы заманауи кеңістік'
    I.append((tag + '.', tag, dict(type='tag', text=tag)))
    if c.get('clubs'):
        clubs = [x[0] for x in c['clubs']]
        I.append((f'Орталықта {num_kk(len(clubs))} үйірме жұмыс істейді: {join_and([x.lower() for x in clubs])}.',
                  f'Орталықта {len(clubs)} үйірме жұмыс істейді: {join_and(clubs)}',
                  dict(type='clubs', count=len(clubs), items=c['clubs'])))
    if c.get('benefits'):   # "Мұнда сен: ..." list (from the centre's own post), shown like the club cards
        b = c['benefits']
        I.append(('Мұнда сен ' + join_and([x[2] for x in b]) + '.', 'Мұнда сен: ' + join_and([x[2] for x in b]),
                  dict(type='clubs', count=0, title='МҰНДА СЕН', items=[[x[0], x[1], x[2]] for x in b])))
    if c.get('participants'):
        nd_say, nd_show = num_dative(c['participants'])
        tail = 'спортпен шұғылданады' if sport else 'өз талантын дамытып жатыр'
        I.append((f'{nd_say.capitalize()} жуық қатысушы {tail}.', f'{nd_show} жуық қатысушы {tail}',
                  dict(type='people', count=c['participants'], label='қатысушы ' + tail)))
    if c.get('street'):
        parts = [p.strip() for p in c['street'].split(',')]
        if len(parts) > 1 and re.match(r'^[\d/ ]+$', parts[-1]): parts = parts[:-2] + [parts[-2] + ', ' + parts[-1]]
        lines = ['Алматы қаласы,', 'Медеу ауданы,'] + [p + (',' if i < len(parts) - 1 else '') for i, p in enumerate(parts)]
        I.append((f'Мекенжайы: Алматы қаласы, Медеу ауданы, {c["street"]}.', f'Мекенжайы: Алматы қаласы, Медеу ауданы, {c["street"]}',
                  dict(type='address', lines=lines)))
    else:
        I.append(('Үйірмелер кестесі мен толық ақпарат біздің Instagram парақшамызда.',
                  'Үйірмелер кестесі мен толық ақпарат — Instagram парақшамызда',
                  dict(type='address', label='ТОЛЫҚ АҚПАРАТ', lines=['Үйірмелер кестесі', 'мен мекенжайы —', '@dosugcenter_medeu'])))
    if c.get('leader'):
        I.append((f'Орталық жетекшісі — {c["leader"]}.', f'Орталық жетекшісі — {c["leader"]}', dict(type='leader', role='Орталық жетекшісі', name=c['leader'])))
    end_line = c.get('slogan') or 'Келіңіздер, біз сіздерді күтеміз!'
    I.append((end_line, end_line, dict(type='end', line=end_line)))
    S = [(x[0], x[1]) for x in I]
    out = ROOT / 'public/centers' / a.slug; out.mkdir(parents=True, exist_ok=True)
    txt = out / 'script.txt'; txt.write_text(' '.join(x[0] for x in S), encoding='utf-8')
    py = '/opt/video-env/bin/python'
    subprocess.run([py, str(ROOT / 'tools/tts_kk.py'), str(txt), str(out / 'voice.wav')], check=True)
    tl = json.load(open(out / 'voice.json'))
    assert len(tl) == len(S), (len(tl), len(S))
    lead = 0.6   # silence before the voice (logo-style hit on the name)
    for x in tl: x['start'] += lead; x['end'] += lead
    duration = round(tl[-1]['end'] + 2.2, 2)
    nxt = lambda i: tl[i + 1]['start'] if i + 1 < len(tl) else duration
    scenes = []
    for i, ((spoken, shown, tpl), x) in enumerate(zip(I, tl)):
        sc = dict(tpl, start=0.0 if i == 0 else round(x['start'] - 0.1, 3), end=duration if tpl['type'] == 'end' else round(nxt(i) - 0.05, 3))
        if tpl['type'] == 'clubs':   # each card appears when its word is said (estimated by character position)
            def at_word(word, sent=spoken, x=x):
                k = sent.lower().find(word.lower()); frac = max(0, k) / len(sent)
                return round(x['start'] + frac * (x['end'] - x['start']) - 0.1, 3)
            sc['clubs'] = [dict(label=it[0], icon=it[1], at=at_word(it[2] if len(it) > 2 else it[0])) for it in tpl['items']]
            del sc['items']
        scenes.append(sc)
    # the centre's own reel shots behind the name / tag / club cards / people / end scenes
    footage = []
    F = c.get('footage')
    if F:
        shots = [tuple(map(float, l.split())) for l in open(ROOT / 'projects/centers/shots' / f'{a.slug}.shots') if l.strip()]
        src = f'centers/{a.slug}/reel.mp4'
        def put(start, end, idx):
            if idx is None or end - start < 0.2: return
            s0, s1 = shots[idx]; footage.append(dict(start=round(start, 3), end=round(end, 3), src=src, from_=s0))
        for sc in scenes:
            t = sc['type']
            if t in ('name', 'tag', 'people', 'end'): put(sc['start'], sc['end'], F.get(t))
            if t == 'clubs':
                m = F.get('benefits' if sc.get('title') else 'clubs', {})
                pts = [(cl['at'], m.get(cl['label'])) for cl in sc['clubs']]
                if pts: pts[0] = (sc['start'] + 0.05, pts[0][1])   # first club's shot from the start of the scene
                for (t0, idx), nx in zip(pts, [p[0] for p in pts[1:]] + [sc['end']]):
                    put(max(sc['start'], t0 - 0.05), nx, idx)
        for x in footage: x['from'] = x.pop('from_')
    # captions: each sentence cut into chunks of <=5 words, timed by length
    phrases = []
    for (spoken, shown), x in zip(S, tl):
        words = shown.split(); groups = [words[i:i + 5] for i in range(0, len(words), 5)]
        total = sum(len(' '.join(g)) for g in groups); t = x['start']
        for g in groups:
            d = (x['end'] - x['start']) * len(' '.join(g)) / total
            phrases.append(dict(start=round(t, 3), end=round(t + d, 3), text=' '.join(g))); t += d
    sfx = [dict(src='impact.wav', at=0.05, volume=0.5)] + [dict(src='whoosh.wav', at=round(max(0, s['start'] - 0.15), 3), volume=0.35) for s in scenes[1:]] + \
          [dict(src='pop.wav', at=cl['at'], volume=0.4) for sc in scenes if sc['type'] == 'clubs' for cl in sc['clubs']]
    # music: calm for creative, energetic for sport; EQ-carved and kept ~20 dB under the voice by the composition
    raw = out / 'music_raw.wav'
    if sport: subprocess.run([py, str(ROOT / 'tools/make_music_upbeat.py'), str(raw), str(duration + 0.5), '124', '--hit', '0.05', '--end', str(scenes[-1]['start'])], check=True)
    else: subprocess.run([py, str(ROOT / 'tools/make_music.py'), str(raw), str(duration + 0.5), '100'], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af',
                    'equalizer=f=500:t=q:w=1.2:g=-5,equalizer=f=1500:t=q:w=1.2:g=-6,equalizer=f=3000:t=q:w=1.4:g=-4', str(out / 'music.wav')], check=True)
    raw.unlink()
    # voice with a short lead-in silence
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out / 'voice.wav'), '-af', f'adelay={int(lead * 1000)}', str(out / 'voice_d.wav')], check=True)
    spec = dict(fps=30, duration=duration, name=c['name'], district='Медеу ауданы', kind=c['kind'], handle='@dosugcenter_medeu',
                scenes=scenes, phrases=phrases, footage=footage, voice=f'centers/{a.slug}/voice_d.wav', music=f'centers/{a.slug}/music.wav', sfx=sfx)
    props = ROOT / 'src/center' / f'{a.slug}.json'
    json.dump(spec, open(props, 'w'), ensure_ascii=False, indent=1)
    print(f'{a.slug}: {duration:.1f} s -> {props}')
    if a.render:
        subprocess.run(['npx', 'remotion', 'render', 'src/index.ts', 'Center', a.render, '--props', json.dumps({'spec': spec}),
                        '--concurrency=4', '--browser-executable=/opt/pw-browsers/chromium', '--log=error'], check=True, cwd=ROOT)

if __name__ == '__main__':
    main()
