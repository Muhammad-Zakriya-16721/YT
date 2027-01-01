"""Disable default playback of the single English timed-text track in our MP4s."""
from assemble import probe
def atoms(f,a,end):
 while a+8<=end:
  f.seek(a)
  size=int.from_bytes(f.read(4),'big');kind=f.read(4)
  assert size>=8 and a+size<=end
  yield kind,a+8,a+size
  a+=size
def single(f,a,b,k):
 pos,=[(x,y) for kind,x,y in atoms(f,a,b) if kind==k]
 return pos
for p in ('02-dialogue.mp4','Inana-v2.1-review.mp4'):
 v,a,s=probe(p)
 assert s['codec_name']=='mov_text' and s['tags']['language']=='eng'
 with open(p,'r+b') as f:
  movie=single(f,0,f.seek(0,2),b'moov')
  tracks=[(x,y) for kind,x,y in atoms(f,*movie) if kind==b'trak']
  assert len(tracks)==3
  mdia=single(f,*tracks[2],b'mdia')
  h,_=single(f,*mdia,b'hdlr')
  f.seek(h+8);assert f.read(4) in (b'sbtl',b'text',b'subt')
  h,_=single(f,*tracks[2],b'tkhd')
  f.seek(h+3);flags=f.read(1)[0]
  f.seek(h+3);f.write(bytes([flags&254]))
 assert probe(p)[2]['disposition']['default']==0
