"""Create the private alignment payload from the paced takes in a fresh film directory."""
from pathlib import Path
import subprocess,json,zipfile
takes=sorted(Path('../audio/02-dialogue').glob('IN01-*.wav'))
if [p.stem for p in takes]!=[f'IN01-{i:02}' for i in range(1,24)]:
 raise ValueError('Expected paced takes 01 through 23')
with zipfile.ZipFile('sync.zip','x',8) as z:
 for p in Path('../../voice-studio/studio').glob('*.py'):
  z.write(p,'studio/'+p.name)
 z.write('../../voice-studio/align_clip.py','align_clip.py')
 z.write('align.py')
 for p in takes:
  k='takes/'+p.stem
  z.writestr(k+'.txt',json.loads((Path('../audio/01-originals/takes')/(p.stem+'.json')).read_text())['text'])
  z.writestr(k+'.flac',subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(p),'-ar','16000','-f','flac','-']))
