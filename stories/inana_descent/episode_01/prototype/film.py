"""The empty seat. Original cut-paper and ink animation. Coordinates in 1280x720 stage units."""
import cairo as ca, numpy as np, cv2 as cv, sys, subprocess, math, random
from math import sin,cos,pi,exp
from pathlib import Path
from functools import lru_cache
cv.setNumThreads(1)
FPS=24
spans=[(6800,7078),(7332,7808),(15027,15533),(15546,15846)]
K='091318'; D='14252b'; B='163957'; U='285c8a'; V='5485a2'; G='e19042'; L='ffcf79'; H='ffe4ac'; S='c5753f'; A='944329'; M='572825'; F='e39b55'
@lru_cache(None)
def col(c):
 return tuple(i/255 for i in bytes.fromhex(c))
def setc(c,a=1):ctx.set_source_rgba(*col(c),a)
def push(x=0,y=0,s=1,r=0,sy=None):
 ctx.save();ctx.translate(x,y);ctx.rotate(r);ctx.scale(s,s if sy is None else sy)
def pop():ctx.restore()
def fill(c,e=None,d=1,a=1):
 if c:
  setc(c,a);ctx.fill_preserve()
 if e:
  setc(e,a);ctx.set_line_width(d);ctx.stroke()
 else:ctx.new_path()
def path(p):
 ctx.move_to(*p[0])
 for v in p[1:]:
  if len(v)==6:ctx.curve_to(*v)
  else:ctx.line_to(*v)
def shape(c,*p,e=None,d=1,a=1):
 path(p);ctx.close_path();fill(c,e,d,a)
def line(c,d,*p,a=1):
 path(p);fill(None,c,d,a)
def box(x,y,w,h,c,e=None,d=1,a=1):
 ctx.rectangle(x,y,w,h);fill(c,e,d,a)
def oval(x,y,w,h,c,e=None,d=1,a=1,r=0):
 push(x,y,1,r);ctx.scale(max(.001,w),max(.001,h));ctx.arc(0,0,1,0,2*pi);pop();fill(c,e,d,a)
def clamp(t):return min(1,max(0,t))
def smooth(t):
 t=clamp(t);return t*t*(3-2*t)
def E(t,a,b):return smooth((t-a)/(b-a))
def bump(t,a,b,c):return E(t,a,b)-E(t,b,c)
def glow(x,y,r,c,a):
 gr=ca.RadialGradient(x,y,0,x,y,r)
 for u,w in ((0,1),(.48,.32),(1,0)):gr.add_color_stop_rgba(u,*col(c),a*w)
 ctx.set_source(gr);ctx.paint()
def emblem(x,y,r,c=L,t=0):
 push(x,y,r,t)
 for i in range(8):
  shape(c,(0,-1),(.116,-.25),(0,-.1),(-.116,-.25));ctx.rotate(pi/4)
 oval(0,0,.16,.16,K,c,.035);oval(0,0,.09,.09,c);pop()
def zig(x,y,w,h,n,c=G):
 for j in range(n):
  p=x+w*j/n
  line(c,h*.13,(p,y),(p+w/n*.5,y+h),(p+w/n,y))
def hatch(x,y,n,dx,dy,w,h,c=K,f=1):
 for i in range(n):
  xx=x+i*dx;yy=y+i*dy
  line(c,f,(xx,yy),(xx+w*(1+.07*sin(i*3)),yy+h))
def texture(size):
 w,h=size
 rng=np.random.default_rng(820)
 yy,xx=np.mgrid[0:h,0:w].astype('float32')
 paper=rng.normal(0,9,(h,w))+cv.resize(rng.normal(0,3,(h//5,w//5)),(w,h))
 paper+=3*np.sin((yy+xx*.61)*1.45+.015*xx+np.sin(yy*.031))
 paper=paper.astype('int16')
 return [np.repeat(np.clip(k*paper,0,255).astype('uint8')[:,:,None],3,2) for k in (1,-1)]
@lru_cache(4)
def plate(name):
 return ca.ImageSurface.create_from_png('art/'+name+'.png')
def background(name,zoom=1,dx=0,dy=0,tint=0):
 im=plate(name);w,h=im.get_width(),im.get_height()
 s=max(1280/w,720/h)*zoom
 push(640+dx,360+dy,s);ctx.set_source_surface(im,-w/2,-h/2)
 ctx.get_source().set_extend(ca.EXTEND_PAD)
 ctx.paint();pop()
 if tint:box(0,0,1280,720,K,a=tint)
def camera(z,x=640,y=360):
 push(640,360,z);ctx.translate(-x,-y)
def dust(t,amt=60,wind=0):
 rng=random.Random(442)
 for j in range(amt):
  r=rng.uniform(.5,2.5);p=rng.random()*6.28
  x=(rng.random()*1400+(7+wind)*t*r+14*sin(t*.74+p))%1400-60
  y=(rng.random()*780-(8+r*7)*t+11*sin(t*.99+p))%780-30
  oval(x,y,r*.74,r,L,a=.34+.31*sin(t*2+p))
def leaf(x,y,s,ang):
 push(x,y,s,ang)
 shape('73321c',(-17,0),(0,-10,10,-5,20,0),(6,6,-1,8,-17,0),e=G)
 line(L,.9,(-22,0),(12,-1));pop()
def orchard(t):
 for j in range(9):
  q=t+j*6
  leaf((j*179+58*q+58*sin(q*2))%1500-110,(j*46+q*79+20*sin(q*3))%875-77,.75+.32*cos(q*3.4),.9*sin(q*3)+j)
def eye(side,t,blink,aim,anger,wide):
 push(side*22,-3,side,0,1)
 slope=4.2+anger*4.9
 shape(K,(-18,-9+anger*6),(-10,-15,10,-20,25,-15-anger*4),(13,-13,5,-12,-9,-6+anger*5),(-16,-5+anger*5))
 line(M,1.3,(-14,-4+anger*3),(-4,-11,11,-12,18,-10))
 push(0,0,1,0,max(.032,1-blink))
 high=6+wide*2-anger*2
 shape(H,(-14,3),(-6,-high,4,-high-1,16,-2),(8,5,2,9,-14,3),e=K,d=1.3)
 u=side*aim*6
 oval(u,1,4.7,4.8,K);oval(u-1*side,-.7,1.1,1.05,H)
 shape(K,(-15,3),(-5,-high-4,8,-high-2,24,-5),(18,-2),(15,-1),(0,-high+2,-7,-2,-15,3))
 pop()
 if blink>.1:line(K,1.9,(-13,3),(1,6,11,0,19,-3),a=blink)
 line(A,1.2,(1,9),(7,9,13,5,19,2))
 hatch(9,13,5,2.1,-1.8,3,-1.2,A,.6)
 pop()
def face(kind,t,aim=0,anger=0,voice=0,blink=0,tilt=0):
 man=kind in 'JDST';judge=kind=='J';queen=kind=='Q'
 skin={'J':'b36938','D':'be7742','Q':'d1804b','T':'b77145','S':'b66c41','N':'d38849'}.get(kind,F)
 push(0,0,1,tilt)
 # hair mass, ears, temple shadows
 oval(0,-12,55,67,K)
 for side in [-1,1]:
  push(0,0,side,0,1)
  oval(46,7,9,17,S,K,1.8,r=.23)
  line(M,2,(48,-1),(57,-10,52,9,46,13))
  if kind in 'QD':oval(49,29,4,9,K,G,2)
  pop()
 shape(skin,(-46,-35),(-29,-64,25,-66,46,-34),(45,2),(41,26),(27,48,11,59,0,59),(-14,57,-32,44,-41,25),(-46,2),e=K,d=2)
 shape(S,(-44,-33),(-25,-35),(-36,-13),(-32,6),(-19,18),(-13,35),(1,57),(-14,54),(-39,28))
 shape(A,(-43,-22),(-34,-18),(-40,6),(-24,14),(-16,36),(-37,25),a=.63)
 shape(L,(6,-35),(37,-33),(41,-20),(34,-14),(12,-17),a=.58)
 shape(L,(42,-5),(40,14),(29,35),(17,44),(27,27),(32,19),(16,15),(32,10),a=.68)
 hatch(-37,15,9,1.38,1.42,5,10,M,.66)
 for side in [-1,1]:eye(side,t,blink,aim,anger,1 if judge else .15)
 if queen:
  for side in (-1,1):
   push(0,0,side,0,1)
   shape(M,(15,9),(41,0),(33,7))
   line('753323',1.3,(21,12),(37,8))
   oval(28,16,1.6,1.6,M)
   pop()
 shape(A,(-4,-7),(-5,11),(-10,21),(-1,24),(8,22),(-1,19))
 line(K,1.4,(-8,21),(-5,19,-3,24,2,23),(7,21));line(L,1.6,(0,-2),(2,17),(5,19))
 hatch(-8,25,4,2.9,0,0,3,A,.63)
 hatch(-30,-24,10,2.8,-1,-6,6,A,.44)
 hatch(22,26,6,2,-2,-6,9,A,.52)
 if man:
  shape(K,(-45,3),(-30,19,-28,24,-14,24),(0,19),(15,25),(33,23,37,10,45,4),(42,54),(31,83),(12,96),(-9,96),(-32,83),(-43,55))
  for j in range(-4,5):
   h=91-abs(j)*4
   x=j*8
   line('79452e',1.9,(x,44+abs(j)*.5),(x+6,56,x-4,62,x*.8,h))
   for k in range(3):line('a26537',.9,(x*.92-3,54+8*k),(x*.92,57+8*k),(x*.92+3,54+8*k))
  line(S,1.1,(-26,34),(-12,24,-4,26,0,27),(10,25,20,28,27,34))
 # mouth and expression
 w=(17 if man else 15)+voice*3
 push(0,34)
 shape('772e23' if not man else S,(-w,1),(0,-3),(w,1),(5,7+voice*15,-6,8+voice*15,-w,1))
 shape(K,(-w,1),(-w*.7,-voice*9,w*.65,-voice*9,w,1),(w*.8,1+voice*22,-w*.78,1+voice*22,-w,1))
 if voice<.18:line(K,1.3,(-w,1),(-4,-.3,5,-.3,w,1))
 if voice>.27:
  shape(H,(-w*.77,.8),(0,-voice*4),(w*.72,.5),(7,2.7),(-8,2.8))
  line('a74931',2,(-5,voice*12),(0,voice*11,4,voice*11,6,voice*12))
 if not man:line(L,1.1,(-6,5+voice*12),(4,5+voice*12))
 pop()
 if not man:
  shape(K,(-48,7),(-50,-42),(-34,-78,36,-84,49,-32),(46,9),(37,-22),(15,-24,6,-49,-7,-41),(-18,-30,-31,-27,-39,-26))
  for j in range(5):
   line('75402c',1.4,(-47,-29-j*4),(-16,-35-j*3,-19,-58-j*3,7,-54-j*3))
   line('915434',1.2,(9,-48-j*3),(27,-44-j*3,27,-32-j*3,45,-28-j*3))
  line(G,1.5,(-43,-26),(-15,-35,-19,-49,3,-46))
  if kind=='N':oval(0,-66,29,19,K,G,1.5)
 if judge or queen:
  shape(D,(-48,-34),(-58,-100),(0,-110),(58,-100),(47,-34),e=K,d=4)
  for j in range(-6,7):
   x=j*7.5
   line('734022',2,(x,-45),(x*1.15,-99))
  box(-49,-52,98,17,G,K,2);zig(-46,-49,92,10,10,K)
  if queen:
   for side in (-1,1):
    push(0,0,side,0,1)
    for j in range(3):
     y=-52-j*19
     shape(G,(5,y),(46,y-5,65,y-14,69,y-45),(76,y-18,64,y+3,38,y+4),e=K,d=2)
     line(L,1.6,(32,y),(49,y-4,62,y-10,66,y-23))
    pop()
   emblem(0,-81,25)
  else:emblem(0,-78,16)
 if kind=='T':
  shape(K,(-48,-17),(-53,-78,47,-92,51,-21),(20,-31),(-11,-22))
  line('b48a60',6,(-49,-27),(-11,-23),(45,-39))
 if kind in 'DS':
  for j in range(19):
   a=-.18+j*.194
   x,y=51*cos(a),-12-51*sin(a)
   oval(x,y,10,11,K)
   line('8a522b',1.4,(x-7,y),(x-8,y-10,x+8,y-10,x+6,y),(x+3,y+7,x-4,y+2,x,y-2))
  if kind=='D':
   line(K,13,(-52,-32),(-15,-46,10,-46,52,-32))
   line(G,7,(-52,-32),(-15,-46,10,-46,52,-32));oval(0,-42,8,8,G,K,2);oval(0,-42,4,4,B)
 pop()
def chair():
 oval(0,183,316,26,K,a=.86)
 # raised stone base
 for j in range(3):
  w=232-j*19;y=175-j*19
  box(-w,y,w*2,22,K)
  box(-w,y,w*2,5,'92542d');line(L,1.6,(-w,y),(w,y))
 shape(K,(-151,64),(-156,-369),(-127,-369),(-127,-396),(127,-396),(127,-369),(156,-369),(151,64),e=G,d=4)
 box(-120,-368,240,387,'462823',G,2)
 for j in range(5):
  w=113-j*8;box(-w,-355+8*j,w*2,359-8*j,None,'7d472d',1.6)
 for side in (-1,1):
  push(0,0,side,0,1)
  box(124,-369,24,452,D,G,2)
  for j in range(12):
   y=-350+j*26;shape(G,(127,y),(137,y+8),(146,y),(137,y+17))
  box(113,-86,56,222,K,G,3)
  box(125,-53,31,163,'703618',G,1)
  for j in range(7):emblem(141,-36+j*21,9)
  box(105,-97,70,26,'8e5029',K,3);box(105,-98,70,6,L)
  for j in range(5):line(K,3,(114+j*13,-90),(114+j*13,-78))
  pop()
 box(-114,5,228,134,K,G,2)
 box(-118,-15,236,26,'8d522b',K,3)
 zig(-116,-10,232,13,16,L)
 zig(-120,-393,240,18,19,G)
 emblem(0,-225,71)
clocktime=0
def robes(k):
 if k=='I' and (293.1<=clocktime<326 or 641.86<=clocktime<644.66):return ('665343','a4865b','e7cc8c')
 return {'I':(B,U,V),'Q':('241b24','512533','ab4b32'),'D':('8f421b','d68029','ffd479'),'J':('131e22','2c3734','997045'),'N':('90613e','c08c56','e6bd82'),'S':('643c28','975433','c39660'),'T':('624133','926850','d1a971')}[k]
def hair(k,t):
 if k not in 'IQT':return
 for side in (-1,1):
  push(0,0,side,0,1)
  for i in range(6):
   x=32+i*4
   y=167+sin(i*23)*30
   off=sin(i*.5+t*2)*9+side*sin(t*2.2)*6
   pts=[(x,-25),(x+24,53,x-24+off,48,x+6+off,88),(x+26+off,114,x+23+off,y-18,x+49+off,y)]
   line(K,24,*pts)
   line('47312a',1.8,*pts)
   if i==5:line(G,1.05,*pts)
  pop()
def arm(k,side,stand,breath,t,lift=0):
 base,mid,top=robes(k)
 push(0,0,side,0,1)
 sx,sy=80,-201+breath
 ex=113+13*(1-stand);ey=-105
 wx=136-34*stand+lift*46;wy=-96+stand*117-lift*148
 if lift:
  ex+=28*lift;ey-=31*lift
 line(K,45,(sx,sy),(ex,ey),(wx,wy))
 line(S,38,(sx,sy),(ex,ey),(wx,wy))
 line(F,13,(ex+8,ey-4),(wx+8,wy-2))
 shape(base,(sx-14,sy-34),(sx+40,sy-11,ex+10,ey-48,ex+29,ey-24),(ex-29,ey+5),(sx-16,sy+4),e=K,d=3)
 shape(mid,(sx-2,sy-28),(sx+34,sy-3),(ex+26,ey-26),(ex+14,ey-23))
 line(top,3,(sx+6,sy-26),(ex+26,ey-24),(ex-28,ey+5))
 line(K,2,(sx+1,sy-18),(ex-17,ey-23))
 push(wx,wy,1,-.42*(1-stand)+lift*.69)
 oval(0,4,19,21,F,K,1.6)
 for j in range(4):
  x=-11+j*8
  line(M,9,(x,8),(x-1,31-abs(1-j)*4))
  line(F,6,(x,7),(x-1,30-abs(1-j)*4))
 line(A,10,(-13,0),(-22,13));line(F,7,(-13,0),(-22,13))
 pop();pop()
def character(k,t,stand=0,aim=0,anger=0,voice=0,blink=0,tilt=0,lift=0,lean=0):
 base,mid,top=robes(k)
 breath=2.7*sin(t*2.45)
 rise=stand*147;moving=4*stand*(1-stand)
 push(0,-rise)
 # pleated robe stretching from lap to a planted hem
 b=166+rise
 w=100-24*stand
 flare=sin(2.1*t)*4+moving*17+abs(lean)*114*sin(t*11)
 shape(base,(-64,-58),(-108,-59,-w-2,-4,-w,12),(-w-10,b-70,-w-10,b-18,-126+flare,b),
       (-77,b+14,65,b+14,125+flare,b),(w+26,b-67,w,61,w,0),(100,-36,86,-44,62,-58),e=K,d=4)
 for j in range(-5,6):
  x=j*w*.157;xx=j*21+flare
  shape(mid,(x,-35),(x+19,16,xx-7,b-71,xx+12,b-5),(xx,b-3),(xx-6,b-80,x+3,38,x-5,7))
  line(top,1.4,(x,4),(x-7,49,xx+6,b-32,xx,b-9))
  hatch(xx-8,b-21,3,3,0,3,13,K,1.2)
 line(top,3,(-119+flare,b-11),(-57,b+4,63,b+4,118+flare,b-11))
 if k=='D':
  for j in range(3):
   for i in range(13):
    x=i*15-92;y=j*46+5+sin(i*.5)*6
    shape(top,(x,y),(x+13,y-2),(x+6,y+30+6*sin(i*4)),e=base,d=1)
    line(mid,1,(x+5,y),(x+6,y+17))
 push(0,breath,1,lean+.055*moving)
 if stand<.995:
  # Foreshortened knees support a folded apron, extending forward of the waist.
  a=1-stand
  for side in (-1,1):
   push(0,0,side,0,1)
   shape(mid,(0,-61),(57,-58,97,-60,100,-9+22*a),(109,18,89,47,86,52),(7,51),(0,30),a=a)
   line(top,2,(9,12),(32,-6,72,-15,89,4),a=a)
   for m in range(6):
    line(base,2,(3,20+m*6),(16,10+m*6,69,2+m*4,88,16+m*7),a=a)
   shape(base,(0,13),(22,46),(11,99),(0,116),a=.9*a)
   line(top,2,(96,13),(75,50,71,80,89,146),a=a)
   pop()
  if k=='D':
   for i in range(12):
    x=i*15-85
    shape(top,(x,26),(x+13,24),(x+8,51+4*sin(i)),e=base,d=1,a=a)
 # back hair behind shoulders
 push(0,-291);hair(k,t);pop()
 arm(k,-1,stand,0,t)
 arm(k,1,stand,0,t,lift)
 shape(S,(-28,-262),(-27,-227),(-78,-210),(-48,-125),(57,-133),(81,-210),(26,-227),(26,-267),e=K,d=3)
 shape(A,(-27,-254),(24,-259),(17,-229),(-6,-205),(-28,-224))
 shape(base,(-91,-202),(-62,-181),(-55,-101),(-80,-39),(-80,-28),(0,-14),(84,-31),(70,-60),(57,-98),(93,-215),(56,-237),(-19,-193),(-62,-225),e=K,d=4)
 shape(mid,(-93,-185),(-48,-143,-52,-105,-74,-57),(18,-81),(57,-101),(67,-167),(88,-207),(61,-235),(-27,-163),(-75,-215))
 shape(top,(-76,-221),(-4,-155),(48,-122),(19,-119),(-89,-200))
 for j in range(7):
  y=-195+16*j
  line(base,3,(-59,y+46),(8,y+27,36,y+12,63,y-14))
  line(top,1.4,(-51,y+41),(5,y+21,26,y+16,54,y-7))
 shape(mid,(-62,-127),(9,-167,36,-189,54,-239),(80,-221),(49,-133,-14,-128,-62,-92),e=K,d=2)
 line(top,4,(-62,-120),(7,-157,43,-188,57,-232))
 for j in range(18):
  f=j/18;x=-56+120*f;y=-118-66*f-37*f**4
  line(base,1.8,(x,y),(x+6,y+9))
 if k in 'QDJ':
  line(top,5,(-64,-75),(0,-56,56,-73,64,-80))
  if k=='D':
   for j in range(14):
    x=65-j*10;y=-213+j*7
    line(top,4,(x,y),(x+7,y+17))
   emblem(0,-66,17)
 if k=='Q':
  for j in range(4):
   line(G,4,(-57,-215+j*6),(-40,-177+j*7,31,-169+j*7,56,-216+j*6))
  emblem(0,-153,16)
 if k=='I':
  # The underworld silhouette wears a plain wrap. No restored jewels.
  line(top,2,(56,-235),(42,-184,-15,-141,-59,-126))
 push(aim*3,-291,1,tilt)
 face(k,t,aim,anger,voice,blink)
 pop()
 pop();pop()
def stage(k,t,**kw):
 push(640,472,.885)
 chair()
 if k:character(k,t,**kw)
 pop()
def pair(t):
 # Matched locked frame. Rise, clear the seat, cross to the mark, settle.
 q=E(t,307.07,308.14)
 shift=E(t,307.74,309.54)
 move=E(t,308.33,309.78)
 sit=E(t,309.55,310.17)
 for xp,o in [(640-820*shift,shift),(640+485*(1-move),1-move)]:
  oval(xp,632+o*20,155,18,K,a=.25*o)
  oval(xp,635+o*20,97,12,K,a=.72*o)
 if t<311.7:
  push(640,472,.885);chair();pop()
  push(640-820*shift,472+22*shift+sin(shift*7*pi)*8,.885)
  character('Q',t,q,aim=1-shift*1.6,blink=bump(t,307.08,307.15,307.24),tilt=.07-.13*q,lean=.13*bump(t,306.86,307.18,307.74)-.094*bump(t,307.73,308.23,309.38))
  pop()
 else:
  push(640,472,.885);chair();pop()
 push(640+485*(1-move),472+20*(1-move)+8*sin(move*5*pi)+5*bump(t,310.11,310.2,310.44),.885)
 character('I',t,1-sit,aim=-1+move,tilt=-.07+.09*move,blink=bump(t,310.01,310.1,310.21),lean=-.06+.06*move+.1*bump(t,309.53,309.84,310.2))
 pop()
def portrait(k,t,zoom,aim,anger,voice,blink,tilt=0):
 push(640,349,zoom,tilt)
 # shoulders and neck below the extreme close-up
 base,mid,top=robes(k)
 shape(S,(-26,37),(-28,76),(-99,109),(-120,188),(120,188),(99,107),(27,76),(26,37),e=K,d=2)
 shape(M,(-27,47),(20,52),(-26,76))
 shape(mid,(-69,94),(6,130),(53,87),(106,103),(159,198),(-185,198),(-108,109),e=K,d=2)
 line(top,5,(-60,165),(27,118,38,111,60,87))
 hair(k,t)
 face(k,t,aim,anger,voice,blink)
 pop()
def judges(t):
 for j in range(7):
  x=640+(j-3)*176
  y=335+abs(3-j)*5
  k=E(t,316.32+.13*abs(3-j),317.65+.13*abs(j-3))
  push(x,y,.78)
  box(-105,-271,210,818,K,D,4)
  line(G,2,(-100,-237),(-100,460));line(G,2,(100,-237),(100,460))
  zig(-100,-253,198,15,10,'81552e')
  for i in range(5):line('483322',2,(-98+i*3,-238),(-98+i*3,395))
  emblem(0,-183,22,'a7612c',j*.17)
  push(0,277+18*(1-k),1.04+.037*sin(j*12),0,1.04+.021*cos(j*4))
  character('J',t+j*.7,aim=(3-j)*.18,blink=1-k,tilt=.013*(j-3))
  pop();pop()
def jaw(t,when):
 return sum(v*bump(t,when+i,when+i+.083,when+i+d) for i,v,d in [(-.07,.39,.18),(.16,.29,.2),(.43,.61,.24),(.69,.32,.18)])
def digit(x,y,length,width,angles,c=F,shade=A,edge=K):
 push(x,y)
 for j,ang in enumerate(angles):
  ctx.rotate(ang)
  n=length*[.45,.31,.24][j]
  w=width*(1-.115*j)
  line(edge,w+4,(0,0),(n,0));line(shade,w,(0,0),(n,0))
  line(c,w*.72,(0,-w*.116),(n,-w*.116))
  line(L if c==F else '93704e',1.7,(1,-w*.42),(n-3,-w*.42))
  if j==2:
   shape('ffcf8e' if c==F else K,(n*.6,-w*.26),(n+.08*w,-w*.26),(n+w*.22,0),(n*.57,0),a=.7)
  ctx.translate(n,0)
 pop()
def tool_hand(t):
 # fingers unfold in sequence while the rod is pulled by the keeper
 u=E(t,286.43,287.68);o=E(t,286.23,287.02)
 tilt=.055+.14*o
 push(581-115*o,377+43*o,1,tilt)
 shape(S,(-845,-63),(-230,-56,-177,-57,-136,-87),(-39,-132),(39,-103),(105,-66),(110,51),(78,83),(9,102),(-124,72),(-185,56,-328,136,-834,131),e=K,d=6)
 shape(F,(-850,-60),(-227,-55,-169,-58,-144,-80),(-87,-104),(25,-81),(-23,28),(-200,20),(-810,95))
 shape(A,(-780,125),(-183,15),(-89,36),(-24,99),(-132,63),(-780,151))
 for j in range(11):
  line(M,2,(-519+j*12,77-j*2),(-292+j*9,44-j*2),(-188+j*5,56-j))
 line(L,5,(-830,-62),(-270,-50,-186,-51,-128,-85))
 line(A,4,(-80,-73),(-86,-10,-38,34,19,31))
 # thumb behind rod
 digit(-80,-67,177,58,[-.62-.41*o,.56+.12*o,.77-.54*o])
 pop()
 pull=E(t,286.49,287.95)
 handx=650+810*pull;handy=361-134*pull
 push(handx,handy,1,.085-.52*pull)
 box(-24,-343,48,684,B,K,6)
 box(-17,-342,10,678,U);box(-9,-342,3,678,V)
 for j in range(31):line(V,2,(8,322-21*j),(22,315-21*j))
 for j in [-1,1]:
  push(0,j*309,1,0,j)
  box(-29,-9,58,40,G,K,3)
  zig(-26,-6,52,15,6,K)
  box(-32,19,64,6,L,K,1)
  pop()
 # free loop rolls and swings back against the keeper's pull
 push(8,-94,1,.22+.055*sin(t*3)+bump(t,286.48,287.43,288.55)*.62)
 for i in range(4):
  x=105+i*7;y=311+16*i
  for c,w in [(K,14),(G,9),(L,2)]:
   line(c,w,(-2,0),(x*.3,69,x*1.41,y*.43,x*.82,y*.85),(x*.57,y*1.17,-x*.36,y*1.22,-x*.47,y*.79),(-x*.58,y*.44,-x*.25,y*.19,6,1))
 pop()
 for j in range(5):
  line(K,13,(-30,-109+10*j),(31,-118+10*j))
  line(G,9,(-30,-109+10*j),(31,-118+10*j))
 pop()
 push(581-115*o,377+43*o,1,tilt)
 for j in range(3,-1,-1):
  a=E(t,286.19+.06*j,286.8+.084*j)
  digit(-13-j*3,-65+j*41,188-j*12,43-j*1.5,[-.08+.046*j+(-.21+.132*j)*a,1.29*(1-a)+a*.095,1.98*(1-a)+a*.095])
 pop()
 # the keeper's hand approaches from the opposite side
 v=E(t,285.34,286.21);gr=E(t,286.05,286.42)
 push(730+690*(1-v)+810*pull,158-116*pull,-1,.13-.19*pull,1)
 shape(D,(-842,-43),(-138,-52),(-40,-80),(37,-58),(35,56),(-58,68),(-137,43),(-830,88),e=K,d=6)
 line(G,3,(-745,79),(-132,37),(-58,62))
 for j in range(4):digit(-9,-52+34*j,161-j*7,34,[-.21+.052*j,.32+gr*1.2,.25+gr*1.32],D,K)
 pop()
def doors(t):
 o=E(t,289.48,291.54)
 background('hall',1.47,tint=.3)
 glow(640,320,227,L,.55*o)
 for i in [-1,1]:
  push()
  ctx.rectangle(0 if i<0 else 640+390*o,0,640-390*o,721);ctx.clip()
  background('gate',1.03+.04*o,390*o*i)
  pop()
  line(L,2+o*6,(640+i*390*o,0),(640+i*390*o,720),a=.42+.5*o)
 # backlit shape of a woman on the threshold
 push(640,630,.59+.1*o)
 character('I',t,1,tilt=-.12)
 # Rank garment still attached until the last threshold. Match its edging to the wipe.
 shape(B,(-83,-334),(-59,-384),(47,-362),(87,-331),(99,158),(-112,158),e=K,d=4)
 line(G,9,(-76,-331),(-96,154))
 line(G,7,(72,-331),(87,154))
 for i in range(8):emblem(-54-i*2,-303+i*58,17)
 for j in range(7):line(U,6,(-14+j*10,-297),(-34+j*16,144))
 line(L,4,(-68,-347),(2,-315),(66,-337))
 pop()
 box(0,0,1280,720,K,a=.17)
def cloth(t):
 # gold-edge dress swept across lens, each trailing fold lags the pull
 v=E(t,291.55,294.96)
 left=-1850+3350*v
 for i in range(18):
  x=left+i*100
  a=sin(i*.89-5*t)*34
  b=45*cos(t*3.1+i*.94)
  def curve(q):return [(x+q+223,-100),(x+q-106+a,161,x+q+159+b,450,x+q-132,885)]
  p=curve(0);r=curve(119)
  shape((U,B,'1b4464','2e6690')[i%4],*p,(r[1][4],r[1][5]),(r[1][2],r[1][3],r[1][0],r[1][1],r[0][0],r[0][1]))
  line(D,8,*p)
  for j in range(6):line(V if i%2 else B,1.6,*curve(13+j*7))
  if i in (0,16):
   for j in [8,69]:line(G,8,*curve(j));line(L,2,*curve(j))
   for k in range(18):
    z=k/18
    xx=(1-z)**3*p[0][0]+3*(1-z)**2*z*p[1][0]+3*(1-z)*z*z*p[1][2]+z**3*p[1][4]
    yy=-100*(1-z)**3+483*(1-z)**2*z+1350*(1-z)*z*z+885*z**3
    emblem(xx+38,yy,20,G)
def jug(t):
 # tumble about the lower rim and spill from the moving lip
 ground=555; angle=1.42*E(t,647.96,648.75)-.082*bump(t,648.74,648.86,649.17)
 def mouth(a):
  return 470-36*cos(a)+327*sin(a),ground-max(0,58*sin(a)-171*cos(a))-36*sin(a)-327*cos(a)
 oval(443+160*sin(angle),ground,189,23,K,a=.65)
 push(470,ground-max(0,58*sin(angle)-171*cos(angle)),1,angle);ctx.translate(-91,0)
 for s in (-1,1):
  push(0,0,s,0,1)
  line(K,36,(86,-277),(175,-302,175,-184,123,-181))
  line(G,21,(86,-277),(175,-302,175,-184,123,-181))
  pop()
 shape('9a4024',(-76,-330),(-66,-254,-149,-269,-149,-171),(-149,-108,-117,-45,-91,0),(85,0),(122,-52,148,-107,148,-177),(148,-251,67,-241,76,-330),e=K,d=6)
 shape(G,(10,-318),(-13,-252,-56,-163,11,-12),(72,-12),(202,-239,47,-229,61,-319))
 for j in range(22):
  line(M,2,(-109+j*4,-225),(-146+j*3,-166,-123+j*3,-100,-82+j*3,-34))
 for y in [-208,-198,-162,-155,-104,-95]:line(K,5,(-137,y),(-60,y+11,75,y+11,137,y))
 zig(-134,-190,264,24,14,M)
 oval(0,-328,94,20,K,G,7)
 line(L,4,(-89,-331),(-77,-360,83,-351,94,-328));pop()
 def drop(t0,now):
  a=1.42*E(t0,647.96,648.75)-.082*bump(t0,648.74,648.86,649.17)
  x,y=mouth(a);s=now-t0
  return (x+430*s,y+93*s+1810*s*s)
 # liquid stream follows a family of ballistic trajectories
 pts=[]
 for j in range(72):
  tt=t-j*.008
  if tt<648.41:break
  x,y=drop(tt,t)
  pts.append((x,min(ground+13,y)))
  if y>ground+13:break
 if len(pts)>1:
  line('c3ae81',33,*pts);line('fff1c9',24,*pts)
  line('fffbe8',7,*[(x+5,y)for x,y in pts])
 r=E(t,648.81,650.73)**.55
 if r>0:
  oval(945,573,292*r,44*r,'ffeabe')
  for j in range(16):
   a=2*pi*j/16
   oval(945+252*cos(a)*r,573+31*sin(a)*r,103*r,17*r,'ffeabe')
  for j in range(22):
   p=(t-648.82-.017*j)%(.43+.03*(j%3))
   if t>648.82+.017*j:
    x=920+160*sin(j*7)*p*3
    y=571-450*p+970*p*p
    oval(x,y,4,9,H,r=sin(j))
def claw(x,y,side,t):
 push(x,y,side,.23*side,1)
 shape(K,(-900,-66),(-118,-43),(-48,-83),(63,-48),(28,49),(-100,44),(-945,130),e='5d4127',d=2)
 for j in range(4):
  p=28-j*16;q=-59+27*j
  shape(K,(p-43,q),(p+53,q-15,p+100,q-8,p+108,q+53+t*34),(p+85,q+12+t*5),(p-44,q+27),e='624932',d=1.6)
 pop()
def hall(t,z=1):
 background('hall',max(1,z),tint=.13)
 glow(640,412,490,G,.14+.045*sin(t*6.1))
def gallery(t):
 # Pairs of matched close-ups: gaze, sentence, shout.
 judge=t<400 or 653.45<=t<655.32
 k='J' if judge else 'I'
 u=t-320.56 if t<400 else t-651.11
 if t>600 and judge:u=1.22+(t-653.45)*.36
 if t>655.3:u=1.64+(t-655.32)*.81
 aim=.72-1.05*E(u,.39,.68)
 angry=.18+.8*E(u,1.4,2.07)
 blink=bump(u,.24,.37,.49)
 voice=jaw(u,2.12) if u<3.16 else .96*E(u,3.68,4.01)*(1-.41*E(u,4.14,4.63))
 if t>655.3:
  voice=jaw(t,655.8)+.86*E(t,658.09,658.42)*(1-.52*E(t,658.63,658.99))
 if t<400 or judge:background('hall',1.3,tint=.68)
 else:background('tree',1.44,tint=.46)
 zoom=8.85-.5*u if u<1.68 else 4.21+.45*E(u,1.9,3.7)
 if t>655.3:zoom=4.24+.5*E(t,655.32,657.93)
 if u>=3.66:zoom=4.92-.98*E(u,3.65,4.14)
 # slight recoil at the command
 if 324.45<t<325.4 or 658.28<t<659.8:
  shake=bump(t,324.45,324.55,325.07) if t<400 else bump(t,658.28,658.46,659.06)
  ctx.translate(3*shake*sin(79*t),5*shake*cos(90*t))
 portrait(k,t,zoom,aim,angry,voice,blink,-.034+.05*E(u,1.4,2))
 if t<400:glow(652,673,388,'cc5d26',.18*voice)
def procession(t):
 background('tree',1.39,-20,-50,.47)
 for i,k in enumerate('NST'):
  x=269+i*374
  a=E(t,635.14+i,635.78+i)
  spot=bump(t,634.92+i,635.73+i,638.75+i*.32)
  push(x,625+21*(1-a),.84)
  oval(0,20,185,26,K,a=.81)
  push(0,-31,1,0,1)
  # bowed figures with a low hem spread over the ground
  shape(robes(k)[0],(-82,-78),(-132,-43,-181,1,-168,45),(163,45),(148,-38,101,-55,66,-82))
  character(k,t+i,0,aim=.4,blink=1,tilt=(-.24+.13*spot),lean=.12*sin(i+1.2)+.08*spot)
  pop()
  pop()
  box(x-184,0,368,720,K,a=.53*(1-spot)*(1-E(t,638.1,638.9)))
  if i<2:line('bd8a50',1,(x+186,53),(x+186,667),a=.64)
 box(0,632,1280,88,'35271e')
 for j in range(61):
  x=j*22-30
  line('815033',1,(x,638+j*11%80),(x+40,636+j*11%80))
  oval(x,636+5*sin(j),24,8+4*cos(j),'35271e')
 dust(t,98,29)
def orchard_stage(t,grabbing=False):
 background('tree',1.03,8*sin(t*.45))
 glow(900,272,380,L,.22)
 a=E(t,645.07,645.56) if grabbing else 0
 stage('D',t,aim=.68-.78*E(t,627.7,629.04)-.81*a,tilt=-.04+.12*a,blink=bump(t,628.02,628.1,628.23),lean=-.12*a,lift=.46*a)
 if grabbing:
  for d in [1,-1]:
   u=E(t,644.78+(d+1)*.14,645.53+(d+1)*.14)
   claw(640-d*(135+586*(1-u)),475-38*u+13*d,d,u)
 orchard(t)
def scene(t):
 global clocktime
 clocktime=t
 if t<287.79:
  background('gate',1.31,tint=.3)
  glow(850,210,560,'df7c34',.23)
  camera(1.01+.136*E(t,283.3,286.55),610+87*E(t,286.42,287.9),347)
  tool_hand(t);pop()
 elif t<289.61:
  background('gate',1.24,tint=.49)
  portrait('I',t,3.87-.31*E(t,287.8,289.6),.91-.55*E(t,288.9,289.4),.1+.56*E(t,288.1,289.5),jaw(t,288.24),bump(t,288.86,288.94,289.04),-.12+.05*sin(t*4))
 elif t<295:
  if t<293.1:doors(t)
  else:
   hall(t);push(640,624,.57);character('I',t,1,blink=1,tilt=.17);pop()
  cloth(t)
 elif t<311.62:
  hall(t)
  camera(1+.035*E(t,305.5,307.69)+.302*E(t,309.66,310.89),640,334+16*E(t,309.68,310.95))
  pair(t);pop()
 elif t<315.5:
  hall(t)
  portrait('I',t,2.52+.65*E(t,311.62,315.55),-.7+1.5*E(t,313.1,313.47),.08,0,bump(t,313,313.11,313.26),.035*sin(t*2))
 elif t<320.56:
  hall(t,1.3)
  camera(1+.049*E(t,315.5,320.56),640,308)
  judges(t);pop()
  # dark silhouette of Inana low in the foreground
  push(640,753-41*E(t,317.42,319.99),2)
  oval(0,-5,58,74,K)
  for j in range(-6,7):
   line('553525',1.3,(j*4,-70+abs(j)*1.9),(j*10,-56,j*5,-30,j*10,23))
  pop()
 elif t<326:gallery(t)
 elif t<631.02:
  camera(1.38-.38*E(t,626.13,629.89),640,342+18*E(t,626.13,629.89))
  orchard_stage(t);pop()
 elif t<635.15:
  background('tree',1.42,tint=.18)
  portrait('D',t,2.8+.47*E(t,631.1,635.1),-.7+.9*E(t,633.04,633.42),.08,0,bump(t,633.4,633.52,633.61),-.065+.065*E(t,633.2,634.4))
  orchard(t)
 elif t<640.21:procession(t)
 elif t<644.66:
  if t<641.86:orchard_stage(t)
  else:
   hall(t);stage('I',t,aim=-.12,tilt=.02)
   glow(640,235,600,'b05325',.12*bump(t,641.86,641.97,642.4))
 elif t<647.5:
  camera(1.45+.5*E(t,644.68,646.93),640,380+44*E(t,644.68,646.93));orchard_stage(t,True);pop()
 elif t<650.69:
  background('tree',1.16,0,-36,.32)
  box(0,425,1280,295,'4e2a1a')
  for i in range(120):
   x=i*137%1350-50;y=433+i*159%290
   line('996032',1+i%3,(x,y),(x+51+i%20,y-2))
  jug(t)
 elif t<658.86:gallery(t)
 else:
  background('tree',1.17,tint=.32)
  # The command cuts to the condemned man between the closing shadows.
  portrait('D',t,3.14+.49*E(t,658.86,660.23),-.96+1.42*E(t,659.12,659.38),0,.23,bump(t,659.02,659.09,659.22),-.12)
  for side in [1,-1]:
   u=E(t,658.83,660.28)
   claw(640-side*(555-467*u),453+85*side+77*u,side,u)
 dust(t,56)
 # Natural edge falloff; warm point sources by the throne.
 if 305<t<320 or 641.86<=t<644.66:
  for i in (-1,1):
   glow(640+i*605,517,282,'ef6b1c',.136+.025*sin(8*t+i)+.009*cos(24*t))
 gr=ca.RadialGradient(640,354,221,640,354,785)
 gr.add_color_stop_rgba(0,0,0,0,0);gr.add_color_stop_rgba(.67,0,0,0,.058);gr.add_color_stop_rgba(1,.015,.036,.055,.52)
 ctx.set_source(gr);ctx.paint()
def frame(idx,w,h):
 cut=idx
 for a,b in spans:
  if cut<b-a:break
  cut-=b-a
 t=(a+cut)/24
 global ctx
 surface=ca.ImageSurface(ca.FORMAT_RGB24,w,h)
 ctx=ca.Context(surface)
 ctx.scale(w/1280,h/720);ctx.set_line_join(ca.LINE_JOIN_ROUND);ctx.set_line_cap(ca.LINE_CAP_ROUND)
 scene(t)
 # Dip between non-contiguous excerpts, with a shorter dip into the milk shot.
 fade=min(E(cut,0,8),1-E(a+cut,b-9,b))
 if fade<1:box(-30,-30,1340,790,K,a=1-fade)
 surface.flush()
 im=cv.cvtColor(np.frombuffer(surface.get_data(),np.uint8).reshape(h,w,4),cv.COLOR_BGRA2BGR)
 plus,minus=paper
 cv.add(im,plus,im);cv.subtract(im,minus,im)
 return im
def offset(t):
 i=0
 for a,b in spans:
  if a<=round(t*24)<b:return i+round(t*24)-a
  i+=b-a
 raise ValueError(t)
if __name__=='__main__':
 if sys.argv[1]=='render':
  start,end=map(int,sys.argv[2:4])
  w,h=1920,1080
  paper=texture((w,h))
  out=Path('shots')/f'{start:04}.mp4'
  enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','24','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-video_track_timescale','24000',str(out)],stdin=subprocess.PIPE)
  for i in range(start,end):
   j=i
   for a,b in spans:
    if j<b-a:break
    j-=b-a
   ts=(a+j)/24
   if any(m<ts<n for m,n in [(285.52,285.98),(286.32,287.64),(291.6,294.42),(307.9,309.79),(645,645.87),(648.05,648.78),(659.2,660.16)]):
    f=cv.addWeighted(frame(i-.13,w,h),.5,frame(i+.13,w,h),.5,0)
   else:f=frame(i,w,h)
   enc.stdin.write(memoryview(f))
   if i%60==0:print(i,flush=True)
  enc.stdin.close()
  assert enc.wait()==0
  assert int(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames','-of','csv=p=0',str(out)]))==end-start
 else:
  w,h=960,540;paper=texture((w,h))
  for arg in sys.argv[2:]:
   cv.imwrite('review/f'+arg+'.jpg',frame(offset(float(arg)),w,h))
