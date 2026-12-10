import re,sys,statistics as st
fn=sys.argv[1];thr=float(sys.argv[2])
rows=[]
for l in open(fn,encoding='utf-8'):
    m=re.match(r'\((?:(\d+):)?(\d+):(\d+)\)\s*(.*)',l)
    if m:
        t=int(m.group(1) or 0)*3600+int(m.group(2))*60+int(m.group(3));rows.append((t,m.group(4).strip()))
wc=lambda s:len(re.findall(r"[A-Za-z0-9’'\-]+",s))
# line speeds
sp=[];ev=[]
for i in range(len(rows)-1):
    t,s=rows[i];d=rows[i+1][0]-t;w=wc(s)
    if d>0:sp.append(w/d*60)
    ex=w/145*60
    if d-ex>=thr: ev.append((t,d,w,round(d-ex),s[-60:]))
print('line wpm median',round(st.median(sp)),'p10',round(sorted(sp)[len(sp)//10]),'p90',round(sorted(sp)[9*len(sp)//10]))
print('events >=',thr,len(ev))
for e in ev:print(f'{e[0]//60}:{e[0]%60:02d} gap {e[1]}s words {e[2]} excess {e[3]}s | ...{e[4]}')
