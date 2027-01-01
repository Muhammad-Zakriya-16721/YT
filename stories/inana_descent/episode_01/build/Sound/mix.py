"""Private V2.3 audio pass. Preserve the full duration and the V2.2 dialogue samples."""
from pathlib import Path
import numpy as np, subprocess as sp, wave,json
R=44100
def ix(s):return round(s*R)
def load(f):
 with wave.open(f) as w:
  assert w.getframerate()==R and w.getsampwidth()==2
  return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).astype('float32')/32768
def save(f,y):
 with wave.open(f,'wb') as w:
  w.setparams((2,2,R,0,'NONE','NONE'))
  for i in range(0,len(y),R*10):
   a=y[i:i+R*10]
   assert np.isfinite(a).all() and abs(a).max()<1
   w.writeframes(np.rint(a*32768).astype('<i2').tobytes())
def audio(k,a,b,filters,fi=.012,fo=.05):
 data=sp.check_output(['ffmpeg','-v','error','-i','audio/'+k+'.wav','-af',filters,'-f','f32le','-'])
 y=np.frombuffer(data,'<f4').reshape(-1,2)[ix(a):ix(b)].copy()
 for x,t in [(y,fi),(y[::-1],fo)]:x[:ix(t)]*=np.sin(np.linspace(0,np.pi/2,ix(t)))[:,None]**2
 return y
voice=load('../Voice/dialogue.wav');fx=load('base.wav')
def put(k,a,b,contact,at,peak,low=85,high=8900):
 y=audio(k,a,b,f'highpass=f={low},lowpass=f={high}')
 i=ix(at-contact+a)
 fx[i:i+len(y)]+=y*(peak/abs(y).max())
for t in (217.8,764.25):put('bolt',0,.97,.557,t,.17 if t<300 else .175,55)
put('bolt',1.11,2.78,2.36,229.91,.097)
for t,a,b,c in [(254.23,1.2,1.9,1.55),(263.39,2,2.95,2.51),(270.08,0,.86,.35),(275.74,1.2,1.92,1.55),(283.23,2,3.11,2.51)]:
 put('bolt_b',a,b,c,t,.042,65,4400)
put('drum_b',0,1.37,.467,332.84,.21,45)
put('stone',1.19,2.08,1.57,140.94,.115,120,7200)
put('turban',.15,1.1,.58,231.94,.023)
put('linen',2.51,4.2,3.09,303.1,.039)
for a,b,c,t in [(0,.97,.397,256.37),(1.91,2.84,2.43,265.32)]:put('beads',a,b,c,t,.048,450)
for a,b,c,t in [(1.46,1.88,1.65,50.73),(1.95,2.32,2.12,51.34),(2.54,3.13,2.82,52.03)]:put('stylus',a,b,c,t,.027,150,4300)
for a,b,c,t in [(0,.28,.15,499.87),(1.29,1.78,1.42,500.015),(.29,.95,.37,500.16)]:put('water',a,b,c,t,.051,160,6200)
x=audio('orchard_b',2.6,21.8,'highpass=f=205,lowpass=f=7800',2,2)
fx[ix(622.3):ix(622.3)+len(x)]+=x*(.0085/abs(x).max())
save('effects.wav',fx)
def lu(x):
 if x.shape[1]==1:x=np.repeat(x,2,axis=1)
 r=sp.run(['ffmpeg','-nostats','-hide_banner','-f','f32le','-ar','44100','-ac','2','-i','-','-af','loudnorm=print_format=json','-f','null','-'],input=x.astype('<f4').tobytes(),stderr=sp.PIPE,check=True).stderr.decode()
 return float(json.loads(r[r.rindex('{'):])['input_i'])
music=np.zeros_like(fx)
for k,t,a,b,delta,fi,fo in [('A_clay',28.15,0,10.4,18,.18,2.2),('B_gates',216.95,0,73,19,2,5),('C_lament',701.75,8,40,20,2.6,4.3)]:
 y=audio(k,a,b,'highpass=f=50,lowpass=f=11300',fi,fo)
 i=ix(t);gain=lu(voice[i:i+len(y)])-delta-lu(y)
 print(k,t,t+b-a,'gain',gain,flush=True)
 music[i:i+len(y)]=y*10**(gain/20)
save('music.wav',music)
for name in ('unscored','mix'):
 with wave.open(name+'.wav','wb') as w:
  w.setparams((2,2,R,0,'NONE','NONE'))
  for i in range(0,len(voice),R*10):
   j=i+R*10
   x=voice[i:j]+fx[i:j]+(music[i:j] if name=='mix' else 0)
   w.writeframes(np.rint(.867*32768*np.tanh(1.94*x)).astype('<i2').tobytes())
