"""Prove that untouched dialogue and captions match the last cut."""
from pathlib import Path
import wave,re,json
import numpy as np
from audition import bounds
from script import ms
def speech(p):
 with wave.open(p) as f:
  assert f.getparams()[:3]==(1,2,44100)
  return np.frombuffer(f.readframes(f.getnframes()),'<i2')
a=speech('../v2.1/dialogue.wav');b=speech('dialogue.wav')
assert len(a)==len(b)
last=0
for start,end in bounds:
 i,j=round(start*44.1),round(end*44.1)
 assert np.array_equal(a[last:i],b[last:i]) and not np.array_equal(a[i:j],b[i:j])
 last=j
assert np.array_equal(a[last:],b[last:])
caps=Path('Inana.en.srt').read_text().strip().split('\n\n')
prev=0;minimum=9999;edits=set()
for row in json.loads(Path('pickups.json').read_text()):
 for j in range(len(row['slots'])):edits.add(int(row['id'][1:])+j)
for n,(orig,now) in enumerate(zip(Path('../v2.1/Inana.en.srt').read_text().strip().split('\n\n'),caps,strict=True),1):
 i,t,*lines=now.splitlines();start,end=map(ms,t.split(' --> '))
 assert int(i)==n and start>=prev and end>start and len(lines)<=2 and max(map(len,lines))<=42
 if n not in edits:assert orig==now
 prev=end;minimum=min(minimum,end-start)
assert minimum>=1000 and prev<774209 and len(caps)==267
assert not re.search(r'\b(gods?|goddess|divine|praise)\b',Path('Inana.en.srt').read_text(),re.I)
print(dict(samples=len(b),regions=len(bounds),untouched_captions=len(caps)-len(edits),min_ms=minimum,peak=round(float(abs(b.astype(float)).max()/32768),4)))
