"""Series 01 • The two promises. Run from Animation/. Coordinates 1280x720."""
import sys, json, bisect, os
sys.path.insert(0,'../../Ep 01 - Inana/Animation')
import scene as ink
from scene import *
from math import atan2,sqrt
from pathlib import Path as P
import subprocess as sp
from functools import lru_cache
os.environ['OPENBLAS_NUM_THREADS']='1'
T='36a499'; PE='9de1ca'; R='d2502f'; C='f6deaf'; BK='081824'; slate='244357'
original=ink.robes
ink.robes=lambda k:{'N':('124344','247871','8bd1b1'),'S':('672426','b7412d','ff9771'),'T':('392636','73455a','e19686')}.get(k) or original(k)
@lru_cache(4)
def plate(n):return ca.ImageSurface.create_from_png(str(n)+'.png')
ink.plate=plate
def label(x,y,msg,size,color=C,bold=True,serif=False):
 ctx.select_font_face('DejaVu Serif' if serif else 'Inter',0,int(bold))
 ctx.set_font_size(size);w=ctx.text_extents(msg)[2];ctx.move_to(x-w/2,y);setc(color);ctx.show_text(msg)
def fade(a,clr=K):
 if a>0:box(-20,-20,1320,760,clr,a=clamp(a))
def shade(dark=.55):
 grad=ca.RadialGradient(640,322,205,640,322,785)
 grad.add_color_stop_rgba(0,*col(BK),0);grad.add_color_stop_rgba(1,*col(K),dark)
 ctx.set_source(grad);ctx.paint()
def name(x,y,title,role):
 w=max(318,len(title)*26,len(role)*17)
 box(x-w/2,y-49,w,102,BK,a=.94)
 line(G,2,(x-w/2,y-49),(x+w/2,y-49))
 label(x,y-3,title,36,C,True,True);label(x,y+33,role,23,PE)
def hand(x,y,s,r,f=F,open=1):
 push(x,y,s,r)
 oval(0,0,26,31,f,K,3)
 for i in range(4):
  X=i*13-19;Y=15;end=(X+(i-1.5)*5*open,19+(37-abs(i-1)*5)*open)
  line(K,14,(X,Y),end);line(f,10,(X,Y-1),end)
 line(K,18,(-18,-8),(-35,17));line(f,12,(-18,-8),(-35,17))
 line(A,2,(-14,6),(5,2),(16,-3));pop()
def ring(x,y,s,rot=0):
 push(x,y,s,rot)
 for w,c in [(18,K),(13,'7f6560'),(3,L)]:oval(0,0,47,34,None,c,w)
 box(-10,28,20,17,G,K,2);oval(0,37,4,4,K);pop()
def cuffs(x,y,s,rot=0):
 push(x,y,s,rot)
 for i in range(-3,4):oval(i*24,55-1.8*i*i+4*sin(t*3+i*.1),16,6+(i%2)*5,None,G,5,r=-.14*i)
 for side in (-1,1):ring(115*side,0,1,side*.38)
 pop()
def actor(k,x,y,s,look=0,act='',rot=0):
 # y is the center of the face. Shoulders, eyelids, wrists and gaze have separate timing.
 role=k;old=k in 'BM';k='N' if old else k
 w=E(u,.1,.62); z=bump(u,.13,.43,.93)
 tilt=.028*sin(t*1.6+x)+.045*look+rot
 blink=bump((t+x*.007)%4.73,.02,.13,.25)
 if act=='sleep':blink=1;tilt=.36
 if act=='wake':blink=max(1-E(u,.1,.23),bump(u,.47,.55,.67));tilt+=.27*(1-w)
 if act=='no':tilt+=.13*sin(14*u)*z
 if act=='yes':y+=13*s*z
 if act in ('grief','cry'):tilt+=.12*w;blink=max(blink,z)
 if act=='look':look=1-2*E(u,.31,.40)
 if act=='nod':tilt-=.11*z
 y+=s*2.2*sin(t*2.2+x)
 push(x,y,s)
 if old:
  shape('bbb6a9' if role=='B' else '773d37',(-50,-53),(8,-120,65,-74,68,-28),(91,149),(-104,127),(-70,-33),e=K,d=4)
 # lower robe to neck
 prev=ink.arm;palette=ink.robes
 if old:ink.robes=lambda k: ('493453','824764','e3a29c') if role=='B' else ('673617','bf7631','ffda81')
 both=act in ('bound','plead','grief','wake')
 if both or act in ('swear','reach'):
  ink.arm=lambda k,side,*a: None if both or side==-1 else prev(k,side,*a)
 push(0,438)
 character(k,t,stand=1,aim=look*.89+.08*sin(4*t),anger=.35 if act=='warn' else -.17,
  voice=(.25+.43*abs(sin(t*10))) if act in ('warn','cry','talk') and .1<u<.85 else 0,
  blink=blink,tilt=tilt,lift=.74*z if act in ('talk','warn','no','yes') else 0)
 pop()
 ink.arm=prev;ink.robes=palette
 if old:
  line('e6d4ae' if role=='B' else 'cd7850',16,(-61,71),(-84,-119,82,-123,62,69))
  for a in (-1,1):
   for j in range(3):line(M,1,(27*a,12+j*3),(38*a,10+j*3))
 if k=='N' and not old:
  oval(0,87,8,11,T,K,2)
  for a in (-1,1):oval(51*a,34,5,10,T,G,2)
 if act in ('cry','grief','tear'):
  for side in [-1,1]:
   dy=(u*1.5+(side+1)*.16)%1
   line(PE,2,(side*24,6),(side*29,9+34*dy),a=.7)
   oval(side*29,9+34*dy,2,4,PE,a=1-dy*.6)
 if act in ('bound','plead','grief','wake','swear','reach'):
  for a in (-1,1):
   if act in ('swear','reach') and a==1:continue
   px,py,ang=34,222,-2.95
   if act=='plead':px,py=35+68*w,220-285*w
   if act in ('grief','wake'):px,py=52,134-112*z
   if act=='swear':px,py,ang=121,148-174*w,-3.22
   if act=='reach':px,py,ang=114+90*w,190-81*w,1.6
   push(0,0,a,0,1)
   ex,ey=120+px*.28,197+(py-120)*.41
   for c,W in ((K,44),(S,37),(F,18)):line(c,W,(91,119),(ex,ey),(px,py))
   hand(px,py,.72,ang,F,.72)
   if act in ('bound','plead'):ring(px,py+20,.59,.1)
   pop()
  if act in ('bound','plead'):
   for m in range(-2,3):oval(m*(px/2.4),py+41-3*m*m,max(13,px/4),6,None,G,4,r=-.23*m)
 pop()
def hunter(x,y,s,side=1,walk=False):
 push(x,y,s*side,0,s);phase=t*6+x*.003
 if walk:
  for a in (-1,1):line(K,32,(0,190),(a*45*sin(phase),275),(a*74*sin(phase-.5),342-25*max(0,a*cos(phase))))
 push(0,6*sin(phase*2) if walk else 3*sin(t*1.7))
 shape(K,(-55,36),(-81,72),(-118,246),(-67,192),(-92,308),(-34,284),(-1,324),(47,274),(84,299),(65,166),(111,235),(79,71),(41,31),e='794130',d=3)
 for i in range(6):
  v=sin(t*3+i)*12
  shape('202830',(-85+i*26,79),(-46+i*23,81),(-72+i*28+v,261-23*(i%2)))
  line('644236',2,(-68+i*26,81),(-72+i*28+v,246-23*(i%2)))
 shape('172631',(-64,58),(-46,-64),(12,-97),(59,-36),(65,43),(1,94),e=K,d=6)
 shape(K,(-46,-16),(7,-56),(45,-8),(25,44),(6,64),(-32,32))
 for a in (-1,1):
  shape('ffb553',(a*7,4),(a*35,-7),(a*23,7))
  line(R,3,(a*16,13),(a*12,28))
 line(G,3,(-59,35),(3,81),(55,30))
 pop();pop()
def pack(x,y,s,moving=True):
 for j in [0,2,1]:
  hunter(x+(j-1)*235*s,y+(j!=1)*28*s,s*(1 if j==1 else .78 if j==0 else .64),1,moving)
def reeds(x,y,s,count=15,bright=False):
 push(x,y,s)
 for j in range(count):
  h=180+92*cos(11*j);p=(j-count/2)*20
  a=.12+.17*sin(j*3.5)+.065*sin(t*2+j*.6)
  c=(G,L,'968945')[j%3] if bright else (K,BK,'173335')[j%3]
  push(p,0,1,a);line(c,5,(0,0),(-10,-h*.5,13,-h*.76,0,-h))
  oval(0,-h,8,30,c)
  shape(c,(0,0),(-12,-h*.65,-61,-h*.61,-64,-h*.88),(-12,-h*.66,-1,-h*.51,0,0))
  pop()
 pop()
def stem(x,y,s,r):
 push(x,y,s,r)
 line(G,11,(0,0),(8,-115,-6,-246,0,-326));oval(0,-363,17,64,G,K,4)
 for a in (-1,1):
  shape(T,(0,-60),(a*9,-202,a*99,-162,a*102,-279),(a*120,-161,a*45,-189,0,-60),e=PE,d=2)
 for j in range(12):line(L,2,(-12,-402+7*j),(11,-393+7*j))
 pop()
def pairreeds(x,y,s,sep):
 for a in (-1,1):stem(x+a*(24+85*sep),y,s,a*(.02+.45*sep)+.03*sin(t*2))
def bird(x,y,s,p):
 push(x,y,s)
 for a in (-1,1):
  push(0,0,a,-a*.74*sin(p),1)
  shape(K,(0,0),(36,-20,86,-18,126,-49),(104,-11),(123,-18),(98,3),(68,17,22,8,0,16))
  pop()
 oval(0,5,9,28,K);pop()
def animal(x,y,s,dog=False,ram=False):
 push(x,y,s)
 oval(0,0,114,10,K,a=.43)
 c=K if dog else C
 for a in [-1,1]:
  for j in [0,1]:
   p=a*59+j*19-9
   line(K,13,(p,-73),(p-8*a,-30),(p,0),(p+8,0))
 if dog:
  line(K,17,(-60,-85),(-120,-65,-130,-127,-102,-132))
  oval(0,-81,85,42,K);oval(72,-108,33,46,K,r=.42)
 else:
  oval(0,-84,100,58,C,K,4)
  for j in range(18):
   a=j*pi/9;oval(88*cos(a),-84+48*sin(a),24,21,C)
  for j in range(12):line('b49364',2,(-83+14*j,-95+20*cos(j*4)),(-80+14*j,-87+20*cos(j*4)),(-74+14*j,-94+20*cos(j*4)))
 push(87,-134+6*sin(t*2+x),1,.09*sin(t*1.7))
 oval(2,5,33,43,K);oval(30,20,30,16,K)
 if dog:
  shape(K,(-26,-12),(-41,-70),(7,-30),(34,-66),(30,0))
  line(G,6,(-37,10),(9,43));line(slate,4,(-20,-22),(-1,-28),(23,-18))
 else:oval(-36,-5,24,10,K,r=-.4)
 if ram:
  for j in range(32):
   a=j*.21;r=40-j*.93;oval(-21+r*cos(a),-4+r*sin(a),11,11,G,M,1)
 oval(14,-6,5,4,L);oval(16,-6,2,3,K)
 pop();pop()
def fire(x,y,s,q):
 push(x,y,s)
 glow(0,-60,340,R,.64*(1-q))
 for j in range(19):
  dx=130*sin(j*5.7);dy=-12+21*cos(j*2)
  oval(dx,dy,24,13,'39292a',K,3,r=j)
  oval(dx,dy-6,16,7,R,a=(1-q)*(.85+.15*cos(7*t+j)),r=j)
  if j%2 and q<1:
   h=(64+32*sin(7*t+j*3)+60*cos(j))*(1-q)
   if h>0:
    shape(L if j%4==1 else R,(dx-20,0),(dx-31,-h*.4,dx+13,-h*.3,dx+18*sin(j+6*t),-h),(dx+44,-h*.42,dx+31,0,dx,0))
 if q>0:
  for j in range(9):
   line(PE if j%2 else C,4+j%4,(204+j*4,-518),(114,-287,154+7*j,-233,9+j*8,0),a=.7*sin(pi*q))
  for i in range(21):
   f=(t*.48+i*.31)%1
   oval(sin(i*6.1+f)*102+f*55,-f*355,21+f*41,11+f*24,'ecdacc',a=.34*(1-f)*q)
 pop()
def cup(x,y,s,r=0):
 push(x,y,s,r);oval(74,-37,33,41,None,K,18);oval(74,-37,33,41,None,G,9)
 shape('a54d28',(-85,-61),(84,-61),(71,34),(35,64),(-45,64),(-71,31),e=K,d=6)
 shape(G,(-76,-55),(29,-55),(12,60),(-44,60),(-64,29))
 box(-73,-19,145,38,BK);zig(-72,-13,143,26,7,L)
 oval(0,-60,85,16,M,L,5);line(L,6,(-46,58),(35,58));pop()
def churn(x,y,s,a=0,broken=0):
 push(x,y,s,a)
 shape(S,(-46,-212),(-35,-179),(-136,-149,-103,-19,-56,0),(56,0),(115,-39,111,-136,35,-179),(46,-212),e=K,d=5)
 shape(M,(6,-179),(42,-140,70,-84,12,-2),(56,-3),(124,-97,68,-163,34,-178))
 for j in [-145,-126,-72,-54]:line(K,6,(-77,j),(0,j+12),(77,j))
 zig(-79,-116,158,32,8,H)
 oval(0,-209,52,10,K,H,4)
 push(0,-206-92*broken,1,-.4*broken)
 line(K,21,(0,-3),(0,-123));line(G,13,(0,-2),(0,-122));box(-33,-128,66,17,G,K,4)
 pop();pop()
def sun(x,y,s):
 push(x,y,s,t*.045)
 glow(0,0,396,G,.83)
 for j in range(32):
  h=197+47*(j%2)+10*sin(t+j)
  shape(L,(-7,130),(0,h),(8,130));ctx.rotate(pi/16)
 oval(0,0,124,124,L,M,4);oval(0,0,110,110,None,M,2);emblem(0,0,92,M)
 pop()
def runner(x,y,s,escape=True):
 # Opposite shoulders and hips. Foot travels back through stance, folds into recovery.
 push(x,y,s)
 a=t*(12 if escape else 5)
 rise=-abs(sin(a))*(28 if escape else 7)
 oval(0,0,99+rise,9,K,a=.33)
 push(0,rise)
 def limb(side):
  p=a+(pi if side<0 else 0);v=1 if escape else .44
  knee=(v*(85*sin(p)+34),-101-v*39*cos(p-.5))
  ankle=(v*(107*sin(p-.6)-29),-8-rise-v*90*max(0,cos(p+1.46)))
  for w,c in ((44,K),(34,A if side<0 else F)):
   line(c,w,(0,-184),knee,ankle)
  push(*ankle,1,.37*sin(p))
  shape(K,(-14,-10),(16,-10),(40,6),(39,14),(-11,14))
  if escape:line(L,4,(-14,-10),(15,-10),(37,3))
  pop()
  d=82*v*sin(p+pi)
  for w,c in ((34,K),(26,A if side<0 else S)):line(c,w,(30,-269),(12+d,-207),(61+d*1.6,-254-43*cos(p)))
  if escape:oval(61+d*1.6,-254-43*cos(p),13,18,K,L,2)
 limb(-1)
 sway=17*sin(2*a)
 shape(M,(23,-273),(-221,-234+sway),(-136,-207+sway),(-184,-173+sway),(3,-189))
 shape(G,(-42,-295),(64,-311),(42,-208),(77,-153),(-104,-158),(-59,-211),e=K,d=5)
 for i in range(8):line(H,5,(i*17-52,-215),(i*23-93,-160))
 line(K,14,(-58,-216),(47,-207))
 push(51 if escape else 30,-342,.86,.14)
 face('D',t,.96,.4,0,bump(t%3,.1,.2,.3));pop()
 limb(1);pop();pop()
def boat(x,y,s):
 push(x,y,s,.025*sin(2*t))
 for j in range(3):hunter(-190+104*j,-185,.39,1)
 cuffs(116,-111,.84)
 shape('c4beae',(15,-173),(251,-144),(270,-99),(121,-128),(68,-108))
 shape(M,(-391,-163),(-275,-14,258,-31,383,-189),(324,38),(60,71,-213,46,-274,30),e=K,d=7)
 for j in range(5):line(G,4,(-335+j*13,-97+j*24),(-193,-22+j*19,154,-12+j*19,356-j*10,-117+j*30))
 for m in range(14):
  w=(m*91+52*t)%760-380
  line(PE,3,(w,49+m*5),(w+53,48+m*5),a=.63)
 pop()
def tablet(x,y,s,v):
 push(x,y,s)
 shape('b46b40',(-360,-191),(-306,-222),(-52,-220),(6,-178),(93,-215),(324,-201),(356,-88),(326,-24),(362,9),(329,183),(145,219),(-76,201),(-116,170),(-174,209),(-343,190),e=K,d=9)
 line(M,4,(0,-178),(-14,197))
 for i in [-1,1]:
  a=1 if (v<.48)==(i==-1) else .35
  box(i*159-129,-153,254,315,K,a=.85-.59*a)
  label(i*159,-101,'HIS DREAM' if i<0 else 'HER READING',26,C)
  for j in range(4):stem(i*159-67+j*40,128,.33+j*.026,.12*sin(j+t))
  if i==1 and v>.49:hunter(160,107-130*E(v,.49,.78),.41)
 pop()
def barley(x,y,s,a):
 push(x,y,s,a);line(G,6,(0,0),(0,-343))
 for j in range(9):
  for h in (-1,1):
   oval(h*13,-217-j*16,9,21,L,M,2,r=h*.68)
   line(G,1,(15*h,-221-j*16),(h*35,-292-j*16))
 pop()
def stream(x,y,s):
 push(x,y,s)
 for j in range(8):
  p=t*2+j
  line([T,PE,C][j%3],9,(-317,15*j),(0,15*j+87*sin(p),106,15*j-58,316,15*j))
 pop()
def border():
 for y in [47,673]:
  line(G,2,(100,y),(1180,y))
  for x in [86,1194]:emblem(x,y,12,L)
def intro(sec):
 background(2,1.12,.9*sec,0,.69)
 dust(sec,72)
 if sec<4:
  emblem(640,206,54,L,sec)
  label(640,331,'SUMERIAN MYTHOLOGY',53,L)
  label(640,411,'We recount these ancient beliefs',41,C,False,True)
  label(640,468,'without endorsing them.',41,C,False,True)
 else:
  pairreeds(640,253,.35,E(sec,5,9))
  label(640,352,'Dumuzid’s Dream',87,L,True,True)
  label(640,443,'A shepherd is being hunted.',44,C,False,True)
  label(640,504,'Only his sister and a friend know where to look.',38,C,False,True)
 border()
 fade(bump(sec,3.79,4,4.24)+E(sec,9.66,10))
def direct(i,b,shot):
 m,*arg=shot.split();act=arg[0] if arg else ''
 v=smooth(u);p=E(u,.14,.84);side=1 if i%2 else -1
 dream=15<=i<=28 or m in ('single','stems','ambush','diagram','artifact','sun','change','change2','shadows','shadows2','linen')
 shade_bg=.52 if dream else .11 if b in (2,7) else .22
 z=1.065+.084*(v if side==1 else 1-v)
 dx=side*(v-.5)*72
 if m in ('run','escape','walk','arrive','home'):
  dx=(.5-u)*288;z=1.26
 background(b,z,dx,4,shade_bg)
 if dream:fade(.28,'112946')
 if i>167:fade(.08+.36*E(i+u,169,182),'112946')
 if b in (5,0) and m!='frog':
  for j in range(23):
   x=640+(j*179%600)-300+16*sin(j+t)
   y=420+5*j if b==5 else 348+5*j
   line(C,1.7,(x,y),(x+12+8*cos(t*3+j),y),a=.47)
 if m in ('D','N','M','B','S'):
  info={'D':('Dumuzid','THE SHEPHERD'),'N':('Geshtinanna','HIS SISTER'),'S':('His friend','THE SECOND CONFIDANT'),'M':('His mother',''),'B':('Belili','HIS HOST')}
  if act in ('sister','friend','name','mother'):
   actor(m,865-35*v,256,2.1,-1,'look' if m=='D' else 'nod')
   name(345,357,*info[m])
  else:
   scale=1.47+.14*v if act in ('plead','bound','swear','reach') else 2.85+.45*(v if i%2 else 1-v)
   x=640-side*(95-70*v)
   if act=='plead':glow(x,18,500,L,.85*v)
   actor(m,x,248 if act in ('swear','bound','reach') else 330,scale,side,act)
   if act=='bound' and i in (103,129):hunter(40,155,2,-1);hunter(1290,166,1.92)
 elif m in ('walk','run','arrive','escape','home'):
  fast=m!='walk'
  if m=='escape':pack(212,328,.83)
  if m=='home':actor('N',1000,257,.65,-1,'warn')
  runner((80+1020*u if m in ('arrive','home') else 563+839*u if m=='escape' else 267+677*u),625,1.23 if fast else 1.07,fast)
  if m=='walk':
   bird(915-210*u,141, .36,t*3)
  if fast:
   for j in range(24):
    x=1310-(t*(394+j*7)+j*103)%1410
    line(L,1.8,(x,624+4*j),(x+70,624+4*j),a=.36)
  for j in range(4):reeds(1550-(j*510+807*u)%2000,786,.85 if fast else .65,10)
 elif m in ('hunt','search','search2','enter','enter2','galla'):
  if m=='galla':
   pack(661,169,1.58,False);name(640,545,'The galla','HUNTERS FROM THE LAND OF THE DEAD')
  elif m=='enter2':
   for j in range(3):
    f=E(u,j*.22,j*.22+.56)
    hunter(140+f*(981-304*j),326-203*f,.74+.86*f,1,True)
  else:
   f=1-u if m=='search2' else u
   pack(-286+1774*f if 'search' in m else 424+488*f,304-78*v,1.02+.32*v)
   if b!=1:reeds(168,776,1.68);reeds(1116,801,1.42)
 elif m in ('hide','found','banks','low','high','empty','marsh','hill','frog'):
  if m in ('hide','found'):
   if m=='found':pack(677,385-218*v,1.02+.32*v)
   actor('D',463+97*v,365+100*v if m=='hide' else 471-116*v,1.61,1,'look')
  if m=='marsh':
   for j in range(4):bird(200+j*126+630*u,90+52*sin(j+u),.32,t*5+j*2)
  if m=='hill':actor('N',304+93*v,241,1.38,1,'warn')
  if m=='frog':
   for j in range(3):
    r=(t*.54+j*.33)%1;oval(674,485,r*375,r*49,None,PE,3,a=1-r)
   oval(635,459,108,31,'36573b',K,5)
   for a in (-1,1):
    oval(635+a*62,432,28,21,'809554',K,3);oval(635+a*62,430,14,11,L);oval(635+a*62,430,10,4,K)
   oval(634,472,47,14+9*sin(7*t),PE,K,3)
  if m=='banks' and i in (61,98):name(640,383,'Arali','THE EARTH BANKS')
  for j in range(4 if m in ('low','high') else 2):
   reeds([125,1162,427,812][j]+(v-.5)*87,807,.79 if m=='low' else 2.28 if m=='high' else 1.46,21,j==2)
  if m=='hide':reeds(684,803,1.13,14)
 elif m in ('siblings','mates','marriage','part','trio','oath','accusation','shadows','shadows2'):
  if m in ('trio','oath','accusation'):
   actor('D',640,193,1,0,'tear' if m=='accusation' else 'talk')
   actor('N',243,277,1.36,1,'swear' if m=='oath' else 'nod')
   actor('S',1037,277,1.36,-1,'swear' if m=='oath' else 'nod')
  elif m in ('shadows','shadows2'):
   for h in [-1,1]:
    actor('N' if h==-1 else 'S',640+h*(287+39*v),295,2.33,-h,'look')
   fade(.62);label(640,560,'Which one?',59,L,True,True)
  else:
   a=228+234*v if m=='part' else 284-42*v
   actor('D',640-a,242,1.52,1,'talk' if i in (33,49,62,64) else 'tear' if i==167 else 'nod')
   actor('S' if m=='mates' else 'I' if m=='marriage' else 'N',640+a,264,1.47,-1,'grief' if i==167 else 'talk' if i in (36,43) else 'nod')
   if m=='marriage':name(900,520,'Inana','HIS WIFE')
   if m=='part':pairreeds(640,771,1.15,v)
 elif m=='dog':
  actor('D',944,150,.86,-1)
  animal(497,626,1.55+.16*v,True);reeds(94,783,1.2)
 elif m in ('sleep','bed','wake'):
  if m=='wake':actor('D',635,500-244*E(u,.04,.28),2.19,0,'wake')
  else:
   push(645,370+65*v,1,1.25*(v if m=='sleep' else 1));actor('D',0,0,1.93,0,'sleep');pop()
   reeds(351,802,1.31,20);reeds(994,802,1.1)
 elif m in ('single','rush','stems','ambush'):
  glow(640,377,444,T,.43)
  if m=='stems':pairreeds(640,695,1.35,p)
  elif m=='single':stem(640,777,1.51,.094*sin(7*t))
  else:
   if m=='ambush':pack(622,633-431*p,1.2,False)
   for j in range(13):
    stem(j*108,813,(.56+.56*abs(sin(j*7)))*(.2+.8*E(u,.02*j,.45+.025*j) if m=='rush' else .83),sin(t*2+j)*.119)
 elif m=='staff':
  push(606,312-746*p,1,.43);line(K,27,(0,333),(0,-121),(2,-188,111,-168,83,-111));line(G,16,(0,333),(0,-121),(2,-188,111,-168,83,-111));pop()
 elif m in ('coals','burn','ashes'):
  fade(.41);fire(632,565,1.7,1 if m=='ashes' else E(u,.32,.88) if m=='coals' else 0)
  if m in ('staff','burn'):
   push(643,181+327*p if m=='burn' else 183-369*p,1,1.38*p if m=='burn' else -.36)
   line(K,24,(0,333),(0,-121),(2,-188,111,-168,83,-111));line(G,15,(0,333),(0,-121),(2,-188,111,-168,83,-111));pop()
 elif m in ('churn','milk','broken','floor','vacant','end','void','pen','flock','herd','ram'):
  if m=='churn':
   churn(612,635,1.61,.18*p,p);hand(645,89-176*p,1.76,0,K)
  elif m in ('milk','broken','floor','vacant','end','void'):
   if m in ('void','end','vacant'):
    for x,y,rx in [(252,553,139),(1080,619,188),(825,647,103),(411,606,89)]:oval(x,y,rx,17,K,a=.37)
    churn(321,521,.7,-1.34);cup(419,572,.63,1.64);churn(1021,580,1.06,1.56);cup(822,612,.94,-1.42)
    if m=='void':fade(.44*v)
   elif m=='floor':
    for j in range(3):cup(219+374*j,436+72*j,1.08+.53*j,(-1)**j*1.68)
   else:
    churn(780,526,1.64,-1.51);churn(1037,421,.89,-1.3);cup(258,566,1.26,1.51)
  elif m=='ram':
   push(0,5*sin(t*9));animal(582,598,2.68,False,True);pop()
   for j in range(11):
    f=(t*2+j*.1)%1;oval(781-f*121,597-sin(f*pi)*26,6,4,G,a=1-f)
  elif m!='pen':
   if m=='herd':actor('D',604,215,.76,1,'reach')
   for j in range(8):
    animal(127+271*(j%4)+119*(j//4)+u*99,511+131*(j//4)+22*sin(j),.83+.36*(j//4),False,j==5)
  else:reeds(56,750,.77)
 elif m in ('peg','fall','take','cup'):
  fade(.34);box(145,-15,147,754,M,K,6);line(K,29,(213,247),(803,247));line(G,17,(213,247),(803,247))
  f=E(u,.46,.98) if m=='take' else v if m=='fall' else 0
  cup(643+221*f,328-66*sin(pi*f)+401*f**3,1.79,.09*sin(3*t)+1.26*f)
  if m in ('take','fall'):
   hx=1410-641*E(u,0,.44)+201*f;hy=141+119*E(u,0,.44)+379*f**3
   line(K,119,(1466,68+hy*.43),(hx,hy));line(slate,6,(1420,93+hy*.43),(hx+21,hy+24))
   hand(hx,hy,2.2,1.03,K,.94-f*.6)
 elif m in ('carry','falcon'):
  x=218+891*u;y=526-387*v
  if m=='carry':animal(x,y+89,.46)
  else:
   reeds(410,751,1.21,32,True);y=163+230*sin(pi*u)
   bird(max(646,x),404 if u<.5 else y+15,.28,t*13)
  bird(x,y,1.23,t*6)
 elif m in ('artifact','diagram'):
  fade(.41);tablet(640,322,1.17+.13*v,u if m=='diagram' else .12)
  label(640,657,'UR     /     UET 6, 186     /     SCHEMATIC',23,L)
 elif m in ('scribe','lyre'):
  actor('N',952,226,1.55,-1,'nod')
  if m=='scribe':
   box(109,223,545,358,S,M,6);stem(316,511,.47,.13);stem(412,511,.47,-.14);line(K,24,(333+97*p,352),(729,240));line(G,14,(333+97*p,352),(729,240));hand(717,245,1.44,1.3,F,.25)
  else:
   box(214,475,388,103,S,K,7)
   for x in (227,590):line(G,28,(x,470),(x,143))
   line(G,18,(184,170),(624,211))
   for j in range(9):line(C,3,(254+j*38,180+j*4),(256+j*38+3*sin(39*t+j),474))
   line(K,62,(880,416),(636-351*p,367));line(S,54,(880,416),(636-351*p,367));hand(636-351*p,367,1.37,1.62)
 elif m in ('boat','cargo','irons'):
  if m=='boat':boat(254+666*u,490,1.04)
  elif m=='cargo':boat(529,651,2.1)
  else:fade(.5);cuffs(640,331,2.58+.34*v,.045*sin(3*t))
 elif m in ('hclose','two','whisper','spy','offer','visit','faceoff','suggest'):
  if m=='hclose':hunter(640+56*v,347,3.62+.47*v)
  elif m in ('two','whisper'):
   hunter(334+68*v,332,1.88)
   hunter(960-74*v,227,2.46,-1)
  elif m=='spy':
   actor('B',918,249,.69,-1,'cry');hunter(178+95*v,281,2.99)
  else:
   hunter(215,232,1.76);hunter(457,301,1.22)
   actor('S' if m in ('visit','suggest') else 'N',918,216,1.37,-1,'talk' if m=='suggest' else 'no')
   if m=='offer':hand(432+221*p,441,1.67,-1.17,K)
 elif m in ('water','wheat','farm','barley'):
  if m=='water':
   stream(611,426,1.53);reeds(122,782,1.61);reeds(1151,790,1.32)
  else:
   for j in range(14):barley(12+j*102,785,1.29+.42*cos(7*j),.13*sin(1.84*t+j*.32))
 elif m in ('door','table','gift','reject','reject2','pour','rest','offering'):
  if m=='door':hunter(1099-82*p,273,.89+.69*p,1,True)
  elif m=='rest':
   actor('D',474,243,1.43,1,'nod');actor('B',961,234,1.24,-1,'nod')
  elif m=='offering':actor('M',919,232,1.6,-1,'look')
  elif 'reject' in m:hunter(671,180,1.78)
  elif m=='gift':
   for j in range(19):
    a=j*.26-.8;oval(640+251*cos(a),331+161*sin(a)+8*sin(t+j*.21),33,26,T if j%2 else G,K,3)
   emblem(632,488,77,L,t*.13)
  if m not in ('door','gift'):
   box(-10,542,1311,189,'713b25',K,5)
   cup(405,456,1.39)
   oval(804,495,193,73,S,K,6);oval(804,476,159,49,C,M,3)
   if m=='pour':
    line(PE,11,(548,74),(423,116,431,262,404,375),a=sin(pi*u));churn(763,68,.89,-1.45-.42*p)
   if m=='reject2':hand(892-235*p,328,2.23,-2.51,K)
 elif m in ('child','kiss','child2','pass'):
  x=510+188*v
  actor('N' if m in ('child','kiss') else 'S',x,186,1.42,1,'nod')
  push(x+84,397,1.22,.39);oval(0,64,72,124,C,K,5);oval(0,2,50,48,F,M,3);oval(0,-38,32,12,K);line(K,4,(-31,-1),(-20,5),(-9,-1));line(K,4,(9,-1),(20,5),(31,-1));oval(0,24,7,5,M);pop()
  if m=='kiss':actor('M',1082-298*p,267+57*p,1.34,-1,'nod',-.38)
  if m=='pass':hunterX=1410-1642*u;actor('T',hunterX,215,1.86,-1)
 elif m in ('trap','net','blow','descent'):
  actor('I' if m=='descent' else 'D',639,247,1.5,0,'bound' if m!='descent' else 'look')
  for a in (-1,1):hunter(640+a*(593-181*p),232,1.84,-a)
  if m=='net':
   for j in range(-8,10):
    for a in (-1,1):line('b48653',6,(j*115,-750+631*p),(j*115+a*765,104+713*p))
  if m=='blow':fade(.87*bump(u,.12,.31,.71),M)
 elif m in ('wife','sun','appeal','change','change2'):
  sun(823 if m!='sun' else 637,239 if m!='sun' else 291,1.03+.26*v)
  if m=='sun':name(640,568,'Utu','INANA’S BROTHER')
  if m=='wife':actor('I',344,248,1.83,1,'look')
  if m=='appeal':actor('D',395,335,1.69,1,'plead')
  if m.startswith('change'):
   actor('D',569,269,1.52,1,'plead' if m=='change' else 'plead')
   glow(571,263,571,L,.91*p)
   for a in [-1,1]:ring(574+a*(132+252*v),248+442*v*v,1.23,a*v*5)
   if m=='change2':
    for a in (-1,1):
     push(563+a*159,489-437*E(u,.1,.62),1,a*.1);shape(K,(-29,-44),(23,-46),(16,25),(-22,26),e=L,d=3);line(L,2,(0,-46),(1,-14));pop()
    fade(.92*E(u,.73,1),L)
 elif m in ('host','exit'):
  actor('B',826-239*v,242,1.37,-1,'cry' if m=='exit' else 'nod')
  if m=='host':name(328,346,'Belili','THE OLDER WOMAN')
 elif m=='linen':
  actor('N',640,454,1.49,0,'cry')
  for j in range(17):
   y=j*16+94*p;line(C,20,(-20,y),(387,y+93*sin(t),807,y-167,1320,y+51*sin(t+2)),a=.68*p)
 else:raise ValueError((i,m))
 dust(t,30,19 if m in ('run','walk','escape') else 0)
 shade(.58)
def plan(words):
 out=[]
 for row in P('shots.txt').read_text().splitlines():
  a,*r=row.split();i=int(a)
  if str(i) not in words:break
  ws=words[str(i)];w=0
  if not r[0].isdigit():
   anchor=r.pop(0).lower()
   w=next(j for j,k in enumerate(ws) if k['text'].lower().strip('.,!?')==anchor)
  out.append([max(10,ws[w]['start']-.13),i,int(r[0]),' '.join(r[1:])])
 assert all(a[0]<b[0] for a,b in zip(out,out[1:])),out
 out[0][0]=10;return out
def paint(sec,unit,i,b,m,size,fadein=0):
 global t,u,ctx
 t=sec;u=clamp(unit)
 w,h=size;surface=ca.ImageSurface(ca.FORMAT_RGB24,w,h);ctx=ink.ctx=ca.Context(surface)
 ctx.scale(w/1280,h/720);ctx.set_line_join(ca.LINE_JOIN_ROUND);ctx.set_line_cap(ca.LINE_CAP_ROUND)
 if sec<10:intro(sec)
 else:direct(i,b,m);fade(fadein)
 surface.flush()
 return surface
def review():
 rows=P('shots.txt').read_text().strip().splitlines()
 for j,row in enumerate(rows):
  a,*r=row.split()
  if not r[0].isdigit():r.pop(0)
  s=paint(21+j,.61,int(a),int(r[0]),' '.join(r[1:]),(320,180))
  s.write_to_png('../Work/p%03d.png'%j)
 for j in [1,5]:paint(j,0,1,0,'',(640,360)).write_to_png('../Work/intro%d.png'%j)
 print(len(rows))
if __name__=='__main__' and sys.argv[1]=='review':review()
