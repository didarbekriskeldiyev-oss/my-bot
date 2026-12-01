"""Gentle, clean voice noise reduction (user 2026-12-01: «шумоизоляция, бірақ құртылып кетпесін, сапалы»).
Learns the noise from the quietest moments of the clip itself and removes 85 % of it (spectral gating, noisereduce),
then high-pass 80 Hz and a soft loudness normalisation. Timing stays identical to the source, so plans keep working.
    python tools/denoise.py SRC(.MOV|.wav) OUT.wav"""
import sys, subprocess, tempfile, numpy as np, scipy.io.wavfile as wf, noisereduce as nr

def main(src, out):
    with tempfile.TemporaryDirectory() as t:
        raw = f'{t}/raw.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-map', '0:a:0', '-ac', '1', '-ar', '48000',
                        '-af', 'highpass=f=80', raw], check=True)
        sr, x = wf.read(raw); x = x.astype(np.float32) / 32768
        n = int(0.05 * sr); frames = x[:len(x) // n * n].reshape(-1, n)
        rms = np.sqrt((frames ** 2).mean(1)); quiet = frames[rms <= np.percentile(rms, 12)].ravel()   # the room tone
        y = nr.reduce_noise(y=x, sr=sr, y_noise=quiet, stationary=True, prop_decrease=0.85, n_fft=2048)
        assert len(y) == len(x)
        mid = f'{t}/nr.wav'; wf.write(mid, sr, (np.clip(y, -1, 1) * 32767).astype(np.int16))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mid, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=9', '-ar', '48000', out], check=True)
        before = 20 * np.log10(np.sqrt((quiet ** 2).mean()) + 1e-9)
        sr2, z = wf.read(out); z = z.astype(np.float32) / 32768; f2 = z[:len(z) // n * n].reshape(-1, n)
        r2 = np.sqrt((f2 ** 2).mean(1)); print(f'{out}: room tone {before:.0f} dB -> {20*np.log10(np.percentile(r2, 12)+1e-9):.0f} dB, '
                                               f'speech {20*np.log10(np.percentile(r2, 90)+1e-9):.0f} dB')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
