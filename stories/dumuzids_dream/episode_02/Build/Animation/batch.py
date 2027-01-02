"""Start from Animation/. Render only ranges closed by the next aligned paragraph."""
import os,subprocess as sp,time,json,hashlib
from pathlib import Path as P
os.environ['OPENBLAS_NUM_THREADS']='1'
W=P('../Work')
def digest(b):return hashlib.sha256(b).hexdigest()
source=b''.join(P(p).read_bytes() for p in ['dream.py','shots.txt','render.py','../Voice/edit.py','../../Ep 01 - Inana/Animation/scene.py'])
prev=0;items=[]
for n in [5,9,13,17,21,25,28,31]:
 key=f'DR{n:02}'
 while not P('../Voice/takes/'+key+'.wav').exists():time.sleep(20)
 time.sleep(1)
 sp.run(['python3','edit.py',str(n)],cwd='../Voice',check=True)
 d=json.loads((W/'timeline.json').read_text())
 stop=round(d['duration']*24) if n==31 else int((d['words'][str(len(d['words']))][0]['start']-.13)*24)
 path=W/f'picture{n:02}.mp4';flag=path.with_suffix('.sha256')
 sig=digest(source+json.dumps(d).encode()+str(prev).encode())
 if not flag.exists() or sig!=flag.read_text() or not path.exists():
  sp.run(['python3','render.py',str(prev),str(stop),str(path)],check=True)
  frames=int(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0',str(path)]))
  assert frames==stop-prev
  flag.write_text(sig)
 items.append("file '"+path.name+"'")
 prev=stop
(W/'pictures.txt').write_text('\n'.join(items)+'\n')
print('Ready',prev,flush=True)
