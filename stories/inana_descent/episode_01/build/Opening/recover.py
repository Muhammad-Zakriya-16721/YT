"""Restore the prior cut from the current video and the private differences file."""
import hashlib,sys,struct,gzip
from pathlib import Path
def blocks(master,delta):
 with master.open('rb') as m,gzip.open(delta,'rb') as d:
  while h:=d.read(12):
   pos,n=struct.unpack('<qI',h)
   if pos<0:yield d.read(n)
   else:m.seek(pos);yield m.read(n)
if __name__=='__main__':
 src=Path(__file__).resolve().parent
 master=src.parents[3]/'Videos/Series 01/Ep 01 - Inana/Inana-v2.4.mp4'
 out=Path(sys.argv[1])
 h=hashlib.sha256()
 with out.open('xb') as f:
  for b in blocks(master,src/'v23.delta.gz'):f.write(b);h.update(b)
 assert h.hexdigest()=='c9703b98f030b2c02acf90c4ab96369425f11e1aaa0bff4a53928b1cd5f295bc'
