"""script.txt -> build/voice.wav + build/voice.json (sentence times) + build/subs_ru.srt.  Usage: python voice.py [--speaker N] [--rate R] [--sample]"""
import argparse, json, pathlib, re, subprocess
import numpy as np, scipy.io.wavfile as wf
from piper_tts import PiperVoice, SynthesisConfig
ap = argparse.ArgumentParser(); ap.add_argument('--speaker', type=int, default=0); ap.add_argument('--rate', type=float, default=1.0)
ap.add_argument('--sample', action='store_true'); a = ap.parse_args()
R = pathlib.Path(__file__).resolve().parent.parent; B = R / 'build'; B.mkdir(exist_ok=True)
v = PiperVoice.load('/opt/piper-voices/kk_KZ-issai-high.onnx'); sr = v.config.sample_rate
cfg = SynthesisConfig(speaker_id=a.speaker, length_scale=1 / a.rate, noise_scale=.2, noise_w_scale=.4)
def say(t):
    w = np.concatenate([np.frombuffer(c.audio_int16_bytes, np.int16) for c in v.synthesize(t, syn_config=cfg)]).astype(np.float32) / 32768
    i = np.where(np.abs(w) > .01)[0]; return w[max(0, i[0] - 400): i[-1] + 1600]
LEAD, GAP, SEC, END = 2.5, .35, 1.3, 6.5     # start, between sentences, between sections, final title
EXTRA = {'2 ': 2.6, '3 ': 2.6, '4 ': 4.2, '11': 10.5}      # more air before a section: main title, live sound (children, water), «Заң мен тәртіп» block
sec, rows, parts, t = '', [], [np.zeros(int(LEAD * sr), np.float32)], LEAD
for ln in (R / 'script.txt').read_text(encoding='utf-8').splitlines():
    if not ln.strip() or ln[0] == '#': continue
    if ln[0] == '[':
        sec = ln.strip('[]')
        if rows: g = SEC - GAP + EXTRA.get(sec[:2], 0); parts.append(np.zeros(int(g * sr), np.float32)); t += g
        continue
    kk, spoken, ru = ln.split('|'); assert not re.search(r'\d', spoken or kk), ln
    w = say(spoken or kk); parts += [w, np.zeros(int(GAP * sr), np.float32)]; d = len(w) / sr
    rows.append(dict(sec=sec, start=round(t, 3), end=round(t + d, 3), kk=kk, said=spoken or kk, ru=ru)); t += d + GAP
    if a.sample and len(rows) == 6: break
parts.append(np.zeros(int(END * sr), np.float32)); x = np.concatenate(parts)
name = f'sample_{a.speaker}' if a.sample else 'voice'
wf.write(B / 'raw.wav', sr, (x / np.abs(x).max() * .9 * 32767).astype(np.int16))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', B / 'raw.wav', '-af', 'highpass=f=70,equalizer=f=3000:t=q:w=1.5:g=2,loudnorm=I=-16:TP=-1.5:LRA=7',
                '-ar', '48000', '-ac', '1', B / f'{name}.wav'], check=True)
def split(s, n=62):      # vertical frame: at most ~2 short lines per subtitle
    k = -(-len(s) // n); out = [[]]; lim = len(s) / k
    for w in s.split():
        if out[-1] and len(' '.join(out[-1] + [w])) > lim + 5 and len(out) < k: out.append([])
        out[-1].append(w)
    return [' '.join(o) for o in out]
ts = lambda s: f'{int(s//3600):02}:{int(s//60%60):02}:{int(s%60):02},{int(s*1000%1000):03}'
srt = []
for r in rows:
    c = split(r['ru']); tot = sum(map(len, c)); s = r['start']
    for p in c:
        e = s + (r['end'] - r['start']) * len(p) / tot; srt.append(f'{len(srt)+1}\n{ts(s)} --> {ts(e)}\n{p}\n'); s = e
if not a.sample:
    (B / 'subs_ru.srt').write_text('\n'.join(srt), encoding='utf-8')
    json.dump(dict(total=len(x) / sr, rows=rows), open(B / 'voice.json', 'w'), ensure_ascii=False, indent=1)
print(name, round(len(x) / sr, 1), 's')
if not a.sample:
    for s in dict.fromkeys(r['sec'] for r in rows):
        q = [r for r in rows if r['sec'] == s]; print(f"{q[0]['start']:6.1f}-{q[-1]['end']:6.1f} {s}")
