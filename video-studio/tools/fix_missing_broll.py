"""After B-roll files are deleted, keep every edit renderable: any segment whose video file no longer exists in public/
becomes the animated green background ('bg:green'). Voice, subtitles and animations stay as they are.
    python tools/fix_missing_broll.py            # all src/edit/*.json
"""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
for f in sorted((ROOT / 'src/edit').glob('p*.json')):
    spec = json.load(open(f)); n = 0
    for g in spec.get('segs', []):
        v = g['video']
        if not v['src'].startswith('bg:') and not (ROOT / 'public' / v['src']).exists():
            g['video'] = {'src': 'bg:green', 'from': 0, 'zoom': [1, 1]}; n += 1
    if n:
        json.dump(spec, open(f, 'w'), ensure_ascii=False, indent=1)
        print(f'{f.name}: {n} segments -> bg:green')
