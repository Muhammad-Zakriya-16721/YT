#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
master="../../../../Videos/Series 01/Ep 01 - Inana/Inana-v2.3.mp4"
picture=${1:-$master}
ffmpeg -v error -nostdin -n -i "$picture" -i mix.wav -i "$master" -map 0:v -map 1:a -map 2:s -c copy -c:a aac -aac_coder fast -b:a 256k -metadata title='Inana’s Descent — Who Takes Her Place?' -metadata:s:a:0 language=eng -movflags +faststart Inana-v2.3.mp4
python3 -B optional.py
sha256sum Inana-v2.3.mp4 "$master"
