"""Accurate word timings for a voice file: split it at pauses and run Whisper on each short piece separately
(on a long file Whisper often swallows a retake — p19 «Оны тек көрсетілім болса, маман» was said twice but transcribed once).
Writes projects/pNN/audio/w16_<cid>.json (the old one is kept as w16_<cid>.orig.json).
    python tools/retranscribe.py p19            # every voice clip of the project
    python tools/retranscribe.py p19 C2 IMG_2951 # only these clips"""
import json, re, sys, pathlib, subprocess, shutil
import whisper

ROOT = pathlib.Path(__file__).resolve().parent.parent

def _rms(wav):
    import numpy as np, scipy.io.wavfile as wf
    sr, x = wf.read(str(wav)); x = x.astype(np.float32).reshape(len(x), -1).mean(1); n = int(0.05 * sr)
    r = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9
    return 20 * np.log10(r / 32768)

def pauses(wav):
    """Pause midpoints, threshold relative to the file's own room tone (a loud-normalised voice has no -38 dB silence)."""
    import numpy as np
    db = _rms(wav); thr = min(np.percentile(db, 10) + 8, np.percentile(db, 60) - 12)
    low = db < thr; out, i = [], 0
    while i < len(low):
        if low[i]:
            j = i
            while j < len(low) and low[j]: j += 1
            if j - i >= 5: out.append((i + j) / 2 * 0.05)    # >= 0.25 s
            i = j
        else: i += 1
    return out

def pieces(wav, dur, most=12.0):
    import numpy as np
    db = _rms(wav)
    cuts, last = [0.0], 0.0
    for m in pauses(wav):
        if m - last >= 2.0: cuts.append(m); last = m            # a piece per phrase (at least 2 s)
    cuts.append(dur)
    out = []
    for a, b in zip(cuts, cuts[1:]):                             # very long phrases: split at the quietest moment
        while b - a > most:
            lo, hi = int((a + most * 0.5) / 0.05), int((a + most) / 0.05)
            k = lo + int(np.argmin(db[lo:hi])) if hi > lo else int((a + most) / 0.05)
            out.append((a, k * 0.05)); a = k * 0.05
        out.append((a, b))
    return out

def main():
    p, only = sys.argv[1], set(sys.argv[2:])
    model = whisper.load_model('turbo')
    for w16 in sorted((ROOT / f'projects/{p}/audio').glob('w16_*.json')):
        cid = w16.stem[4:]
        if cid.endswith('.orig') or (only and cid not in only): continue
        wav = ROOT / f'public/{p}/voice_{cid}.wav'
        if not wav.exists(): print('skip (no voice file)', cid); continue
        audio = whisper.load_audio(str(wav)); dur = len(audio) / 16000
        words = []
        for a, b in pieces(wav, dur):
            seg = audio[int(a * 16000):int(b * 16000)]
            r = model.transcribe(seg, language='kk', fp16=False, word_timestamps=True, condition_on_previous_text=False)
            n = sum(len(s.get('words', [])) for s in r['segments'])
            if n < 0.9 * (b - a) and b - a > 2.5:   # Whisper dropped most of a spoken piece: try again, more carefully
                r2 = model.transcribe(seg, language='kk', fp16=False, word_timestamps=True, condition_on_previous_text=False,
                                      beam_size=5, best_of=5, temperature=(0.0, 0.2, 0.4))
                if sum(len(s.get('words', [])) for s in r2['segments']) > n: r = r2
            for s in r['segments']:
                for w in s.get('words', []):
                    words.append({'word': w['word'], 'start': round(w['start'] + a, 3), 'end': round(w['end'] + a, 3)})
        backup = w16.with_name(f'w16_{cid}.orig.json')
        if not backup.exists(): shutil.copy(w16, backup)
        json.dump({'segments': [{'words': words, 'text': ' '.join(w['word'] for w in words)}]}, open(w16, 'w'), ensure_ascii=False)
        print(p, cid, f'{len(words)} words in {dur:.1f}s')

if __name__ == '__main__':
    main()
