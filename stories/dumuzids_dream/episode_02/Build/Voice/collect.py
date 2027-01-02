"""Fetch only completed alignment checkpoints from our approved endpoint. Credentials stay with the CLI."""
import sys,time,subprocess as sp,json,hashlib,zipfile,wave
from pathlib import Path as P
helper=sys.argv[1:]
def get(path,local):
 p=P(local);p.parent.mkdir(exist_ok=True,parents=True)
 if p.exists():return p
 tmp=p.with_suffix('.part')
 if tmp.exists():tmp.unlink()
 sp.run(helper+['download',str(tmp),'/content/dream2/'+path],check=True,timeout=140)
 tmp.replace(p);return p
for n in range(1,32):
 k=f'DR{n:02}'
 for attempt in range(180):
  try:
   if not P(f'times/{k}/timings.json').exists():
    a=P('../Work/latest.zip');a.unlink(missing_ok=True)
    with zipfile.ZipFile(get('times.zip',a)) as z:
     q=f'times/{k}/timings.json'
     if q not in z.namelist():time.sleep(55);continue
     P(q).parent.mkdir(exist_ok=True,parents=True);P(q).write_bytes(z.read(q))
   f='takes/'+k
   data=json.loads(get(f+'.json',f+'.json').read_text())
   file=get(f+'.wav',f+'.wav')
   if hashlib.sha256(file.read_bytes()).hexdigest()!=data['sha256']:
    file.unlink();raise ValueError('checksum')
   with wave.open(str(file)) as w:assert w.getnframes()==round(44100*data['seconds'])
   q=json.loads(P(f'times/{k}/timings.json').read_text())
   print(k,round(data['seconds'],1),data['stopped'],round(len(data['text'].split())*60/data['seconds']),round(data['elapsed']),[w['word'] for w in q['spoken'] if w['confidence']<.3],flush=True)
   break
  except Exception as e:
   print(k,type(e).__name__,flush=True);time.sleep(40)
 else:raise SystemExit('Transfer unavailable')
