#!/bin/sh
# Assemble video.mp4 + keyframes.jpg from frames/ + audio.wav.
# Requires: python3 main.py (frames + audio already generated), ffmpeg.
set -e
cd "$(dirname "$0")"
ffmpeg -y -v error -framerate 12 -i frames/frame_%04d.png -i audio.wav \
  -c:v libx264 -pix_fmt yuv420p -crf 20 -c:a aac -b:a 160k \
  -shortest -movflags +faststart video.mp4
# 8 keyframes, exactly as the bounty rules prescribe: stills at
# (i + 0.5) * duration / 8, each fitted in 248x441 on black, tiled 4x2
# into one 1004x886 sheet. The still-*.png intermediates are deleted:
# they must not go into the repository.
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
rm -f still-0.png still-1.png still-2.png still-3.png still-4.png still-5.png still-6.png still-7.png
ffprobe -v error -show_entries format=duration,size \
  -show_entries stream=codec_type,codec_name,width,height \
  -of default=noprint_wrappers=1 video.mp4
ls -la video.mp4 keyframes.jpg
