from google.colab import files
from pathlib import Path
import hashlib, zipfile, io

job = Path('/content/inana-06-094623c8')
job.mkdir(exist_ok=True)
pack = job / 'input.zip'
if not pack.exists():
    data, = files.upload().values()
else:
    data = pack.read_bytes()
if hashlib.sha256(data).hexdigest() != '5c7e7d000f318938c41c22ba411b6f6ccd1244b0762d025f599e03e6b42dbc44':
    raise ValueError('Select Inana-input.zip')
pack.write_bytes(data)
with zipfile.ZipFile(io.BytesIO(data)) as z:
    z.extractall(job)
ns = {}
exec((job / 'start.py').read_text(), ns)
ns['launch'](job)
