"""Lock clean dialogue, then mix original foley. Run from this directory."""
import wave,csv,re,sys,subprocess as sp
import numpy as np
from pathlib import Path
from film import spans
R=44100
def cut(w):
 with wave.open(w) as s:
  assert s.getsampwidth()==2 and s.getframerate()==R
  pieces=[]
  for a,b in spans:
   s.setpos(round(a*R/24))
   x=np.frombuffer(s.readframes(round(b*R/24)-round(a*R/24)),'<i2').reshape(-1,s.getnchannels()).astype(float)/32768
   target=round((b-a)*R/24)
   if len(x)!=target:x=np.pad(x,((0,max(0,target-len(x))),(0,0)))[:target]
   n=990
   for side in (x,x[::-1]):side[:n]*=np.sin(np.linspace(0,np.pi/2,n))[:,None]**2
   pieces.append(x)
  arr=np.concatenate(pieces)
  assert len(arr)==65*R
  return arr
def wav(name,x):
 assert np.max(abs(x))<.99999
 with wave.open(name,'wb') as out:
  out.setparams((x.shape[1],2,R,0,'NONE','NONE'));out.writeframes(np.rint(x*32768).astype('<i2').tobytes())
def ff(*args):sp.run(['ffmpeg','-nostdin','-v','error','-y',*args],check=True)
def mux(pic,sound,out):
 ff('-i',pic,'-i',sound,'-i','proof.en.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-aac_coder','fast','-b:a','256k','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata:s:a:0','language=eng','-disposition:s:0','0','-movflags','+faststart',out)
def stamp(x):
 m,ms=divmod(round(x*1000),60000);s,ms=divmod(ms,1000)
 return f'00:{m:02}:{s:02},{ms:03}'
def secs(st):
 a,b,c,d=map(int,re.split('[:,]',st));return a*3600+b*60+c+d/1000
def captions():
 cues=[];s=0
 with open('timeline.csv','w') as sheet:
  w=csv.writer(sheet,lineterminator='\n')
  w.writerow(['sequence','source_in','source_out_exclusive','proof_in','proof_out_exclusive','source_time','proof_time'])
  for tag,(a,b) in zip('ABCD',spans):
   w.writerow([tag,a,b,s,s+b-a,stamp(a/24),stamp(s/24)])
   for cue in Path('../film/Inana.en.srt').read_text().strip().split('\n\n'):
    _,period,*text=cue.splitlines()
    left,right=map(secs,period.split(' --> '))
    if right<=a/24 or left>=b/24:continue
    assert left>=a/24 and right<=b/24
    dt=(s-a)/24
    cues.append(f'{len(cues)+1}\n{stamp(left+dt)} --> {stamp(right+dt)}\n'+'\n'.join(text))
   s+=b-a
 assert cues[4].endswith('\nThen') and cues[5].endswith('from the throne.')
 cues[4:6]=[cues[4].split(' --> ')[0]+' --> '+cues[5].split(' --> ')[1].splitlines()[0]+'\nThen Inana makes her sister\nget up from the throne.']
 cues=[str(i+1)+'\n'+c.split('\n',1)[1] for i,c in enumerate(cues)]
 Path('proof.en.srt').write_text('\n\n'.join(cues)+'\n')
def mix(x):
 # identical voice path for both comparisons
 return .88*np.tanh(x*1.94)
if __name__=='__main__':
 assert Path('01-silent.mp4').exists()
 vo=cut('../audio/03-review/Inana-dialogue-v1.wav')
 captions()
 wav('clean.wav',np.repeat(mix(vo),2,axis=1))
 mux('01-silent.mp4','clean.wav','02-voice.mp4')
