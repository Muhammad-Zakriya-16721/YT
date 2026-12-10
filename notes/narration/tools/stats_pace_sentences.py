import re,sys,statistics as st
fn=sys.argv[1]
L=open(fn,encoding='utf-8').read().split('\n')
rows=[]
for l in L:
    m=re.match(r'\((?:(\d+):)?(\d+):(\d+)\)\s*(.*)',l)
    if m:
        h=int(m.group(1) or 0);t=h*3600+int(m.group(2))*60+int(m.group(3))
        rows.append((t,m.group(4).strip()))
wc=lambda s:len(re.findall(r"[A-Za-z0-9’'\-]+",s))
tot=sum(wc(s) for _,s in rows)
first=rows[0][0];last=rows[-1][0]
print('lines',len(rows),'words',tot,'first',first,'last',last)
# headings: Part N / Prologue
heads=[(t,s) for t,s in rows if re.match(r'(Part \d+|Prologue|Chapter|Story|\d+\.|Episode)',s) and wc(s)<12]
print('heads',heads)
# per section pace
if len(sys.argv)>2:
    marks=eval(sys.argv[2])  # list of (name,startsec)
else: marks=[]
def pace(a,b):
    w=sum(wc(s) for t,s in rows if a<=t<b); 
    return w,(b-a)/60,w/((b-a)/60) if b>a else 0
for i,(n,a) in enumerate(marks):
    b=marks[i+1][1] if i+1<len(marks) else last+10
    w,m,p=pace(a,b);print(f'{n:30s} {a:6d}-{b:6d} words {w:5d} min {m:5.1f} wpm {p:6.1f}')
# whole
print('overall wpm (first->last+8s):',tot/((last+8-first)/60))
# 5-min blocks
blk={}
for t,s in rows: blk.setdefault(t//300,0); blk[t//300]+=wc(s)
print('per 5min wpm',[ (k*5,round(v/5)) for k,v in sorted(blk.items())])
# gaps
gaps=[]
for i in range(len(rows)-1):
    t,s=rows[i];n=rows[i+1][0];d=n-t;w=wc(s)
    gaps.append((t,d,w))
# expected duration at 150wpm
long=[(t,d,w,round(d-w/150*60)) for t,d,w in gaps if d-w/150*60>=8]
print('lines where gap exceeds 150wpm-expected by >=8s:',len(long))
for x in long: print(x)
# sentence stats (skip headings)
text=' '.join(s for t,s in rows if not re.match(r'(Part \d+:|Prologue:|Episode)',s))
text=text.replace('“','"').replace('”','"')
sents=[x.strip() for x in re.split(r'(?<=[.!?])["”]?\s+(?=["“A-Z0-9])',text) if x.strip()]
ls=[wc(x) for x in sents]
print('sentences',len(ls),'mean',round(st.mean(ls),1),'median',st.median(ls),'<8:',round(100*sum(1 for x in ls if x<8)/len(ls),1),'>25:',round(100*sum(1 for x in ls if x>25)/len(ls),1),'max',max(ls))
print('questions (?)',text.count('?'),'per1000w',round(1000*text.count('?')/tot,2),'exclaim',text.count('!'))
for pat in ['you','your','we ','us ',' I ']:
    print(pat,len(re.findall(pat,text)))

import json;json.dump(sents,open(sys.argv[3] if len(sys.argv)>3 else "sents.json","w"))
