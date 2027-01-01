"""Private audition edits in source seconds. Only valid for this exact pair of renders."""
import hashlib
from pathlib import Path
import subprocess
import wave
import numpy as np

# End, added pause, tempo for preceding phrase. Gain knots are in dB.
edits = {
    'opening': (
        '197706256f51db6e5407b6c306162df7ad2bbaf8bb966077bd3e4f788fc1e1a7',
        [(3.09,.12,1),(5.07,.48,1),(7.12,.18,1),(9.27,.07,1),
         (10.96,.06,1),(14.72,.37,.924),(17.14,.31,.97),(18.22,.1,1),
         (19.81,.67,1),(21.48,.25,.966),(23.75,.16,.942),(25.1,.45,1)],
        [(0,0),(5,0),(6.1,.4),(6.83,1),(7.12,0),(9.6,0),(10.3,.6),
         (10.96,0),(12.36,.6),(13.1,0),(14.1,.7),(14.72,0),(17.14,0),
         (17.5,1.2),(18.1,1),(18.35,0),(19.3,.5),(19.81,0),(20,-.65),
         (21.3,-.5),(21.6,0),(22.15,.45),(23.4,0),(23.85,1.2),(25,1.2)]),
    'return': (
        'a969b48923dcbdbd5026fc372b1bc62aa8219d3c3c67912b1d3c3946559efb0b',
        [(2.74,.36,1),(4.64,.22,1),(6.14,.29,1),(7.75,.04,1),(9.13,.52,.95),
         (11.82,.32,.965),(13.89,.65,.934),(17.2,.36,1),(19,.09,1),
         (21.35,.07,.939),(23.73,.36,.97),(26.15,.17,.95),(27.69,.84,.925),(28.9,.61,1)],
        [(0,0),(2.69,0),(2.84,-4),(3.01,-4),(3.08,0),(6.12,0),(6.22,-5),
         (6.4,-5),(6.48,0),(9.09,0),(9.21,-5),(9.39,-5),(9.47,0),
         (11.77,0),(11.89,-6),(12,-6),(12.06,0),(12.5,.65),(13.2,0),
         (13.89,0),(14.95,.65),(15.55,.65),(16.26,0),(18.54,.45),(19,0),
         (20,0),(20.83,.7),(21.35,0),(21.48,-80),(21.598,-80),(21.609,0),(23.72,0),(24.17,.85),(25.8,.35),
         (26.12,0),(26.41,-.55),(27.45,.4),(27.69,0),(27.86,-.9),(28.9,-.9)])
}

for name,(digest,cuts,knots) in edits.items():
    src=Path('raw',name+'.wav')
    assert hashlib.sha256(src.read_bytes()).hexdigest()==digest
    with wave.open(str(src)) as f:
        sr=f.getframerate()
        x=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(float)
    db=np.interp(np.arange(len(x))/sr,*zip(*knots))
    y=x*10**(db/20)
    assert abs(y).max()<32767
    y=np.rint(y).astype('<i2')
    parts=[]
    start=0
    for end,pause,tempo in cuts:
        stop=round(end*sr)
        chunk=y[start:stop].tobytes()
        if tempo!=1:
            chunk=subprocess.check_output(['ffmpeg','-v','error','-f','s16le','-ar',str(sr),
                '-ac','1','-i','-','-af',f'atempo={tempo}','-f','s16le','-'],input=chunk)
        parts.extend([chunk,bytes(2*round(sr*pause))])
        start=stop
    assert start==len(x)
    with wave.open(name+'-story.wav','wb') as f:
        f.setparams((1,2,sr,0,'NONE','not compressed'))
        f.writeframes(b''.join(parts))
