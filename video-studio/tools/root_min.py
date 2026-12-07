"""(Re)write the minimalist compositions block of src/Root.tsx: one PNNM per src/edit/pNNm.json (except p19m, written by hand)."""
import re, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
R = ROOT / 'src/Root.tsx'; s = R.read_text()
ps = sorted(p.stem[:-1] for p in (ROOT / 'src/edit').glob('p*m.json') if p.stem != 'p19m')
A, B = '// MINIMAL-IMPORTS-START', '// MINIMAL-IMPORTS-END'
C, D = '{/* MINIMAL-COMPS-START */}', '{/* MINIMAL-COMPS-END */}'
imp = '\n'.join(f"import {p}m from './edit/{p}m.json';\nconst spec{p[1:]}m = {p}m as unknown as EditSpec;" for p in ps)
comp = '\n'.join(f'    <Composition id="{p.upper()}M" component={{Edit}} defaultProps={{{{spec: spec{p[1:]}m}}}}\n'
                 f'      durationInFrames={{Math.round(endLen(spec{p[1:]}m) * spec{p[1:]}m.fps)}} fps={{spec{p[1:]}m.fps}} width={{1080}} height={{1920}} />' for p in ps)
if A not in s:
    s = s.replace('export const Root', f'{A}\n{B}\n\nexport const Root', 1)
    s = s.replace('  </>\n);', f'    {C}\n    {D}\n  </>\n);', 1)
s = re.sub(re.escape(A) + r'.*?' + re.escape(B), f'{A}\n{imp}\n{B}', s, flags=re.S)
s = re.sub(re.escape(C) + r'.*?' + re.escape(D), f'{C}\n{comp}\n    {D}', s, flags=re.S)
R.write_text(s); print('Root:', ', '.join(p.upper() + 'M' for p in ps))
