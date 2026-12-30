#!/usr/bin/env bash
# Rebuild the video after editing config.json.  Needs node + playwright, ffmpeg.
# The voice only needs rebuilding if the script changes:
#   python3 src/audio.py kokoro-v1.0.onnx voices-v1.0.bin
set -euo pipefail; cd "$(dirname "$0")"
node src/render.js
for i in 0 1 2 3; do echo "file part$i.mp4"; done > build/list.txt
mux(){ ffmpeg -y -loglevel error -f concat -safe 0 -i build/list.txt -i "$1" -c:v copy -af "loudnorm=I=$3:TP=-1.5:LRA=11,aresample=48000" -c:a aac -b:a 192k -t 60 -movflags +faststart "$2"; }
mux build/mix.wav output/meet-ys.mp4 -14 &
mux build/mix_novoice.wav output/meet-ys-no-voice.mp4 -24 &
wait
