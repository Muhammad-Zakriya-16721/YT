#!/bin/bash
set -euo pipefail
cd ../Work
ffmpeg -nostdin -v error -y -i corrected.wav -f f32le -ar 48000 -ac 2 -i bed.f32 -filter_complex '[0:a]aresample=48000,highpass=f=64,acompressor=threshold=0.16:ratio=1.65:attack=13:release=135:makeup=1.26,pan=stereo|c0=c0|c1=c0[n];[1:a][n]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.84:level=false:latency=1' -c:a pcm_s24le mix.wav
ffmpeg -hide_banner -nostdin -i mix.wav -af loudnorm=I=-16:TP=-1.6:LRA=10:print_format=json -f null - 2>measure.log
python3 - <<'PY'
import json,subprocess
m=json.loads(open('measure.log').read().split('[Parsed_loudnorm')[-1].split(']',1)[1])
print(m)
f='loudnorm=I=-16:TP=-1.6:LRA=10:linear=true:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:print_format=summary,aresample=48000,volume=0:enable=lt(t\\,3.02)'.format(**m)
subprocess.run(['ffmpeg','-nostdin','-hide_banner','-y','-i','mix.wav','-af',f,'-c:a','pcm_s24le','master.wav'],check=True,stderr=open('master.log','w'))
PY
