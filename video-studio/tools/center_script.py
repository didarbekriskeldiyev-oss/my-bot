"""Leisure-centre promo from a free-form script (the user's own text), Kazakh computer voice + kinetic cards + the
centres' own reel shots. Same look as tools/center_video.py (component src/center/Center.tsx).

    python tools/center_script.py projects/centers/scripts.json oimak [--render OUT.mp4]

scripts.json entry: {slug, name, say_name?, kind, items: [{say, show?, scene: {...}, shot?: [reel, idx]}]}
  scene types: name | tag {text} | clubs {title, items: [[label, icon, word]]} | address {label, lines} | end {line}
  reel = a source name with public/<path> + projects/centers/shots/<name>.shots (see REELS).
"""
import argparse, json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REELS = {'alatau': 'centers/alatau/reel.mp4', 'albenis': 'centers/albenis/reel.mp4', 'r2': 'centers/_src/r2.mp4', 'r4': 'centers/_src/r4.mp4'}
PY = '/opt/video-env/bin/python'

def shots_of(name):
    return [tuple(map(float, l.split())) for l in open(ROOT / 'projects/centers/shots' / f'{name}.shots') if l.strip()]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('data'); ap.add_argument('slug'); ap.add_argument('--render', default='')
    a = ap.parse_args()
    c = next(x for x in json.load(open(a.data))['centers'] if x['slug'] == a.slug)
    items = c['items']
    out = ROOT / 'public/centers' / a.slug; out.mkdir(parents=True, exist_ok=True)
    (out / 'script.txt').write_text(' '.join(it['say'] for it in items), encoding='utf-8')
    subprocess.run([PY, str(ROOT / 'tools/tts_kk.py'), str(out / 'script.txt'), str(out / 'voice.wav')], check=True)
    tl = json.load(open(out / 'voice.json'))
    assert len(tl) == len(items), f'{len(tl)} sentences voiced vs {len(items)} items — keep one sentence per item'
    lead = 0.6
    for x in tl: x['start'] += lead; x['end'] += lead
    duration = round(tl[-1]['end'] + 2.4, 2)
    nxt = lambda i: tl[i + 1]['start'] if i + 1 < len(tl) else duration
    scenes, footage = [], []
    RATE = 0.6   # reel shots are ~1 s: play them slowed down and chain neighbouring shots of the same reel
    def put(start, end, shot):
        if not shot or end - start < 0.2: return
        if isinstance(shot[0], list): chain = [tuple(x) for x in shot]          # explicit list of [reel, idx]
        else:
            reel, idx = shot; n = len(shots_of(reel))
            chain = [(reel, i) for i in (idx, idx + 1, idx + 2) if i < n]          # neighbouring shots of the same reel
        t, k = start, 0
        while end - t > 0.15 and k < 6:
            reel, i = chain[k % len(chain)]; s0, s1 = shots_of(reel)[i]
            d = min(end - t, (s1 - s0) / RATE)
            footage.append(dict(start=round(t, 3), end=round(t + d, 3), src=REELS[reel], rate=RATE, **{'from': s0}))
            t += d; k += 1
    for i, (it, x) in enumerate(zip(items, tl)):
        sc = dict(it['scene']); t = sc['type']
        sc['start'] = 0.0 if i == 0 else round(x['start'] - 0.1, 3)
        sc['end'] = duration if t == 'end' else round(nxt(i) - 0.05, 3)
        if t == 'clubs':
            say = it['say'].lower()
            def at_word(w):
                k = say.find(w.lower()); frac = max(0, k) / len(say)
                return round(x['start'] + frac * (x['end'] - x['start']) - 0.1, 3)
            sc['count'] = sc.get('count', 0)
            sc['clubs'] = [dict(label=l, icon=ic, at=at_word(w)) for l, ic, w in sc.pop('items')]
            shots = it.get('shots') or []
            pts = [cl['at'] for cl in sc['clubs']]; pts[0] = sc['start'] + 0.05
            for k, (t0, sh) in enumerate(zip(pts, shots)):
                put(t0, pts[k + 1] if k + 1 < len(pts) else sc['end'], sh)
        else:
            put(sc['start'], sc['end'], it.get('shot'))
        scenes.append(sc)
    phrases = []
    for it, x in zip(items, tl):
        shown = it.get('show', it['say'].rstrip('.!?')); words = shown.split()
        groups = [words[i:i + 5] for i in range(0, len(words), 5)]; total = sum(len(' '.join(g)) for g in groups); t = x['start']
        for g in groups:
            d = (x['end'] - x['start']) * len(' '.join(g)) / total
            phrases.append(dict(start=round(t, 3), end=round(t + d, 3), text=' '.join(g))); t += d
    sfx = [dict(src='impact.wav', at=0.05, volume=0.5)] + [dict(src='whoosh.wav', at=round(max(0, s['start'] - 0.15), 3), volume=0.35) for s in scenes[1:]] + \
          [dict(src='pop.wav', at=cl['at'], volume=0.4) for s in scenes if s['type'] == 'clubs' for cl in s['clubs']]
    raw = out / 'music_raw.wav'
    subprocess.run([PY, str(ROOT / 'tools/make_music.py'), str(raw), str(duration + 0.5), '100'], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af',
                    'equalizer=f=500:t=q:w=1.2:g=-5,equalizer=f=1500:t=q:w=1.2:g=-6,equalizer=f=3000:t=q:w=1.4:g=-4', str(out / 'music.wav')], check=True)
    raw.unlink()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out / 'voice.wav'), '-af', f'adelay={int(lead * 1000)}', str(out / 'voice_d.wav')], check=True)
    spec = dict(fps=30, duration=duration, name=c['name'], district='Медеу ауданы', kind=c['kind'], handle='@dosugcenter_medeu',
                scenes=scenes, phrases=phrases, footage=footage, voice=f'centers/{a.slug}/voice_d.wav', music=f'centers/{a.slug}/music.wav', sfx=sfx)
    json.dump(spec, open(ROOT / 'src/center' / f'{a.slug}.json', 'w'), ensure_ascii=False, indent=1)
    print(f'{a.slug}: {duration:.1f} s, {len(scenes)} scenes, {len(footage)} footage pieces')
    if a.render:
        subprocess.run(['npx', 'remotion', 'render', 'src/index.ts', 'Center', a.render, '--props', json.dumps({'spec': spec}),
                        '--concurrency=4', '--browser-executable=/opt/pw-browsers/chromium', '--log=error'], check=True, cwd=ROOT)

if __name__ == '__main__':
    main()
