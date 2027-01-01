import json,subprocess as sp,wave,hashlib,cv2, numpy as np
from motion import read,total,F
from pathlib import Path
def streams(p):
 return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams']
def video_hash(p):
 return sp.check_output(['ffmpeg','-v','error','-i',p,'-map','0:v','-c','copy','-f','hash','-']).decode().strip()
p='Inana-v1.mp4'
out=streams(p)
assert len(out)==3
v,a,s=out
assert v['codec_name']=='h264' and a['codec_name']=='aac' and s['codec_name']=='mov_text'
assert int(v['nb_frames'])==total and abs(float(v['duration'])-float(a['duration']))<1/F
assert all(float(x['start_time'])==0 for x in [v,a])
video=[video_hash(f) for f in ['01-picture.mp4','02-dialogue.mp4',p]]
assert len(set(video))==1
print(video[0],v['duration'],a['duration'],total)
sp.run(['ffmpeg','-hide_banner','-nostats','-xerror','-i',p,'-map','0:v','-map','0:a','-af','ebur128=peak=true','-f','null','-'],stderr=open('decode.log','w'),check=True)
with open('SHA256SUMS','w') as f:
 for path in sorted(Path('art').glob('*.png'))+list(map(Path,['01-picture.mp4','02-dialogue.mp4','Inana-v1.mp4','Inana.en.srt','effects.wav','mix.wav','times.zip'])):
  with path.open('rb') as src:
   h=hashlib.sha256()
   for block in iter(lambda:src.read(1048576),b''):h.update(block)
   print(h.hexdigest(),str(path),sep='  ',file=f)
