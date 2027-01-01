"""Prepare private side-by-side listens. Never replace the approved dialogue here."""
from pathlib import Path
import numpy as np,wave,json
from validate import validate
# Measured quiet points in V2.1 dialogue, milliseconds. Keep a pause between adjacent takes.
bounds=[(60,5510),(11850,16160),(70120,75880),(93860,96800),(118900,125760),(146090,154090),(155400,162880),(346180,351520),(365450,370050),(398350,407710),(411480,415450),(466800,470200),(509850,516510),(521310,524660),(576830,583930),(671900,687300),(687460,693320),(763550,772600)]
def source():
 with wave.open('../v2.1/dialogue.wav') as w:
  assert w.getparams()[:3]==(1,2,44100)
  audio=np.frombuffer(w.readframes(w.getnframes()),'<i2')
 jobs=json.loads(Path('pickups.json').read_text())
 assert len(jobs)==len(bounds)
 for j,(a,b) in zip(jobs,bounds):
  assert a<j['slots'][0][0] and b>j['slots'][-1][1]
  for pos in [a,b]:
   y=audio[round(44.1*pos)-441:round(44.1*pos)+441].astype(float)
   assert np.mean(y*y)<85**2
  yield j,a,b,audio[round(44.1*a):round(44.1*b)]
def level(x):
 y=x[:len(x)//882*882].astype(float).reshape(-1,882)
 return np.percentile(np.sqrt(np.mean(y*y,axis=1)),80)
if __name__=='__main__':
 takes=validate('Inana-v2.2-takes.zip')
 out=Path('audition');out.mkdir(exist_ok=True)
 for j,a,b,old in source():
  key=j['id'];raw=takes[key].astype(float)
  gain=min(level(old)/max(1,level(raw)),30000/np.max(abs(raw)))
  print(key,a,b,'available seconds',(b-a)/1000,'raw',len(raw)/44100,'audition gain',round(gain,3))
  with wave.open(str(out/(key+'.wav')),'wb') as f:
   f.setparams((1,2,44100,0,'NONE','NONE'))
   f.writeframes(old.tobytes()+bytes(44100)+np.rint(raw*gain).astype('<i2').tobytes())
