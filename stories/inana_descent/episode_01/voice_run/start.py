"""User-run Colab only. A separate environment leaves the notebook's loaded models alone."""
from pathlib import Path
from google.colab import files
from IPython.display import Audio, display
import os, subprocess, shutil, hashlib

def launch(root):
    def run(*args,**kwargs):
        subprocess.run(args,cwd=root,check=True,**kwargs)
    gpu,free=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.free','--format=csv,noheader,nounits'],text=True).splitlines()[0].split(',')
    if not (gpu.startswith('NVIDIA A100') or gpu=='NVIDIA L4'):
        raise RuntimeError('Expected A100 or L4. Found '+gpu)
    if int(free)<21300:
        raise RuntimeError('Not enough free GPU memory for this run. No other model was unloaded.')
    mark=root/'ready'
    if not mark.exists():
        if shutil.disk_usage(root).free<40*1024**3:
            raise RuntimeError('Allow 40 GiB free disk for setup and weights.')
        run('bash','setup.sh')
        mark.touch()
    env=dict(os.environ,PYTHONPATH=str(root/'source'))
    run(str(root/'env/bin/python'),'-u','render.py',env=env)
    files.download(str(root/'Inana-voice.zip'))
    display(Audio(filename=str(root/'rough.wav')))
