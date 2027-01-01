import csv,sys,json,zipfile,re
from pathlib import Path
sys.path.insert(0,'../../voice-studio')
from studio import subtitles as sub
words=[]
with zipfile.ZipFile('times.zip') as z:
 assert z.testzip() is None
 for row in csv.DictReader(open('../audio/03-review/timeline.csv')):
  raw=json.loads(z.read(row['take']+'/timings.json'))
  mm,ss=row['start'].split(':')
  start=int(mm)*60+float(ss)
  print('\n'+row['take'],end=' ')
  for j,w in enumerate(raw['words']):
   v=sub.Word(w['text'],w['start']+start,w['end']+start)
   assert v.start<v.end and (not words or v.start>=words[-1].end)
   if not j or words[-1].text[-1] in '.?!' or v.start-words[-1].end>.48:print('%.1f'%v.start,v.text,end=' ')
   words.append(v)
norm=lambda s:re.sub('[^a-z]','',s.lower())
assert norm(' '.join(w.text for w in words))==norm(Path('../narration.txt').read_text())
cues=sub.build_cues(words)
cues[65].start-=.055
print('\n',len(words),len(cues),sub.validate_cues(cues)[:25])
Path('Inana.en.srt').write_text(sub.to_srt(cues))
Path('words.json').write_text(json.dumps([vars(w) for w in words]))
