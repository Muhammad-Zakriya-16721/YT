"""Run from v2.1 with the private boards and original motion prototype in place."""
import csv,subprocess as sp
from pathlib import Path
exec(compile(Path('../prototype/film.py').read_text().split("if __name__==")[0],'film.py','exec'))
@lru_cache(6)
def plate(name):
 if isinstance(name,str):return ca.ImageSurface.create_from_png('../prototype/art/'+name+'.png')
 src=cv.imread('../film/art/%d.png'%(name//4))
 h,w=src.shape[:2];y,x=divmod(name%4,2)
 a=cv.cvtColor(src[y*h//2+9:(y+1)*h//2-9,x*w//2+9:(x+1)*w//2-9],cv.COLOR_BGR2BGRA)
 return ca.ImageSurface.create_for_data(a,ca.FORMAT_RGB24,a.shape[1],a.shape[0])
rows=list(csv.DictReader(open('../film/edit.csv')))
ends=[int(r['frame_out_exclusive']) for r in rows]
from bisect import bisect_right
W,HEIGHT=1920,1080
@lru_cache(5)
def base(name,tint,zoom,w,h):
 global ctx
 save=ctx
 surf=ca.ImageSurface(ca.FORMAT_RGB24,w,h);ctx=ca.Context(surf);ctx.scale(w/1280,h/720)
 background(name,zoom,tint=tint)
 grad=ca.RadialGradient(640,354,190,640,354,790)
 grad.add_color_stop_rgba(0,0,0,0,0);grad.add_color_stop_rgba(1,.015,.028,.05,.6)
 ctx.set_source(grad);ctx.paint();ctx=save
 return surf
def bg(name='hall',tint=.25,z=1):
 ctx.save();ctx.identity_matrix();ctx.set_source_surface(base(name,tint,z,W,HEIGHT));ctx.paint();ctx.restore()
def draw(i):
 global ctx,clocktime
 surf=ca.ImageSurface(ca.FORMAT_RGB24,W,HEIGHT)
 ctx=ca.Context(surf);ctx.scale(W/1280,HEIGHT/720);ctx.set_line_join(ca.LINE_JOIN_ROUND);ctx.set_line_cap(ca.LINE_CAP_ROUND)
 n=bisect_right(ends,i);a=int(rows[n]['frame_in']);b=ends[n]
 t=clocktime=i/24
 if 6800<=i<7080 or 7332<=i<7824 or 15027<=i<15846:scene(t)
 else:
  story(n,t,(i-a)/(b-a))
  if 674.35<=t<678.3:tag('He calls to Utu','DUMUZID’S BROTHER-IN-LAW')
  dust(t,35)
 fade=min(E(i,0,12),1-E(i,18542,18580))
 if fade<1:box(0,0,1280,720,K,a=1-fade)
 surf.flush()
 return np.frombuffer(surf.get_data(),np.uint8).reshape(HEIGHT,W,4)
def render(a,b):
 path='shots/%05d.mp4'%a
 cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr0','-s','1920x1080','-r','24','-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-video_track_timescale','24000',path]
 enc=sp.Popen(cmd,stdin=sp.PIPE)
 try:
  for i in range(a,b):
   im=draw(i)
   enc.stdin.write(memoryview(im))
 finally:enc.stdin.close();rc=enc.wait()
 assert rc==0 and int(sp.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames','-of','csv=p=0',path]))==b-a
 print(a,b,flush=True)
def label(s,x,y,size,c=H,serif=False):
 ctx.select_font_face('P052' if serif else 'Inter',0,0 if serif else 1);ctx.set_font_size(size)
 l,_,w,*_=ctx.text_extents(s)
 ctx.move_to(x-w/2-l,y);setc(c);ctx.show_text(s)
def tag(s,small='',x=290):
 box(x-229,490,458,115,K,a=.92);box(x-229,490,4,115,G)
 label(s,x,545,43,H,True);label(small,x,582,17,L)
def blink(t):
 return bump(t%4.7,2.24,2.35,2.48)
def close(k,t,p,look=.6,mood=0,speak=0,place='hall'):
 bg(place,.53,1.34)
 portrait(k,t,2.67+.52*smooth(p),look*(1-1.55*E(p,.51,.6)),mood,speak,blink(t),-.057+.105*smooth(p))
def actor(k,t,x=640,s=.93,stand=1,y=515,look=.65,lift=0,bow=0):
 oval(x,y+167*s,149*s,16*s,K,a=.66)
 push(x,y+2.3*sin(t*2.13),s)
 character(k,t,stand,aim=look,blink=max(blink(t+x*.01),bow),tilt=-.053*look+.22*bow+.017*sin(t*2),lift=lift,lean=.14*bow+.019*sin(t*1.7))
 pop()
def detail(n,p):
 background(n,1.11+.18*smooth(p),23-50*p,13*sin(p*4),.11)
def hands(t,u,dist=0):
 for d in (1,-1):
  push(640-d*(316-193*E(t,18.95,21.55)),325+d*(28+dist)+6*sin(t*2),.56*d,.07*d,.56)
  shape(S,(-1110,-70),(12,-72),(96,-26),(103,61),(-35,86),(-1110,117),e=K,d=6)
  shape(F,(-1110,-55),(0,-63),(53,-27),(-10,20),(-1110,65))
  for j in range(4):digit(41, -47+j*33,157-abs(j-1)*16,32,[.08*j,.04+j*.12*u,.19*u])
  digit(-40,-38,121,45,[-.67,.32,.42])
  box(-129,-82,46,177,B if d==1 else A,K,4)
  for i in range(4):line(L,4,(-125+i*12,-75),(-125+i*12,85))
  pop()
def drum(t,hit=False):
 bg(4,.55)
 push(575,345,1,.1)
 line('b57837',25,(-132,-162),(-320,-460));line(L,4,(-128,-162),(-316,-460))
 z=bump(t,332.62,332.84,333.26) if hit else 0
 for r,c in [(254,M),(244,G),(233,'99502e'),(216,'dfaa63'),(207,'ebc683')]:
  oval(0,0,r-6*z,r,c,K,3)
 for j in range(32):
  push(0,0,1,j*pi/16);line(H,3,(-25,-235),(0,-211),(24,-235));oval(0,-219,4,4,K);pop()
 emblem(0,0,84,'b4783d',.2)
 if hit:
  for j in range(3):
   d=t-332.84-j*.061
   if 0<d<.54:oval(10,0,33+d*303,33+d*303,None,H,4,1-d/.54)
 push(496-466*z,72-69*z+6*sin(t*2),.83,-.18)
 line(K,88,(840,258),(73,9));line(S,79,(840,258),(73,9))
 oval(26,4,77,65,F,K,4)
 for j in range(4):digit(5,-44+28*j,98-8*j,28,[3.17,0,.12])
 pop();pop()
def opening(t):
 bg(41,.84)
 z=E(t,42.5,47.5)
 push(892,363+92*z,1+.29*z,-.036+.036*z)
 shape('99532c',(-192,-252),(-160,-285),(154,-278),(193,-229),(188,213),(148,270),(-166,264),(-206,206),e='e1a360',d=5)
 for j in range(12):
  y=-212+38*j
  line('713916',4,(-107,y),(91+21*cos(j*12.4),y))
  label(str(j+1),-143,y+7,20,'deb07b')
  if j in (5,6):
   a=E(t,44.84+(j-5)*.58,45.53+(j-5)*.58)
   if a:line(H,7,(-107,y),(-107+a*(198+21*cos(j*12.4)),y))
 pop()
 label('CBS 13902',327,195,67,H,True)
 label('SCHEMATIC LINE GUIDE',327,237,20,L)
 for j,(a,b,title,sub) in enumerate([(31.67,38.35,'Philadelphia','PENN MUSEUM'),(38.35,42.7,'Nippur','PRESENT-DAY IRAQ'),(42.7,50,'Lines 6–7','RETURN TO LIFE')]):
  if a<=t<b:
   f=E(t,a,a+.45)
   ctx.push_group()
   label(title,327,396+18*(1-f),54,H,True)
   label(sub,327,445,24,L)
   ctx.pop_group_to_source();ctx.paint_with_alpha(f)
   line(G,3,(107,311),(107+440*f,311))
   oval(107+440*f,311,6,6,L)
def copies(t):
 bg(41,.69,1.05)
 for j in range(2):
  a=E(t,50+j*3.36,50.5+j*3.36)
  if not a:continue
  push(855+112*j+42*(1-a),292+95*j,.92,-.08+.14*j)
  box(-217,-191,434,382,'a36137' if j else '814021',G,4)
  for k in range(6):
   x=-156+(285+25*cos(k*6.7))*E(t,50.52+3.35*j+k*.4,50.86+3.35*j+k*.4)
   y=-125+48*k
   if x>-156:line('46200e',6,(-156,y),(x,y))
  if j and t>56.5:
   a=E(t,56.5,57.1)
   line(L,5,(-156,19),(-156+161*a,19));line(L,5,(54,19),(54+67*a,19))
  if t<53.35+3.35*j:
   k=min(5,max(0,int((t-50.52-3.35*j)/.4)))
   y=-125+48*k
   x=-156+(285+25*cos(k*6.7))*E(t,50.52+3.35*j+k*.4,50.86+3.35*j+k*.4)
   shape('e6b46c',(x,y),(x+110,y-284),(x+139,y-268),(x+18,y-4),e=K,d=3)
  pop()
 label('Sumerian',315,321,66,H,True)
 label('MANY COPIES   /   ONE POEM',315,379,23,L)
 label('SCHEMATIC COMPARISON',315,435,17,G)
def tablet(n,t,p):
 if n in (6,7):return opening(t)
 second=n>=137
 bg(41,.82)
 push(899,356,1+.055*smooth(p),-.025 if second else .018)
 shape('99532c',(-192,-252),(-160,-285),(154,-278),(193,-229),(188,213),(148,270),(-166,264),(-206,206),e='e1a360',d=5)
 if second:shape(K,(50,-282),(200,-284),(201,-107),(155,-126),(124,-203))
 start=14 if n==142 else 1
 marked={6,7} if n in (6,7,98) else {9} if n==100 else {12} if n==102 else {6} if n==138 else {19}
 for j in range(12):
  idx=start+j;y=-212+38*j;on=idx in marked
  if n<8 and idx>=8:break
  if second and start==1 and idx>9:break
  label(str(idx),-143,y+7,18,H if on else 'deb07b')
  line(H if on else '69371f',6 if on else 3,(-107,y),(-107+(212+21*cos(j*12.4))*E(p,0,.16),y))
 pop()
 label('REVERSE' if second else 'OBVERSE',335,202,21,L)
 label('CBS 06894' if second else 'CBS 13902',335,293,67,H,True)
 line(G,2,(110,332),(560,332))
 info={6:'Penn Museum  ·  Philadelphia',7:'Nippur  ·  Iraq',98:'Lines 6–7   /   Return to life',100:'Line 9   /   The seizure',102:'Line 12   /   A substitute',138:'Line 6   /   The lament',142:'Line 19   /   The fly'}[n]
 label('Line 9' if n==100 and t<519.54 else info,335,399,28);label('SCHEMATIC LINE GUIDE',335,467,16,G)
def stone(t,u):
 bg(7,.64)
 push(635,351,1,.13)
 for d in (1,-1):
  push(d*91*u,43*u,d,d*u*.24,1)
  shape(B,(0,-141),(147,-167),(206,-55),(156,87),(22,146),(0,132),(d*21,65),(-d*43,-47),e=K,d=5)
  shape('2874ac',(0,-136),(141,-159),(96,-96),(17,-43))
  line(G,3,(105,-98),(55,-38),(87,-11),(40,58))
  for j in range(12):line(V,3,(94+j*5,-54),(62+j*5,79))
  pop()
 pop()
def story(n,t,p):
 u=smooth(p)
 if n in [6,7,98,100,102,138,142]:tablet(n,t,p)
 elif n in (0,3,30,147,148):
  bg(4,.37)
  camera(1+.06*u,640,351)
  actor('I',t,414,lift=.27+.54*u)
  if n!=148:actor('N',t,853,.88,look=-.82,bow=.44*bump(p,0,.57,1))
  pop()
  if n==3 and p>.46:bg('gate',.53);hands(t,u,65*(1-u))
 elif n==1:close('N',t,p,-.86,place=4);tag('Ninshubur','INANA’S MINISTER')
 elif n in (2,20,62,112):drum(t,n==62)
 elif n==4:
  bg('gate',.51);actor('N',t,640,.98,.84,522,-.8,0,.32*u)
  claw(164+309*u,280+62*u,1,u);claw(1170-324*u,492-55*u,-1,u)
 elif n==5:
  bg('gate',.67);emblem(640,179,49,L,.15*u)
  label('Inana’s Descent',640,366,99,H,True)
  line(G,2,(640-304*u,411),(640+304*u,411));label('A SUMERIAN POEM',640,473,21,L)
 elif n==8:
  copies(t)
 elif n in (9,69,70,122):
  detail({9:4,69:18,70:18,108:4,116:4,122:32}[n],p)
  if n in (9,70,116):tag(*{9:('Uruk','INANA’S CITY'),70:('Ur','THE CITY OF NANNA'),116:('Umma','THE SECOND REFUSAL')}[n])
 elif n in (64,67,71,73,75):appeal(n,t,p)
 elif n in (10,17,18,19,21,22,26,28,63,64,65,67,71,73,75,113):
  if n in (10,17,19,22,64,67,71,73,75,113):
   bg(4 if n in (10,17,19) else 'hall',.38)
   actor('N',t,872 if n in (10,17,19) else 340,.84,look=-1 if n in (10,17,19) else 1,bow=.32*u)
   other={64:'S',67:'S',71:'T',73:'T',75:'D'}.get(n)
   if other:actor(other,t,875,1.05,.6,483,-1,.9*u)
   elif n in (10,17,19):actor('I',t,442,lift=.42*u)
   else:label({22:'Enlil',113:'Nippur     ·     Ur     ·     Eridu'}[n],853,350,43,H,True)
   if n==64:tag('Enlil','THE FIRST APPEAL',878)
  elif n in (65,28):detail(7,p)
  else:close('N',t,p,-.7,place=4)
 elif n in (11,35,39,153):
  hall(t);stage('Q',t,aim=-.76,tilt=.06*sin(2*t),blink=blink(t),lift=.64*bump(p,0,.46,1))
  if n in (35,153):tag('Ereshkigala','QUEEN OF THE DEAD')
 elif n==24:detail(5,p)
 elif n in (23,25):stone(t,E(t,140.94,141.45) if n==25 else 0)
 elif n in (27,29):
  detail(18 if n==27 else 4,p);tag('Ur' if n==27 else 'Eridu','NANNA' if n==27 else 'ENKI')
 else:part2(n,t,p)
def regalia(t,p,focus=0):
 bg('gate' if t>160 else 4,.49)
 z,cy,cx={0:(1.0,350,640),1:(2.12,139,640),2:(2.65,275,640),3:(2.95,322,640),4:(2.88,359,640),5:(4.6,410,737)}[focus]
 camera(1+(z-1)*(.87+.13*smooth(p)),cx,cy)
 push(640,500,.91)
 character('I',t,1,aim=.4*sin(1.5*t),blink=blink(t),tilt=.019*sin(2*t))
 def loss(a,b):
  return 1-E(t,a,a+.84)+E(t,b,b+1.13)
 d=loss(83.1,231.74)
 if d<1:
  push(0,-490-212*d,1,.14*d)
  for j in range(4):
   oval(0,-10*j,63-j*4,19,'e5c78d' if j%2 else 'bb814b',K,2)
   line(H,1.5,(-49+j*3,-9*j),(0,14-10*j),(49-j*3,-13*j))
  emblem(0,-12,14,K);pop()
 for k in range(2):
  d=loss(85.53+k*1.45,256.05+8.87*k)
  if d<1:
   push(910*d,-365-441*d,1,.43*d)
   line(G,3,(-46,-8),(-36,55+k*43,36,55+k*43,46,-8))
   for j in (range(-7,8) if k==0 else (-1,1)):
    x=j*(6 if not k else 15)
    y=40-.018*x*x if not k else 68
    r=6 if not k else 14
    oval(x,y,r,r,'195eb2',L,1.5);oval(x-2,y-2,r*.32,r*.32,'76c5ed')
   pop()
 d=loss(88.21,270.89)
 if d<1:
  push(-930*d,-239-440*d,1,-.61*d)
  shape('ce822b',(-51,-27),(51,-27),(40,6),(0,40),(-40,6),e=L,d=3);emblem(0,-2,24,K);pop()
 if t>91:
  push(-110,-18-536*(1-E(t,91,92.25)))
  box(-6,-312,12,456,B,L,2)
  for j in range(4):oval(-36,-22,34+j*3,72+j*3,None,G,2,r=.27+.072*sin(3*t))
  pop()
 d=loss(89,277.1)
 if d<1:
  push(106+138*d*d,-104+30*min(1,3*d)+150*d*d+2.7*sin(t*2.45),1,.82*d)
  oval(0,0,6+7*d,2+8*d,None,L,3);oval(0,0,4+7*d,1+8*d,None,G,1.2);pop()
 pop();pop()
 if focus and t>230:
  box(45,43,166,54,K,a=.94);label('GATE   '+str(focus)+'   /   7',128,78,20,L)
def bolt(t,a):
 bg('gate',.09,1.56)
 push(640,374)
 for x in [-286,178]:
  box(x,-137,91,274,'884427',K,6)
  for j in [-1,1]:oval(x+45,96*j,16,16,G,K,4)
 push(-496+496*E(t,a-.57,a),0)
 box(-575,-53,985,106,'71401e',K,6)
 for j in range(13):line('bc7842',1.9,(-563,-42+7*j),(-270,-51+7*j,173,-32+7*j,392,-42+7*j))
 box(352,-48,52,96,G,K,3);emblem(378,0,22,M);pop()
 for x in [-289,175]:box(x,-74,97,148,'a66535',K,6);box(x+8,-66,81,20,L)
 pop()
def hook(t,p):
 bg("hall",.64,1.1)
 push(669+17*sin(t*1.74),-55,1,.032*sin(t*1.74))
 for d,c in [(37,K),(19,'845339'),(6,G)]:line(c,d,(0,-88),(0,231),(1,328,-146,315,-99,229))
 pop()
 box(0,0,1280,720,K,a=.31+.28*sin(t*3.35))
def part2(n,t,p):
 u=smooth(p)
 if 12<=n<=16:regalia(t,p,[1,2,0,0,0][n-12])
 elif n in (31,36):
  bg('gate',.14);actor('I',t,641,.95,1,510,-.5,.13+1.16*bump(p,.19,.59,.9))
  if n==31 and p>.48:detail(8,p)
  if n==36:regalia(t,p)
 elif n in (32,34,42,44):
  if n==34:
   bg();actor('T',t,322+416*u,.81,1,520+5*sin(4*pi*u))
  else:close('T',t,p,-.75,.34,jaw(t,rows_time(n)+1),place='gate')
  if n==32:tag('Neti','GATEKEEPER')
 elif n in (33,37,38):regalia(t,p,{33:0,37:2,38:5}[n])
 elif n in (40,152):bolt(t,217.8 if n==40 else 764.25)
 elif n==41:
  bg('gate',.52)
  for j in range(7):
   push(640,381,.94**j*(1-j*.085+.035*u))
   box(-475,-302,950,616,K,G,5);zig(-464,-280,928,18,36);pop()
 elif n in (43,48,49,50,51):
  k=1 if n==43 else n-46
  regalia(t,p,k if p<.72 else 0)
 elif n in (45,46,47):
  bg('gate',.39);tool_hand(285.5 if n!=46 else 286.36+1.55*u)
  if n!=45:tag('One copy' if n==46 else 'Main reading','TAKEN AT GATE ONE' if n==46 else 'HELD UNTIL GATE SIX',935)
 elif n in (53,54,55):
  bg();actor('I',t,640,.95,1-.98*E(t,301.2,302.5),509,-.3,.05,.85*E(t,300.49,302.62))
  if n==53:close('I',t,p,-.5,.37,jaw(t,296.4))
 elif n==61 and t>=332.45:drum(t,True)
 elif n in (60,61,66,79,92):hook(t,p)
 else:part3(n,t,p)
def rows_time(n):return int(rows[n]['frame_in'])/24
def guest(x,y,s,t,side,v=0,gesture=0):
 push(x,y+4*sin(2*t+side),s*side,.071*sin(t*2),s)
 for j in range(3):
  shape(['154559','2d7580','86bda7'][j],(-41+12*j,-15),(-68,31,22,92,-81+21*j,162),(78,90,28,44,37-12*j,-8),e=K,d=2)
 for d in [-1,1]:
  line(L,7,(d*21,28),(d*50,66),(d*(58-47*gesture),47-21*gesture))
  oval(d*(58-47*gesture),47-21*gesture,6,7,H)
 oval(0,-18,44,51,'a2764c',K,4)
 for j in [-1,1]:
  line(K,4,(8*j,-20),(22*j,-23));oval(15*j,-17,7,3,K);oval(15*j+2,-18,1.6,1.6,H)
 line('674025',2,(0,-18),(-4,-5),(1,-4));oval(0,6,7,1+5*v,K);emblem(0,-49,13,K)
 pop()
def visitors(t,scale=1,v=0,g=0):
 for j in [0,1]:guest(640+(j*2-1)*171,335,scale,t+j*.31,1-2*j,v,g*(E(t,441.48+.29*j,442.1+.29*j) if 441.48<=t<444.26 else E(t,446.49+.29*j,447.1+.29*j) if 446.49<=t<449 else 1))
def gift(t,x,y,s,plant):
 push(x,y,s,.06*sin(2*t))
 if plant:
  line(L,6,(0,53),(0,-83))
  for j in range(6):
   d=1-2*(j%2);h=37-j*19
   shape('749955',(0,h),(9*d,h-32,45*d,h-36,62*d,h-38),(33*d,h-28,42*d,h+3,0,h),e='e7ce78',d=2)
 else:
  shape('c36530',(-32,-69),(-25,-22,-84,-12,-45,60),(45,60),(84,-12,25,-22,32,-69),e=K,d=4)
  oval(0,-69,35,10,'589cba',L,4);zig(-43,6,86,21,6,L)
 pop()
def gap(t,p):
 bg(41,.7)
 for d in [1,-1]:
  push(640+d*(15+147*smooth(p)),360,d,-.045*d,1)
  shape('9a5836',(13,-261),(349,-268),(397,-211),(379,223),(312,265),(16,251),(43,176),(12,50),(48,-57),(0,-101),(38,-177),e=G,d=3)
  for j in range(12):line('69351e',5,(49+16*sin(j),-206+j*38),(311,-206+j*38))
  pop()
 box(362,290,556,123,K,a=.94);label('A break in the text',640,368,46,H,True)
def exchange(n,t,p):
 if n==83:detail(23,p);return
 bg('hall',.62)
 if n in (84,85):
  q=n==84;start=438.65 if q else 444.26;cut=441.48 if q else 446.49
  u=bump(t,start,start+.93,cut) if t<cut else bump(t,cut,cut+.7,cut+2.81)
  if t<cut:
   push(632,646,1.44,-.16)
   character('Q',t,0,aim=.72,blink=u,tilt=.13*u,voice=.37*u,lean=.056)
   line(K,43,(128,-103),(89,-61),(21,-(167 if q else 102)*u-31*(1-u)))
   line(S,36,(128,-103),(89,-61),(21,-(167 if q else 102)*u-31*(1-u)))
   pop()
  else:visitors(t,1.91,.46*u,u if q else .66*u)
 else:
  actor('Q',t,347,1.11,0,436,.81,.54*bump(p,0,.39,1))
  for j in [0,1]:guest(782+202*j,386,1.22,t+j,-1,.15,.56+.37*sin(3*t))
def part3(n,t,p):
 u=smooth(p)
 if n in (68,72,74,80):
  if n==68:detail(17,p)
  elif n==72:stone(t,0)
  else:
   detail(19,p)
   if n==74:tag('Enki','THE THIRD APPEAL')
 elif n in (76,77):
  bg(20,.32)
  for j in [0,1]:
   m=E(t,400.56+4*j,402.24+4*j)
   if m>0:
    x=487+297*j;y=332-128*m
    guest(x,y,m*.86,t,j*2-1)
    for k in range(16):oval(x+91*sin(k*8)*m,y+125*cos(k*8)*m,3,4,L,a=1-m)
 elif n in (78,95):
  bg('hall',.55);visitors(t,1.16)
  for j in (0,1):gift(t,485+317*j,490-46*E(p,.1+.23*j,.49+.23*j),.84,j==0)
 elif n in (81,82,86):
  bg('gate',.09,1.31)
  box(594,0,93,720,K);box(603,0,76,720,'a26837')
  for j in range(4):
   box(586,155*j,108,126,'784120',K,6)
   for b in (7,106):box(584,155*j+b,113,11,G)
  for j in (0,1):
   m=E(t,426.12+1.46*j,429.67+1.46*j)
   if n!=86:guest(203+900*m,244+j*154,.81-.72*sin(m*pi)**4,t,1)
  if n==86:box(0,0,1280,720,K,a=.42);actor('I',t,640,.91,1,512,.82,.6*u)
 elif n in (83,84,85,87,88,93,94):exchange(n,t,p)
 elif n in (89,137,143,146):gap(t,p)
 elif n in (90,91):
  detail(24 if n==90 else 25,p)
  if p>.6:
   box(0,0,1280,720,K,a=.39);visitors(t,1.22,0,E(p,.59,.81))
 elif n==96:
  bg('hall',.63)
  push(625,486,2.28,-1.39)
  shape(B,(-26,45),(-50,100),(-180,450),(170,450),(50,100),(26,45),e=K,d=4);line(G,5,(-42,92),(61,161));hair('I',t);face('I',t,0,0,0,1-E(t,500.25,500.86))
  pop()
  for j in range(13):
   m=E(t,496.65+j*.058,497.6+j*.058)
   if 0<m<1:leaf(535+j*15+53*sin(m*5+j),82+343*m,1.38,m*4+j)
  for j in range(3):
   m=E(t,499.03+j*.145,499.87+j*.145)
   if 0<m<1:oval(638+j*19,62+307*m*m,8,17,'90dceb',H,2)
  for j in range(12):
   m=E(t,499.87,500.41)
   if 0<m<1:oval(637+154*m*cos(j*4),367-295*m*(1-m)+m*54*sin(j),4,7,H,a=1-m)
 elif n==97:
  bg();actor('I',t,640,.92,E(t,501.49,502.21),518,0,.87*bump(p,.08,.36,.91),.66*(1-u))
 elif n==99:close('N',t,p,-.42,place=4)
 elif n==101:
  hall(t);judges(t)
  for d in [-1,1]:claw(640-d*(625-356*u),501,d,u)
 else:part4(n,t,p)
def appeal(n,t,p):
 k={64:17,67:17,71:18,73:18,75:19}[n]
 bg('hall',.49)
 actor('N',t,307,.88,1,515,.91,.45*sin(pi*p),.26+.24*smooth(p))
 # Each god has a distinct emblem and palette. The crescent marks the second house.
 x=886;y=478
 push(x,y,.92)
 chair()
 who='T' if k!=19 else 'S'
 character(who,t,0,aim=(-1+1.74*E(p,.42,.68)) if n in (67,73) else -.92,blink=blink(t),tilt=.08*smooth(p),lift=.82*sin(pi*p),lean=.095*smooth(p))
 pop()
 push(x,101)
 if k==18:
  oval(0,-14,79,62,L,K,4);oval(0,-39,78,60,K)
 elif k==17:
  for i in range(3):line(L,5,(-68,-18+i*16),(0,-9+i*16),(68,-18+i*16))
 else:
  for i in range(3):line('82ced9',6,(-86,i*14),(-26,-52+i*14,32,47+i*14,86,-5+i*14))
 pop()
 if n in (64,71,75):tag(*{64:('Enlil','FIRST APPEAL'),71:('Nanna','SECOND APPEAL'),75:('Enki','THIRD APPEAL')}[n],880)
original_robes=robes
def robes(k):
 if k in 'TS' and 340<=clocktime<398.5:
  return ('392320','924326','edb461') if clocktime<366 else ('1f354a','486787','c4d7df') if clocktime<384 else ('12343a','266969','8ad1c9')
 return original_robes(k)
def shade(x,t,front=False):
 push(x,519+6*sin(6*t),.98)
 oval(0,145,154,23,K,a=.61)
 shape(K,(-100,151),(-118,49,-47,-113,-98,-249),(-47,-305),(-76,-437),(0,-375),(66,-454),(44,-293),(108,-243),(53,-131,103,80,144,151),e='664b38',d=3)
 for d in [-1,1]:line(G,3,(d*12,-306),(d*34,-312))
 for j in range(6):line('624632',2,(-82+24*j,-181),(-111+31*j,118))
 line(K,26,(54,-208),(143,-104));line(G,9,(143,134),(143,-396))
 if front:emblem(143,-395,34,G,.12)
 else:oval(143,-367,33,48,'9b592a',L,3)
 pop()
def shield(n,t,p):
 k='N' if n<116 else 'S' if n<119 else 'T'
 fall=E(t,565.32,566.27) if n==109 else E(t,594,594.9) if n==116 else 1
 step=E(t,573.19,574.66) if n<116 else E(t,606,607) if n<119 else E(t,614.51,615.59)
 if n==115:step=1
 bg(4,.42,1.27)
 if n==116:camera(1.72+.12*E(t,591.2,598.95),394,178+171*fall)
 elif n==117:camera(1.14,616,330)
 elif n==119:camera(1.17,658,359)
 elif n==120:camera(1.22,710,306)
 x=392
 actor(k,t,x,.88,1-fall,519,.75,0,.94*fall)
 oval(x,663,197,17,'563a27')
 for j in range(41):line('be8447',2,(x-151+7*j,650+j%7*3),(x-126+7*j,650+j%7*3))
 if n in (110,111,114,117,118,120):
  reach=E(p,0,.62) if n in (110,117) else 1
  claw(1123-524*reach+439*step,362+42*sin(p*3),-1,reach)
 actor('I',t,931-302*step,.89,1,516,-.85+1.6*step,.08+1.38*step)
 if n in (116,117,119,120):pop()
 if n==118:tag('Shara','INANA’S ATTENDANT',279)
 if n==119:tag('Lulal','INANA’S COMPANION',279)
 if n==116:tag('Umma','THE SECOND REFUSAL',279)
def sorrow(t,p):
 bg(37,.48)
 push(640,331,3.14+.25*smooth(p),-.13+.14*smooth(p))
 shape(B,(-26,39),(-32,68),(-130,98),(-155,191),(137,187),(126,97),(32,68),(29,34))
 hair('I',t);face('I',t,-.41,.18,.07+.16*bump(p,.09,.37,.81),max(blink(t),bump(p,.15,.32,.68)))
 for j in [-1,1]:
  u=E(p,.07+.14*j,.89+.08*j)
  line('f3d09d',1,(27*j,4),(30*j,5+31*u),a=.65)
  oval(30*j,5+31*u,1.3,2.6,H,a=.82)
 pop()
def reeds(t,p):
 for j in range(79):
  x=j*19-100;y=330+171*sin(j*37);dx=49*sin(j+1.6*t)+128*p
  line(['5b4320','b2722b','dfb04e',K][j%4],4+j%6,(x,726),(x+dx*.19,581,x+dx*.65,y+76,x+dx,y))
  line('c68e39',9,(x+dx,y),(x+dx+11,y-37))
def part4(n,t,p):
 u=smooth(p)
 if n in (103,104,105,106,107):
  bg('gate',.42)
  if n==106:detail(3,p);return
  camera(1+.095*u,640,355)
  m=-53+107*E(t,532.04,543.54)
  if n==104:camera(2.09,1040,216)
  if n==105:camera(2.1,328,216)
  shade(264+m,t,True);shade(978+m,t+.62)
  actor('I',t,634+m,.89,1,520+3*sin(t*6),-.6)
  pop()
  if n in (104,105):pop()
  if n==107:claw(162+278*u,458,1,u)
 elif n==108:close("N",t,p,-.81,place=4)
 elif n in (109,110,111,114,115,116,117,118,119,120):shield(n,t,p)
 elif n==121:procession(635.19+4.91*p)
 elif n==123:scene(t)
 elif n in (130,131):
  bg('tree',.29,1.18)
  if n==130 or p<.56:portrait('D',t,3.3-.6*u,-.72,.18,.22,blink(t),-.11)
  else:orchard_stage(t)
 elif n==132:close('I',t,p,.55,.14,place='tree')
 elif n in (133,135,136):
  bg('tree',.39)
  lift=E(t,670.43,671.86)*(1-E(t,687.6,688.74))
  free=E(t,688.73,690.97)
  x=648+771*free
  if n==135:detail(36,p);return
  push(x,520+9*sin(free*4*pi),.9)
  character('D',t,1,aim=-.31,voice=.23*lift,blink=blink(t),tilt=-.15*lift,lift=1.88*lift)
  pop()
  for d in (1,-1):claw(640-d*(295+578*free),532+d*48,d,1-free)
  if n==136:reeds(t,p)
 elif n==134:detail(34,p)
 elif n in (139,149,150):sorrow(t,p)
 elif n in (140,151):detail(38 if n==140 else 40,p)
 elif n==141:
  bg(37,.36)
  x=151+687*u;y=301+96*sin(10*p)*(1-u)
  push(x,y,.63+.58*u,.11*sin(9*p))
  for j in [-1,1]:
   for k in range(3):line(K,6,(j*12,k*13),(j*47,42-26*k),(j*72,28-22*k))
   oval(48*j,28,59,24,'c9c19e',K,3,a=.62,r=j*(.61+.37*sin(51*t)))
  oval(0,9,23,56,K,G,3);oval(0,-33,29,22,K)
  for j in [-1,1]:oval(14*j,-39,13,12,'a04b22',G,1.5)
  pop()
 elif n==144:
  bg('hall',.78);label('Dumuzid',640,298,51,H,True);line(G,2,(499,352),(781,352))
  if t>730:label('Someone else',640,432,51,H,True)
 elif n==145:
  bg('hall',.78)
  for j in [0,1]:
   angle=pi*(1+j)
   ctx.arc(640,346,218,angle+.024,angle+.024+(pi-.048)*E(p,.04+j*.34,.41+j*.34))
   fill(None,G if j==0 else '69b5d1',21)
  label('Dumuzid',640,298,51,H,True);label('His sister',640,432,51,H,True)
  line(G,2,(499,352),(781,352))
 else:raise ValueError(n)
base_arm=arm
def arm(k,side,stand,breath,t,lift=0):
 if k=='D' and side==-1 and t>=669.75:
  lift=1.88*E(t,670.43,671.86)*(1-E(t,687.6,688.74))
 base_arm(k,side,stand,breath,t,lift)
# Reuse the same premultiplied falloff texture for consecutive wide shots.
@lru_cache(8)
def pool(r,c):
 s=ca.ImageSurface(ca.FORMAT_ARGB32,768,768);painter=ca.Context(s)
 gr=ca.RadialGradient(384,384,0,384,384,384)
 for u,w in ((0,1),(.48,.32),(1,0)):gr.add_color_stop_rgba(u,*col(c),w)
 painter.set_source(gr);painter.paint()
 return s
original_glow=glow
def glow(x,y,r,c,a):
 if 315.54<=clocktime<326 or 626.125<=clocktime<660.25:
  push(x-r,y-r,2*r/768);ctx.set_source_surface(pool(r,c));ctx.paint_with_alpha(a);pop()
 else:original_glow(x,y,r,c,a)
