from pathlib import Path
from align_clip import process
from studio import adapters
import shutil,json,hashlib
model=adapters.load_wav2vec2_aligner(device='cpu')
Path('times').mkdir(exist_ok=True)
for p in sorted(Path('takes').glob('*.flac')):
 out=Path('times')/p.stem
 if not out.exists():
  process(p,p.with_suffix('.txt').read_text(),out,aligner=model)
 print(p,flush=True)
z=shutil.make_archive('inana-times','zip','times')
print(hashlib.sha256(Path(z).read_bytes()).hexdigest())
