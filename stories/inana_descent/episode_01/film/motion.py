"""Illustrated film. Run from film/ with the numbered private 2x2 art boards."""
import cv2 as cv, numpy as np, math, csv, subprocess, sys
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from math import sin,cos,pi
cv.setNumThreads(1)
W,H,F=1280,720,24
gold=(101,177,238)
cream=(195,227,251)
blue=(224,126,59)
ink=(22,21,12)
rng=np.random.default_rng(149)
dust=rng.uniform(size=(70,5))
def ease(a):
 a=max(0,min(1,a))
 return a*a*(3-2*a)
@lru_cache(12)
def shot(n):
 src=cv.imread('art/%d.png'%(n//4))
 h,w=src.shape[:2]
 y,x=divmod(n%4,2)
 return src[y*h//2+8:(y+1)*h//2-8,x*w//2+8:(x+1)*w//2-8].copy()
@lru_cache(128)
def typeface(s,size,style):
 font=ImageFont.truetype('/usr/share/fonts/opentype/'+['urw-base35/P052-Roman.otf','inter/Inter-Medium.otf','urw-base35/P052-Italic.otf'][style],size)
 im=Image.new('L',(int(font.getlength(s))+24,2*size))
 draw=ImageDraw.Draw(im)
 draw.text((10,size),s,anchor='ls',font=font,fill=255)
 return np.asarray(im.crop(im.getbbox()))
def label(f,s,x,y,size,c=cream,style=0,alpha=1,center=False):
 if not s or alpha<=0:return
 mask=typeface(s,size,style)
 h,w=mask.shape
 y=int(y-h/2)
 x=int(x-w/2) if center else int(x)
 assert x>=0 and x+w<=W and y>=0 and y+h<=H,(x,y,w,s)
 roi=f[y:y+h,x:x+w]
 a=mask[:,:,None].astype('float32')*(alpha/255)
 roi[:]=roi*(1-a)+np.array(c,'float32')*a
def line(f,a,b,c=gold,d=2):cv.line(f,tuple(map(round,a)),tuple(map(round,b)),c,d,cv.LINE_AA)
def circle(f,x,y,r,c=gold,d=2):cv.circle(f,(round(x),round(y)),round(r),c,d,cv.LINE_AA)
def star(f,x,y,r,theta=0):
 for j in range(8):
  a=theta+j*pi/4
  pts=np.array([(x+sin(a+b)*r*k,y+cos(a+b)*r*k) for b,k in [(0,1),(.36,.21),(0,.1),(-.36,.21)]],np.int32)
  cv.fillConvexPoly(f,pts,gold,cv.LINE_AA)
 circle(f,x,y,r*.15,ink,-1)
 circle(f,x,y,r*.1,cream,-1)
def symbol(f,k,x,y,r):
 def pt(a,b):return (round(x+r*a),round(y+r*b))
 def stroke(*pts,c=gold,d=3):
  for a,b in zip(pts,pts[1:]):line(f,pt(*a),pt(*b),c,d)
 if k==1:
  for j in range(5):
   cv.ellipse(f,pt(0,.19-.072*j),(int(.78*r-.045*r*j),int(.47*r)),0,180,360,gold,3,cv.LINE_AA)
  stroke((-.78,.19),(.78,.19),(.72,.38),(-.72,.38),(-.78,.19))
 elif k in (2,3):
  for a in np.linspace(-1.5,1.5,19):
   p=pt(.73*sin(a),-.46+1.04*cos(a))
   circle(f,*p,r*(.068 if k==2 else .023),blue if k==2 else gold,-1)
   circle(f,*p,r*.08,gold,1)
  if k==3:
   for dx in [-.21,.21]:
    cv.ellipse(f,pt(dx,.49),(round(.185*r),round(.28*r)),0,0,360,blue,-1,cv.LINE_AA)
    cv.ellipse(f,pt(dx,.49),(round(.185*r),round(.28*r)),0,0,360,gold,2,cv.LINE_AA)
 elif k==4:
  stroke((-.83,-.55),(0,.71),(.83,-.55),(-.83,-.55))
  star(f,x,y-.16*r,.38*r)
 elif k==5:
  for j in (.49,.62):circle(f,x,y,r*j,gold,4)
  circle(f,x,y-.55*r,.14*r,cream,-1)
 elif k==6:
  circle(f,*pt(.18,.07),.47*r,blue,5)
  circle(f,*pt(.18,.07),.39*r,gold)
  stroke((-.72,.72),(.56,-.69),d=7)
  stroke((.64,.01),(.74,.46),(.65,.8),d=3)
 else:
  stroke((-.3,-.72),(-.6,-.52),(-.35,-.28),(-.59,.69),(.59,.69),(.35,-.28),(.6,-.52),(.3,-.72),(0,-.4),(-.3,-.72))
  for j in range(4):stroke((-.36-j*.06,-.23+j*.26),(.39+j*.035,-.32+j*.26),c=blue)
def gradient(values):
 return np.repeat(np.interp(np.arange(W),[a for a,b in values],[b for a,b in values])[None,:,None],3,axis=2).astype('float32')
shade=gradient([(0,.92),(315,.86),(750,.0)])
def dim(f,mask):
 cv.multiply(f,cv.repeat(1-mask,H,1),dst=f,dtype=cv.CV_8U)
@lru_cache(6)
def veil(kind):
 m=shade if kind=='side' else gradient([(0,.91),(410,.82),(900,.62),(1280,.76)])
 return cv.repeat(1-m,H,1)
def paint(f,style):
 cv.multiply(f,veil(style),dst=f,dtype=cv.CV_8U)
def card(f,mode,txt,t,p,dur):
 a=ease(t/.56)
 if mode=='tablet':
  paint(f,'center')
  title,sub,*lines=txt.split('|')
  label(f,title,88,205,22,gold,1,a)
  label(f,sub,86,292,60,cream,0,a)
  line(f,(88,350),(88+round(425*a),350))
  for j,s in enumerate(lines):
   label(f,s,88,410+54*j,28,cream,1,ease((t-.45-j*.52)/.5))
  # Abstract line index. No imitation writing.
  x=903
  for j in range(12):
   yy=146+j*35
   active=(j+1 in (6,7,9,12) if '13902' in sub else j+1 in (6,))
   if '13902' in sub and '6–7' in txt and '12' not in txt:active=j in (5,6)
   if 'judges' in txt:active=j==8
   if 'substitute' in txt:active=j==11
   if '06894' in sub and 'fly' in txt:active=j==8
   u=ease((t-.085*j)/.42)
   if u:
    num=j+1+(10 if 'fly' in txt else 0)
    label(f,str(num),x-120,yy,16,gold if active else cream,1,u,True)
    line(f,(x-90,yy),(x-90+int((238+24*sin(j*19.6))*u),yy),gold if active else (81,89,94),6 if active else 2)
  label(f,'LINE GUIDE',x+14,607,17,cream,1,a,True)
  return
 if mode=='title':
  paint(f,'center')
  star(f,640,224,int(45*a),p*.28)
  label(f,'Inana’s Descent',640,360,108,cream,0,a,True)
  label(f,'AN ILLUSTRATED SUMERIAN MYTH',640,467,21,gold,1,ease((t-.32)/.5),True)
  return
 if mode=='gate':
  paint(f,'side')
  k=int(txt)
  for j in range(7):
   x=108+53*j
   circle(f,x,569,6,gold if j<k else (84,94,98),-1 if j<k else 1)
  label(f,'GATE  '+['','I','II','III','IV','V','VI','VII'][k],263,158,24,gold,1,a,True)
  symbol(f,k,264,round(310+50*(1-a)-48*ease((p-.77)/.25)),106)
  label(f,['','The turban','Lapis beads','The twin beads','The pectoral','The gold ring','Rod and line','The dress'][k],264,470,49,cream,0,a,True)
  return
 if mode=='name':
  if t>5:return
  alpha=ease(t/.55)*ease((5-t)/.65)
  if alpha<=0:return
  roi=f[435:]
  m=lower
  cv.multiply(roi,1-m*alpha,dst=roi,dtype=cv.CV_8U)
  a1,a2=txt.split('|')
  label(f,a1,78,548+18*(1-alpha),59,cream,0,alpha)
  label(f,a2,80,611,21,gold,1,alpha)
  return
 if mode=='half':
  paint(f,'center')
  for k in range(2):
   cv.ellipse(f,(640,350),(169,169),-90,k*180,k*180+int(177*ease((t-k*1.9)/1.4)),gold if not k else blue,10,cv.LINE_AA)
  star(f,640,350,83,t*.07)
  label(f,'Dumuzid',998,350,51,gold,0,a,True)
  label(f,'His sister',280,350,51,cream,0,ease((t-1.85)/.5),True)
  label(f,'HALF A YEAR EACH',640,606,23,cream,1,ease((t-3)/.6),True)
  return
 if mode=='path':
  paint(f,'center')
  for j,(s,u) in enumerate([('Enlil',''),('Nanna','UR'),('Enki','ERIDU')]):
   x=247+393*j
   if j<int(txt):line(f,(x+20,348),(x+20+int(352*(a if j+1==int(txt) else 1)),348))
   if j<=int(txt):
    if j==int(txt):star(f,x,348,37,t*.07)
    else:circle(f,x,348,7,gold,-1)
    label(f,s,x,248,60,cream,0,a if j==int(txt) else 1,True)
    label(f,u,x,430,21,gold,1,a,True)
  return
 if mode=='source':
  paint(f,'side')
  title,sub,*lines=txt.split('|')
  label(f,title,80,212,22,gold,1,a)
  label(f,sub,78,302,55,cream,0,a)
  line(f,(80,362),(80+round(415*a),362))
  for j,s in enumerate(lines):
   label(f,s,80,414+57*j,28,cream,1,ease((t-.45-j*.65)/.5))
lower=np.repeat(np.repeat(np.linspace(0,.96,285,dtype='float32')[:,None,None]**.69,W,axis=1),3,axis=2)
def portal(f,t,p):
 # Perspective projection of lintels and floor joints on a shared vanishing point.
 for i in range(10):
  z=i+1.2-p*2.4
  if z<.3:continue
  half=460/z
  b=790/z
  c=tuple(int(v*min(.88,2/z)) for v in gold)
  for side in [-1,1]:
   x=640+side*half
   line(f,(x,360+b),(x,360-b),c,max(1,int(7/z)))
   line(f,(x,360-b),(640,360-b),c,max(1,int(8/z)))
   line(f,(x,360+b),(640,360+b),c)
def make(f,n,mode,txt,t,p,dur):
 # Drifting particles in three focal planes.
 for x,y,r,v,phi in dust:
  xx=(x*W+sin(t*.26+phi*9)*20-t*(10+v*15))%W
  yy=(H*y-t*(8+v*15))%H
  bright=.55+.42*sin(2*phi*pi+t)
  circle(f,xx,yy,r*1.3,tuple(int(b*bright) for b in cream),-1)
 if mode=='portal':
  paint(f,'center')
  portal(f,t,p)
 elif mode=='break':
  # The fracture is an illustration of a plea.
  pts=[(.52,.04),(.48,.22),(.53,.3),(.48,.46),(.51,.53),(.43,.65),(.48,.7),(.41,.98)]
  for j in range(int(ease((t-1.3)/.44)*7)):
   a,b=pts[j:j+2]
   line(f,(W*a[0],H*a[1]),(W*b[0],H*b[1]),ink,6)
   line(f,(W*a[0]+3,H*a[1]),(W*b[0]+3,H*b[1]),gold,2)
 elif mode=='sparks':
  for j in range(120):
   center=632 if j%2 else 818
   m=(t*.39+j/120)%1
   x=center+sin(j*17+t*1.7)*120*(1-m)
   y=499-316*m+sin(j*5)*17
   circle(f,x,y,1.8*sin(m*pi),gold,-1)
 elif mode=='gap':
  paint(f,'center')
  for j in range(6):
   x=452+65*j
   line(f,(x,300),(x,420),gold,1)
  for j in range(9):
   y=282+j*20
   line(f,(123,y),(378+25*sin(j*91),y),gold,2)
   line(f,(895+24*sin(j*73),y),(1160,y),gold,2)
  label(f,'A break in the text',640,540,45,cream,2,ease(t/.56),True)
 elif mode=='echo':
  for j in range(2):
   q=(t*.39+j/2)%1
   x=330 if int(t/2.58)%2==0 else 1005
   circle(f,x,388,42+q*257,tuple(int(b*(1-.62*q)) for b in gold),1)
 elif mode:card(f,mode,txt,t,p,dur)
def render(i,start,stop,n,fx,fy,zoom,mode,txt,frame):
 raw=shot(n)
 if n==26:raw=raw[:int(len(raw)*.79),:int(raw.shape[1]*.79)]
 if n==12:raw=raw[int(len(raw)*.2):int(len(raw)*.8),int(raw.shape[1]*.4):]
 h,w=raw.shape[:2]
 t=(frame-start)/F
 dur=(stop-start)/F
 p=t/dur
 q=p*.52+.48*ease(p)
 z=1.017+abs(zoom)*(q if zoom>0 else 1-q)
 s=max(W/w,H/h)*z
 dx=(W-w*s)*fx
 dy=(H-h*s)*fy
 f=cv.warpAffine(raw,np.array([[s,0,dx],[0,s,dy]],float),(W,H),flags=cv.INTER_LINEAR)
 make(f,n,mode,txt,t,p,dur)
 if frame<18 or frame>total-38:
  f=cv.convertScaleAbs(f,alpha=ease(min(frame/18,(total-frame)/38)))
 return f
total=round(774.221*F)
def read():
 rows=[s.split(' ',6) for s in Path('shots.txt').read_text().splitlines() if s and not s.startswith('#')]
 starts=[round(float(r[0])*F) for r in rows]+[total]
 assert all(b>a for a,b in zip(starts,starts[1:]))
 return [(i,starts[i],starts[i+1],int(r[1]),*map(float,r[2:5]),*(r[5:]+['',''])[:2]) for i,r in enumerate(rows)]
def run(lo,hi):
 seq=[r for r in read() if lo<=r[1]<hi]
 path=f'cuts/{lo:05}.mp4'
 enc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r',str(F),'-i','-','-an','-c:v','libx264','-threads','3','-preset','superfast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',path],stdin=subprocess.PIPE)
 last=None
 for r in seq:
  i,start,end,n,fx,fy,z,m,txt=r
  print(i,n,start,flush=True)
  for j in range(start,end):
   f=render(*r,j)
   if last is not None and j-start<10 and m!='gate' and n!=lastn:
    a=ease((j-start+1)/10)
    f=cv.addWeighted(f,a,last,1-a,0)
   enc.stdin.write(memoryview(f))
  last=f
  lastn=n
 enc.stdin.close()
 assert enc.wait()==0
if __name__=='__main__':
 if len(sys.argv)>1:run(*map(int,sys.argv[1:]))
 else:
  for r in read():
   if Path('art/%d.png'%(r[3]//4)).exists():
    im=render(*r,(r[1]+r[2])//2)
    cv.imwrite('frames/%03d.jpg'%r[0],cv.resize(im,(480,270),interpolation=cv.INTER_AREA))
