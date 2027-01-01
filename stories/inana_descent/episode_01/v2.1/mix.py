"""Audition using unchanged V2 effects and its transfer curve."""
import wave,shutil,numpy as np
from assemble import ff
shutil.copyfile('../v2/effects.wav','effects.wav')
with wave.open('effects.wav') as e,wave.open('dialogue.wav') as v,wave.open('mix.wav','wb') as m:
 assert v.getnframes()==e.getnframes() and v.getframerate()==e.getframerate()==44100
 m.setparams(e.getparams())
 for i in range(0,e.getnframes(),441000):
  x=np.frombuffer(e.readframes(441000),'<i2').reshape(-1,2).astype('float32')/32768
  y=np.frombuffer(v.readframes(441000),'<i2').astype('float32')/32768
  m.writeframes(np.rint(.867*32768*np.tanh(1.94*(x+y[:,None]))).astype('<i2').tobytes())
ff('-i','02-dialogue.mp4','-i','mix.wav','-map','0:v','-map','1:a','-map','0:s','-c','copy','-c:a','aac','-aac_coder','fast','-b:a','256k','-metadata','title=Inana’s Descent — Who Takes Her Place?','-metadata:s:a:0','language=eng','-movflags','+faststart','Inana-v2.1-review.mp4')
