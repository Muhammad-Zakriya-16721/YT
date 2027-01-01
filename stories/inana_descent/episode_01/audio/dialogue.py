"""Build review v1 from verified IN01 takes. Run in audio/ with numpy and ffmpeg."""
import csv, hashlib, json, subprocess, wave
from pathlib import Path
import numpy as np
from inspect_audio import load, gaps
R=44100
# Tempo, extra hold after take, then original quiet points and extra milliseconds.
plan=[
(1,1.15,''),
(.99,.55,'3.17/320 10.34/200 19.54/390 27.38/210 29.46/380 38.19/160 43.62/300'),
(.98,.40,'2.1/180 12.95/250 15.54/290 21.26/300 28.04/280 33.56/230 36.01/300'),
(.97,.65,'5.62/160 9.16/230 16.48/380 20.49/200 24.37/270 27.97/370 33.98/380 36.31/260'),
(.97,.4,'3.8/220 7.82/240 9.76/230 14.61/310 17.95/190 21.88/300'),
(.98,.68,'3.61/180 6.51/200 9.54/190 13.62/190 16.87/310 20.04/360 25.7/210 29.46/410'),
(.95,.42,'3.35/310 5.36/220 9.22/350 10.79/250 13.38/310 16.49/300 20.78/250'),
(.97,.62,'3.94/200 5.02/250 8.23/200 10.95/210 14.76/310 20.04/270 21.92/290 26.07/310'),
(.96,.8,'1.01/390 4.04/250 8.2/350 9.88/260 13.07/480 16.76/280 18.12/540'),
(.95,1.38,'2.59/320 4.08/270 5.52/170 7.04/190 8.19/670 9.75/550 11.44/200'),
(.98,.45,'2.88/510 5.74/310 7.48/180 11.12/250 13.44/250 15.83/280 17.5/460 19.13/200 24.33/200'),
(.98,.55,'4.14/270 7.2/180 11.2/230 13.8/390 17.83/200 20.4/290 24.54/390 27.83/200'),
(.94,.58,'3.08/280 5.14/240 7.94/320 11.11/270 14.72/300 19.08/360 22.54/220 25.88/360'),
(.99,.37,'6.2/240 8.78/250 11.08/330 13.09/280 16.92/250 20.76/290 23.02/160 29.46/240'),
(.96,1.05,'2.98/190 6.77/230 10.89/190 14.88/360 16.97/240 19.8/270 21.13/320 24/340 25.72/240 28.1/250 29.92/560'),
(.94,.52,'1.02/180 4.92/360 10.75/450 12.86/490 14.47/420 17.31/260 19.28/340'),
(.97,.55,'3.36/210 7.69/250 10.5/200 13.5/210 15.33/230 18.84/350'),
(1,.12,''),
(.98,.92,'3.54/190 7.34/220 9.37/250 14.46/280 19.74/200 21.63/340 23.84/170'),
(.97,.48,'3.08/310 6.9/560 9.24/240 10.66/390 15.28/220 19.26/340 21.98/260 24.42/410 28.81/270 30.88/300 33.14/350 38.29/190'),
(.96,.46,'1.88/220 6.1/200 10.64/300 15.98/290 17.27/280 19.26/190'),
(.95,.75,'2.54/250 4.37/260 7.1/370 9.6/200 12.87/300 16.02/190 18.39/370 22.04/320'),
(.95,2,'1.92/240 4.53/390 6.68/340 11.46/240 13.8/300 17.51/470 21.94/220 24.3/310 26.6/480 27.76/740 31.03/330 33.38/520 38.61/610')]
def save(p,data):
 with wave.open(str(p),'wb') as w:
  w.setparams((1,2,R,0,'NONE','NONE'))
  w.writeframes(data)
def process(x,effect):
 p=subprocess.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(R),'-ac','1','-i','-','-af',effect,'-f','f32le','-'],input=x.astype('<f4').tobytes(),capture_output=True,check=True)
 return np.frombuffer(p.stdout,'<f4'),p.stderr.decode()
def clock(t):return f'{int(t//60):02}:{t%60:06.3f}'
out=Path('03-review')
for d in [out,Path('02-dialogue')]:d.mkdir(exist_ok=True)
mix=bytearray()
with (out/'timeline.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['take','start','end','tempo','gain_db','hold_after','first_words'])
 for i,(speed,hold,points) in enumerate(plan,1):
  name=f'IN01-{i:02}'
  src=Path('01-originals/takes')/(name+'.wav')
  meta=json.loads(src.with_suffix('.json').read_text())
  assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['sha256']
  x=load(i)
  gain=0
  if i not in (1,18):
   if i==2:x[round(17.34*R):round(17.91*R)]=0
   if i==23:x[round(19.8*R):round(20.06*R)]=0
   quiet=dict(gaps(x))
   for pair in reversed(points.split()):
    t,ms=map(float,pair.split('/'))
    assert t in quiet,(i,t)
    j=round(t*R)
    x=np.insert(x,j,np.zeros(round(ms*R*speed/1000)))
   x=x.copy()
   for edge in [x,x[::-1]]:edge[:220]*=np.linspace(0,1,220)
   x,_=process(x,f'atempo={speed}')
   _,log=process(x,'loudnorm=print_format=json')
   m=json.loads(log[log.rindex('{'):])
   gain=min(-21.8-float(m['input_i']),-1.5-float(m['input_tp']))
   x=x*10**(gain/20)
  assert abs(x).max()<1
  data=np.rint(x*32768).astype('<i2').tobytes()
  save('02-dialogue/'+src.name,data)
  start=len(mix)/(2*R)
  mix.extend(data)
  w.writerow([name,clock(start),clock(len(mix)/(2*R)),speed,round(gain,2),hold,' '.join(meta['text'].split()[:9])])
  mix.extend(bytes(2*round(hold*R)))
save(out/'Inana-dialogue-v1.wav',mix)
subprocess.run(['ffmpeg','-v','error','-y','-i',str(out/'Inana-dialogue-v1.wav'),'-b:a','192k',str(out/'Inana-dialogue-v1.mp3')],check=True)
