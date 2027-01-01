from pathlib import Path
import json,hashlib,wave,time,zipfile,os
import numpy as np
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(path):
 with wave.open(str(path)) as f:
  assert f.getparams()[:3]==(1,2,44100)
  x=np.frombuffer(f.readframes(f.getnframes()),'<i2')
  assert len(x)==f.getnframes() and x.any()
  return len(x)/44100,float(abs(x.astype(float)).max()/32768)
def run():
 jobs=json.loads(Path('pickups.json').read_text())
 model=None
 files=[Path('pickups.json'),Path('installed.txt')]
 start=time.monotonic()
 for i,j in enumerate(jobs,1):
  key=j['id'];wav=Path(key+'.wav');log=Path(key+'.json')
  print(f'[{i}/{len(jobs)}] {key}   {j["text"]}',flush=True)
  if log.exists() and wav.exists() and (record:=json.loads(log.read_text()))['sha256']==digest(wav) and record['text']==j['text']:
   check(wav);print('Verified checkpoint',key)
  else:
   if model is None:
    from ming_tiny import MingTinyTTS
    import torch
    print('Loading pinned Ming Tiny once…',flush=True)
    model=MingTinyTTS.from_pretrained('weights',device='cuda:0',text_normalization=False)
   then=time.monotonic();tmp=Path(key+'.part.wav')
   result=model.generate(task='basic',text=j['text'],prompt_wav='ref.wav',speed='中速',pitch='中',volume='中',seed=1234,output_path=str(tmp))
   duration,peak=check(tmp);stopped=bool(result.stopped);del result
   target=(j['slots'][-1][1]-j['slots'][0][0])/1000
   record=dict(**j,seconds=duration,target=target,peak=peak,stopped=stopped,sha256=digest(tmp),elapsed=time.monotonic()-then,seed=1234)
   tmp.replace(wav);temp=log.with_suffix('.tmp');temp.write_text(json.dumps(record,ensure_ascii=False,indent=2));temp.replace(log)
   print(f'{duration:.2f}s / window {target:.2f}s | peak VRAM {torch.cuda.max_memory_allocated()/2**30:.1f} GiB | elapsed {time.monotonic()-start:.0f}s')
  if not record['stopped'] or record['peak']>=.999 or abs(record['seconds']/record['target']-1)>.16:print('REVIEW',key)
  files.extend([wav,log])
  with zipfile.ZipFile('next.zip','w',zipfile.ZIP_DEFLATED) as z:
   for f in files:z.write(f)
  with zipfile.ZipFile('next.zip') as z:assert z.testzip() is None
  os.replace('next.zip','partial.zip')
 os.replace('partial.zip','Inana-v2.2-takes.zip')
if __name__=='__main__':run()
