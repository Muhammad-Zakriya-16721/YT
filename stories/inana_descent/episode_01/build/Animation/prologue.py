"""Animate two full-screen cards, then draw the first two story shots without a banner."""
import refined as r,sys
import cairo as ca
from math import sin,cos,pi
def card(i):
 t=i/24
 s=ca.ImageSurface(ca.FORMAT_RGB24,1920,1080)
 c=r.ctx=ca.Context(s);c.scale(1.5,1.5)
 first=i<96
 u=t if first else t-4
 r.background(4 if first else 'gate',1.04+.008*u,0,0,.78 if first else .64)
 grad=ca.RadialGradient(640,353,60,640,353,660)
 grad.add_color_stop_rgba(0,.018,.043,.070,.91)
 grad.add_color_stop_rgba(.65,.018,.043,.070,.79)
 grad.add_color_stop_rgba(1,.018,.043,.070,.12)
 c.set_source(grad);c.paint()
 r.dust(t,40)
 gold='F0B661';ivory='FFF0D2'
 y=190 if first else 146
 r.emblem(640,y,40,gold,0.04*sin(t))
 for side in [-1,1]:
  a=640+side*62;b=a+side*(92+32*r.E(u,0,1.25))
  r.line(gold,1.4,(a,y),(b,y),a=.86)
  r.shape(gold,(b,y-4),(b+4,y),(b,y+4),(b-4,y))
 if first:
  r.label('SUMERIAN MYTHOLOGY',640,300,34,gold)
  r.label('We recount these ancient beliefs',640,394,59,ivory,True)
  r.label('without endorsing them.',640,473,59,ivory,True)
 else:
  r.label('Inana’s Descent',640,318,102,ivory,True)
  r.label('If Inana doesn’t return, her minister',640,423,44,ivory)
  r.label('Ninshubur must find help.',640,487,44,gold)
 for x in (44,1236):
  for yy in (44,676):
   dx,dy=(1 if x<640 else -1),(1 if yy<360 else -1)
   r.line(gold,1.4,(x+dx*84,yy),(x,yy),(x,yy+dy*84),a=.74)
   r.line(gold,1.4,(x+dx*33,yy),(x,yy+dy*33),a=.74)
 opacity=(r.E(u,0,.22) if not first else 1)*(1-r.E(u,3.8 if first else 5.68,4 if first else 6))
 r.box(0,0,1280,720,'03070A',a=1-opacity)
 s.flush()
 return bytes(s.get_data())
if __name__=='__main__':
 for i in range(240):sys.stdout.buffer.write(card(i))
 for i in range(242):sys.stdout.buffer.write(r.draw(i).tobytes())
