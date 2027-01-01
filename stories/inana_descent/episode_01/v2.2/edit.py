"""Fit approved takes into measured V2.1 pauses. All offsets in milliseconds."""
from audition import source,validate
from script import cue,ms
from pathlib import Path
import subprocess as sp, json,numpy as np,wave
R=44100
def ix(t):return round(t*44.1)
# key, start of WAV, tempo, internal boundaries on raw take with extra hold, caption ranges
plan={
1:(90,1,[],[(200,3010),(3200,5290)]),
6:(12050,.97,[],[(12150,15670)]),
26:(70290,.97,[(1830,120)],[(70410,72220),(72370,75410)]),
34:(93960,1,[],[(94060,96700)]),
43:(119080,.98,[],[(119180,122520),(122570,125220)]),
52:(146200,.99,[(1670,130),(3530,75)],[(146310,147990),(148070,149920),(150040,151800),(151990,153840)]),
57:(155440,1,[],[(155560,158130),(158270,162400)]),
122:(346330,.98,[],[(346460,348640),(348820,350980)]),
128:(365760,.96,[],[(365850,369600)]),
141:(398400,1.02,[],[(398510,401760),(401800,404410),(404620,407600)]),
145:(411560,1,[],[(411690,415290)]),
161:(466960,.98,[],[(467070,469910)]),
178:(510020,.965,[],[(510110,513860),(513900,515990)]),
182:(521380,1.045,[],[(521480,524590)]),
201:(576990,.98,[(1710,160),(4030,170)],[(577050,578780),(578960,581260),(581470,583540)]),
235:(672045,.975,[(4350,460),(8650,770)],[(672120,676520),(677070,681370),(682280,686690)]),
238:(687500,1.01,[],[(687600,689810),(689960,691730),(691820,693250)]),
265:(763780,.955,[(4640,1080)],[(763880,764970),(765010,768670),(769890,772040)])}
def tempo(x,t):
 cmd=['ffmpeg','-v','error','-f','f32le','-ar','44100','-ac','1','-i','-','-af','atempo='+str(t),'-f','f32le','-']
 return np.frombuffer(sp.check_output(cmd,input=x.astype('<f4').tobytes()),'<f4').astype(float)
def edge(x,n=360):
 for y in (x,x[::-1]):y[:n]*=np.sin(np.linspace(0,np.pi/2,n))**2
 return x
def loud(x):
 cmd=['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar','44100','-ac','1','-i','-','-af','loudnorm=print_format=json','-f','null','-']
 s=sp.run(cmd,input=x.astype('<f4').tobytes(),stderr=sp.PIPE,check=True).stderr.decode()
 return float(json.loads(s[s.rindex('{'):])['input_i'])
def main():
 with wave.open('../v2.1/dialogue.wav') as w:
  params=w.getparams();mix=np.frombuffer(w.readframes(w.getnframes()),'<i2').copy()
 takes=validate('Inana-v2.2-takes.zip')
 caps=Path('Inana.preview.en.srt').read_text().strip().split('\n\n')
 rows=[]
 for j,a,b,old in source():
  k=j['id'];i=int(k[1:]);start,t,holds,cues=plan[i]
  x=takes[k].astype(float)/32768
  if i==182:
   # Shorten intake before Enki while retaining the onset.
   x=np.r_[edge(x[:ix(945)].copy()),edge(x[ix(1190):].copy())]
  for at,hold in reversed(holds):
   x=np.r_[edge(x[:ix(at)].copy()),np.zeros(ix(hold)),edge(x[ix(at):].copy())]
  if t!=1:x=tempo(x,t)
  length=ix(b)-ix(start)
  if len(x)>length:
   assert max(abs(x[length:]))<.012,(k,len(x)-length)
   x=x[:length]
  edge(x,660)
  target=loud(old.astype(float)/32768)
  gain=min(np.clip(target,-22.7,-21.1)-loud(x),20*np.log10(.93/max(abs(x))))
  x*=10**(gain/20)
  assert start>=a and len(x)<=length
  mix[ix(a):ix(b)]=0
  mix[ix(start):ix(start)+len(x)]=np.rint(x*32768).astype('<i2')
  assert len(cues)==len(j['slots'])
  for n,((s,e),(_,_,line)) in enumerate(zip(cues,j['slots']),i):
   caps[n-1]=cue(n,s,e,line)
  rows.append([k,a,b,start,t,round(gain,2),round(loud(x),2)])
  print(rows[-1],flush=True)
 prev=0
 for cap in caps:
  s,e=map(ms,cap.splitlines()[1].split(' --> '))
  assert prev<=s and e-s>=1000,cap
  prev=e
 assert ' '.join(' '.join(c.splitlines()[2:]) for c in caps).split()==Path('narration.txt').read_text().split()
 Path('Inana.en.srt').write_text('\n\n'.join(caps)+'\n')
 Path('edit.csv').write_text('id,in_ms,out_ms,wav_start_ms,tempo,gain_db,LUFS\n'+''.join(','.join(map(str,row))+'\n' for row in rows))
 with wave.open('dialogue.wav','wb') as w:w.setparams(params);w.writeframes(mix.tobytes())
if __name__=='__main__':main()
