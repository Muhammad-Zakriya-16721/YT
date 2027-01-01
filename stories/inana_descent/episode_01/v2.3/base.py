"""Rebuild two deterministic sound beds with selected events muted, preserving RNG order."""
import csv,wave
from pathlib import Path
import numpy as np
R=44100
spans=[(int(x['source_in']),int(x['source_out_exclusive'])) for x in csv.DictReader(open('../prototype/timeline.csv'))]
def save(name,x):
 with wave.open(name,'wb') as w:
  w.setparams((2,2,R,0,'NONE','NONE'))
  for a in range(0,len(x),441000):
   y=x[a:a+441000]
   assert abs(y).max()<1
   w.writeframes(np.rint(y*32768).astype('<i2').tobytes())
p=Path('../prototype/foley.py').read_text()
p=p[p.index('from math'):p.index("with open('sound.csv'")].replace("assert Path('02-voice.mp4').exists()","").replace(' ref=0'," if name=='apple leaves':level=0\n ref=0")
exec(p)
stem=np.rint(bus*32768)/32768
del bus
with wave.open('../prototype/effects.wav') as f:
 old=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2)/32768
delta=np.flatnonzero(np.any(old!=stem,axis=1))/R
assert delta.min()>32 and delta.max()<47
s=Path('../v2/sound.py').read_text()
s=s[s.index('fx=np.zeros'):s.index("with open('sound.csv'")].replace('len(voice)','34143143')
s=s[:s.index('with wave.open(')]+s[s.index("for row in csv.DictReader"):]
s=s.replace(' log.append((round(at',""" if tag in ('drum','imagined fracture','stylus','sliding bolt') or (tag=='timber' and 217<=at<=284 or tag=='timber' and at>764) or (tag=='cloth' and at in (231.77,303.1)) or (tag=='beads' and at>250) or (tag=='water' and at>499):level=0
 log.append((round(at""")
exec(s)
save('base.wav',fx)
with wave.open('../v2.2/effects.wav') as w,wave.open('base.wav') as f:
 for i in range(775):
  a=w.readframes(R);b=f.readframes(R)
  if not any(lo<=i<=hi for lo,hi in [(50,53),(140,142),(217,220),(229,233),(254,258),(263,267),(270,272),(275,277),(282,285),(303,305),(332,336),(499,502),(627,642),(763,766)]):assert a==b,i
print('Unrelated seconds match V2.2')
