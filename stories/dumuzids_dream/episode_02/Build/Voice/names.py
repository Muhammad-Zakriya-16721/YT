import json,wave,sys
import numpy as np
from pathlib import Path as P
names=sys.argv[1:]
pieces=[]
for f in sorted(P('times').glob('*/timings.json')):
 k=f.parent.name
 if not P("takes",k+".wav").exists():continue
 with wave.open('takes/'+k+'.wav') as a:x=np.frombuffer(a.readframes(a.getnframes()),'<i2')
 for j,w in enumerate(json.loads(f.read_text())['words']):
  if w['text'].lower().strip('.,?!').split('’')[0] in names:
   print(k,j,w['text'],round(w['end']-w['start'],2))
   pieces.extend([x[max(0,int((w['start']-.065)*44100)):int((w['end']+.095)*44100)],np.zeros(10000,'<i2')])
with wave.open('../Work/names.wav','wb') as f:
 f.setparams((1,2,44100,0,'NONE',''));f.writeframes(np.concatenate(pieces).tobytes())
