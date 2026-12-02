#!/bin/bash
# Assemble rendered PNG frames + narration + captions into the final video.
set -e
cd "$(dirname "$0")/.."
SRC="${1:-frames_all}"
FPS="${2:-24}"
ls "$SRC"/f*.png >/dev/null || { echo "no frames in $SRC"; exit 1; }
N=$(ls "$SRC"/f*.png | wc -l)
echo "frames: $N"
# 1) frames -> silent video, gentle film look, vignette
ffmpeg -y -framerate "$FPS" -pattern_type glob -i "$SRC/f*.png" \
  -vf "eq=contrast=1.05:saturation=1.04,vignette=PI/6,noise=alls=4:allf=t" \
  -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p _silent.mp4
# 2) burn captions and mix narration
ffmpeg -y -i _silent.mp4 -i audio/mix.wav \
  -filter_complex "[0:v]ass=vo/captions.ass[v];[1:a]highpass=f=70,acompressor=threshold=0.09:ratio=3:attack=8:release=180,dynaudnorm=p=0.92[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p \
  -c:a aac -b:a 192k -shortest the_clock_that_lied.mp4
echo "DONE $(du -h the_clock_that_lied.mp4 | cut -f1) $(ffprobe -v error -show_entries format=duration -of csv=p=0 the_clock_that_lied.mp4)s"
