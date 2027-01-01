import numpy as np,wave,subprocess,re
from pathlib import Path
def load(i):
 with wave.open(f'01-originals/takes/IN01-{i:02}.wav') as w:return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)/32768
def gaps(x,db=-43,minimum=.13):
 e=(x[:len(x)//441*441].reshape(-1,441)**2).mean(1)<10**(db/10)
 a=np.flatnonzero(np.diff(np.r_[0,e,0])).reshape(-1,2)/100
 return [(round((i+j)/2,2),round(j-i,2)) for i,j in a if j-i>=minimum-.001]
if __name__=='__main__':
 for i in range(1,24):
  x=load(i)
  print(i, ' '.join('%g/%d'%(t,round(d*100)) for t,d in gaps(x)))
