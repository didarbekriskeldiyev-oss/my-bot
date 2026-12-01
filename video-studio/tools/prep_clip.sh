#!/bin/bash
# Prepare one source clip for a project: proxy (1080x1920, 30 fps), colour-graded copy (onscreen), clean + denoised voice.
#   bash tools/prep_clip.sh pNN NAME SRC.mov onscreen|voiceover
set -e; cd "$(dirname "$0")/.."; p=$1; n=$2; src=$3; kind=$4; PY=/opt/video-env/bin/python
mkdir -p public/$p
VF="scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30"
if [ "$kind" = onscreen ]; then
  [ -f public/$p/$n.mp4 ] || ffmpeg -nostdin -v error -y -i "$src" -an -vf "$VF" -c:v libx264 -crf 19 -preset veryfast -pix_fmt yuv420p public/$p/$n.mp4
  [ -f public/$p/${n}_cc.mp4 ] || ffmpeg -nostdin -v error -y -i public/$p/$n.mp4 -vf "$(cat tools/speaker_grade.txt)" -c:v libx264 -crf 19 -preset veryfast -pix_fmt yuv420p public/$p/${n}_cc.mp4
fi
# iPhone spatial-audio clips: stream a:0 is APAC (no decoder) -> take the first AAC stream
AI=$(ffprobe -v error -select_streams a -show_entries stream=codec_name -of csv=p=0 "$src" | grep -n aac | head -1 | cut -d: -f1); AI=$(( ${AI:-1} - 1 ))
RAW=$(mktemp --suffix=.wav); ffmpeg -nostdin -v error -y -i "$src" -map 0:a:$AI -ac 1 -ar 48000 $RAW
[ -f public/$p/voice_$n.wav ] || ffmpeg -nostdin -v error -y -i $RAW -ac 1 -ar 48000 -af "highpass=f=80,afftdn=nr=6:nf=-50,loudnorm=I=-16:TP=-1.5:LRA=7" public/$p/voice_$n.wav
[ -f public/$p/voice_${n}_nr.wav ] || $PY -I tools/denoise.py $RAW public/$p/voice_${n}_nr.wav
rm -f $RAW
echo "ok $p $n"
