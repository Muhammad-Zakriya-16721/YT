#!/bin/bash
set -euo pipefail
cp ../v2.2/Inana.en.srt .
ffmpeg -v error -nostdin -y -i ../v2.2/02-dialogue.mp4 -i mix.wav -map 0:v -map 1:a -map 0:s -c copy -c:a aac -aac_coder fast -b:a 256k -metadata title='Inana’s Descent — Who Takes Her Place?' -metadata:s:a:0 language=eng -movflags +faststart Inana-v2.3.mp4
python3 -B optional.py
python3 -B verify.py
sha256sum -c SHA256SUMS
