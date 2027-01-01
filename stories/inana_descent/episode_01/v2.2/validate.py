"""Verify private audio delivery without extracting untrusted archive paths."""
from pathlib import Path
import zipfile,hashlib,json,wave,io
import numpy as np
def validate(src):
 expected=Path('pickups.json').read_bytes()
 takes={}
 with zipfile.ZipFile(src) as z:
  assert len(z.namelist())==38 and len(set(z.namelist()))==38
  assert sum(p.file_size for p in z.infolist())<128*1024**2
  assert z.testzip() is None and z.read('pickups.json')==expected and z.read('installed.txt')
  for j in json.loads(expected):
   k=j['id'];meta=json.loads(z.read(k+'.json'));data=z.read(k+'.wav')
   assert all(meta[a]==b for a,b in j.items()) and meta['seed']==1234
   assert hashlib.sha256(data).hexdigest()==meta['sha256']
   with wave.open(io.BytesIO(data)) as w:
    assert w.getparams()[:3]==(1,2,44100)
    x=np.frombuffer(w.readframes(w.getnframes()),'<i2')
    assert len(x)==w.getnframes() and x.any() and abs(len(x)/44100-meta['seconds'])<.001
   print(k,round(meta['seconds'],2),'s', 'stopped' if meta['stopped'] else 'CHECK STOP',round(meta['peak'],3))
   takes[k]=x
 print('Archive SHA256',hashlib.sha256(Path(src).read_bytes()).hexdigest())
 return takes
if __name__=='__main__':validate('Inana-v2.2-takes.zip')
