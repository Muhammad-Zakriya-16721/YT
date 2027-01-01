"""Foley sketch only. Synthetic room, cloth, wood and a single drum impact."""
import wave, subprocess
import numpy as np
from pathlib import Path
R=44100
out=Path('03-review')
rng=np.random.default_rng(106)
with wave.open(str(out/'Inana-dialogue-v1.wav')) as w:
 w.setpos(round(289.7*R))
 voice=np.frombuffer(w.readframes(round(47.16*R)),'<i2')/32768
def air(n,lo,hi):
 f=np.fft.rfftfreq(n,1/R)
 noise=np.fft.rfft(rng.normal(size=n))
 y=np.fft.irfft(noise*(1-np.exp(-(f/lo)**4))*np.exp(-(f/hi)**2),n)
 return y/y.std()
def impact(d,modes):
 t=np.arange(round(d*R))/R
 x=sum(a*np.sin(2*np.pi*f*(t+.002*(1-np.exp(-90*t))))*np.exp(-k*t) for f,a,k in modes)
 x+=.26*air(len(t),200,2100)*np.exp(-84*t)
 return x*(1-np.exp(-2000*t))
def cloth():
 t=np.arange(R)/R
 return air(R,600,5800)*(.62*np.exp(-((t-.23)/.115)**2)+np.exp(-((t-.56)/.21)**2))
drum=impact(3,[(94,1,3.9),(151,.57,5),(201,.36,9),(279,.2,13),(411,.14,16)])
wood=impact(1,[(124,.8,13),(230,.7,21),(485,.26,32)])
events=[(.13,wood,.085),(1.63,cloth(),.022),(14.08,cloth(),.017),(19.9,wood,.045),(43.14,drum,.25)]
t=np.arange(len(voice))/R
room=air(len(t),78,360)*np.interp(t,[0,.4,22,31,34.7,43,45,50,51],[0,.006,.004,.006,0,0,.003,.003,0])
channels=[]
for side in (0,1):
 y=.84*room+.002*air(len(t),150,900)*np.interp(t,[0,.7,31,34.7,43,45,50,51],[0,1,1,0,0,.6,.6,0])
 for start,x,level in events:
  z=x*level/max(abs(x))
  j=round(start*R)
  y[j:j+len(z)]+=z
  for delay in rng.uniform(.028,.85,110):
   j=round((start+delay)*R)
   y[j:j+len(z)]+=z*rng.choice([-1,1])*.115*np.exp(-4.7*delay)
 channels.append(y)
fx=np.column_stack(channels)
for name,x in [('effects',fx),('dry',np.column_stack([voice]*2)),('preview',voice[:,None]+fx)]:
 x[-R:]*=np.linspace(1,0,R)[:,None]
 assert abs(x).max()<.99
 p=out/f'gates-{name}.wav'
 with wave.open(str(p),'wb') as w:
  w.setparams((2,2,R,0,'NONE','NONE'))
  w.writeframes(np.rint(x*32768).astype('<i2').tobytes())
 if name!='effects':
  subprocess.run(['ffmpeg','-v','error','-y','-i',str(p),'-b:a','224k',str(p.with_suffix('.mp3'))],check=True)
