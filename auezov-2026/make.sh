#!/bin/sh
# whole film: voice -> people masks -> frames (4 workers) -> sound -> out.mp4   (footage/, build/ and *.mp4 are not in git)
set -e; cd "$(dirname "$0")"; P=/opt/video-env/bin/python
[ "$1" = join ] || { $P tools/voice.py; $P tools/plan.py; for k in 0 1 2; do $P tools/seg.py $k; done; $P tools/sound.py
for K in 0 1 2 3; do (for i in 0 1 2 3; do $P tools/render.py $((i*4+K)) 16; done) & done; wait; }
for i in $(seq -w 0 15); do echo "file hq_$i.mp4"; done > build/parts.txt
# master 1440x2560 without a second compression, then a 1080x1920 copy for Instagram
ffmpeg -v error -y -f concat -safe 0 -i build/parts.txt -i build/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart Auezov_2026_2K.mp4
ffmpeg -v error -y -i Auezov_2026_2K.mp4 -vf scale=1080:1920:flags=lanczos -c:v libx264 -preset faster -crf 19 -maxrate 10M -bufsize 20M -pix_fmt yuv420p -c:a copy -movflags +faststart Auezov_2026_Instagram.mp4
