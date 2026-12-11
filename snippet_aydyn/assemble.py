"""Cut the 7 AI clips to the song (assets/song_clip.mp4, 28.4 s), grade them, add grain; the room shot runs to the end.
Output: output/snippet_9x16.mp4 (1080x1920; SCALE=2 -> 2160x3840)."""
import os, subprocess
K = int(os.environ.get('SCALE', '1')); W, H = 1080 * K, 1920 * K
TOTAL = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 'assets/song_clip.mp4']))
# (clip, start, end, grade) — cuts follow the sung lines
COOL = 'eq=saturation=0.9:gamma=0.97,colorbalance=bs=0.06:bm=0.03:rh=0.04'
WARM = 'eq=saturation=1.08,colorbalance=rs=0.05:rm=0.04:bs=-0.05'
SHOTS = [('k1_box', 0.0, 3.6, COOL), ('k2_look', 3.6, 7.2, COOL), ('k3_photo', 7.2, 10.6, WARM),
         ('k4_park', 10.6, 14.1, WARM), ('k5_away', 14.1, 17.9, 'eq=saturation=0.55,colorbalance=bs=0.03'),
         ('k6_room', 17.9, TOTAL, COOL)]       # last shot runs to the end (played forward, then backward, so it never looks slowed down)
XF = 0.35
os.makedirs('build', exist_ok=True)

inputs, parts, chain = [], [], []
for i, (clip, a, b, grade) in enumerate(SHOTS):
    dur = b - a + (XF if i < len(SHOTS) - 1 else 0)
    src = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'build/ai/{clip}.mp4']))
    k = max(1.0, dur / (src - 0.05))
    inputs += ['-i', f'build/ai/{clip}.mp4']
    if dur > 1.6 * src:   # ping-pong: forward + reversed copy, then a gentle slow-down to fill the slot
        k = max(1.0, dur / (2 * src - 0.1))
        parts.append(f'[{i}:v]split[f{i}][r{i}];[r{i}]reverse[rr{i}];[f{i}][rr{i}]concat=n=2:v=1:a=0,setpts={k:.4f}*(PTS-STARTPTS),fps=30,'
                     f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},'
                     f'{grade},trim=duration={dur:.3f},setpts=PTS-STARTPTS,format=yuv420p,settb=1/30[v{i}]')
        continue
    parts.append(f'[{i}:v]setpts={k:.4f}*(PTS-STARTPTS),fps=30,scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},'
                 f'{grade},trim=duration={dur:.3f},setpts=PTS-STARTPTS,format=yuv420p,settb=1/30[v{i}]')
off, prev = 0.0, '[v0]'
for i in range(1, len(SHOTS)):
    off += SHOTS[i - 1][2] - SHOTS[i - 1][1]
    tr = 'fadewhite' if SHOTS[i][0] in ('k4_park', 'k6_room') else 'fade'     # into / out of the memory
    chain.append(f'{prev}[v{i}]xfade=transition={tr}:duration={XF}:offset={off:.3f}[x{i}]'); prev = f'[x{i}]'
n = len(SHOTS)
fc = (';'.join(parts + chain) +
      f';{prev}trim=duration={TOTAL},noise=alls=7:allf=t,fade=t=in:d=0.5,fade=t=out:st={TOTAL - 0.8}:d=0.8[pic];'
      f'[pic]format=yuv420p[vout];'
      f'[{n}:a]afade=t=out:st={TOTAL - 0.8}:d=0.8[aout]')
os.makedirs('output', exist_ok=True)
OUT = 'output/snippet_9x16.mp4' if K == 1 else 'output/snippet_9x16_4k.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-i', 'assets/song_clip.mp4',
                '-filter_complex', fc, '-map', '[vout]', '-map', '[aout]', '-t', str(TOTAL),
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k',
                '-movflags', '+faststart', OUT], check=True)
print(OUT)
