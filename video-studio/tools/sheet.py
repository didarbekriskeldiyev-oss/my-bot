"""Tile the stills of tools/stills.mjs into one labelled contact sheet: python tools/sheet.py p20 DIR OUT.jpg"""
import json, sys, pathlib, subprocess
P, D, OUT = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
s = json.load(open(pathlib.Path(__file__).resolve().parent.parent / f'src/edit/{P}m.json'))
items = [(round(x['at'] + x['dur'] / 2, 2), x['video']['src'].split('/')[-1].replace('.mp4', '').replace('_cc', '')) for x in s['segs']]
items.append((round(s['endCard']['at'] + 1, 2), 'END'))
ins, lab = [], []
for k, (t, name) in enumerate(items):
    f = D / f'{P.upper()}M_{t}.jpg'
    if not f.exists(): continue
    ins += ['-i', str(f)]
    lab.append(f"[{len(lab)}]scale=216:384,drawtext=text='{k} {t}s {name}':fontcolor=yellow:fontsize=17:box=1:boxcolor=black@0.7:x=3:y=3[v{len(lab)}]")
n = len(lab); cols = 8
lay = '|'.join(f'{(i % cols) * 216}_{(i // cols) * 384}' for i in range(n))
fc = ';'.join(lab) + ';' + ''.join(f'[v{i}]' for i in range(n)) + f'xstack=inputs={n}:layout={lay}:fill=black'
subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-q:v', '3', OUT], check=True)
print(OUT, n)
