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
 (229.8,324.5,64,357,.004,'gates'),(334,354,124,726,.003,'outside'),
 (363,386,116,655,.003,'bank'),(397,411,87,340,.003,'water house'),
 (424,465,67,321,.0038,'chamber'),(474.2,483.6,151,1150,.0035,'river'),
 (489,503.5,75,285,.0032,'revival'),(518,556.2,60,223,.0046,'ascent'),
 (560,572,90,550,.0028,'dust'),(589.6,621,100,587,.0028,'plain'),
 (622.3,651,160,1080,.003,'orchard'),(655,671,60,318,.003,'shadow'),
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
for j,t in enumerate([173.32,217.8,229.91,254.23,263.39,270.08,275.74,283.5,289.83,309.8,428.51,519.22,645,764.25]):
 scale=rng.uniform(.81,1.18)
 add(t,hit([(a*scale,b,c)for a,b,c in wood]),.092 if j<3 else .061,(-1)**j*.19,'timber',.74)
for t in [216.94,229.37,282.99,763.52]:
 add(t,sweep(.61,132,1250),.042,-.13,'sliding bolt')
for t in [9.7,96.9,120,171.9,231.15,291.37,303.1,337.5,428.22,479.82,565.17,592.92,608.86,689.7,707.22]:
 add(t,sweep(.86,480,4900),.021,.23,'cloth',.15)
for t in [86.16,208.62,254.83,264.81,276.36]:
 for j in range(3):
  v=rng.uniform(.84,1.25)
  add(t+j*.117,hit([(1432*v,.7,58),(2112*v,.53,82)],.24),.029/(1+j*.6),.18,'beads',.19)
add(140.94,hit([(334,1,40),(954,.7,64),(1824,.6,50)]),.082,0,'imagined fracture')
add(332.84,hit([(94,1,3.9),(151,.57,5),(201,.36,9),(279,.2,13),(411,.14,16)],3),.25,0,'drum',.96)
for t in [409.85,497.25,499.87,648.45]:
 sec=.31
 a=np.arange(round(sec*R))/R
 for j in range(4 if t>640 else 1):
  x=np.sin(2*np.pi*rng.uniform(428,710)*(a+8*a*a))*np.exp(-34*a)*(1-np.exp(-680*a))
  add(t+j*.137,x,.031,.2,'water' if t<640 else 'spill',.48)
add(648.18,sweep(1.6,300,2800),.044,.14,'milk',.18)
with open('sound.csv','w') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['seconds','effect','level','pan'])
 w.writerows(sorted(log))
for name in ['effects','mix']:
 if name=='mix':
  fx+=voice[:,None]
  # Gentle saturation above the loudest speech peaks only.
  fx*=1.66
  mask=np.abs(fx)>.75
  fx[mask]=np.sign(fx[mask])*(.75+.092*np.tanh((np.abs(fx[mask])-.75)/.092))
 assert np.isfinite(fx).all() and abs(fx).max()<.9
 with wave.open(name+'.wav','wb') as w:
  w.setparams((2,2,R,0,'NONE','NONE'))
  for off in range(0,len(fx),R*15):
   w.writeframes(np.rint(fx[off:off+R*15]*32768).astype('<i2').tobytes())
subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i','02-dialogue.mp4','-i','mix.wav','-map','0:v','-map','1:a','-map','0:s','-c','copy','-c:a','aac','-aac_coder','fast','-b:a','256k','-metadata','title=Inana’s Descent','-metadata:s:a:0','language=eng','-movflags','+faststart','Inana-v1.mp4'],check=True)
