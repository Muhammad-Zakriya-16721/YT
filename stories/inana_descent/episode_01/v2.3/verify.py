from assemble import *
import hashlib,re
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify():
 files=['../v2.2/01-silent.mp4','../v2.2/02-dialogue.mp4','Inana-v2.3.mp4']
 hashes=[];report={}
 for n,p in enumerate(files):
  streams=probe(p);v=streams[0]
  assert len(streams)==(3 if n else 1)
  assert int(v['nb_frames'])==18581 and v['r_frame_rate']=='24/1' and v['width']==1920 and v['height']==1080
  assert abs(float(v['duration'])-18581/24)<.001
  if n:
   _,a,s=streams
   assert a['codec_name']=='aac' and s['codec_name']=='mov_text'
   assert float(v['start_time'])==float(a['start_time'])==0 and abs(float(a['duration'])-float(v['duration']))<1/24
   report[p]=[float(v['duration']),float(a['duration'])]
  hashes.append(sp.check_output(['ffmpeg','-v','error','-i',p,'-map','0:v','-c','copy','-f','hash','-']).decode().strip())
 assert len(set(hashes))==1
 report['picture']=hashes[0]
 report['frames']=18581
 assert digest('Inana.en.srt')==digest('../v2.2/Inana.en.srt')
 caps=Path('Inana.en.srt').read_text().strip().split('\n\n')
 words=' '.join(' '.join(x.splitlines()[2:]) for x in caps).split()
 assert words==Path('../v2.2/narration.txt').read_text().split() and len(caps)==267
 report['captions']=len(caps);report['words']=len(words)
 p=files[-1]
 for media in files[1:]:
  sub=probe(media)[2]
  assert sub['tags']['language']=='eng' and sub['disposition']['default']==0
  decoded=sp.check_output(['ffmpeg','-v','error','-i',media,'-map','0:s:0','-f','srt','-']).decode()
  assert decoded.split()==Path('Inana.en.srt').read_text().split()
 report['subtitle_roundtrip']=True
 pts=sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','packet=pts','-of','csv=p=0',p])
 stamps=sorted(int(x) for x in pts.splitlines())
 assert len(stamps)==18581 and max(abs(x-i*1000) for i,x in enumerate(stamps))<24
 report['max_frame_timestamp_error_ms']=round(max(abs(x-i*1000) for i,x in enumerate(stamps))/24,3)
 print(report,flush=True)
 with open('decode.log','w') as f:
  sp.run(['ffmpeg','-hide_banner','-nostats','-xerror','-threads','3','-i',p,'-map','0:v','-map','0:a','-af','ebur128=peak=true','-f','null','-'],stderr=f,check=True)
 summary=Path('decode.log').read_text().split('Summary:')[-1]
 report['LUFS'],report['dBTP']=[float(re.search(k+r'\s+(-?[\d.]+)',summary)[1]) for k in ['I:','Peak:']]
 print(report,flush=True)
 assert report['dBTP']<=-1
 data={f:digest(f) for f in ['Inana-v2.3.mp4','Inana.en.srt','effects.wav','mix.wav','unscored.wav','music.wav','Inana-v2.3-audio.zip']}
 report['final_sha256']=data[p]
 Path('check.json').write_text(json.dumps(report,indent=2)+'\n')
 Path('SHA256SUMS').write_text(''.join(v+'  '+k+'\n' for k,v in data.items()))
if __name__=='__main__':verify()
