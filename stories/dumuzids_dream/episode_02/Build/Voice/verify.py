import json,hashlib,wave,csv,zipfile
from pathlib import Path as P
def verify():
 rows=list(csv.DictReader(open('segments.csv')))
 assert len(rows)==31
 texts=[];report=[]
 remote=P('voice.log').read_text().split('ZIP SHA256')[-1].strip()
 assert len(remote)==64
 with zipfile.ZipFile('Dream-voice.zip','w',zipfile.ZIP_DEFLATED) as z:
  for name in ['narration.txt','segments.csv','installed.txt','rough.wav']:
   if name=='narration.txt':z.write('../../../../Videos/Series 01/Ep 02/narration.txt',name)
   elif name!='rough.wav':z.write(name)
  for row in rows:
   k=row['id'];f=P(f'takes/{k}.wav');q=f.with_suffix('.json')
   r=json.loads(q.read_text());t=json.loads(P('times',k,'timings.json').read_text())
   assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
   assert r['id']==k and r['stopped']==True and hashlib.sha256(r['text'].encode()).hexdigest()==row['text_sha256']
   assert r['text'].split()==' '.join(w['text'] for w in t['words']).split()
   with wave.open(str(f)) as w:
    assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,44100)
    assert abs(w.getnframes()/44100-t['duration'])<.002
   texts.append(r['text']);z.write(f);z.write(q)
   report.append((k,r['seconds'],r['sha256']))
 assert '\n\n'.join(texts)+'\n'==P('../../../../Videos/Series 01/Ep 02/narration.txt').read_text()
 with zipfile.ZipFile('Dream-voice.zip') as z:assert z.testzip()==None and len(z.namelist())==65
 assert hashlib.sha256(P('../Work/latest.zip').read_bytes()).hexdigest()==P('align.log').read_text().strip().splitlines()[-1]
 print('Individually verified',len(report),sum(r[1] for r in report),'seconds. Remote ZIP identifier',remote)
if __name__=='__main__':verify()
