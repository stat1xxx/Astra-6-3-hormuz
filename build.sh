#!/usr/bin/env bash
# Full build: detect ships, classify by hull length, render the video, add a track, strip metadata.
# Usage: ./build.sh hormuz_pack.tar [track.m4a start_seconds]
set -euo pipefail
tar xf "$1"
python3 ships20.py fuj20.jpg     # wide-area check at 20 m
python3 ships20.py str20.jpg
for f in ba10.jpg fuj10.jpg fujS10.jpg; do python3 ships10.py "$f"; done   # 10 m detections
python3 classify.py              # -> ships_all.json
mkdir -p out
python3 render.py video 0 315 out/a.mp4 &
python3 render.py video 315 630 out/b.mp4 &
wait
printf "file 'a.mp4'\nfile 'b.mp4'\n" > out/l.txt
ffmpeg -v error -y -f concat -safe 0 -i out/l.txt -c copy render.mp4
if [ $# -ge 2 ]; then
  # drop of the track lands on the start of the scan (3.4 s)
  ffmpeg -v error -y -i render.mp4 -ss "${3:-0}" -t 21 -i "$2" -map 0:v -map 1:a -c:v copy \
    -af "volume=-3dB,alimiter=limit=0.8,afade=t=in:st=0:d=0.3,afade=t=out:st=19.8:d=1.2" -c:a aac -b:a 192k -shortest mixed.mp4
  ./clean_metadata.sh mixed.mp4 astra_6_3_hormuz.mp4
else
  ./clean_metadata.sh render.mp4 astra_6_3_hormuz.mp4
fi
rm -rf out render.mp4 mixed.mp4
echo "done: astra_6_3_hormuz.mp4"
