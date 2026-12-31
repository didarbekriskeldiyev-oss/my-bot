"""Letter-by-letter hearing of the voice (CTC, no language model), to find stutters: python tools/hear.py out|in  -> prints what is said next to the script, with times.
Model: aismlv/wav2vec2-large-xlsr-kazakh in build/w2v"""
import sys, json, pathlib, subprocess, numpy as np, torch
from transformers import Wav2Vec2ForCTC
B = pathlib.Path(__file__).resolve().parent.parent / 'build'; m = Wav2Vec2ForCTC.from_pretrained(B / 'w2v').eval(); V = {v: k for k, v in json.load(open(B / 'w2v/vocab.json')).items()}
load = lambda f: np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(f), '-ac', '1', '-ar', '16000', '-f', 'f32le', '-']), np.float32)
def hear(x, t0):
    x = (x - x.mean()) / (x.std() + 1e-7)
    with torch.no_grad(): p = m(torch.tensor(x)[None]).logits[0].argmax(-1).numpy()
    s, last = [], 44
    for i, c in enumerate(p):
        if c != last and c < 43: s.append((V[c].replace('|', ' '), t0 + i * .02))
        last = c
    out, w = '', ''
    for ch, t in s + [(' ', 0)]:
        if ch == ' ':
            if w: out += f'{w}[{tw:.2f}] '
            w = ''
        else: tw = t if not w else tw; w += ch
    return out
if __name__ == '__main__':
    if sys.argv[1] == 'out':
        x = load(B / 'voice.wav')
        for i, r in enumerate(json.load(open(B / 'voice.json'))['rows']): print(i, r['said'], '\n   ', hear(x[int((r['start'] - .15) * 16000):int((r['end'] + .15) * 16000)], r['start'] - .15), flush=True)
    else:
        for f in sorted((B.parent / 'voice_in').glob('*.m4a')):
            x = load(f); n = 12 * 16000; print(f.stem, ' // '.join(hear(x[a:a + n + 8000], a / 16000) for a in range(0, len(x) - 4000, n)), flush=True)
