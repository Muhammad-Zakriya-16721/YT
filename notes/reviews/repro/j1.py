import sys; sys.path.insert(0,"/home/user/YT/studio-app")
import numpy as np
from studio import clipcheck as C
sr=24000; rng=np.random.default_rng(0)
def speechlike(dur, amp, noise_rms, pause=True):
    t=np.arange(int(sr*dur))/sr
    env=(0.5+0.5*np.sin(2*np.pi*3*t))**2          # syllable-ish bursts
    if pause: env=env*(((t%3.0)<2.4).astype(float))   # 0.6 s pause per 3 s
    s=amp*env*np.sin(2*np.pi*140*t)*1.0
    n=noise_rms*rng.standard_normal(len(t))
    return (s+n).astype(np.float32)
def rep(name,x):
    c=C.check_clip(x,sr); r=C.rows(c)
    print(f"{name:38s} peak={c['peak']:.3f}({20*np.log10(c['peak']):.1f}dBFS) speech={c['speech_db']} noise={c['noise_db']} diff={c['speech_db']-c['noise_db']:.1f} ok={c['ok']} issues={[i[1][:40] for i in c['issues']]}")
# known: sine amp .5 => rms .354 => -9.0 dBFS; frames of pure sine
t=np.arange(sr*10)/sr
rep("pure sine amp0.5 (no noise)", (0.5*np.sin(2*np.pi*200*t)).astype(np.float32))
rep("speechlike amp0.68 noise -60dBFS", speechlike(26,0.68,0.001))
rep("speechlike amp0.68 noise -40dBFS(0.01)", speechlike(26,0.68,0.01))
rep("speechlike amp0.68 noise -20dBFS(0.1)", speechlike(26,0.68,0.1))
rep("speechlike amp0.68 noise -20, NO pause", speechlike(26,0.68,0.1,False))
rep("speech w/ digital silence gaps", np.where(speechlike(26,0.68,0.0)>0, speechlike(26,0.68,0.0),0).astype(np.float32))
rep("very quiet amp0.05", speechlike(26,0.05,0.0005))
rep("clipped", np.clip(speechlike(26,2.0,0.001),-1,1))
# expected: speech burst rms
