"""Compose the soundtrack against the edited speech clock. Existing recordings are read only."""
from pathlib import Path as P
import json,subprocess as sp,csv,sys,os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
W=P('../Work')
data=json.loads((W/'timeline.json').read_text());words=data['words'];dur=data['duration'];sr=48000
rng=np.random.default_rng(3001)
def pos(n,at='',off=0):
 if n==0:return off
 if str(n) not in words:return dur+off
 ws=words[str(n)]
 if at:return next(w['start'] for w in ws if w['text'].strip('.,?!').lower()==at.lower())+off
 return ws[0]['start']+off
def pcm(path):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(path),'-ac','1','-ar','48000','-f','f32le','-']),'<f4')
def asset(s):return pcm(next(P(s).glob('*.wav')))
N=int(round(dur*sr));mix=np.memmap(W/'bed.f32',mode='w+',shape=(N,2),dtype='f')
reg=[]
def place(label,time,x,db,pan=0,fi=.006,fo=.03,cap=10):
 a=round(time*sr)
 if a>=N or time<3.02:return
 x=x[:N-a].copy();n=len(x)
 if n<5:return
 scale=max(np.sqrt(np.mean(x*x)),abs(x).max()/cap,.0000001);x*=10**(db/20)/scale
 for section,f in [(x,fi),(x[::-1],fo)]:
  d=min(n,round(sr*f))
  if d:section[:d]*=np.sin(np.linspace(0,1.570796,d))**2
 for j in (0,1):mix[a:a+n,j]+=x*np.sqrt(1+(2*j-1)*pan)
 reg.append([round(time,3),label,round(n/sr,3),db,pan])
def noise(d,f):
 n=int(d*sr);size=max(3,int(f*d))
 return np.interp(np.arange(n),np.linspace(0,n-1,size),rng.normal(size=size)).astype('f')
def wind(a,b,level):
 while a<b-.15:
  d=min(12,b-a);z=np.arange(round(d*sr),dtype='f')/sr
  x=noise(d,370)+.23*noise(d,1800)
  x*=.77+.16*np.sin(z*1.27)+.07*np.sin(z*3.2)
  place('air',a,x,level,float(rng.uniform(-.22,.22)),min(d/2,1.1),min(d/2,1.4))
  a+=10.82
wind(3.08,min(dur,pos(179)),-51)
def clip(src,start,stop,db,offset=0,fi=1,fo=1,pan=0):
 if start>=dur:return
 end=min(stop,dur);x=asset(src);length=round((end-start)*sr)
 if length<100:return
 x=x[int(sr*offset):][:length]
 place(src,start,x,db,pan,fi,fo,6.3)
# Score entries are independent reprises. Leave threats, refusals and the final room to the voice.
for a,b,s,offset,db in [(0,6,'Score',0,-36),(9,14,'Sister',4,-36),(15,21,'Sister',42,-37),(28,33,'Score',64,-36),(38,45,'Sister',78,-35),(49,56,'Pursuit',0,-37),(63,69,'Sister',8,-37),(80,88,'Score',31,-38),(96,102,'Pursuit',42,-36),(104,108,'Sister',85,-37),(113,119,'Score',5,-36),(120,130,'Pursuit',12,-35),(132,134,'Pursuit',32,-35),(139,145,'Sister',50,-37),(148,151,'Pursuit',61,-35),(155,161,'Sister',81,-35),(165,172,'Score',43,-38)]:
 if a<=len(words):clip(s,pos(a,off=-.3) if a else 4.04,pos(b,off=.21),db,offset,1.3,2.2)
for a,b,s,offset,db,pan in [(7,11,'Marsh',1,-40,-.18),(12,14,'Water',1,-43,.18),(16,18,'Marsh',11,-43,.21),(18,19,'Embers',0,-39,.14),(22,24,'Flock',0,-36,-.32),(32,34,'Marsh',0,-44,-.17),(46,47,'Embers',2,-40,.1),(48,49,'Flock',4,-42,.22),(50,54,'Water',0,-39,-.16),(60,62,'Marsh',8,-41,.28),(73,74,'Water',0,-37,-.22),(77,79,'Marsh',0,-42,.23),(83,84,'Flock',0,-42,.16),(84,85,'Water',0,-37,-.22),(90,94,'Marsh',0,-43,-.15),(97,99,'Marsh',6,-45,.12),(131,133,'Marsh',9,-45,.21),(137,138,'Water',0,-39,.14),(152,153,'Water',0,-42,-.2),(157,158,'Flock',0,-40,.24),(168,171,'Embers',1,-38,.2)]:
 if a<=len(words):clip(s,pos(a,off=-.24),pos(b),db,offset,.34,.67,pan)
def fx(tag,a,off=0,db=-33,pan=0,at='',speed=1):
 if a>len(words):return
 s=pos(a,at,off)
 d,frequency,decay,air={'cup':(1.3,684,4,.08),'clay':(.48,329,12,.18),'chains':(.72,1320,9,.22),'step':(.23,97,25,.52),'hoof':(.16,206,31,.32),'bar':(.61,141,12,.28),'snap':(.22,581,25,.74),'hiss':(1.7,3150,2.1,1),'reeds':(1.9,2400,2,1),'wing':(.47,627,7,1),'cloth':(.78,1480,4,1),'rope':(.45,885,7,.95),'knock':(.43,201,14,.24)}[tag]
 q=np.arange(int(sr*d),dtype='f')/sr
 f=frequency*speed
 x=(np.sin(q*6.283*f)+.53*np.sin(q*6.283*f*1.462)+.24*np.sin(q*6.283*f*2.15))*(1-air)
 x+=air*(noise(d,frequency*2.8)+.29*noise(d,12340))
 x*=np.exp(-decay*q)
 if tag in ('wing','reeds','cloth','rope'):x*=np.sin(np.pi*q/d)**1.6
 if tag=='hiss':x*=1-np.exp(-31*q)
 place(tag,s,x,db,pan,.002,.061)
for a in [1,10,61,69,89,90,92,95,96,99,109,122,123,132,149,157,165,168]:
 if a>len(words):continue
 fast=a in (122,123,132,149,157)
 start=pos(a,'runs') if a==149 else pos(a)
 end=pos(a+1)
 for j,tm in enumerate(np.arange(start+.15,min(start+4.4,end-.05),.19 if fast else .48)):
  fx('hoof' if fast else 'step',a,tm-pos(a),-35 if fast else -39,-.34+.67*(tm-start)/(end-start),speed=rng.uniform(.86,1.19))
for a in [1,10,16,17,39,40,42,44,61,69,75,86,92,95,100,156,159]:
 fx('reeds',a,.02,-45,-.27)
 fx('cloth',a,.75,-46,.29)
for a in [4,14,29,32,50,59,62,64,67,74,76,85,87,104,107,113,129,140,146,149,158,160,166]:
 fx('cloth',a,.06,-41,.24)
for a in [47,52,53,110,113,119,120,121,128,129,130,145,149]:
 for j in range(3):fx('chains',a,.17+j*.097,-38-j,.19,speed=[.78,1.15,.89][j])
for a in [5,21,39,51,55,56,70,80,83,90,93,96,100,109,124,127,141,143,145,161,165,168]:
 fx('bar',a,-.13,-37,-.17)
for a in [18,46,171]:
 if a>len(words):continue
 until=pos(a+1) if a!=46 else pos(46,'where')
 offset=(until-pos(a))*.39
 fx('hiss',a,offset,-35,.18)
 clip('Water',pos(a)+offset,until,-36,0,.03,.25,-.1)
for j in range(5):fx('wing',21,j*.24,-40,-.45+.18*j,'bird',.75+j*.06)
for a in [19,170]:fx('snap',a,.45,-34,-.24,at='pulling' if a==19 else '')
for a in [20,174]:
 if a<=len(words):
  f=pos(a+1)-pos(a)
  fx('cup',a,f*.48,-33,.14);fx('clay',a,f*.88,-34,.24)
for a in [58,59,135,137,138]:fx('clay',a,.36,-38,-.18)
for a in [109,128]:fx('rope',a,.19,-36,.13);fx('rope',a,.81,-37,-.19)
for a in [133,140,143,145,169]:fx('knock',a,.24,-34,.13)
fx('bar',169,.76,-32,.19);fx('clay',175,.31,-37,-.24)
with open(W/'sound.csv','w') as f:
 w=csv.writer(f);w.writerow(['seconds','element','duration','target_rms_db','pan']);w.writerows(sorted(reg))
mix.flush()
print('entries',len(reg),'duration',dur)
