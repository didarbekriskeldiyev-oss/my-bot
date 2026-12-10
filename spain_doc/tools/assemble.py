"""Cut the AI clips to the voice timeline, add the text layer, music and voice -> ../output/spain_democracy_kk.mp4"""
import json, os, subprocess
K = int(os.environ.get('SCALE', '1')); VW, VH = 1920 * K, 1080 * K   # SCALE=2 -> 4K UHD
B = '../build'; T = json.load(open(f'{B}/voice.json')); TOTAL = T['total']
S = {s['seg']: s['start'] for s in T['segments']}
c = lambda n: round(S[n] - 0.25, 2)          # picture cuts land just before each line starts
# (clip, start, end) — a clip is slowed down only if it is shorter than its slot
SHOTS = [('s01_earth', 0, c(2)),
         ('s02_palace', c(2), c(2) + 2.75), ('s03_congreso', c(2) + 2.75, c(3)),
         ('s04_archive', c(3), c(4) - 1.9), ('s05_madrid_now', c(4) - 1.9, c(4)),
         ('s06_vote', c(4), c(4) + 3.4), ('s07_constitution', c(4) + 3.4, c(5)),
         ('s08_crown', c(5), c(6)),
         ('s09_branches', c(6), c(7)),
         ('s10_map17', c(7), c(7) + 3.2), ('s11_crowd', c(7) + 3.2, c(7) + 4.9), ('s12_press', c(7) + 4.9, c(8)),
         ('s13_sunset', c(8), TOTAL)]
XF = 0.4   # crossfade length
inputs, parts, chain = [], [], []
for i, (clip, a, b) in enumerate(SHOTS):
    dur = b - a + (XF if i < len(SHOTS) - 1 else 0)
    src = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'{B}/ai/{clip}.mp4']))
    k = max(1.0, dur / (src - 0.1))
    inputs += ['-i', f'{B}/ai/{clip}.mp4']
    grade = ',hue=s=0,eq=contrast=1.1' if clip == 's04_archive' else ''
    parts.append(f'[{i}:v]setpts={k:.4f}*(PTS-STARTPTS),fps=30,scale={VW}:{VH}:force_original_aspect_ratio=increase:flags=lanczos,crop={VW}:{VH}{",unsharp=5:5:0.6" if K > 1 else ""},'
                 f'trim=duration={dur:.3f},setpts=PTS-STARTPTS,format=yuv420p,settb=1/30{grade}[v{i}]')
off, prev = 0.0, '[v0]'
for i in range(1, len(SHOTS)):
    off += SHOTS[i - 1][2] - SHOTS[i - 1][1]
    tr = 'fadeblack' if SHOTS[i][0] in ('s04_archive', 's08_crown') else 'fade'
    chain.append(f'{prev}[v{i}]xfade=transition={tr}:duration={XF}:offset={off:.3f}[x{i}]'); prev = f'[x{i}]'
n = len(SHOTS)
fc = ';'.join(parts + chain) + f';{prev}trim=duration={TOTAL},fade=t=in:d=0.6,fade=t=out:st={TOTAL - 1.0}:d=1.0[pic];' \
     f'[pic][{n}:v]overlay=format=auto,format=yuv420p[vout];' \
     f'[{n+2}:a]volume=0.32,equalizer=f=1500:t=q:w=1.2:g=-5[m];[{n+1}:a]asplit[v1][v2];' \
     f'[m][v1]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[md];' \
     f'[v2][md]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[aout]'
os.makedirs('../output', exist_ok=True)
OUT = '../output/spain_democracy_kk.mp4' if K == 1 else '../output/spain_democracy_kk_4k.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-i', f'{B}/overlay.mov' if K == 1 else f'{B}/overlay_{K}x.mov', '-i', f'{B}/voice.wav', '-i', f'{B}/music.wav',
                '-filter_complex', fc, '-map', '[vout]', '-map', '[aout]', '-t', str(TOTAL),
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', *(['-profile:v', 'high', '-level', '5.1'] if K > 1 else []), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
                '-movflags', '+faststart', OUT], check=True)
print(OUT)
