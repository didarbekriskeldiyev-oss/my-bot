#!/bin/bash
# Re-download the free stock clips used behind animations (public/stock is not in git). Mixkit + Coverr, no key needed.
# Needs mixkit.co / assets.mixkit.co / cdn.coverr.co allowed in the environment network.
set -e; cd "$(dirname "$0")/.."; mkdir -p public/stock; T=$(mktemp -d)
prox() { ffmpeg -v error -y -i "$1" -an -t 12 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p" -c:v libx264 -crf 23 -preset veryfast "$2"; }
for id in 11850 12866 12926 13039 13041 13059 14599 14643 16075 18266 20904 21495 28823 33025 33026 33227 33257 33453 33744 33747 35881 36710 42898 43270 43839 46057 47583 47606 47607 48618 4883 49010 4915 49479 49539 49543 5048 51171 51394 51399 9117; do
  [ -f public/stock/m$id.mp4 ] && continue
  curl -sfL -o $T/$id.mp4 "https://assets.mixkit.co/videos/$id/$id-720.mp4" && prox $T/$id.mp4 public/stock/m$id.mp4 && echo "m$id"
done
[ -f public/stock/c_knee1.mp4 ] || { curl -sfL -o $T/knee.mp4 "https://cdn.coverr.co/videos/coverr-knee-pain-close-up-in-street/1080p.mp4" && prox $T/knee.mp4 public/stock/c_knee1.mp4 && echo c_knee1; }
