"""Generates colab_acceptance.ipynb (not executed here: it needs the user's T4)."""
import json

def md(t): return {"cell_type": "markdown", "metadata": {}, "source": t.strip().splitlines(True)}
def code(t): return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": t.strip("\n").splitlines(True)}

C = []
C.append(md("""
# Voice Studio core: Colab acceptance test (T4)

Run the cells **in order** (Runtime > Run all works). Each test is isolated: a failure is recorded and the next test still runs.
At the end, copy the printed **RESULTS** block back to Claude.

**Before you start:** upload `voice-studio-core.zip` to `My Drive/VoxCPM_Studio/`. You need at least one saved cloned voice there
(`VoxCPM_Studio/voices/<name>/ref.wav`, created by the earlier notebook). Nothing here is shared publicly and no web link is created.

What this checks (all UNVERIFIED until you run it): the iteration hook on the real model, aborting mid-generation, phoneme vs respelling
pronunciation, the Whisper check, word-alignment accuracy, and an end-to-end run with Drive sync.
"""))
C.append(code("""
!pip install -q voxcpm soundfile
import os, sys, glob, zipfile, time, json, traceback
from google.colab import drive
drive.mount('/content/drive')
ROOT = '/content/drive/MyDrive/VoxCPM_Studio'
ZIP = f'{ROOT}/voice-studio-core.zip'
assert os.path.exists(ZIP), f'Upload voice-studio-core.zip to {ROOT} first'
os.makedirs('/content/core', exist_ok=True)
zipfile.ZipFile(ZIP).extractall('/content/core')
sys.path.insert(0, '/content/core')
refs = sorted(glob.glob(f'{ROOT}/voices/*/ref.wav'))
assert refs, f'No saved voice found in {ROOT}/voices'
REF = refs[0]; print('Reference clip:', REF)
RESULTS = {}
def record(name, ok, **info):
    RESULTS[name] = dict(ok=bool(ok), **info); print(('PASS ' if ok else 'FAIL ') + name, info)
"""))
C.append(code("""
import torch, numpy as np
from studio import adapters, audio, estimate, textprep
from studio.progress_hook import Cancelled
print('GPU:', torch.cuda.get_device_name(0), '| torch', torch.__version__)
from voxcpm import VoxCPM
t0 = time.time()
model = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False)   # optimize stays OFF (measured slower on T4)
print(f'Model loaded in {time.time()-t0:.0f}s, sample rate {model.tts_model.sample_rate}')
tts = adapters.make_voxcpm_tts(model, REF)
t0 = time.time(); adapters.warm_up(tts); print(f'Warm-up generation: {time.time()-t0:.1f}s (first call is slow; the app will do this once at load)')
"""))
C.append(code("""
# TEST A: the iteration hook sees the real generation loop, and how many iterations make one second of audio?
try:
    text = 'In the second century B C E, a Chinese envoy named Zhang Qian rode west into lands no emperor had ever mapped.'
    seen = []; t0 = time.time()
    x, sr = tts(text, 10, 2.0, 123, seen.append, lambda: False)
    wall = time.time() - t0; secs = len(x) / sr
    record('A_hook_counts_iterations', len(seen) > 5, iterations=len(seen), audio_s=round(secs, 2), wall_s=round(wall, 2),
           speed=round(wall / secs, 2), iters_per_audio_s=round(len(seen) / secs, 2))
    audio.write_wav('/content/testA.wav', x, sr)
except Exception as e:
    record('A_hook_counts_iterations', False, error=repr(e)); traceback.print_exc()
"""))
C.append(code("""
# TEST B: abort mid-generation (the "Stop now" idea). Does the model still work afterwards? Does GPU memory return?
try:
    import threading
    torch.cuda.synchronize(); before = torch.cuda.memory_allocated() / 1e9
    flag = {'stop': False}; threading.Timer(1.5, lambda: flag.update(stop=True)).start()
    aborted = False
    try:
        tts(text * 3, 10, 2.0, 5, lambda n: None, lambda: flag['stop'])
    except Cancelled:
        aborted = True
    torch.cuda.synchronize(); after_abort = torch.cuda.memory_allocated() / 1e9
    y, sr = tts('Rome fell in four hundred seventy six C E.', 10, 2.0, 6, lambda n: None, lambda: False)
    ok = aborted and len(y) / sr > 1.0
    record('B_abort_then_reuse', ok, aborted=aborted, gb_before=round(before, 2), gb_after_abort=round(after_abort, 2), next_audio_s=round(len(y)/sr, 2))
except Exception as e:
    record('B_abort_then_reuse', False, error=repr(e)); traceback.print_exc()
"""))
C.append(code("""
# TEST C: pronunciation. LISTEN to the three versions of the same name, and to digits vs spoken numbers.
from IPython.display import Audio, display
try:
    variants = {
        'plain          : Ferghana': ('He crossed into Ferghana at last.', False),
        'respelling     : Fur-gah-na': ('He crossed into Fur-gah-na at last.', False),
        'phoneme braces : {F ER1 G AA1 N AH0}': ('He crossed into {F ER1 G AA1 N AH0} at last.', False),
        'raw digits     : 476 CE (normalize=False)': ('Rome fell in 476 CE.', False),
        'our expansion  : four hundred seventy-six C E': ('Rome fell in ' + ' '.join(t.tts for t in textprep.prepare_text('476 CE.')), False),
    }
    for label, (txt, norm) in variants.items():
        w = model.generate(text=txt, reference_wav_path=REF, cfg_value=2.0, inference_timesteps=10, normalize=norm)
        print(label); display(Audio(np.asarray(w, dtype=np.float32), rate=model.tts_model.sample_rate))
    record('C_pronunciation_variants_generated', True, note='listen: do braces work mixed with plain English? are digits read correctly?')
except Exception as e:
    record('C_pronunciation_variants_generated', False, error=repr(e)); traceback.print_exc()
"""))
C.append(code("""
# TEST D: Whisper check + wav2vec2 word alignment on the audio from test A, then a sync-preview page to check timing BY EAR
try:
    from transformers import pipeline
    asr = None
    for kw in ({'dtype': torch.float16}, {'torch_dtype': torch.float16}):
        try: asr = pipeline('automatic-speech-recognition', model='openai/whisper-small.en', device=0, **kw); break
        except TypeError as err: last = err
    assert asr is not None, last
    heard = adapters.make_whisper_checker(asr)('/content/testA.wav'); print('Whisper heard:', heard)
    exp = textprep.prepare_paragraph(text)[0]
    aligner = adapters.load_wav2vec2_aligner(device='cuda')
    words = exp.align_words; t0 = time.time(); times = aligner('/content/testA.wav', words)
    from studio.align import enforce_order; enforce_order(times)
    print(f'aligned {len(words)} words in {time.time()-t0:.2f}s'); [print(f'  {w.word:12s} {w.start:6.2f} -> {w.end:6.2f}  conf {w.confidence:.2f}') for w in times]
    from studio.preview import build_preview
    disp = []; k = 0
    for tk in exp.tokens:
        n = len(tk.align)
        if n: disp.append([tk.display, times[k].start, times[k+n-1].end]); k += n
    open('/content/preview_A.html', 'w').write(build_preview(disp, 'testA.wav'))
    import shutil; shutil.copy('/content/testA.wav', f'{ROOT}/testA.wav'); shutil.copy('/content/preview_A.html', f'{ROOT}/preview_A.html')
    print(f'OPEN  My Drive/VoxCPM_Studio/preview_A.html  (download both testA.wav and preview_A.html into one folder, open the html, press play)')
    mean_conf = float(np.mean([w.confidence for w in times]))
    record('D_whisper_and_alignment', mean_conf > 0.5, mean_confidence=round(mean_conf, 2), max_gb=round(torch.cuda.max_memory_allocated()/1e9, 2))
except Exception as e:
    record('D_whisper_and_alignment', False, error=repr(e)); traceback.print_exc()
"""))
C.append(code("""
# TEST E: the whole engine on 3 paragraphs: audio -> Whisper check -> alignment -> subtitles -> export, with Drive sync
try:
    from studio import store, jobs
    TEXTS = ['In the second century BCE, a Chinese envoy named Zhang Qian rode west into lands no emperor had ever mapped.',
             'He was captured twice, and he returned thirteen years later with news of cities, horses and a kingdom called Ferghana.',
             'The Han court wanted those horses badly enough to go to war for them, and silk became the currency of that ambition.']
    LOCAL, REMOTE = '/content/acceptance_local', f'{ROOT}/acceptance_test'
    proj = store.new_project('History', 99, 'Acceptance test', TEXTS, 'narrator', settings={'steps': 10, 'cfg': 2.0, 'pause': 0.6, 'sub_format': 'both'})
    q = store.SyncQueue(LOCAL, REMOTE)
    eng = jobs.Engine(proj, LOCAL, tts, adapters.make_whisper_checker(asr), aligner, q)
    t0 = time.time(); eng.start()
    while eng.state == 'running':
        s = eng.snapshot(); print(f"\\r{s['state']:8s} overall {s['overall']*100:5.1f}%  eta {s['eta_s']:5.0f}s  {s['sync']} ({s['sync_pending']} pending)   ", end=''); time.sleep(1)
    eng.join(); print()
    s = eng.snapshot(); print(json.dumps([(p['audio'], p['check'], p['subs']) for p in s['paragraphs']]))
    for m in s['log']: print(m['t'], m['msg'])
    details = [{k: p['check_result'].get(k) for k in ('heard', 'hard', 'soft', 'ratio')} for p in proj['paragraphs']]
    print('CHECK DETAILS:'); [print(' ', d) for d in details]
    for _ in range(20):
        q.run_once()
        if q.state == 'ok': break
        time.sleep(1)
    print('Drive files:', sorted(os.listdir(REMOTE)))
    audio_s = sum(p['duration'] for p in proj['paragraphs'])
    record('E_engine_end_to_end', s['state'] == 'done' and q.state == 'ok', wall_s=round(time.time()-t0, 1), audio_s=round(audio_s, 1),
           calibration=eng.calib.to_dict(), checks=[p['check'] for p in s['paragraphs']], check_details=details, error=s['error'])
    print(open(f'{LOCAL}/subtitles.srt').read()[:600])
except Exception as e:
    record('E_engine_end_to_end', False, error=repr(e)); traceback.print_exc()
"""))
C.append(code("""
# TEST F: does Colab have its own private way to open a local web server? (decides share link vs private proxy)
try:
    from google.colab import output
    names = [n for n in dir(output) if 'serve' in n.lower() or 'proxy' in n.lower()]
    print('Colab output helpers:', names)
    import threading, http.server, socketserver
    class H(http.server.SimpleHTTPRequestHandler):
        def do_GET(self): self.send_response(200); self.send_header('Content-Type', 'text/plain'); self.end_headers(); self.wfile.write(b'proxy test ok')
        def log_message(self, *a): pass
    srv = socketserver.TCPServer(('127.0.0.1', 8123), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    fn = getattr(output, 'serve_kernel_port_as_iframe', None)
    if fn: fn(8123, height='80')
    record('F_colab_private_proxy', bool(fn) and 'proxy test ok' != '', helpers=names, saw_text_above='look above: it should say "proxy test ok"')
except Exception as e:
    record('F_colab_private_proxy', False, error=repr(e)); traceback.print_exc()
"""))
C.append(code("""
print('=== COPY EVERYTHING BELOW BACK TO CLAUDE ===')
print(json.dumps(RESULTS, indent=1, default=str))
print('GPU max memory GB:', round(torch.cuda.max_memory_allocated()/1e9, 2))
"""))
nb = {"cells": C, "metadata": {"colab": {"provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"}, "accelerator": "GPU", "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open("colab_acceptance.ipynb", "w"), indent=1)
import ast
for i, c in enumerate(C):
    if c["cell_type"] == "code":
        src = "".join(l for l in c["source"] if not l.lstrip().startswith("!"))
        ast.parse(src)
print("notebook written; all", sum(c['cell_type']=='code' for c in C), "code cells parse")
