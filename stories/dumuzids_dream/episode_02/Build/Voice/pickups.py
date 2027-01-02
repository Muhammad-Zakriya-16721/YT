"""Same-narrator word pickups. Preserve frame count, timing and every source take."""
from pathlib import Path as P
import json,wave
import numpy as np
W=P('../Work')
d=json.loads((W/'timeline.json').read_text());ws=d['words']
with wave.open(str(W/'narrator.wav')) as f:
 fmt=f.getparams();x=np.frombuffer(f.readframes(fmt.nframes),'<i2').astype('f')
sr=fmt.framerate
def get(n,key,j=0):
 return [w for w in ws[str(n)] if w['text'].strip('.?!,').lower()==key][j]
def use(n,src,key='dumuzid',j=0):
 a=get(n,key);b=get(src,key,j)
 l=round(sr*a['start']);r=round(sr*a['end']);p=round(sr*b['start']);q=round(sr*b['end'])
 extra=round(sr*.042)
 old=x[l:r].copy()
 y=x[p-extra:q+extra].copy()
 ratio=(r-l)/(q-p)
 # Keep most of the source duration where the gap can accommodate the onset.
 if ratio<.97:
  l-=min(q-p-(r-l),round(.092*sr));ratio=(r-l)/(q-p)
 if not .94<ratio<1.10:
  raise ValueError((n,ratio))
 y=np.interp(np.linspace(0,len(y)-1,r-l+2*extra),np.arange(len(y)),y)
 gain=np.clip(np.std(old)/np.std(y),.75,1.19)
 a0=l-extra;b0=r+extra
 fade=np.minimum(1,np.minimum(np.arange(len(y)),np.arange(len(y))[::-1])/(extra*.75))
 x[a0:b0]=x[a0:b0]*(1-fade)+y*gain*fade
 print(n,src,round(a['start'],2),round(gain,2),round(ratio,3))
use(60,7,'dumuzid’s')
use(61,29)
with wave.open(str(W/'corrected.wav'),'wb') as f:
 f.setparams(fmt);f.writeframes(np.clip(x,-32767,32767).astype('<i2').tobytes())
