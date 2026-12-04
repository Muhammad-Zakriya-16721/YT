"""Generates colab_app.ipynb (launch the real app on Colab) and colab_app_test.ipynb (the measurements and end-to-end check that cannot run in the CPU sandbox)."""
import json, ast, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import make_acceptance as m
md, code = m.md, m.code

SETUP = code('''
!pip install -q voxcpm soundfile gradio==6.32.0 "fastapi<0.140" pydantic psutil
import os, sys, zipfile, time, json, traceback
from google.colab import drive
drive.mount('/content/drive')
ROOT = '/content/drive/MyDrive/VoxCPM_Studio'
ZIP = f'{ROOT}/voice-studio-core.zip'
assert os.path.exists(ZIP), f'Upload voice-studio-core.zip to {ROOT} first'
os.makedirs('/content/core', exist_ok=True)
zipfile.ZipFile(ZIP).extractall('/content/core')
sys.path.insert(0, '/content/core')
print('ready; studio files:', len(os.listdir('/content/core/studio')))
import torch
assert torch.cuda.is_available(), 'NO GPU on this runtime. Runtime > Change runtime type > pick a T4 or L4 GPU, Save, then Runtime > Run all again.'
print('GPU:', torch.cuda.get_device_name(0))
''')

APP = [md("""
# Voice Studio (the app)

Runtime > Run all, with a **GPU** (L4 if you can; T4 works). Cell 2 loads the voice model (about 2 minutes), cell 3 opens the app below.
Everything you create is saved on this runtime's disk and copied to `My Drive/VoxCPM_Studio/channels/...` in the background;
voices and saved styles live directly in `VoxCPM_Studio/voices` and `VoxCPM_Studio/presets`.
**Before you close the tab or stop the runtime, run the last cell** (it finishes the Drive copy).
If Colab resets, run the notebook again: your videos are brought back from Drive automatically.
"""), SETUP, code('''
import torch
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
S, demo = app.launch(LOCAL, models.engine_factory(ROOT, sync_factory), models=models, shared=ROOT, hub=hub, drive_root=ROOT,
                     server_port=7860, share=False, prevent_thread_lock=True, quiet=True)
from google.colab import output
from IPython.display import display, HTML
output.serve_kernel_port_as_iframe(7860, height='1500')      # taller than before; the app also fits a full browser tab (link below)
try:
    URL = output.eval_js("google.colab.kernel.proxyPort(7860)")
    display(HTML('<p><b>Bigger window:</b> <a href="' + URL + '" target="_blank">open the app in its own browser tab</a></p>'))
    print('Full-tab link:', URL)
    print('If that link shows "404 Not Found" in a new tab, tell Claude (this Colab then only serves the app inside this notebook page). Use the optional SHARE cell below instead.')
except Exception as e:
    print('Could not build the full-tab link:', repr(e)[:200], '- tell Claude. The app above still works.')
'''), code('''
# OPTIONAL: a public full-tab link (gradio share=True), protected by a random password. Set SHARE = True and run this cell. Default: off.
# Anyone who has BOTH the link and the password can use the app and download files of the project folder. The password is only printed here, never saved.
SHARE = False
if SHARE:
    import secrets
    PASSWORD = secrets.token_urlsafe(9)
    demo.close()
    S, demo = app.launch(LOCAL, models.engine_factory(ROOT, sync_factory), models=models, shared=ROOT, hub=hub, drive_root=ROOT,
                         server_port=7860, share=True, auth=('studio', PASSWORD), prevent_thread_lock=True, quiet=True)
    print('Open this link in a new tab:', getattr(demo, 'share_url', None) or '(no share link was created: tell Claude what this cell printed above)')
    print('Username: studio    Password:', PASSWORD)
    print('Open your video again from the list at the top of the page (this is a new session of the app).')
'''), code('''
# run this before closing the tab: finishes copying to Drive
print('all copied:', hub.flush(300), '| not on Drive yet:', hub.pending_total())
print('Drive copy finished')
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
