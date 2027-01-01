"""Original non-musical sound design. All event times relative to locked picture."""
import numpy as np, wave, csv,subprocess
from pathlib import Path
assert Path('02-dialogue.mp4').exists()
R=44100
with wave.open('../audio/03-review/Inana-dialogue-v1.wav') as w:
 voice=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('float32')/32768
fx=np.zeros((len(voice),2),'float32')
rng=np.random.default_rng(2167)
log=[]
def air(n,lo,hi):
 f=np.fft.rfftfreq(n,1/R)
 a=np.fft.rfft(rng.normal(size=n))
 y=np.fft.irfft(a*(1-np.exp(-(f/lo)**4))*np.exp(-(f/hi)**2),n)
 return y/y.std()
def hit(modes,sec=1.2):
 t=np.arange(round(R*sec))/R
 x=sum(a*np.sin(2*np.pi*f*(t+.002*(1-np.exp(-90*t))))*np.exp(-k*t) for f,a,k in modes)
 return (x+.23*air(len(t),200,2100)*np.exp(-95*t))*(1-np.exp(-1800*t))*np.minimum(1,(sec-t)*60)
def sweep(d,lo,hi):
 t=np.arange(round(d*R))/R
 return air(len(t),lo,hi)*np.sin(np.pi*t/d)**2*(1+.2*np.sin(38*t))
def add(at,signal,level,pan,tag,room=.5):
 log.append((round(at,3),tag,level,pan))
 y=signal*level/np.max(np.abs(signal))
 for k in range(2):
  idx=round(at*R)
  fx[idx:idx+len(y),k]+=y*(1+pan*(2*k-1))
  for d in rng.uniform(.03,.68,60):
   j=idx+round(d*R)
   fx[j:j+len(y),k]+=y*rng.choice([-1,1])*room*.14*np.exp(-4.5*d)
# Different spaces, breathing between lines. Quiet over the verdict and the plea.
for start,end,lo,hi,level,tag in [
 (4,21.4,90,540,.003,'terrace'),(22.6,30.9,52,218,.005,'shadow'),
 (60.5,82,140,900,.003,'reeds'),(96.9,108,90,380,.0027,'air'),
 (165.8,194.7,56,293,.005,'threshold'),(195,228,65,260,.0036,'hall'),
 (229.8,283.44,64,357,.004,'gates'),(334,354,124,726,.003,'outside'),
 (363,386,116,655,.003,'bank'),(397,411,87,340,.003,'water house'),
 (424,465,67,321,.0038,'chamber'),(474.2,483.6,151,1150,.0035,'river'),
 (489,503.5,75,285,.0032,'revival'),(518,556.2,60,223,.0046,'ascent'),
 (560,572,90,550,.0028,'dust'),(589.6,621,100,587,.0028,'plain'),
 (622.3,626.23,160,1080,.003,'orchard'),(660.26,671,60,318,.003,'shadow'),
 (677,693.6,110,820,.0036,'reeds'),(699,723,70,393,.0025,'dusk'),
 (727,744,65,249,.003,'depth'),(756.95,774,79,481,.003,'chamber')]:
 log.append((start,tag,level,0))
 n=round((end-start)*R)
 t=np.arange(n)/R
 env=np.minimum(1,np.minimum(t,end-start-t)/1.1)*level*(.85+.18*np.sin(t*1.55)+.11*np.sin(t*3))
 mono=air(n,lo,hi)*env
 for k in range(2):
  fx[round(start*R):round(start*R)+n,k]+=mono+.36*air(n,lo,hi)*env
wood=[(122,.84,14),(245,.56,27),(427,.36,39)]
# One action, one contact. Leave the door light on the visitors' passage.
for j,t in enumerate([173.32,217.8,229.91,254.23,263.39,270.08,275.74,283.23,520.25,764.25]):
 scale=rng.uniform(.81,1.18)
 add(t,hit([(a*scale,b,c)for a,b,c in wood]),.081 if j<3 else .054,(-1)**j*.19,'timber',.74)
for t in [217.21,229.37,282.69,763.67]:
 add(t,sweep(.61,132,1250),.036,-.13,'sliding bolt')
for t in [9.7,83.04,96.9,120,171.9,231.77,303.1,337.5,428.22,479.82,501.58,565.17,573.24,594,609.44,689.7,707.22]:
 add(t,sweep(.86,480,4900),.018,.23,'cloth',.15)
for t in [86.16,208.62,256.37,265.32]:
 for j in range(2 if t>260 else 3):
  v=rng.uniform(.84,1.25)
  add(t+j*.117,hit([(1432*v,.7,58),(2112*v,.53,82)],.24),.025/(1+j*.6),.18,'beads',.19)
add(271.24,hit([(357,1,21),(610,.33,18)]),.037,-.21,'pectoral')
add(277.58,hit([(952,1,23),(1950,.4,32)]),.036,.3,'ring')
add(140.94,hit([(334,1,40),(954,.7,64),(1824,.6,50)]),.078,0,'imagined fracture')
add(332.84,hit([(94,1,3.9),(151,.57,5),(201,.36,9),(279,.2,13),(411,.14,16)],3),.218,0,'drum',.96)
for t in [409.85,499.87,500.015,500.16]:
 a=np.arange(round(.31*R))/R
 x=np.sin(2*np.pi*rng.uniform(428,710)*(a+2*a*a))*np.exp(-51*a)*(1-np.exp(-680*a))
 add(t,x,.028,.2,'water',.28)
for t in [50.73,51.34,52.03]:
 add(t,sweep(.14,560,3104),.018,.29,'stylus')
for t in [401.2,405.24,426.9,428.47,497.24]:
 add(t,sweep(.61,670,3230),.016,-.17,'light movement')
# Preserve original foley without music or baked-in dialogue.
with wave.open('../prototype/effects.wav') as w:
 assert w.getnchannels()==2 and w.getframerate()==R and w.getsampwidth()==2
 stem=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768
for row in csv.DictReader(open('../prototype/timeline.csv')):
 a,b,c,d=[round(int(row[k])*R/24) for k in ['source_in','source_out_exclusive','proof_in','proof_out_exclusive']]
 count=min(b-a,d-c)
 fx[a:a+count]+=stem[c:c+count]
for row in csv.DictReader(open('../prototype/sound.csv')):
 log.append((float(row['source_seconds']),row['sound'],float(row['peak_before_pan']),float(row['pan'])))
with open('sound.csv','w') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['seconds','effect','level','pan']);w.writerows(sorted(log))
for name in ['effects','mix']:
 with wave.open(name+'.wav','wb') as w:
  w.setparams((2,2,R,0,'NONE','NONE'))
  for off in range(0,len(fx),R*15):
   z=fx[off:off+R*15]
   if name=='mix':z=.867*np.tanh(1.94*(z+voice[off:off+len(z),None]))
   assert np.isfinite(z).all() and abs(z).max()<.9
   w.writeframes(np.rint(z*32768).astype('<i2').tobytes())
from assemble import ff
ff('-i','02-dialogue.mp4','-i','mix.wav','-map','0:v','-map','1:a','-map','0:s','-c','copy','-c:a','aac','-aac_coder','fast','-b:a','256k','-metadata','title=Inana’s Descent — Who Takes Her Place?','-metadata:s:a:0','language=eng','-movflags','+faststart','Inana-v2.mp4')
