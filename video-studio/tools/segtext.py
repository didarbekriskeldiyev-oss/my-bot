"""What is on screen while what is said: python tools/segtext.py p20"""
import json, sys, pathlib
P = sys.argv[1]
s = json.load(open(pathlib.Path(__file__).resolve().parent.parent / f'src/edit/{P}m.json'))
ws = [w for ph in s['phrases'] for w in ph['words']]
for k, x in enumerate(s['segs']):
    a, b = x['at'], x['at'] + x['dur']
    said = ' '.join(w['text'] for w in ws if a - 0.05 <= w['start'] < b - 0.05)
    v = x['video']['src'].replace('.mp4', '').replace('_cc', '')
    print(f"{k:2d} {a:6.2f} {x['dur']:5.2f} {v:22s} {('r' + str(x['video'].get('rate'))) if x['video'].get('rate') else '':6s} {said}")
