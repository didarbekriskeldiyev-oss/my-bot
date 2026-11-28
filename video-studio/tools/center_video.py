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
    clubs = [x[0] for x in c['clubs']]
    nd_say, nd_show = num_dative(c['participants'])
    sport = c['kind'] == 'sport'
    # (spoken text, caption text)
    S = [
        (f'Медеу ауданындағы «{say}» демалыс орталығы.', f'Медеу ауданындағы «{c["name"]}» демалыс орталығы'),
        (f'{"Спорттық" if sport else "Шығармашылық"} бағыттағы заманауи кеңістік.', f'{"Спорттық" if sport else "Шығармашылық"} бағыттағы заманауи кеңістік'),
        (f'Орталықта {num_kk(len(clubs))} үйірме жұмыс істейді: {join_and([x.lower() for x in clubs])}.',
         f'Орталықта {len(clubs)} үйірме жұмыс істейді: {join_and(clubs)}'),
        (f'{nd_say.capitalize()} жуық қатысушы {"спортпен шұғылданады" if sport else "өз талантын дамытып жатыр"}.',
         f'{nd_show} жуық қатысушы {"спортпен шұғылданады" if sport else "өз талантын дамытып жатыр"}'),
        (f'Мекенжайы: Алматы қаласы, Медеу ауданы, {c["street"]}.', f'Мекенжайы: Алматы қаласы, Медеу ауданы, {c["street"]}'),
        (f'Орталық жетекшісі — {c["leader"]}.', f'Орталық жетекшісі — {c["leader"]}'),
        ('Келіңіздер, біз сіздерді күтеміз!', 'Келіңіздер, біз сіздерді күтеміз!'),
    ]
    out = ROOT / 'public/centers' / a.slug; out.mkdir(parents=True, exist_ok=True)
    txt = out / 'script.txt'; txt.write_text(' '.join(x[0] for x in S), encoding='utf-8')
    py = '/opt/video-env/bin/python'
    subprocess.run([py, str(ROOT / 'tools/tts_kk.py'), str(txt), str(out / 'voice.wav')], check=True)
    tl = json.load(open(out / 'voice.json'))
    assert len(tl) == len(S), (len(tl), len(S))
    lead = 0.6   # silence before the voice (logo-style hit on the name)
    for x in tl: x['start'] += lead; x['end'] += lead
    end_voice = tl[-1]['end']
    duration = round(end_voice + 2.2, 2)
    nxt = lambda i: tl[i + 1]['start'] if i + 1 < len(tl) else duration
    # scenes: one per sentence; clubs appear when their word is said (estimated by character position)
    sent3 = S[2][0]; t3 = tl[2]
    def at_word(word):
        k = sent3.lower().find(word.lower()); frac = max(0, k) / len(sent3)
        return round(t3['start'] + frac * (t3['end'] - t3['start']) - 0.1, 3)
    parts = [p.strip() for p in c['street'].split(',')]
    if len(parts) > 1 and re.match(r'^[\d/ ]+$', parts[-1]): parts = parts[:-2] + [parts[-2] + ', ' + parts[-1]]
    lines = ['Алматы қаласы,', 'Медеу ауданы,'] + [p + (',' if i < len(parts) - 1 else '') for i, p in enumerate(parts)]
    scenes = [
        dict(type='name', start=0.0, end=round(nxt(0) - 0.05, 3)),
        dict(type='tag', start=round(tl[1]['start'] - 0.1, 3), end=round(nxt(1) - 0.05, 3), text=S[1][1]),
        dict(type='clubs', start=round(tl[2]['start'] - 0.1, 3), end=round(nxt(2) - 0.05, 3), count=len(clubs),
             clubs=[dict(label=l, icon=i, at=at_word(l)) for l, i in c['clubs']]),
        dict(type='people', start=round(tl[3]['start'] - 0.1, 3), end=round(nxt(3) - 0.05, 3), count=c['participants'],
             label='қатысушы ' + ('спортпен шұғылданады' if sport else 'өз талантын дамытып жатыр')),
        dict(type='address', start=round(tl[4]['start'] - 0.1, 3), end=round(nxt(4) - 0.05, 3), lines=lines),
        dict(type='leader', start=round(tl[5]['start'] - 0.1, 3), end=round(nxt(5) - 0.05, 3), role='Орталық жетекшісі', name=c['leader']),
        dict(type='end', start=round(tl[6]['start'] - 0.1, 3), end=duration, line='Келіңіздер, біз сіздерді күтеміз!'),
    ]
    # captions: each sentence cut into chunks of <=5 words, timed by length
    phrases = []
    for (spoken, shown), x in zip(S, tl):
        words = shown.split(); groups = [words[i:i + 5] for i in range(0, len(words), 5)]
        total = sum(len(' '.join(g)) for g in groups); t = x['start']
        for g in groups:
            d = (x['end'] - x['start']) * len(' '.join(g)) / total
            phrases.append(dict(start=round(t, 3), end=round(t + d, 3), text=' '.join(g))); t += d
    sfx = [dict(src='impact.wav', at=0.05, volume=0.5)] + [dict(src='whoosh.wav', at=round(max(0, s['start'] - 0.15), 3), volume=0.35) for s in scenes[1:]] + \
          [dict(src='pop.wav', at=cl['at'], volume=0.4) for cl in scenes[2]['clubs']]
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
                scenes=scenes, phrases=phrases, voice=f'centers/{a.slug}/voice_d.wav', music=f'centers/{a.slug}/music.wav', sfx=sfx)
    props = ROOT / 'src/center' / f'{a.slug}.json'
    json.dump(spec, open(props, 'w'), ensure_ascii=False, indent=1)
    print(f'{a.slug}: {duration:.1f} s -> {props}')
    if a.render:
        subprocess.run(['npx', 'remotion', 'render', 'src/index.ts', 'Center', a.render, '--props', json.dumps({'spec': spec}),
                        '--concurrency=4', '--browser-executable=/opt/pw-browsers/chromium', '--log=error'], check=True, cwd=ROOT)

if __name__ == '__main__':
    main()
