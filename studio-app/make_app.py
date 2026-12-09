"""Generates colab_app.ipynb (launch the real app on Colab) and colab_app_test.ipynb (the measurements and end-to-end check that cannot run in the CPU sandbox)."""
import json, ast, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import make_acceptance as m
md, code = m.md, m.code

SETUP = code('''
# STEP 0, before the long install: GPU and Python version, each with one plain sentence (hardening C10, R2)
import os, sys, subprocess, zipfile, time, json, traceback
_g = subprocess.run(['nvidia-smi', '-L'], capture_output=True, text=True) if __import__('shutil').which('nvidia-smi') else None
if _g is None or _g.returncode != 0 or 'GPU' not in _g.stdout:
    raise SystemExit('NO GPU on this runtime. Runtime > Change runtime type > pick a T4 or L4 GPU, Save, then Runtime > Run all again.')
print('GPU:', _g.stdout.strip().splitlines()[0])
if sys.version_info < (3, 10):
    raise SystemExit(f'This runtime uses Python {sys.version_info.major}.{sys.version_info.minor}, but the voice model needs Python 3.10 or newer. Pick a newer runtime version, or tell Claude.')
if sys.version_info >= (3, 13):
    print('Note: Python 3.13. The VoxCPM README lists 3.10 to 3.12; install, model load and a real generation were checked on a Colab T4 with 3.13 on 2026-12-09, so this continues. If the install fails below, tell Claude.')
print('Python', sys.version.split()[0])
from google.colab import drive
drive.mount('/content/drive')
ROOT = '/content/drive/MyDrive/VoxCPM_Studio'
ZIP = f'{ROOT}/voice-studio-core.zip'
assert os.path.exists(ZIP), f'Upload voice-studio-core.zip to {ROOT} first'
os.makedirs('/content/core', exist_ok=True)
zipfile.ZipFile(ZIP).extractall('/content/core')
sys.path.insert(0, '/content/core')
print('ready; studio files:', len(os.listdir('/content/core/studio')))
# Install (hardening C5, USER: mechanism only). If constraints.txt exists (in the zip or in VoxCPM_Studio/) the install uses it; if that fails, today's plain line runs.
# No versions are pinned here. UNVERIFIED on Colab: after a good run the launch cell saves VoxCPM_Studio/constraints.candidate.txt (pip freeze); rename it to constraints.txt to start using it.
PKGS = ['voxcpm', 'soundfile', 'gradio==6.32.0', 'fastapi<0.140', 'pydantic', 'psutil']
CONS = next((c for c in ('/content/core/constraints.txt', f'{ROOT}/constraints.txt') if os.path.exists(c)), None)
def _pip(extra=()): return subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *PKGS, *extra]).returncode
if CONS:
    print('installing with constraints:', CONS)
    if _pip(['-c', CONS]) != 0:
        print('The pinned install failed, so the plain install runs instead (your constraints.txt is probably out of date).'); assert _pip() == 0, 'pip install failed'
else:
    assert _pip() == 0, 'pip install failed (read the red text above)'
import torch
assert torch.cuda.is_available(), 'NO GPU on this runtime. Runtime > Change runtime type > pick a T4 or L4 GPU, Save, then Runtime > Run all again.'
print('GPU:', torch.cuda.get_device_name(0))
''')

APP = [md("""
# Voice Studio (the app)

Last full Colab test of the notebook: 2026-12-02 (an older app version); this version has NOT been tested on Colab yet (UNVERIFIED). Install pins: gradio 6.32.0, fastapi below 0.140.
Use a paid Colab plan with a positive compute-unit balance: Colab's FAQ says free-tier runtimes that mainly serve a web UI can be terminated at any time.

Runtime > Run all, with a **GPU** (L4 if you can; T4 works). Cell 2 loads the voice model (about 2 minutes), cell 3 opens the app and then **keeps running**: that is on purpose (it keeps Colab from idling out and it is the safe close).
Cell 3 prints a public link and a password (user `studio`, new each run): open the link in a NEW tab and sign in.
Everything you create is saved on this runtime's disk and copied to `My Drive/VoxCPM_Studio/channels/...` in the background;
voices and saved styles live directly in `VoxCPM_Studio/voices` and `VoxCPM_Studio/presets`.
**To close: press Stop on cell 3** (wait until it says the Drive copy finished), then close the tab. The last cell does the same check again.
If the share link does not work: Stop cell 3, then run the backup cell (an in-page copy WITHOUT a password).
If Colab resets, run the notebook again: your videos are brought back from Drive automatically.
"""), SETUP, code('''
from studio import app, store, models as M
print('GPU:', torch.cuda.get_device_name(0))
LOCAL = '/content/studio_local'
os.makedirs(LOCAL, exist_ok=True)
# Storage session (v3-19): NOTHING is restored here any more. app.launch lists every Drive video from its manifest.json (On Drive only), copies back only the LAST-OPENED video,
# and restores the others when you open them (progress dialog, every file checked). hub = one durable sync queue per video (pending list survives a restart).
models = M.Models(); t0 = time.time(); models.load(); print(f'models ready in {time.time()-t0:.0f}s')
from studio import storage
storage.mark_drive(ROOT, mount_point='/content/drive')     # proves Drive is really mounted (a marker file in the Drive folder); archive and sync refuse without it
hub = storage.SyncHub(LOCAL, ROOT)
sync_factory = hub.queue_for
'''), code('''
# LAUNCH + KEEP RUNNING. This cell does not finish while the app is open: Stop = safe close (copies everything to Drive, then flushes the Drive mount).
import secrets, logging, logging.handlers, shutil
PASSWORD = secrets.token_urlsafe(9)          # new every run; shown only here, never saved
LOG = f'{LOCAL}/studio.log'                  # server errors go to this file AND to this cell (C7); a copy lands on Drive at close
_h = logging.handlers.RotatingFileHandler(LOG, maxBytes=2_000_000, backupCount=2); _h.setFormatter(logging.Formatter('%(asctime)s %(name)s %(levelname)s %(message)s'))
for _n in ('studio', 'uvicorn', 'uvicorn.error', 'gradio', 'fastapi'): logging.getLogger(_n).addHandler(_h); logging.getLogger(_n).setLevel(logging.INFO)
logging.getLogger('studio').addHandler(logging.StreamHandler())
# The Wikimedia contact (settings.json on Drive) is read by the app and never printed; this only says whether the file is there.
print('settings.json on Drive:', 'found' if os.path.exists(f'{ROOT}/settings.json') else 'NOT found (image search from Wikimedia will say so)')
S, demo = app.launch(LOCAL, models.engine_factory(ROOT, sync_factory), models=models, shared=ROOT, hub=hub, drive_root=ROOT,
                     server_port=7860, share=True, login=('studio', PASSWORD), prevent_thread_lock=True, quiet=False, show_error=True)
URL = getattr(demo, 'share_url', None)
print('Open this link in a NEW browser tab:', URL or '(no share link was created: copy everything this cell printed and tell Claude)')
print('Username: studio    Password:', PASSWORD)
print('The login page appears first. After signing in, open your video from the list.')
print('Leave this cell running. Press Stop on this cell to close safely.')
print('First time only: open the app, Settings > Connection, and paste the link of THIS notebook (the address of this Colab tab) in "My notebook link". After a restart, Open Colab then opens it.')
# freeze list of THIS working install, saved next to the zip; never replaces constraints.txt (UNVERIFIED until a real run; rename it yourself after a good run)
try:
    _f = subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True).stdout
    if _f.strip(): open(f'{ROOT}/constraints.candidate.txt', 'w').write(_f); print('saved pip freeze to VoxCPM_Studio/constraints.candidate.txt')
except Exception as e: print('could not save constraints.candidate.txt:', repr(e)[:150])
from google.colab import drive
try:
    demo.block_thread()
except KeyboardInterrupt:
    print('Stopping...')
finally:
    print('Copying to Drive (up to 5 minutes)...')
    print('all files copied to the Drive folder:', hub.flush(300), '| still waiting:', hub.pending_total())
    try: shutil.copy(LOG, f'{ROOT}/studio.log')
    except Exception as e: print('log not copied:', repr(e)[:120])
    try:
        drive.flush_and_unmount(); print('Drive upload finished. It is safe to close this tab now.')
    except Exception as e:
        print('Drive could NOT be flushed:', repr(e)[:200], '| do not stop the runtime yet; run the last cell and tell Claude.')
'''), code('''
# BACKUP, only if the share link does not work. Stop the launch cell first. This starts a SECOND copy of the app inside this notebook page:
# own port 7861, NO password, no public link. The share copy is closed first (two copies must never write the same folder).
# UNVERIFIED: Colab does not document who can open this in-page address; do not rely on it being private to you.
from google.colab import drive, output
drive.mount('/content/drive')                                      # the launch cell unmounted Drive when you stopped it
storage.mark_drive(ROOT, mount_point='/content/drive')
try: demo.close()
except Exception as e: print('share copy was already closed:', repr(e)[:100])
S, demo = app.launch(LOCAL, models.engine_factory(ROOT, sync_factory), models=models, shared=ROOT, hub=hub, drive_root=ROOT,
                     server_port=7861, share=False, login=None, prevent_thread_lock=True, quiet=True)
output.serve_kernel_port_as_iframe(7861, height='1500')
print('The app is in the box above (no password). A new-tab link for it does not work (404); use the box.')
'''), code('''
# run this before closing the tab if you did not stop the launch cell: finishes copying to Drive
from google.colab import drive
print('all files copied to the Drive folder:', hub.flush(300), '| still waiting:', hub.pending_total())
if os.path.ismount('/content/drive'):
    try: drive.flush_and_unmount(); print('Drive upload finished. It is safe to close this tab now.')
    except Exception as e: print('Drive could NOT be flushed:', repr(e)[:200], '| do not stop the runtime yet; tell Claude.')
else:
    print('Drive was already closed by the launch cell. Nothing more to do.')
'''), md("""
## Optional checks (run by hand, only after cell 2; never part of a normal start)
Press Stop on the launch cell first (cells run one after another), or use these before it. Each prints one line to copy to Claude.
"""), code('''
# SMOKE TEST (optional, about 3-6 minutes): GPU, the 3 models with real load seconds, one 2-paragraph video through the real engine, a Drive write/read/checksum.
# Prints ONE line `SMOKE {...}` and writes VoxCPM_Studio/smoke_<date>.json. UNVERIFIED until it has run once on a real Colab.
exec(open('/content/core/colab_smoke.py').read())
'''), code('''
# DIAGNOSTICS (optional): a read-only status report of the running app (needs the launch cell's S, so run it in the same session). Saved to VoxCPM_Studio/diag.json.
from studio import shell_api
_d = shell_api.act(S, LOCAL, {'op': 'diag_dump', 'pip': True})
open(f'{ROOT}/diag.json', 'w').write(json.dumps(_d['diag'], indent=1, default=str))
print('DIAG saved to VoxCPM_Studio/diag.json;', 'models:', [(m['kind'], m['loaded']) for m in (_d['diag']['models'] or [])], '| log lines:', len(_d['diag']['log']['lines']))
''')]

TEST = [md("""
# App test on real Colab: measurements and one end-to-end run

Runtime > Run all, with a GPU. About 10 minutes. It needs the voice `narrator_v2` from the integration test (skips the voice part if missing).
It measures things I cannot measure in my sandbox: how fast **this** Colab machine renders video, whether Inter is installed, which museum/Wikimedia/Met
addresses answer from Colab, and whether the new app code works with the real models.
Output to copy back to Claude: the **RESULTS** block at the end. Also look at the files in `My Drive/VoxCPM_Studio/app_test/`:
`demo_final.mp4` (do the pictures match what is said? is the number of pictures per 10 seconds about right? do the captions use a clean font now?) and `style_preview.png`.
"""), SETUP, code('''
import subprocess, shutil, requests, numpy as np
RESULTS = {}
def record(name, ok, **info):
    RESULTS[name] = dict(ok=bool(ok), **info); print(('PASS ' if ok else 'FAIL ') + name, info)
def sh(cmd): return subprocess.run(cmd, shell=True, capture_output=True, text=True)
'''), code('''
# T1: machine and ffmpeg
try:
    ff = sh('ffmpeg -version | head -1').stdout.strip(); ass = 'Render ASS' in sh('ffmpeg -hide_banner -filters').stdout
    inter = sh('fc-list | grep -ci "inter"').stdout.strip(); fonts = sh('fc-list : family | sort -u | head -40').stdout.split('\\n')
    record('T1_machine', ass, ffmpeg=ff, libass=ass, cpus=os.cpu_count(), inter_font_matches=inter, sample_fonts=fonts[:12])
except Exception as e: record('T1_machine', False, error=repr(e))
'''), code('''
# T2: which sources answer from Colab, using the app's own search code
try:
    from studio import assets
    res = {}
    for name, fn in (('cleveland', assets.search_cleveland), ('aic', assets.search_aic), ('wellcome', assets.search_wellcome), ('wikimedia', assets.search_commons)):
        try:
            t0 = time.time(); r = fn('Pont du Gard', 8); res[name] = f'{len(r)} usable results in {time.time()-t0:.1f}s' + (f"; first: {r[0]['title'][:40]} [{r[0]['licence']}]" if r else '')
        except Exception as e: res[name] = 'ERR ' + (str(e)[:120])
    record('T2_sources_from_colab', not any(res[k].startswith('ERR') for k in ('wellcome', 'cleveland')), **res)
except Exception as e: record('T2_sources_from_colab', False, error=repr(e))
'''), code('''
# T3: render speed on THIS machine (60 s of video, 6 scenes, captions)
try:
    from studio import assets, render, ass as assmod, spec
    from studio.timeline import Seg
    from studio.subtitles import Word
    work = '/content/bench'; shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    plan_assets = [sc['asset'] for sc in json.load(open('/content/core/demo/demo_scene_plan.json'))['data']['scenes'] if sc.get('asset')]; paths = [assets.fetch(a, work + '/img') for a in plan_assets[:6]]; st = 'demo plan images'
    assert len(paths) >= 3, ('too few images', st)
    sh(f'ffmpeg -y -loglevel error -f lavfi -i sine=f=200:d=60 {work}/a.wav')
    n = 6; segs = [Seg(i * 10, (i + 1) * 10, 1, i + 1, {'x': 1}, ['push', 'pull', 'pan'][i % 3]) for i in range(n)]
    imgs = {i + 1: paths[i % len(paths)] for i in range(n)}
    words = [Word(w, 0.3 + i * 0.33, 0.3 + i * 0.33 + 0.28) for i, w in enumerate(('Engineers had two choices go around the valley or build across it ' * 20).split())]
    out = {}
    for name, cfg in (('480p_veryfast', dict(resolution='480p', x264_preset='veryfast', crf=28)), ('720p_veryfast', dict(resolution='720p', x264_preset='veryfast')), ('1080p_medium', dict(resolution='1080p', x264_preset='medium'))):
        rs = spec.validate('render', cfg); W, H = render.SIZES[rs.resolution]
        open(f'{work}/c.ass', 'w').write(assmod.build_ass(words, spec.validate('subtitle_style', {}), W, H))
        t0 = time.time(); render.render(segs, f'{work}/a.wav', f'{work}/c.ass', f'{work}/{name}.mp4', rs, imgs); out[name] = round(time.time() - t0, 1)
    record('T3_render_speed_60s_video', True, seconds_to_render_60s_of_video=out, cpus=os.cpu_count())
except Exception as e: record('T3_render_speed_60s_video', False, error=repr(e)); traceback.print_exc()
'''), code('''
# T4: the real-voice DEMO: 6 short paragraphs about Roman aqueducts, with the images I chose, 2-3 shots per 10 s
try:
    from studio import voices, store, models as M, session as SS
    models = M.Models(); t0 = time.time(); models.load(); load_s = round(time.time() - t0, 1)
    vlist = [v['id'] for v in voices.list_voices(ROOT) if not v['needs_transcript']]
    assert vlist, 'no voice with a confirmed transcript on Drive (run the integration notebook first)'
    script = json.load(open('/content/core/demo/demo_script.json'))['data']; plan_text = open('/content/core/demo/demo_scene_plan.json').read()
    LOCAL = '/content/apptest_local'; shutil.rmtree(LOCAL, ignore_errors=True); os.makedirs(LOCAL)
    S = SS.Session(LOCAL, models.engine_factory(ROOT), shared=ROOT)
    S.new_video('History', 95, 'Aqueduct demo', script['paragraphs'], vlist[0], settings={'steps': 10, 'cfg': 2.0, 'pause': 0.6, 'sub_format': 'srt'},
                voice_sig=voices.signature(voices.load_voice(ROOT, vlist[0])))
    t0 = time.time(); S.engine.start(); S.engine.join(900); gen_s = round(time.time() - t0, 1)
    snap = S.engine.snapshot(); assert snap['state'] == 'done', snap['error']
    S.apply_paste(plan_text)
    S.apply_paste(json.dumps({'section': 'render', 'data': {'resolution': '720p', 'x264_preset': 'veryfast'}}))
    segs, warns = S.timeline(); audio_s = round(sum(p['duration'] for p in snap['paragraphs']), 1)
    r = S.render('final', blocking=True)
    os.makedirs(f'{ROOT}/app_test', exist_ok=True); shutil.copy(r['out'], f'{ROOT}/app_test/demo_final.mp4'); shutil.copy(S.style_preview(), f'{ROOT}/app_test/style_preview.png')
    record('T4_demo_with_real_voice', r['state'] == 'done', model_load_s=load_s, generation_s=gen_s, audio_s=audio_s, shots=len(segs), shots_per_10s=round(len(segs) / max(audio_s, 1) * 10, 1),
           render_state=r['state'], render_s=r['seconds'], warnings=warns, error=r['error'])
except Exception as e: record('T4_demo_with_real_voice', False, error=repr(e)); traceback.print_exc()
print('\\n===== RESULTS (copy this to Claude) =====')
for k, v in RESULTS.items(): print(k, v)
print('\\nNow open My Drive/VoxCPM_Studio/app_test/ : watch demo_final.mp4 and look at style_preview.png.')
''')]

def write(name, cells, gpu=True):
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}
    json.dump(nb, open(name, "w"), indent=1)
    for c in cells:
        if c["cell_type"] == "code": ast.parse("".join(l for l in c["source"] if not l.startswith("!")))
    print(name, "written; all code cells parse")
if __name__ == "__main__":
    write("colab_app.ipynb", APP); write("colab_app_test.ipynb", TEST)
