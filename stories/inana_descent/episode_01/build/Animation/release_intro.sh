#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
episode=$(realpath "../../../../Videos/Series 01/Ep 01 - Inana")
out=$(realpath ../Sound)
test ! -e "$out/Inana-v2.4.mp4"
(cd ../Sound && sha256sum -c stems.sha256)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
 python3 -B prologue.py | ffmpeg -v error -f rawvideo -pixel_format bgr0 -video_size 1920x1080 -framerate 24 -i - -c:v libx264 -preset veryfast -threads 3 -crf 17 -pix_fmt yuv420p -video_track_timescale 24000 -force_key_frames 4,10 "$tmp/front.mp4"
if [[ $# == 0 ]]; then
 ffmpeg -v error -ss 20.083333 -i "$episode/Inana-v2.4.mp4" -map 0:v -c copy "$tmp/tail.mp4"
else
 ffmpeg -v error -ss 10.083333 -i "$1" -map 0:v -c copy "$tmp/tail.mp4"
fi
cp "$episode/Inana.en.srt" "$tmp/"
python3 - "$episode" "$tmp" <<'PY'
from pathlib import Path
import sys,subprocess as sp
e,t=map(Path,sys.argv[1:])
for f,n in [('front',482),('tail',18339)]:
 assert int(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0',t/(f+'.mp4')]))==n
PY
printf "file 'front.mp4'\nduration 20.083333333\nfile 'tail.mp4'\n" > "$tmp/join.txt"
ffmpeg -v error -xerror -n -f concat -safe 0 -i "$tmp/join.txt" -i ../Sound/effects.wav -i ../Sound/mix.wav -i "$tmp/Inana.en.srt" \
-filter_complex '[1:a]atrim=start=11:end=18,asetpts=PTS-STARTPTS,volume=2,afade=t=in:st=0:d=1.3,afade=t=out:st=5.8:d=1.2,adelay=3000:all=1[lead];[lead][2:a]concat=n=2:v=0:a=1[mix]' \
-map 0:v -map '[mix]' -map 3:s -c:v copy -video_track_timescale 24000 -c:a aac -aac_coder fast -b:a 256k -c:s mov_text -metadata:s:s:0 language=eng -metadata:s:a:0 language=eng -metadata title='Inana’s Descent — Who Takes Her Place?' -movflags +faststart "$tmp/Inana-v2.4.mp4"
sed 's/Inana-v2.3.mp4/Inana-v2.4.mp4/g' ../Sound/optional.py > "$tmp/optional.py"
cp ../Sound/assemble.py "$tmp/"
(cd "$tmp"; python3 -B optional.py)

mv -n "$tmp/Inana-v2.4.mp4" "$out/"
