#!/bin/bash
# concat the 8 farm segments, burn captions, grade, and mix the narration
set -e
cd "$(dirname "$0")/.."
ls seg_*.mp4 2>/dev/null | sort -t_ -k2 -n > seglist.txt
[ -s seglist.txt ] || { echo "no segments"; exit 1; }
: > concat.txt
while read -r f; do echo "file '$PWD/$f'" >> concat.txt; done < seglist.txt
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy raw.mp4
# grade: gentle teal shadows / warm highlights, vignette, light grain, captions
ffmpeg -y -i raw.mp4 -i vo/vo.mp3 -filter_complex "\
[0:v]eq=contrast=1.06:saturation=0.94:brightness=0.012,colorbalance=rs=-0.03:bs=0.05:rh=0.03:bh=-0.02,vignette=PI/5,noise=alls=5:allf=t,\
ass=vo/captions.ass[v];\
[1:a]highpass=f=70,acompressor=threshold=0.09:ratio=3:attack=8:release=180,dynaudnorm=p=0.92[a]" \
 -map "[v]" -map "[a]" -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -shortest the_clock_that_lied.mp4
echo "DONE $(du -h the_clock_that_lied.mp4 | cut -f1)"
