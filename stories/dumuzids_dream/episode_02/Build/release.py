"""Run after batch.py signals Ready. Publish into the local episode directory only."""
from pathlib import Path as P
import json,subprocess as sp,hashlib,re,shutil,os,sys
os.environ['OPENBLAS_NUM_THREADS']='1'
V=P('../../../Videos/Series 01/Ep 02').resolve();W=P('Work').resolve()
d=json.loads((W/'timeline.json').read_text());w=d['words'];duration=d['duration']
assert len(w)==181
def run(args,cwd=W):sp.run(args,cwd=cwd,check=True)
def cap(args):return sp.check_output(args,cwd=W)
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
if '--verify' not in sys.argv:
 run(['python3','pickups.py'],'Voice');run(['python3','mix.py'],'Sound');run(['bash','master.sh'],'Sound')
 run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','1','-i','pictures.txt','-i','master.wav','-i','dream.srt','-map','0:v:0','-map','1:a:0','-map','2:s:0','-c:v','copy','-c:a','aac','-b:a','256k','-ar','48000','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata:s:s:0','handler_name=English','-metadata:s:a:0','language=eng','-metadata','title=Dumuzid’s Dream | The Shepherd Who Dreamed His Own Death','-disposition:s:0','0','-movflags','+faststart','candidate.mp4'])
file=W/'candidate.mp4'
m=json.loads(cap(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(file)]))
video,audio,sub=m['streams']
assert (video['width'],video['height'],video['avg_frame_rate'],video['pix_fmt'])==(1920,1080,'24/1','yuv420p')
assert int(video['nb_frames'])==round(duration*24)
assert audio['channels']==2 and audio['sample_rate']=='48000' and audio['codec_name']=='aac'
assert abs(float(audio['duration'])-duration)<.055
assert sub['disposition']['default']==0 and sub['tags']['language']=='eng'
run(['ffmpeg','-v','error','-xerror','-threads','2','-i',str(file),'-map','0:v','-map','0:a','-f','null','-'])
assert not any(cap(['ffmpeg','-v','error','-i',str(file),'-t','3','-map','0:a','-f','s16le','-']))
srt=(W/'dream.srt').read_text()
out=cap(['ffmpeg','-v','error','-i',str(file),'-map','0:s','-f','srt','-']).decode()
def parse(s):
 l=[]
 for b in s.strip().split('\n\n'):
  idx,pair,*lines=b.splitlines()
  def tm(t):
   h,m,s,ms=map(int,re.split('[:,]',t))
   return h*3600+m*60+s+ms/1000
  a,z=map(tm,pair.split(' --> '));assert a<z<=duration and len(lines)<=2 and max(map(len,lines))<=42
  if l:assert a>=l[-1][1]
  l.append((a,z,' '.join(lines)))
 return l
c=parse(srt);other=parse(out)
assert len(c)==len(other) and all(abs(a-b)<.003 and abs(e-f)<.003 and s==r for (a,e,s),(b,f,r) in zip(c,other))
assert ' '.join(z[2] for z in c)==' '.join((V/'narration.txt').read_text().split())
measure=sp.run(['ffmpeg','-hide_banner','-i',str(file),'-map','0:a','-af','loudnorm=I=-16:TP=-1.5:LRA=10:print_format=json','-f','null','-'],capture_output=True,check=True).stderr.decode()
level=json.loads(measure.split('[Parsed_loudnorm')[-1].split(']',1)[1]);assert float(level['input_tp'])<=-.8 and -17<float(level['input_i'])<-15
print('PASS',duration,video['nb_frames'],len(c),level)
meta=dict(duration=duration,frames=int(video['nb_frames']),cues=len(c),peak=level['input_tp'],lufs=level['input_i'],cps=round(max(len(s)/(b-a) for a,b,s in c),2),sound=len((W/'sound.csv').read_text().splitlines())-1,sha256=digest(file))
(W/'checks.json').write_text(json.dumps(meta,indent=2))
for origin,dest in [(file,V/'Dumuzid.mp4'),(W/'dream.srt',V/'Dumuzid.en.srt')]:
 if dest.exists() and digest(dest)!=digest(origin):raise FileExistsError(dest)
 if not dest.exists():shutil.copyfile(origin,dest)
 assert digest(dest)==digest(origin)
