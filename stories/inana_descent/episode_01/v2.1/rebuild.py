from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from subprocess import run,check_output
import shutil,hashlib
def build(row):
 a,b=map(int,row.split())
 changed=any(a<y and b>x for x,y in [(386,534),(760,1466),(1929,2405),(5040,5100),(6616,6800),(9590,12000),(12390,12498),(14189,14816),(16184,16280),(17493,17568)])
 p=Path('shots/%05d.mp4'%a)
 key=hashlib.sha256(Path('render.py').read_bytes()+row.encode()).hexdigest()
 flag=p.with_suffix('.ok')
 if not changed:shutil.copyfile('../v2/'+str(p),p)
 elif not(flag.exists() and flag.read_text()==key and p.exists()):
  run(['python3','-B','run.py',str(a),str(b)],check=True)
 n=check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames','-of','csv=p=0',p])
 assert int(n)==b-a
 if changed:flag.write_text(key)
 print(a,b,'render' if changed else 'copy',flush=True)
Path('shots').mkdir(exist_ok=True)
with ThreadPoolExecutor(2) as pool:list(pool.map(build,Path('ranges.txt').read_text().splitlines()))
