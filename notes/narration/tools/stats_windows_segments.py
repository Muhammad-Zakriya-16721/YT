# Usage: python3 -I stats_windows_segments.py <transcript.txt>
# Prints (a) words/min for hand-picked scene windows (edit WIN), (b) per-segment density of casual-aside markers, 'you', hedges, present-tense date openers.
import re,sys
wc=lambda s:len(re.findall(r"[A-Za-z0-9’'\-]+",s))
r=[]
for l in open(sys.argv[1],encoding='utf-8'):
    m=re.match(r'\((?:(\d+):)?(\d+):(\d+)\)\s*(.*)',l)
    if m: r.append((int(m.group(1) or 0)*3600+int(m.group(2))*60+int(m.group(3)),m.group(4).strip()))
WIN={}   # {'name':(start_sec,end_sec)}, fill per transcript
SEG=[]   # [('name',start,end)]
for k,(a,b) in WIN.items():
    n=sum(wc(s) for t,s in r if a<=t<b);print(k,n,round(n/((b-a)/60)))
asides=r"\b(honestly|apparently|basically|literally|actually|by the way|to be fair|in fairness|Okay,|I mean|straight up|kind of|just vibes|which is|fancy|insane|wild|absurd|crazy)\b"
pat={'aside/casual markers':asides,'you':r'\b[Yy]ou(?:r)?\b',"present-tense date opener":r"\bIt'?s (?:the year |around |roughly |sometime |summer of |\d)",'hedges':r'\b(?:allegedly|reportedly|supposedly|debated|some scholars|some historians|not everyone agrees|Nobody (?:knows|is sure))\b'}
for n,a,b in SEG:
    T=' '.join(s for t,s in r if a<=t<b);W=wc(T)
    print(n,W,{k:round(1000*len(re.findall(p,T))/W,1) for k,p in pat.items()})
# Settings used in the notes:
# Manish SEG=[('laws',0,872),('drugs',872,1870),('tech',1870,2868),('weapons',2868,5000)]
# Gilgamesh WIN examples: Bull of Heaven (2882,2948), death vigil (3596,3703), post-flood silence (5394,5440), dark tunnel (4222,4308)
