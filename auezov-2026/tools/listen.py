"""Whisper writes down the announcer's files (part K of N) with word times -> build/v/NN.json"""
import sys,json,glob,torch,whisper
K,N=map(int,sys.argv[1:3]); torch.set_num_threads(4//N); m=whisper.load_model('turbo')
for f in sorted(glob.glob('build/v/??_16.wav'))[K::N]:
    r=m.transcribe(f,language='kk',fp16=False,temperature=0,condition_on_previous_text=False,word_timestamps=True)
    json.dump([dict(w=w['word'].strip(),s=round(float(w['start']),2),e=round(float(w['end']),2)) for s in r['segments'] for w in s['words']],open(f.replace('_16.wav','.json'),'w'),ensure_ascii=False)
    print(f[8:10],r['text'].strip(),flush=True)
