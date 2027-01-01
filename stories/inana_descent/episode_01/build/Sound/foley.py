"""Non-musical effects in original V1 clock units. No stock recordings."""
from finish import *
from math import pi
assert Path('02-voice.mp4').exists()
rng=np.random.default_rng(6813)
bus=np.zeros((R*65,2))
log=[]
def tvec(d):return np.arange(round(d*R))/R
def band(n,lo,hi):
 m=2**int(np.ceil(np.log2(n)))
 hz=np.fft.rfftfreq(m,1/R)
 y=np.fft.irfft(np.fft.rfft(rng.normal(size=m))*(1-np.exp(-(hz/lo)**4))*np.exp(-(hz/hi)**2))[:n]
 return y/y.std()
def put(at,name,x,level,pan=0,room=.28):
 ref=0
 for a,b in spans:
  if a/24<=at<b/24:break
  ref+=b-a
 else:raise ValueError(at)
 start=round((ref-a+24*at)*R/24);end=round((ref+b-a)*R/24)
 log.append((round(start/R,4),at,name,level,pan))
 x=x/np.max(abs(x))*level
 for ch in range(2):
  y=x*(1+(2*ch-1)*pan)
  n=min(end-start,len(y))
  bus[start:start+n,ch]+=y[:n]
  if room:
   for delay in rng.uniform(.023,.54,38):
    j=start+round(delay*R);n=min(end-j,len(y))
    if n>0:bus[j:j+n,ch]+=y[:n]*room*.19*np.exp(-4.8*delay)*rng.choice([-1,1])
def friction(d,lo,hi,rate=11):
 t=tvec(d)
 return band(len(t),lo,hi)*np.sin(pi*t/d)**1.8*(.65+.22*np.sin(rate*t)+.13*np.sin(2.27*rate*t))
def knock(d,base,fric,decay):
 t=tvec(d)
 z=sum(np.sin(2*pi*base*f*(t+.001*(1-np.exp(-175*t))))*a*np.exp(-decay*t*m) for f,a,m in [(1,1,1),(1.67,.48,1.7),(2.91,.26,1.93),(5.02,.13,3.8)])
 return (z+fric*band(len(t),320,3800)*np.exp(-90*t))*(1-np.exp(-2000*t))*np.clip((d-t)*33,0,1)
def air(at,d,band1,band2,vol):
 for i in [-1,1]:
  t=tvec(d)
  env=np.minimum(1,np.minimum(t,d-t)/.46)*(.82+.1*np.sin(t*.92+i)+.08*np.sin(3.1*t+i))
  put(at,'space',band(len(t),band1,band2)*env,vol,i*.46,0)
air(283.36,11.51,96,326,.014)
air(305.52,18.53,68,225,.014)
air(626.15,15.54,131,1030,.012)
air(641.91,2.63,68,225,.016)
air(644.71,2.4,118,594,.013)
air(647.76,3.3,142,871,.011)
air(651.34,6.15,75,231,.013)
for a,d,p in [(285.41,.58,.39),(286.34,.72,.28),(290.85,.73,-.29),(292.07,1.83,.18),(307.04,1,-.21),(309.39,.87,.05),(627.1,.81,-.15),(635.29,.49,-.25),(637.12,.58,.38),(645.17,.91,.06),(659.1,.85,.25)]:
 put(a,'wool',friction(d,320,4270,19),.044 if d>1 else .022,p)
put(286.18,'grip',knock(.3,382,.36,33),.043,.28)
put(286.49,'cord passes through fingers',friction(.62,740,2270,83),.054,.23)
put(287.12,'rod clears',knock(.36,579,.26,22),.027,.39)
put(289.52,'cedar weight',knock(1.2,73,.14,7),.106,-.06,.63)
t=tvec(1.98)
put(289.55,'hinge',friction(1.98,58,310,36)+.38*np.sin(2*pi*(144*t-9*t*t+1.5*np.sin(t*4)))*np.sin(pi*t/1.98)**2,.077,-.25,.55)
put(291.45,'stop',knock(.71,99,.31,12),.066,.18)
for a,p in [(307.87,-.18),(308.22,-.37),(308.67,.35),(309.15,.24),(309.57,.12)]:
 put(a,'sandals',knock(.33,143,.48,29)+friction(.33,143,1460,75)*.18,.037,p,.45)
put(310.15,'seat contact',knock(.92,86,.23,9),.076,0,.64)
for a in [315.59,653.51]:
 put(a,'court',knock(1.14,64,.075,4.82),.054,0,.71)
for a,p in [(627.89,-.45),(630.43,.34),(633.11,-.31),(638.13,.35),(640.12,-.23)]:
 put(a,'apple leaves',friction(.96,1370,6220,23),.013,p,0)
put(645.56,'clasp',knock(.59,111,.23,16),.063,-.25)
put(647.82,'churn scrape',friction(.47,121,1760,76),.064,-.3)
put(648.69,'vessel impact',knock(.63,214,.39,15),.094,-.16,.14)
put(648.96,'vessel settles',knock(.38,244,.23,16),.039,-.13,.14)
t=tvec(1.86)
water=band(len(t),305,2500)*np.minimum(1,t*14)*np.minimum(1,(1.86-t)*4)*np.exp(-.42*t)
for j in range(99):
 a=rng.uniform(0,1.63);dur=rng.uniform(.018,.079);z=tvec(dur)
 base=rng.uniform(280,1380)
 drop=np.sin(2*pi*base*z*(1+1.8*z))*np.exp(-105*z)*np.minimum(1,z*1300)
 water[round(a*R):round(a*R)+len(z)]+=drop*rng.uniform(.11,.65)
put(648.81,'milk hits soil',water,.045,.27,.07)
s=0
for a,b in spans:
 n=round((b-a)*R/24)
 for z in [bus[s:s+n],bus[s:s+n][::-1]]:z[:4350]*=np.linspace(0,1,4350)[:,None]
 s+=n
with open('sound.csv','w') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['proof_seconds','source_seconds','sound','peak_before_pan','pan'])
 w.writerows(sorted(log))
wav('effects.wav',bus)
voice=cut('../audio/03-review/Inana-dialogue-v1.wav')
wav('mix.wav',mix(voice+bus))
mux('01-silent.mp4','mix.wav','Inana-65s.mp4')
