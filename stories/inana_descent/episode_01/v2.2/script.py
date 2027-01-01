from pathlib import Path
import re,json,textwrap
def ms(t):
 h,m,s,f=map(int,re.split('[:,]',t));return 3600000*h+60000*m+1000*s+f
def stamp(t):
 return f'00:{t//60000:02}:{t//1000%60:02},{t%1000:03}'
def cue(i,a,b,s):
 lines=textwrap.wrap(s,width=42,break_long_words=False)
 if len(lines)==2:
  w=s.split()
  lines=min(([ ' '.join(w[:j]),' '.join(w[j:])] for j in range(1,len(w))),key=lambda l:max(map(len,l))+3*(l[0].split()[-1].lower() in ['a','the','to','of','and','in','her']))
 assert len(lines)<=2 and max(map(len,lines))<=42,s
 return '\n'.join([str(i),stamp(a)+' --> '+stamp(b),*lines])
revisions=[
(1,"Before Inana descends to the land of the dead,","she tells a woman how to mourn her."),
(6,"She even tells her exactly what to say when she pleads for help."),
(26,"Think how far you could travel","and still come across a temple dedicated to Inana."),
(34,"The poem says she carries seven powers."),
(43,"Then, dressed in a single garment like a beggar,","she’s to go alone to Enlil’s temple."),
(52,"If Enlil turns her away,","she must go on to Nanna in Ur.","She’s to call him father too,","and tell him about the stone."),
(57,"Then she must go to Enki in Eridu.","In the poem, he knows of a plant and water said to restore life."),
(122,"Listen to what Ninshubur is asking.","She wants him to save his daughter."),
(128,"So Ninshubur heads for Ur, this time to see Nanna."),
(141,"The poem tells us Enki scrapes a speck of dirt","from under one fingernail and shapes it into a creature.","From a second fingernail, he shapes another."),
(145,"Now the two have what they need for Inana’s return."),
(161,"The poem says she makes them a solemn promise."),
(178,"Stop here and you have a story about a woman who kept her word","and brought Inana back from the dead."),
(182,"In the poem, Enki has found a way to revive her."),
(201,"She tells them about the drum.","About the journey her minister made alone,","from one temple to the next."),
(235,"He raises his hands to the sky and calls out to Utu, his brother-in-law.","He reminds him of the milk and butter he used to bring to Utu’s mother.","Then he asks for the hands and feet of a snake, so he can slip free."),
(238,"In the tale, Utu hears him.","His hands and feet change,","and Dumuzid escapes."),
(265,"And the last lines","of the poem are for the sister who ordered the gates bolted.","They’re a tribute to Ereshkigala.")]
if __name__=='__main__':
 blocks=Path('../v2.1/Inana.en.srt').read_text().strip().split('\n\n')
 old=Path('../narration.txt').read_text()
 manifest=[]
 for row in revisions:
  i,*parts=row
  before=' '.join(' '.join(b.splitlines()[2:]) for b in blocks[i-1:i-1+len(parts)])
  plain=' '.join(parts)
  assert ' '.join(old.split()).count(before)==1,before
  old,n=re.subn(r'\s+'.join(map(re.escape,before.split())),plain,old)
  assert n==1
  slots=[]
  for j,s in enumerate(parts,i):
   a,b=map(ms,blocks[j-1].splitlines()[1].split(' --> '))
   slots.append([a,b,s]);blocks[j-1]=cue(j,a,b,s)
  manifest.append(dict(id=f'P{i:03}',text=plain,slots=slots))
 assert ' '.join(' '.join(b.splitlines()[2:]) for b in blocks).split()==old.split()
 assert not re.search(r'\b(gods?|goddess|divine|praise)\b',old,re.I)
 Path('narration.txt').write_text(old)
 Path('pickups.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 Path('Inana.preview.en.srt').write_text('\n\n'.join(blocks)+'\n')
 print(len(old.split()),len(manifest),sum(len(m['slots']) for m in manifest))
