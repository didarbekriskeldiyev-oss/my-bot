"""Accurate word timings for a voice file: split it at pauses and run Whisper on each short piece separately
(on a long file Whisper often swallows a retake — p19 «Оны тек көрсетілім болса, маман» was said twice but transcribed once).
Writes projects/pNN/audio/w16_<cid>.json (the old one is kept as w16_<cid>.orig.json).
    python tools/retranscribe.py p19            # every voice clip of the project
    python tools/retranscribe.py p19 C2 IMG_2951 # only these clips"""
import json, re, sys, pathlib, subprocess, shutil
import whisper

ROOT = pathlib.Path(__file__).resolve().parent.parent

def pauses(wav):
    log = subprocess.run(['ffmpeg', '-i', str(wav), '-af', 'silencedetect=noise=-38dB:d=0.3', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    return [(a + b) / 2 for a, b in zip(st, en)]

def pieces(wav, dur, most=12.0):
    cuts, last = [0.0], 0.0
    for m in pauses(wav):
        if m - last >= 2.0: cuts.append(m); last = m            # a piece per phrase (at least 2 s)
    cuts.append(dur)
    out = []
    for a, b in zip(cuts, cuts[1:]):                             # very long phrases: hard split
        while b - a > most: out.append((a, a + most)); a += most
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
            r = model.transcribe(audio[int(a * 16000):int(b * 16000)], language='kk', fp16=False, word_timestamps=True,
                                 condition_on_previous_text=False)
            for s in r['segments']:
                for w in s.get('words', []):
                    words.append({'word': w['word'], 'start': round(w['start'] + a, 3), 'end': round(w['end'] + a, 3)})
        backup = w16.with_name(f'w16_{cid}.orig.json')
        if not backup.exists(): shutil.copy(w16, backup)
        json.dump({'segments': [{'words': words, 'text': ' '.join(w['word'] for w in words)}]}, open(w16, 'w'), ensure_ascii=False)
        print(p, cid, f'{len(words)} words in {dur:.1f}s')

if __name__ == '__main__':
    main()
