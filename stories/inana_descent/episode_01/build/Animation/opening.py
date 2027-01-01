"""Preserve V2.1 motion and add a timed editorial note to the hook."""
from pathlib import Path
import subprocess as sp
exec(compile(Path('refined.py').read_text(),'refined.py','exec'))
original_camera=camera
def camera(z,x=640,y=360):
 if clocktime<130/24:y-=112
 original_camera(z,x,y)
base_draw=draw
def draw(i):
 im=base_draw(i)
 t=i/24
 if t<8.15:
  f=E(t,.05,.45)*(1-E(t,7.65,8.15))
  ctx.push_group()
  box(95,24,1090,108,K,a=.96)
  line(G,2,(335,131),(945,131))
  label('SUMERIAN MYTHOLOGY',640,62,25,L)
  label('We recount ancient beliefs for historical study without endorsing them.',640,103,26,H)
  ctx.pop_group_to_source();ctx.paint_with_alpha(f)
  ctx.get_target().flush()
 return im
