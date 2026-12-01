#!/bin/bash
# New session: put the archived media back where the plans expect it (media/ is in git on the work branch).
#   bash tools/restore_media.sh
# - clinic B-roll media/lib2 -> public/lib2; speaker clips + voices (FLAC -> WAV) -> public/pNN
# - free stock clips: tools/fetch_stock.sh (Mixkit/Coverr); calm music re-generated (tools/make_music.py, 84 BPM + voice EQ)
set -e; cd "$(dirname "$0")/.."; PY=/opt/video-env/bin/python
mkdir -p public/lib2 && cp -n media/lib2/* public/lib2/
for d in media/p*/; do p=$(basename $d); mkdir -p public/$p
  for f in $d*.mp4; do [ -e "$f" ] && cp -n "$f" public/$p/; done
  for f in $d*.flac; do [ -e "$f" ] || continue; o=public/$p/$(basename ${f%.flac}).wav; [ -f $o ] || ffmpeg -v error -i "$f" $o; done
  if [ -f src/edit/$p.json ] && [ ! -f public/$p/music_calm.wav ]; then
    dur=$(python3 -c "import json;print(json.load(open('src/edit/$p.json'))['duration']+2)")
    $PY tools/make_music.py /tmp/m_$p.wav $dur 84 >/dev/null && ffmpeg -v error -y -i /tmp/m_$p.wav -af "equalizer=f=500:t=q:w=1.2:g=-5,equalizer=f=1500:t=q:w=1.2:g=-6,equalizer=f=3000:t=q:w=1.4:g=-4" public/$p/music_calm.wav
  fi
  echo "restored $p"
done
bash tools/fetch_stock.sh || echo "stock: allow mixkit.co / assets.mixkit.co / cdn.coverr.co in the environment network"
