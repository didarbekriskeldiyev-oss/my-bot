"""Check the FINAL voice of an edit against its script (user rule 2026-11-30: no repeated / cut words).
Builds the voice track exactly as the edit plays it (src/edit/pNN.json segs), transcribes it with Whisper, and prints:
  REPEAT  — the same word or two-word phrase said twice in a row (a retake left in);
  diff    — words added / missing compared with the script (projects/pNN/plan.py CLIPS).
    python tools/verify_audio.py p19 [p20 ...]"""
import json, re, sys, pathlib, subprocess, difflib, ast

ROOT = pathlib.Path(__file__).resolve().parent.parent
PY = '/opt/video-env/bin/python'
norm = lambda w: re.sub(r'[^\wәғқңөұүһі]', '', w.lower())

def script_words(p):
    src = (ROOT / f'projects/{p.rstrip("m")}/plan.py').read_text()   # p19m (minimal cut) uses the p19 script
    body = src[src.index('CLIPS = ['):]; body = body[:body.index('\n]\n') + 3]
    clips = ast.literal_eval(body.split('=', 1)[1].strip())
    return [w for c in clips for w in c[3].replace('—', ' ').split()]

def build_voice(p, out):
    spec = json.load(open(ROOT / f'src/edit/{p}.json'))
    segs = [s for s in spec['segs'] if s.get('voice')]
    inputs, parts = [], []
    for k, s in enumerate(segs):
        inputs += ['-i', str(ROOT / 'public' / s['voice']['src'])]
        parts.append(f"[{k}:a]atrim={s['voice']['from']}:{s['voice']['from'] + s['dur']},asetpts=PTS-STARTPTS,aresample=16000,aformat=channel_layouts=mono[a{k}]")
    fc = ';'.join(parts) + ';' + ''.join(f'[a{k}]' for k in range(len(segs))) + f'concat=n={len(segs)}:v=0:a=1[o]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', fc, '-map', '[o]', str(out)], check=True)

def main():
    tmp = ROOT / 'out/verify'; tmp.mkdir(parents=True, exist_ok=True)
    for p in sys.argv[1:]:
        wav = tmp / f'{p}.wav'; build_voice(p, wav)
        subprocess.run([PY, '-m', 'whisper', str(wav), '--model', 'turbo', '--language', 'kk', '--fp16', 'False',
                        '--word_timestamps', 'True', '--output_format', 'json', '--output_dir', str(tmp)], check=True, capture_output=True)
        hw = [w for s in json.load(open(tmp / f'{p}.json'))['segments'] for w in s['words']]
        sw = script_words(p)
        a = [norm(w['word']) for w in hw]; b = [norm(w) for w in sw]
        pairs = set(zip(b, b[1:]))
        print(f'===== {p}  ({len(a)} heard / {len(b)} script words)')
        for i in range(1, len(a)):
            if a[i] and a[i] == a[i - 1] and (a[i], a[i]) not in pairs:
                print(f'  REPEAT  {hw[i]["start"]:6.2f}s  «{hw[i - 1]["word"].strip()} {hw[i]["word"].strip()}»')
            if i > 2 and a[i - 1:i + 1] == a[i - 3:i - 1] and all(a[i - 3:i + 1]):
                print(f'  REPEAT  {hw[i]["start"]:6.2f}s  «{" ".join(w["word"].strip() for w in hw[i - 3:i + 1])}»')
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op == 'equal' or (op == 'replace' and abs((i2 - i1) - (j2 - j1)) <= 1): continue   # equal-length replace = Whisper spelling
            t = f'{hw[i1]["start"]:6.2f}s' if i1 < len(hw) else '  end '
            print(f'  {op:7s} {t}  heard «{" ".join(w["word"].strip() for w in hw[i1:i2])}»  script «{" ".join(sw[j1:j2])}»')

if __name__ == '__main__':
    main()
