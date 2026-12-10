import re,sys,json
fn=sys.argv[1]
rows=[]
for l in open(fn,encoding='utf-8'):
    m=re.match(r'\((?:(\d+):)?(\d+):(\d+)\)\s*(.*)',l)
    if m:
        t=int(m.group(1) or 0)*3600+int(m.group(2))*60+int(m.group(3));rows.append((t,m.group(4).strip()))
wc=lambda s:len(re.findall(r"[A-Za-z0-9’'\-]+",s))
text=' '.join(s for t,s in rows).replace('“','"').replace('”','"')
parts=text.split('"')
narr=' '.join(parts[0::2]);dia=' '.join(parts[1::2])
print('quote marks',text.count('"'),'dialogue words',wc(dia),'narration words',wc(narr),'dialogue share %',round(100*wc(dia)/(wc(dia)+wc(narr)),1))
for name,s in (('narr',narr),('dia',dia)):
    print(name,'? count',s.count('?'),' "you/your" count',len(re.findall(r'\b(you|your)\b',s,re.I)),' ! count',s.count('!'))
# narration questions list
for m in re.finditer(r'[^.!?"]*\?',narr): print('NARR Q:',m.group(0).strip()[:110])
pats={'Not X but/Y':r'\bNot [^.]{3,60}?,? (?:but|and not)\b','No X. No X':r'(?:\bNo [a-z ]{2,25}\.){2,}','Every time':r'\bEvery time\b','Where X was..':r'\bWhere [A-Z]\w+ was\b','For N days':r'\bFor (?:six|twelve|two|three) days\b','This was / That was':r'\bThis was\b|\bThat was\b','But':r'(?:^|[.!?"] )But\b','And (sentence-start)':r'(?:^|[.!?"] )And\b','Then':r'(?:^|[.!?"] )Then\b','fragments(<=4w)':None}
for k,p in pats.items():
    if p: print(k,len(re.findall(p,narr)))
sents=json.load(open(sys.argv[2]))
frag=[s for s in sents if wc(s)<=4]
print('fragments <=4 words',len(frag),'of',len(sents))
import collections
print(collections.Counter(frag).most_common(12))
# sentence length by position: first sentences after each Part? skip
# sensory words
sens=['silence','dark','darkness','heavy','cold','smell','hot','breath','whisper','dust','tremble','cry','wept','blood']
print({w:len(re.findall(r'\b'+w,narr,re.I)) for w in sens})
# similes
print('like a/as though/as if',len(re.findall(r'\blike (?:a|an|the)\b|\bas though\b|\bas if\b',narr)))
