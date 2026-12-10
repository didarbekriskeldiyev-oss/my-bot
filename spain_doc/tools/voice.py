"""Synthesise the Kazakh narration segment by segment from ../narration_kk.md.
Lines are laid end to end at a natural pace (the picture is cut to them). Writes ../build/voice.wav (48 kHz) and ../build/voice.json (where each line actually sits)."""
import json, re, subprocess, sys
import numpy as np, scipy.io.wavfile as wf
sys.path.insert(0, '.')
from tts_kk import soft
from piper import PiperVoice, SynthesisConfig

SR_OUT = 48000
md = open('../narration_kk.md', encoding='utf-8').read()
rows = re.findall(r'^\| (\d\d):(\d\d)–(\d\d):(\d\d) \| [^|]+\| (.+?) \|$', md, re.M)
segs = [(int(a) * 60 + int(b), int(c) * 60 + int(d), t.strip()) for a, b, c, d, t in rows]
assert len(segs) == 8, segs
# Names the Kazakh voice does not know how to read: spell them as said.
FIX = {'Франсиско Франконың': 'Франсиско Франконың', 'Фелипе Алтыншы': 'Фелипе Алтыншы'}

voice = PiperVoice.load('/opt/piper-voices/kk_KZ-issai-high.onnx'); sr = voice.config.sample_rate
def say(text, rate):
    cfg = SynthesisConfig(length_scale=1.0 / rate, noise_scale=0.2, noise_w_scale=0.4)
    out = []
    for sent in [s for s in re.split(r'(?<=[.!?])\s+', text) if s]:
        w = np.concatenate([np.frombuffer(c.audio_int16_bytes, np.int16) for c in voice.synthesize(soft(sent), syn_config=cfg)]).astype(np.float32) / 32768
        # trim leading/trailing silence
        idx = np.where(np.abs(w) > 0.01)[0]; w = w[max(0, idx[0] - 200): idx[-1] + 800]
        out += [w, np.zeros(int(0.28 * sr), np.float32)]
    return np.concatenate(out[:-1])

RATE, LEAD, GAP, END = 1.1, 0.5, 0.45, 2.4   # speaking rate; silence before first line, between lines, after last line
waves = [say(t, RATE) for _, _, t in segs]
TOTAL = LEAD + sum(len(w) for w in waves) / sr + GAP * (len(waves) - 1) + END
track = np.zeros(int(TOTAL * sr) + 1, np.float32); log = []; t = LEAD
for i, ((a, b, text), w) in enumerate(zip(segs, waves)):
    s = int(t * sr); track[s:s + len(w)] += w
    log.append(dict(seg=i + 1, start=round(t, 2), end=round(t + len(w) / sr, 2), script_slot=[a, b], text=text))
    print(f'{i+1}: {t:5.2f}-{t+len(w)/sr:5.2f}s  (script {a}-{b}s)')
    t += len(w) / sr + GAP
print(f'total {TOTAL:.2f}s')
import os; os.makedirs('../build', exist_ok=True)
wf.write('../build/voice_raw.wav', sr, (track / np.abs(track).max() * 0.9 * 32767).astype(np.int16))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '../build/voice_raw.wav', '-af',
                'highpass=f=70,equalizer=f=3000:t=q:w=1.5:g=2,loudnorm=I=-16:TP=-1.5:LRA=7', '-ar', str(SR_OUT), '-ac', '1',
                '../build/voice.wav'], check=True)
json.dump(dict(total=round(TOTAL, 2), rate=RATE, segments=log), open('../build/voice.json', 'w'), ensure_ascii=False, indent=1)
