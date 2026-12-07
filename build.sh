#!/bin/bash
# Rebuild video.mp4 from source. Requires: python3 with numpy+Pillow, ffmpeg.
set -e
cd "$(dirname "$0")"
python3 render.py 0 1440
python3 make_audio.py
ffmpeg -y -framerate 24 -i frames/f%05d.png -i audio.wav \
  -c:v libx264 -preset medium -crf 23 -pix_fmt yuv420p -c:a aac -b:a 128k \
  -shortest -movflags +faststart video.mp4
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
