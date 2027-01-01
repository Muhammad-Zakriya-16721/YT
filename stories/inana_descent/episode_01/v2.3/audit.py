"""Check this episode's private batch against the pinned Colab job list."""
from pathlib import Path
import hashlib,zipfile,json,io,wave,csv
import numpy as np
def digest(data):return hashlib.sha256(data).hexdigest()
def main():
 code=Path('colab.py').read_bytes()
 assert digest(code)=='fc10c6dea13214da2fad21193199efcc6760152cf7d44a90d35cbb4ca14feef6'
 ns={}
 exec("rev="+code.decode().split("\nrev=",1)[1].split('worker=r')[0],ns)
 jobs=ns['jobs']
 path=Path('Inana-v2.3-audio.zip')
 print(path.stat().st_size,digest(path.read_bytes()))
 out=Path('audio');out.mkdir(exist_ok=True)
 rows=[];seen=set()
 with zipfile.ZipFile(path) as z:
  assert len(z.namelist())==42 and set(z.namelist())=={j[0]+e for j in jobs for e in ('.wav','.json')}
  assert sum(p.file_size for p in z.infolist())<240000000 and z.testzip() is None
  for name,dur,seed,at,prompt in jobs:
   model='small-sfx' if (name,dur,seed,at,prompt) in ns['fx'] else 'small-music'
   m=json.loads(z.read(name+'.json'));data=z.read(name+'.wav')
   checksum=digest(data)
   assert checksum==m['sha256'] and checksum not in seen
   seen.add(checksum)
   for key,val in dict(model=model,source=ns['rev'],duration=dur,seed=seed,at=at,prompt=prompt,steps=8,cfg_scale=1.0,batch=1,precision='float32',device='cuda').items():
    assert m[key]==val,(name,key)
   with wave.open(io.BytesIO(data)) as f:
    r=f.getframerate();c=f.getnchannels()
    assert r==m['sample_rate'] and f.getsampwidth()==3 and c==2 and f.getnframes()==dur*r
    raw=np.frombuffer(f.readframes(dur*r),np.uint8).reshape(-1,3).astype(np.int32)
    x=((raw[:,2]<<24)|(raw[:,1]<<16)|(raw[:,0]<<8)).reshape(-1,c).astype(float)/2**31
    assert len(x)==r*dur and np.isfinite(x).all() and np.max(abs(x))>1e-5
    peak=abs(x).max();full=(abs(x)>=1-2**-23).sum()
    rms=np.sqrt((x*x).mean());corr=np.corrcoef(x.T)[0,1]
    t=abs(x).argmax()//c/r
    print(name,dur,r,'peak',round(20*np.log10(peak),2),'full',full,'rms',round(20*np.log10(rms),1),'corr',round(corr,2),'at',round(t,3))
    rows.append([name,model,m['checkpoint'],seed,dur,r,round(20*np.log10(peak),2),full,round(20*np.log10(rms),2),round(corr,3),round(t,3),checksum])
    p=out/(name+'.wav')
    if p.exists():assert digest(p.read_bytes())==checksum
    else:p.write_bytes(data)
 with open('audit.csv','w') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow('take model checkpoint seed seconds Hz peak_dBFS full_scale_samples RMS_dBFS stereo_correlation peak_time sha256'.split());w.writerows(rows)
if __name__=='__main__':main()
