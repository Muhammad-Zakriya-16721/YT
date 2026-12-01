"""Generates colab_link.ipynb: a cell that watches a Drive folder for small test jobs from Claude and writes results back.
Protocol (all under My Drive/VoxCPM_Studio/_link/):  inbox/NNN_name.py  ->  runs in THIS kernel (globals persist, e.g. the loaded model)
-> outbox/NNN_name.result.json {ok, stdout, error, seconds}, outbox/heartbeat.json every cycle. A file named STOP in inbox ends the loop."""
import json, ast
def md(t): return {"cell_type": "markdown", "metadata": {}, "source": t.strip().splitlines(True)}
def code(t): return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": t.strip("\n").splitlines(True)}
C = [md("""
# Claude test link (Drive-watching cell)

Lets Claude run small tests on YOUR Colab runtime without you pasting anything. How it works: Claude drops a small Python file into
`My Drive/VoxCPM_Studio/_link/inbox/`; this notebook runs it, and writes `outbox/<job>.result.json` (output or error) that Claude reads back.

**You stay in control.** Every job file is printed here before it runs and stays in `_link/inbox/done/` afterwards. Claude will tell you in chat
BEFORE sending any job that installs packages or touches files outside `VoxCPM_Studio/`. Anyone who can write to that Drive folder can run code
on this runtime, so keep the folder private (do not share it). Stop any time: interrupt the cell, or put a file named `STOP` in `inbox/`.
Keep this tab open (Colab Pro has no background execution). Use a GPU runtime (T4 or L4). Delay between Claude saving a file and you seeing it here: usually seconds to a minute (Drive sync).
"""),
code("""
import os, sys, glob, zipfile, time, json, traceback, io, contextlib, threading, shutil
from google.colab import drive
drive.mount('/content/drive')
ROOT = '/content/drive/MyDrive/VoxCPM_Studio'
LINK = f'{ROOT}/_link'
for d in ('inbox', 'inbox/done', 'outbox'): os.makedirs(f'{LINK}/{d}', exist_ok=True)
ZIP = f'{ROOT}/voice-studio-core.zip'
if os.path.exists(ZIP):
    os.makedirs('/content/core', exist_ok=True); zipfile.ZipFile(ZIP).extractall('/content/core'); sys.path.insert(0, '/content/core')
    print('Unzipped voice-studio-core.zip')
print('Ready. Jobs folder:', f'{LINK}/inbox')
"""),
code("""
# The watcher. Leave this cell running. Interrupt (stop button) to end, or create inbox/STOP.
G = globals()                                        # jobs run in this namespace, so a loaded model persists between jobs
MAX_OUT = 200_000
def hb(state, job=None):
    info = {'time': time.strftime('%Y-%m-%dT%H:%M:%S'), 'state': state, 'job': job, 'python': sys.version.split()[0]}
    try:
        import torch; info['torch'] = torch.__version__; info['gpu'] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    except Exception as e: info['torch'] = repr(e)
    tmp = f'{LINK}/outbox/.heartbeat.tmp'; json.dump(info, open(tmp, 'w')); os.replace(tmp, f'{LINK}/outbox/heartbeat.json')
def run_job(path):
    name = os.path.basename(path); src = open(path, encoding='utf-8').read()
    print(f'--- job {name} ({len(src)} chars) ---\\n' + src[:1500] + ('\\n...[cut]' if len(src) > 1500 else ''))
    buf, res, t0 = io.StringIO(), {'job': name, 'ok': False, 'error': None}, time.time()
    def target():
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf): exec(compile(src, name, 'exec'), G)
            res['ok'] = True
        except BaseException: res['error'] = traceback.format_exc()
    th = threading.Thread(target=target, daemon=True); th.start(); th.join(900)      # 15 min per job
    if th.is_alive(): res['error'] = 'TIMEOUT after 900 s (the job may still be running in the background)'
    res.update(seconds=round(time.time() - t0, 1), stdout=buf.getvalue()[-MAX_OUT:])
    tmp = f'{LINK}/outbox/.tmp.json'; json.dump(res, open(tmp, 'w'), indent=1); os.replace(tmp, f'{LINK}/outbox/{name[:-3]}.result.json')
    shutil.move(path, f'{LINK}/inbox/done/{name}'); print('-->', 'ok' if res['ok'] else 'FAILED', f"in {res['seconds']} s")
try:
    while True:
        if os.path.exists(f'{LINK}/inbox/STOP'): os.remove(f'{LINK}/inbox/STOP'); hb('stopped'); print('STOP file found: ending.'); break
        jobs = sorted(glob.glob(f'{LINK}/inbox/*.py'))
        hb('busy' if jobs else 'idle', os.path.basename(jobs[0]) if jobs else None)
        for j in jobs: run_job(j)
        time.sleep(5)
except KeyboardInterrupt:
    hb('interrupted'); print('Interrupted by you.')
"""),
]
nb = {"cells": C, "metadata": {"accelerator": "GPU", "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open("colab_link.ipynb", "w"), indent=1)
for c in C:
    if c["cell_type"] == "code": ast.parse("".join(c["source"]))
print("colab_link.ipynb written")
