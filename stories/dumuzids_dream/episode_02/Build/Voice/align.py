from pathlib import Path as P
import time, json,zipfile,hashlib,torch
from align_clip import process,adapters
torch.set_num_threads(2)
al=adapters.load_wav2vec2_aligner(device='cpu')
P('times').mkdir(exist_ok=True)
for j in range(1,32):
 k=f'DR{j:02}';f=P('takes',k+'.json');out=P('times',k)
 while not f.exists():time.sleep(5)
 if not (out/'timings.json').exists():
  rec=json.loads(f.read_text())
  process(f.with_suffix('.wav'),rec['text'],out,'cpu',al)
 q=json.loads((out/'timings.json').read_text())
 print(k,round(q['duration'],2),[w['word'] for w in q['spoken'] if w['confidence']<.25])
 with zipfile.ZipFile('temp.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in P('times').glob('*/timings.json'):z.write(p)
 P('temp.zip').replace('times.zip')
print(hashlib.sha256(P('times.zip').read_bytes()).hexdigest())
