"""Run without options to sample every range. Use --render to create picture.mp4."""
import os,sys,subprocess as sp
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
import opening,standard,refined
changes=[(386,534),(760,1466),(1929,2405),(5040,5100),(6616,6800),(9590,12000),(12390,12498),(14189,14816),(16184,16280),(17493,17568)]
def engine(a,b):
 if a==0:return opening
 return refined if any(a<y and b>x for x,y in changes) else standard
def main():
 full=sys.argv[1:]==['--render']
 if sys.argv[1:] and not full:raise SystemExit('Expected --render or no arguments')
 if full:
  if Path('picture.mp4').exists():raise SystemExit('Move existing picture.mp4 first')
  Path('shots').mkdir(exist_ok=False)
 lines=[];end=0
 for row in Path('ranges.txt').read_text().splitlines():
  a,b=map(int,row.split())
  assert a==end and b>a
  end=b
  layer=engine(a,b)
  if full:layer.render(a,b)
  else:
   import hashlib
   print(a,hashlib.sha256(layer.draw((a+b)//2)).hexdigest(),flush=True)
  lines.extend([f"file 'shots/{a:05}.mp4'",f'duration {(b-a)/24:.9f}'])
 assert end==18581
 if full:
  Path('reel.txt').write_text('\n'.join(lines)+'\n')
  sp.run(['ffmpeg','-v','error','-n','-f','concat','-safe','0','-i','reel.txt','-c','copy','-movflags','+faststart','picture.mp4'],check=True)
if __name__=='__main__':main()
