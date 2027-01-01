import json,re
from pathlib import Path
def ms(s):
 h,m,s,f=map(int,re.split('[:,]',s));return ((60*h+m)*60+s)*1000+f
def stamp(n):
 return f'00:{n//60000:02}:{n//1000%60:02},{n%1000:03}'
c=[]
for block in Path('../v2/Inana.en.srt').read_text().strip().split('\n\n'):
 n,clock,*lines=block.splitlines();a,b=map(ms,clock.split(' --> '))
 c.append([int(n),a,b,lines])
for n in reversed([43,58,92,94,111,139,178,183,193,227,233]):
 item=c[n-1];other=c.pop(n)
 words=' '.join(item[3]+other[3]).split()
 splits=[[' '.join(words[:i]),' '.join(words[i:])] for i in range(1,len(words))]
 item[2]=other[2]
 item[3]=min(splits,key=lambda pair:max(map(len,pair))+10*(pair[0].split()[-1].lower() in ['the','a','of','to','her','in']))
 if len(' '.join(words))<=42:item[3]=[' '.join(words)]
out=[]
for i,(n,a,b,lines) in enumerate(c):
 limit=c[i+1][1]-40 if i+1<len(c) else 774200
 if b-a<1000:
  b=max(b,min(limit,756600 if n==273 else a+1200))
  if b-a<1000:a=max(c[i-1][2]+40,a-(1000-(b-a)))
 c[i][1:3]=a,b
 assert a<b and (not i or c[i-1][2]<=a)
 if b-a<1000 or max(map(len,lines))>42:print(n,b-a,lines)
 out.append('\n'.join([str(i+1),stamp(a)+' --> '+stamp(b),*lines]))
assert ' '.join(' '.join(x[3]) for x in c).split()==[w['text'] for w in json.load(open('../film/words.json'))]
print(len(out),min(b-a for n,a,b,l in c))
Path('Inana.en.srt').write_text('\n\n'.join(out)+'\n')
