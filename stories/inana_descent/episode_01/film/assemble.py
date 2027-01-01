from motion import read,total,F
from pathlib import Path
import subprocess as sp, csv,json,wave
def run(*cmd):
 sp.run(['ffmpeg','-v','error','-xerror','-nostdin','-y',*cmd],check=True)
def probe(p):
 return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams']
s=read()
with open('reel.txt','w') as reel,open('edit.csv','w') as edit:
 w=csv.writer(edit,lineterminator='\n')
 w.writerow(['shot','frame_in','frame_out_exclusive','seconds','plate','treatment','text'])
 for i,a,b,n,x,y,z,m,t in s:
  p=Path(f'cuts/{a:05}.mp4')
  assert p.with_suffix('.ok').exists(),(i,p)
  st=probe(p)[0]
  assert int(st['nb_frames'])==b-a and st['r_frame_rate']=='24/1',(p,st)
  print("file '"+str(p)+"'",file=reel)
  w.writerow([i,a,b,round(a/F,4),n,m,t])
run('-f','concat','-safe','0','-i','reel.txt','-c','copy','-movflags','+faststart','01-picture.mp4')
pic=probe('01-picture.mp4')
assert len(pic)==1 and int(pic[0]['nb_frames'])==total
wav='../audio/03-review/Inana-dialogue-v1.wav'
with wave.open(wav) as v:
 assert abs(v.getnframes()/v.getframerate()-total/F)<.5/F
print('Silent picture',total,flush=True)
run('-i','01-picture.mp4','-i',wav,'-i','Inana.en.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-b:a','192k','-c:s','mov_text','-metadata:s:s:0','language=eng','-disposition:s:0','0','-movflags','+faststart','02-dialogue.mp4')
v,a,c=probe('02-dialogue.mp4')
assert abs(float(v['duration'])-float(a['duration']))<1/F
print('Narrated',v['duration'],a['duration'],flush=True)
