from pathlib import Path
from hashlib import sha256
import zipfile
src=Path('../Inana-input.zip')
assert sha256(src.read_bytes()).hexdigest()=='5c7e7d000f318938c41c22ba411b6f6ccd1244b0762d025f599e03e6b42dbc44'
out=Path('Inana-v2.2-input.zip')
with zipfile.ZipFile(src) as z,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as w:
 for name in ['ref.wav','generate.py','launch.py','setup.sh','pickups.json']:
  w.writestr(zipfile.ZipInfo(name),z.read(name) if name=='ref.wav' else Path(name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(out) as z:assert z.testzip() is None
print(sha256(out.read_bytes()).hexdigest())
