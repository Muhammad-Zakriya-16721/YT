"""Use quantized low energy cuts to open up sentence boundaries. Write paragraph and word clocks."""
import sys,json,re,wave,hashlib,csv,subprocess as sp,math
from pathlib import Path as P
import numpy as np
sys.path.insert(0,'../../../voice-studio')
from studio import subtitles as sub
sr=44100
V=P('../../../../Videos/Series 01/Ep 02')
def read(p):
 with wave.open(str(p),'rb') as f:
  assert f.getframerate()==sr and f.getnchannels()==1
  return np.frombuffer(f.readframes(f.getnframes()),'<i2').astype('f')/32768
def silent(n):return np.zeros(round(sr*n),'f')
def quiet(x,left,right):
 # 14 ms local energy minimum, with a slight central preference.
 L=max(0,round(left*sr));R=min(round(right*sr),len(x))
 if R-L<100:return (L+R)//2
 a=np.arange(L,R,44);energy=np.cumsum(np.r_[0,x[max(0,L-320):R+320].astype(float)**2]);b=a-max(0,L-320)
 rms=(energy[np.minimum(b+310,len(energy)-1)]-energy[np.maximum(0,b-310)])/610
 return int(a[np.argmin(rms+1.e-7*((a-(L+R)/2)/(R-L))**2)])
def tapered(a):
 a=a.copy();n=min(220,len(a)//2)
 if n:a[:n]*=np.linspace(0,1,n);a[-n:]*=np.linspace(1,0,n)
 return a
holds={3:.79,5:.8,6:1.2,8:.93,9:1.12,13:1.08,14:1.33,17:.88,19:.76,20:1.2,23:1.1,24:.82,25:.9,26:.93,27:1.11,28:1.47,29:.88,30:1.25,31:.88,34:.71,35:.95,38:.91,40:.85,41:1,42:.72,44:1,45:.76,48:.88,50:.83,55:1.03,56:.77,59:.91,63:1.06,67:.9,68:.84,71:.73,72:.75,74:.79,76:.81,79:.88,81:.79,82:1.04,84:.63,85:.73,87:.78,88:.92,91:.89,94:.81,96:.88,97:.9,98:.98,99:1.08,100:1.14,102:1,103:1.02,106:.86,107:.96,108:1,111:.82,113:1.06,116:.84,119:.78,121:.88,122:1.16,124:.75,126:.75,127:.94,129:.98,132:.83,133:.9,134:.81,138:1.13,139:1.57,140:.9,144:.96,145:1,146:1.08,149:.9,150:.76,151:.93,153:.83,156:1.05,157:.82,158:.88,160:.95,164:.77,166:1.1,167:1.38,168:1,169:.88,170:1,171:1.2,172:.99,173:1.09,174:1.47,175:.94,176:1.08,177:1.91,178:1.04,179:1.24,180:2.22,181:4.6}
def edit(limit=31):
 script=(V/'narration.txt').read_text().strip().split('\n\n')
 segments=list(csv.DictReader(open('segments.csv')))
 clock={};clips=[silent(10)];total=len(clips[0]);notes=[]
 for j,r in enumerate(segments[:limit],1):
  k=r['id'];file=P('takes/'+k+'.wav')
  if not file.exists():break
  rec=json.loads(file.with_suffix('.json').read_text())
  assert rec['sha256']==hashlib.sha256(file.read_bytes()).hexdigest()
  ws=json.loads(P('times/'+k+'/timings.json').read_text())['words']
  x=read(file);rate=len(ws)*60/rec['seconds']
  tempo=max(.925,min(1,183/rate))
  if tempo<1:
   x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(file),'-af','atempo=%.6f'%tempo,'-f','f32le','-']),'<f4')
   for w in ws:
    for fld in ('start','end'):w[fld]/=tempo
  block=int(.05*sr);level=np.sqrt(np.mean(x[:len(x)//block*block].reshape(-1,block)**2,axis=1))
  gain=.11/np.percentile(level,83)
  x=x*gain
  start=quiet(x,0,max(0,ws[0]['start']-.09))
  stop=quiet(x,min(len(x)/sr,ws[-1]['end']+.115),len(x)/sr)
  idx=0
  for n in range(int(r['first_paragraph']),int(r['last_paragraph'])+1):
   a=script[n-1].split();g=ws[idx:idx+len(a)]
   assert len(g)==len(a) and all(w['text'].lower().replace('’',"'")==s.lower().replace('’',"'") for w,s in zip(g,a)),(n,a,g)
   clock[str(n)]=[]
   for w,s in zip(g,a):
    w['text']=s;idx+=1
    clock[str(n)].append(dict(text=s,start=w['start']+(total-start)/sr,end=w['end']+(total-start)/sr))
    last=idx==len(ws);para=w is g[-1]
    if not last and not para and not s.endswith(('.','!','?')):continue
    t=w['end'];t2=ws[idx]['start'] if not last else stop/sr
    want=holds.get(n,.61) if para else .39
    if n==3 and not para:want=.68
    gap=max(0,want-(t2-t)-(.085 if last else 0))
    if not last and (gap<.045 or t2-t<.115):continue
    cut=stop if last else quiet(x,t+.042,t2-.035)
    if not last and np.max(abs(x[cut-132:cut+132]))>.024:continue
    piece=tapered(x[start:cut]);pause=silent(gap)
    clips.extend((piece,pause));total+=len(piece)+len(pause);start=cut
  assert idx==len(ws)
  notes.append([k,round(rate),round(tempo,4),round(gain,3),round(total/sr,3)])
 with wave.open('../Work/narrator.wav','wb') as f:
  f.setparams((1,2,sr,0,'NONE',''))
  for a in clips:
   a=a.copy();h=abs(a)>.82;a[h]=np.sign(a[h])*(.82+.17*np.tanh((abs(a[h])-.82)/.17))
   f.writeframesraw((a*32767).astype('<i2').tobytes())
 duration=math.ceil(total/sr*24)/24
 data=dict(words=clock,duration=duration,edits=notes)
 P('../Work/timeline.json').write_text(json.dumps(data,ensure_ascii=False))
 cues=[]
 for w in clock.values():
  cues.extend(sub.build_cues([sub.Word(**v) for v in w]))
 for j,c in enumerate(cues):
  limit=cues[j+1].start-.06 if j+1<len(cues) else duration-.2
  c.end=min(limit,max(c.end+.13,c.start+max(1,len(c.flat)/18)))
 for _ in range(3):
  for j,c in enumerate(cues):
   need=max(.92,len(c.flat)/19.8)-(c.end-c.start)
   if need>0:
    if j:
     prev=cues[j-1];edge=max(prev.start+max(.94,len(prev.flat)/19.8),prev.end-.22)
     c.start=min(c.start,max(edge+.048,c.start-min(.22,need)));prev.end=min(prev.end,c.start-.045)
    if j+1<len(cues):
     nxt=cues[j+1];edge=min(nxt.start+.17,nxt.end-max(.94,len(nxt.flat)/19.8))
     c.end=max(c.end,min(edge-.05,c.start+max(.94,len(c.flat)/19.8)));nxt.start=max(nxt.start,c.end+.045)
 assert ' '.join(c.flat for c in cues)==' '.join(' '.join(script[:len(clock)]).split())
 print(len(clock),duration,len(cues),sub.validate_cues(cues)[:12]);print(notes[-1])
 P('../Work/dream.srt').write_text(sub.to_srt(cues))
if __name__=='__main__':edit(int(sys.argv[1]) if len(sys.argv)>1 else 31)
