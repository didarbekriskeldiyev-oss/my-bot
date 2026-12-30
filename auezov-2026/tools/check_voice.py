"""Whisper listens to part K of N of build/voice.wav, sentence by sentence and prints words that differ from the script."""
import sys,json,re,difflib,torch,whisper,numpy as np
K,N=map(int,sys.argv[1:3]); torch.set_num_threads(1)
R=json.load(open('build/voice.json'))['rows']; R=R[K::N] if len(sys.argv)<4 else R[int(sys.argv[3])+K::N]
x=whisper.load_audio('build/voice.wav'); m=whisper.load_model('turbo'); f=lambda s:re.findall(r'[\wәғқңөұүһі]+',s.lower())
for r in R:
    h=m.transcribe(x[int(max(0,r['start']-.1)*16000):int((r['end']+.2)*16000)],language='kk',fp16=False,temperature=0,condition_on_previous_text=False)['text']
    a,b=''.join(f(r['kk'])),''.join(f(h)); print(f"{difflib.SequenceMatcher(None,a,b,False).ratio():.2f} {r['start']:.0f}s | {h.strip()}", flush=True)
