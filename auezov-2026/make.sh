#!/bin/sh
# whole film: voice -> people masks -> frames (4 workers) -> sound -> out.mp4   (footage/, build/ and *.mp4 are not in git)
set -e; cd "$(dirname "$0")"; P=/opt/video-env/bin/python
[ "$1" = join ] || { $P tools/voice.py; $P tools/plan.py; for k in 0 1 2; do $P tools/seg.py $k; done; $P tools/sound.py
for K in 0 1 2 3; do (for i in 0 1 2 3; do $P tools/render.py $((i*4+K)) 16; done) & done; wait; }
for i in $(seq -w 0 15); do echo "file part_$i.mp4"; done > build/parts.txt
ffmpeg -v error -y -f concat -safe 0 -i build/parts.txt -i build/mix.wav -map 0:v -map 1:a -c:v libx264 -preset ${PRESET:-faster} -crf ${CRF:-22} -maxrate 7M -bufsize 14M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -shortest -movflags +faststart ${OUT:-Auezov_2026.mp4}
