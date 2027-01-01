import time,os,subprocess as sp,threading,shutil,json,hashlib,zipfile
from pathlib import Path
from google.colab import files
from IPython.display import Audio,display
def launch(root):
 start=time.monotonic()
 def gpu():
  return sp.check_output(['nvidia-smi','--query-gpu=name,memory.free,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
 print('GPU, free MiB, use %',gpu())
 name,free,_=gpu().split(',')
 if 'A100' not in name or int(free)<21300:raise RuntimeError('Requires your existing A100 with 21300 MiB free. No other job will be stopped.')
 done=threading.Event()
 def monitor():
  while not done.wait(25):
   print(f'⏱ {(time.monotonic()-start)/60:.1f} min | {gpu()} | {len(list(root.glob("P*.wav")))} WAVs including work in progress | {shutil.disk_usage(root).free/2**30:.1f} GiB disk free',flush=True)
 threading.Thread(target=monitor,daemon=True).start()
 def run(args):
  with (root/'progress.log').open('a') as log:
   env=dict(os.environ,PYTHONPATH=str(root/'source'),PYTHONUNBUFFERED='1')
   with sp.Popen(args,cwd=root,env=env,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors='replace') as p:
    try:
     for line in p.stdout:
      print(line,end='',flush=True);log.write(line);log.flush()
     if p.wait():raise RuntimeError('See messages above. Rerun this cell in the same session to resume verified takes.')
    except BaseException:
     if p.poll() is None:p.terminate()
     raise
 try:
  if not (root/'ready').exists():
   if shutil.disk_usage(root).free<40*2**30 and not (root/'weights').exists():raise RuntimeError('Setup needs 40 GiB free disk.')
   print('1/3 • Isolated Python, dependencies, weights and preflight',flush=True)
   run(['bash','setup.sh']);(root/'ready').touch()
  print('2/3 • Generating and checking narration. Keep the runtime open.',flush=True)
  run([str(root/'env/bin/python'),'-u','generate.py'])
 finally:done.set()
 out=root/'Inana-v2.2-takes.zip'
 print('3/3 • Download',out,out.stat().st_size,'bytes | SHA256',hashlib.sha256(out.read_bytes()).hexdigest())
 files.download(str(out))
 for j in json.loads((root/'pickups.json').read_text()):
  print(j['id'],j['text']);display(Audio(filename=str(root/(j['id']+'.wav')),normalize=True))
