#!/usr/bin/env bash
# Reference videos: cut every 0.5s into frames + build contact sheets for analysis.
# Usage: video_tools/analyze.sh path/to/video1.mp4 [video2.mp4 ...]
set -euo pipefail
OUT="${OUT:-analysis}"
for f in "$@"; do
  name="$(basename "${f%.*}")"
  dir="$OUT/$name"
  mkdir -p "$dir/frames"
  # 2 fps = one frame every 0.5 s, timestamp burned in for reference
  ffmpeg -loglevel error -y -i "$f" \
    -vf "fps=2,drawtext=text='%{pts\:hms}':x=10:y=10:fontsize=28:fontcolor=yellow:box=1:boxcolor=black@0.6" \
    "$dir/frames/f_%04d.jpg"
  # 4x3 contact sheets (6 seconds per sheet)
  ffmpeg -loglevel error -y -i "$f" \
    -vf "fps=2,scale=360:-1,tile=4x3" "$dir/sheet_%02d.jpg"
  # scene cuts (where the editor switches shots)
  ffmpeg -i "$f" -vf "select='gt(scene,0.3)',showinfo" -f null - 2>&1 \
    | grep -o 'pts_time:[0-9.]*' | cut -d: -f2 > "$dir/cuts.txt" || true
  ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate \
    -of default=nw=1 "$f" > "$dir/info.txt"
  echo "$name: $(ls "$dir/frames" | wc -l) frames, $(wc -l < "$dir/cuts.txt") cuts -> $dir"
done
