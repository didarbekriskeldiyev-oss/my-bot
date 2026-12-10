"""Kazakh text-to-speech (free, offline after the first download).

Default engine: Piper with the ISSAI Kazakh voice `kk_KZ-issai-high` (/opt/piper-voices, from huggingface rhasspy/piper-voices)
— best of the free voices tested (≈80 % of words heard back identically by Whisper, the rest mostly Whisper's own spelling).
Fallback `--engine mms`: Meta MMS-TTS `facebook/mms-tts-kaz` (≈70 %, clips sentence ends; knows only lowercase Cyrillic).

The text is normalised first:
  numbers -> Kazakh words (25 -> жиырма бес, 2024 -> екі мың жиырма төрт, 10:00 -> он нөл нөл), % -> пайыз,
  Latin names -> Cyrillic (see LATIN / NAMES), letters the model lacks (ч, ё, ъ) -> nearest Kazakh sound.
Sentences are spoken one by one with a pause between them (commas get a shorter pause), so intonation stays natural.
A check pass (Whisper) prints words it could not hear back, so wrong readings can be fixed in NAMES/text.

Usage:  python tools/tts_kk.py text.txt out.wav [--rate 1.0] [--seed 7] [--check]
Model download needs huggingface.co + us.aws.cdn.hf.co allowed (done on this environment); set HF_HUB_DISABLE_XET=1.
"""
import argparse, json, os, re, subprocess, sys, tempfile
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')

ONES = ['нөл', 'бір', 'екі', 'үш', 'төрт', 'бес', 'алты', 'жеті', 'сегіз', 'тоғыз']
TENS = ['', 'он', 'жиырма', 'отыз', 'қырық', 'елу', 'алпыс', 'жетпіс', 'сексен', 'тоқсан']

def num_kk(n: int) -> str:
    if n < 10: return ONES[n]
    if n < 100: return (TENS[n // 10] + (' ' + ONES[n % 10] if n % 10 else ''))
    if n < 1000:
        h = n // 100
        return ((ONES[h] + ' ' if h > 1 else '') + 'жүз' + (' ' + num_kk(n % 100) if n % 100 else ''))
    if n < 1_000_000:
        k = n // 1000
        return ((num_kk(k) + ' ' if k > 1 else '') + 'мың' + (' ' + num_kk(n % 1000) if n % 1000 else ''))
    m = n // 1_000_000
    return num_kk(m) + ' миллион' + (' ' + num_kk(n % 1_000_000) if n % 1_000_000 else '')

# whole-word replacements (lowercase). Extend as needed: proper names, abbreviations, foreign words.
NAMES = {
    'albenis': 'альбенис', 'champion': 'чемпион', 'чемпион': 'чемпион', 'asyl': 'асыл', 'ine': 'ине', 'kaspi': 'каспи', 'kz': 'кейзет',
    'instagram': 'инстаграм', 'whatsapp': 'уатсап', 'direct': 'директ', 'директ': 'директ',
    'оймак': 'оймақ', 'болашак': 'болашақ', 'мейірім': 'мейірім',
    'тел': 'телефон', 'ж': 'жыл', 'мкр': 'шағынаудан', 'м-н': 'шағынаудан', 'көш': 'көшесі', 'тг': 'теңге', '₸': 'теңге',
}
LATIN = dict(zip('abcdefghijklmnopqrstuvwxyz', ['а', 'б', 'к', 'д', 'е', 'ф', 'г', 'х', 'и', 'ж', 'к', 'л', 'м', 'н', 'о', 'п', 'к',
                                                'р', 'с', 'т', 'у', 'в', 'у', 'кс', 'й', 'з']))
LACKS = {'ч': 'ш', 'ё': 'йо', 'ъ': ''}

def normalise(text: str, lacks=True) -> str:
    t = text.lower().replace('ё', 'е')
    t = re.sub(r'(\d+):(\d\d)', lambda m: num_kk(int(m[1])) + ' ' + (num_kk(int(m[2])) if int(m[2]) else 'нөл нөл'), t)
    t = re.sub(r'(\d+)\s*%', lambda m: num_kk(int(m[1])) + ' пайыз', t)
    t = re.sub(r'(\d+)[-–](\d+)', lambda m: num_kk(int(m[1])) + ' ' + num_kk(int(m[2])), t)
    t = re.sub(r'\d+', lambda m: num_kk(int(m[0])), t)
    t = re.sub(r'[\w-]+', lambda m: NAMES.get(m[0], m[0]), t)
    t = re.sub(r'[a-z]+', lambda m: ''.join(LATIN.get(c, c) for c in m[0]), t)
    if lacks: t = ''.join(LACKS.get(c, c) for c in t)
    return t

def soft(text: str) -> str:
    """For Piper: expand only numbers / Latin / abbreviations, keep case and punctuation (Piper pauses on them)."""
    return re.sub(r'[\w%:₸-]+', lambda m: normalise(m[0], lacks=False)
                  if re.search(r'[\da-zA-Z%₸]', m[0]) or m[0].lower() in NAMES else m[0], text)

def chunks(text: str):
    """[(phrase, pause_after_seconds)] — sentences get a long pause, commas a short one."""
    out = []
    for sent in re.split(r'(?<=[.!?…])\s+|\n+', text.strip()):
        parts = [p for p in re.split(r'[,;:—–]\s*', sent) if p.strip()]
        for i, p in enumerate(parts):
            out.append((p, 0.18 if i < len(parts) - 1 else 0.45))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('text'); ap.add_argument('out')
    ap.add_argument('--rate', type=float, default=0.92, help='speaking rate (0.9 slower, 1.1 faster)')
    ap.add_argument('--seed', type=int, default=7); ap.add_argument('--check', action='store_true')
    ap.add_argument('--engine', choices=['piper', 'mms'], default='piper')
    ap.add_argument('--noise', type=float, default=0.2); ap.add_argument('--noise_w', type=float, default=0.4)
    ap.add_argument('--voice', default='/opt/piper-voices/kk_KZ-issai-high.onnx')
    a = ap.parse_args()
    raw = open(a.text, encoding='utf-8').read() if os.path.exists(a.text) else a.text
    import numpy as np
    if a.engine == 'piper':
        from piper import PiperVoice, SynthesisConfig
        voice = PiperVoice.load(a.voice); sr = voice.config.sample_rate
        cfg = SynthesisConfig(length_scale=1.0 / a.rate, noise_scale=a.noise, noise_w_scale=a.noise_w)
        pieces, timeline, t = [], [], 0.0
        for sent in [x for x in re.split(r'(?<=[.!?…])\s+|\n+', raw.strip()) if x.strip()]:
            said = soft(sent)
            wav = np.concatenate([np.frombuffer(c.audio_int16_bytes, dtype=np.int16) for c in voice.synthesize(said, syn_config=cfg)]).astype(np.float32) / 32768
            pieces += [wav, np.zeros(int(0.35 * sr), dtype=np.float32)]
            timeline.append({'text': sent.strip(), 'said': said, 'start': round(t, 3), 'end': round(t + len(wav) / sr, 3)})
            t += len(wav) / sr + 0.35
        return finish(a, np.concatenate(pieces), sr, timeline, t)
    import torch
    from transformers import VitsModel, AutoTokenizer
    model = VitsModel.from_pretrained('facebook/mms-tts-kaz'); tok = AutoTokenizer.from_pretrained('facebook/mms-tts-kaz')
    model.speaking_rate = a.rate
    sr = model.config.sampling_rate
    pieces, timeline, t = [], [], 0.0
    for phrase, pause in chunks(raw):
        said = re.sub(r'[^\w\s-]', ' ', normalise(phrase)).strip()
        said = re.sub(r'\s+', ' ', said)
        if not said: continue
        torch.manual_seed(a.seed)
        with torch.no_grad():
            wav = model(**tok(said, return_tensors='pt')).waveform[0].numpy()
        pieces += [wav, np.zeros(int(pause * sr), dtype=np.float32)]
        timeline.append({'text': phrase.strip(), 'said': said, 'start': round(t, 3), 'end': round(t + len(wav) / sr, 3)})
        t += len(wav) / sr + pause
    return finish(a, np.concatenate(pieces), sr, timeline, t)

def finish(a, audio, sr, timeline, t):
    import numpy as np
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f: tmp = f.name
    import scipy.io.wavfile as wf
    wf.write(tmp, sr, (audio / max(1e-6, np.abs(audio).max()) * 0.9 * 32767).astype(np.int16))
    # 48 kHz, gentle presence boost, broadcast loudness
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af',
                    'highpass=f=70,equalizer=f=3000:t=q:w=1.5:g=2,loudnorm=I=-16:TP=-1.5:LRA=7', '-ar', '48000', '-ac', '1', a.out], check=True)
    os.unlink(tmp)
    json.dump(timeline, open(os.path.splitext(a.out)[0] + '.json', 'w'), ensure_ascii=False, indent=1)
    print(f'{a.out}: {t:.1f} s, {len(timeline)} phrases')
    if a.check:   # listen back with Whisper and show words that did not come out right
        import whisper, difflib
        r = whisper.load_model('turbo').transcribe(a.out, language='kk', fp16=False)
        heard = re.findall(r'[\wәғқңөұүһі]+', normalise(r['text']))
        want = re.findall(r'[\wәғқңөұүһі]+', normalise(' '.join(x['said'] for x in timeline)))
        sm = difflib.SequenceMatcher(None, want, heard)
        bad = [(' '.join(want[i1:i2]), ' '.join(heard[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal']
        print(f'check: {sm.ratio() * 100:.0f}% words heard back the same')
        for w, h in bad: print(f'  wanted «{w}» — heard «{h}»')

if __name__ == '__main__':
    main()
