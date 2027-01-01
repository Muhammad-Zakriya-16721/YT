"""Fixed-clock dialogue pickups from the approved recording only."""
import numpy as np,wave
with wave.open('../audio/03-review/Inana-dialogue-v1.wav') as w:
 params=w.getparams();r=w.getframerate()
 assert (r,w.getnchannels(),w.getsampwidth())==(44100,1,2)
 raw=np.frombuffer(w.readframes(w.getnframes()),'<i2')
x=raw.astype(float)
def splice(start,stop,target,db,fade=.012):
 a,b,c=[round(t*r) for t in (start,stop,target)]
 u=np.arange(b-a)
 env=np.sin(np.minimum(1,np.minimum(u,b-a-1-u)/(r*fade))*np.pi/2)**2
 y=x[c:c+b-a]
 y+=env*(raw[a:b]*10**(db/20)-y)
splice(368.153,368.655,150.202,0,.018) # Ur
splice(601.894,602.49,608.055,-1,.026) # Shara
# Match the sibilant with each destination so the next word stays connected.
splice(631.201,631.611,669.933,.5,.021)
splice(631.216,631.615,732.093,.5,.019)
t=np.arange(round(3.2*r))/r
x[round(459.23*r):round(459.23*r)+len(t)]*=10**(np.interp(t,[0,.17,1.04,3.2],[0,-1.7,-1.7,0])/20)
assert max(abs(x))<32768
with wave.open('dialogue.wav','wb') as w:
 w.setparams(params);w.writeframes(np.rint(x).astype('<i2').tobytes())
