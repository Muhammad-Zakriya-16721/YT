from pathlib import Path
from google.colab import files
import hashlib, zipfile, io
root = Path('/content/inana-v22-bc9d083e')
root.mkdir(exist_ok=True)
pack = root / 'input.zip'
data = pack.read_bytes() if pack.exists() else next(iter(files.upload().values()))
assert hashlib.sha256(data).hexdigest() == 'bc9d083e2093a45802e62215152bbe894494097243e750cf23b501b3d1a9f0b9', 'Choose Inana-v2.2-input.zip'
pack.write_bytes(data)
with zipfile.ZipFile(io.BytesIO(data)) as z:
    z.extractall(root)
ns = {}
exec((root/'launch.py').read_text(), ns)
ns['launch'](root)
