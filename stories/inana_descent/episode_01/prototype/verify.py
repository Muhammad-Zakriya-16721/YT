import json,subprocess as sp,hashlib
from pathlib import Path
import numpy as np
from finish import spans,secs
import re
def hash_stream(p,stream):
 return sp.check_output(['ffmpeg','-v','error','-i',p,'-map','0:'+stream,'-c','copy','-f','hash','-']).decode().strip()
deliver=['01-silent.mp4','02-voice.mp4','Inana-65s.mp4','Compare.mp4']
def check():
 hashes=[];report={}
 for i,path in enumerate(deliver):
  streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))['streams']
  v=streams[0]
  assert int(v['nb_frames'])==1560 and v['r_frame_rate']=='24/1' and float(v['duration'])==65
  assert v['width']==1920 and v['height']==(672 if i==3 else 1080)
  if i:
   assert streams[1]['codec_type']=='audio' and float(streams[1]['start_time'])==0 and abs(float(streams[1]['duration'])-65)<1/24
  else:assert len(streams)==1
  if i in (1,2):assert streams[2]['codec_name']=='mov_text'
  if i<3:hashes.append(hash_stream(path,'v'))
  report[path]=[v['nb_frames'],v['width'],v['height'],float(v['duration'])]
 assert len(set(hashes))==1
 assert hash_stream(deliver[1],'a')==hash_stream(deliver[3],'a')
 report['video_stream']=hashes[0]
 blocks=Path('proof.en.srt').read_text().strip().split('\n\n')
 words=[];last=0
 for block in blocks:
  _,time,*text=block.splitlines()
  l,r=map(secs,time.split(' --> '))
  assert last<=l<r<=65
  last=r;words+=(' '.join(text)).split()
 raw=json.load(open('../film/words.json'))
 canon=[w['text'] for w in raw if any(a/24<=w['start']<b/24 for a,b in spans)]
 assert words==canon,(words,canon)
 report['words']=len(words);report['subtitle_cues']=len(blocks)
 for path in (deliver[2],deliver[3]):
  out=sp.run(['ffmpeg','-hide_banner','-nostats','-xerror','-i',path,'-map','0:v','-map','0:a','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True)
  s=out.stderr.split('Summary:')[-1]
  report[path+' LUFS, dBTP']=[float(re.search(k+r'\s+(-?[\d.]+)',s)[1]) for k in ['I:','Peak:']]
  print(path,s,flush=True)
  assert report[path+' LUFS, dBTP'][1]<=-1
 Path('review/check.json').write_text(json.dumps(report,indent=2)+'\n')
 with open('SHA256SUMS','w') as f:
  for p in sorted(Path('art').glob('*.png'))+list(map(Path,deliver+['proof.en.srt','mix.wav','effects.wav','clean.wav'])):
   with p.open('rb') as src:print(hashlib.file_digest(src,'sha256').hexdigest(),str(p),sep='  ',file=f)
if __name__=='__main__':check()
