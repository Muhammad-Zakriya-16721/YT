"""Generates colab_spike.ipynb: the UI plumbing gate. A tiny (undesigned) Gradio page on the real Colab proxy, wired to the real Engine."""
import json, ast, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import make_acceptance as m
md, code = m.md, m.code
C = [md("""
# UI plumbing test on real Colab (before any real UI is built)

Opens a plain test page inside this notebook (through Colab's own private iframe, no public link) that talks to the real studio engine and the real voice model.
What it proves: one-object calls work, the page keeps polling while the GPU generates, switches and text edits take effect while a job runs, **stop now** works,
and re-opening the page mid-job keeps showing progress. Needs the finished `integration_test` setup from before (voice `narrator_v2` saved on Drive).
Steps: upload the newest `voice-studio-core.zip` to `My Drive/VoxCPM_Studio/`, Runtime > Run all (GPU). About 8 minutes. Then do the checklist printed under the page and copy the RESULTS block to Claude.
"""), m.C[1]]
C.append(code('''
import torch, numpy as np
from studio import adapters, audio, voices, store, jobs, spike
from voxcpm import VoxCPM
print('GPU:', torch.cuda.get_device_name(0))
voice = voices.load_voice(ROOT, 'narrator_v2'); assert not voice['needs_transcript'], 'run the integration notebook first (it saves and confirms voice narrator_v2)'
t0 = time.time(); model = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False); print(f'model loaded in {time.time()-t0:.0f}s')
tts = voices.make_tts(model, voice); adapters.warm_up(tts)
'''))
C.append(code('''
# a 4-paragraph test project (real voice, real generation: roughly 3 minutes of GPU work), no Whisper/alignment so it stays simple
PARAS = ["In 331 BCE, Alexander III of Macedon faced the army of Darius III at Gaugamela, on a plain in what is now northern Iraq. Ancient writers say the Persian army was far larger.",
         "Around 138 BCE, the Han emperor Wu sent an envoy named Zhang Qian into the unknown west. He was captured, held for about ten years, and did not return until 126 BCE.",
         "Rome was founded, by its own tradition, in 753 BCE. By 27 BCE it had an emperor, Augustus, and by the second century CE it ruled from Britain to Syria.",
         "Constantinople fell on 29 May 1453, after a siege of about fifty-three days. A 21-year-old sultan, Mehmed II, had decided to do what no one else had managed."]
LOCAL = '/content/spike_local'
import shutil; shutil.rmtree(LOCAL, ignore_errors=True)
proj = store.new_project('History', 97, 'UI spike', PARAS, voice['id'], settings={'steps': 10, 'cfg': 2.0, 'pause': 0.6, 'export': False}, voice_sig=voices.signature(voice))
eng = jobs.Engine(proj, LOCAL, tts, None, None)
import gradio as gr
demo = spike.build(eng)
demo.launch(server_port=7860, share=False, prevent_thread_lock=True, quiet=True)
from google.colab import output
output.serve_kernel_port_as_iframe(7860, height='520')
print("""
CHECKLIST (click in the page above, watch the 'state' line):
 1. 'ping' -> shows {"pong": 1}.   2. 'add(object)' -> {"sum": 5}.   3. 'toggle(object)' -> {"ok": true}   (if any shows ERROR, tell Claude the text)
 4. 'start' -> state becomes running and 'overall' climbs while the GPU works. 'polls' must keep rising about once per second the whole time.
 5. While it runs, click 'edit text of paragraph 2 while running' -> {"ok": true}
 6. While it runs, RE-RUN THE CELL ABOVE'S LAST LINE (output.serve_kernel_port_as_iframe(7860, height='520')) in a NEW cell = re-opening the page. Overall must continue, not restart.
 7. Run 'start' again, then click 'stop now' after ~10 s -> state becomes idle within a few seconds.
 8. Finally let one run finish: state 'done'.
Write down: the largest 'max gap between polls' number you saw (should stay near 1000 ms; thousands of ms = the page froze while the GPU worked).
""")
'''))
C.append(code('''
# AFTER the checklist: print what the engine saw (copy this block to Claude)
s = eng.snapshot()
print('state:', s['state'], '| error:', s['error'], '| paragraphs:', [(p['audio'], p['check']) for p in s['paragraphs']])
print('paragraph 2 text now:', eng.p['paragraphs'][1]['text'][:70])
for m_ in s['log'][-12:]: print(m_['t'], m_['msg'])
'''))
nb = {"cells": C, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open("colab_spike.ipynb", "w"), indent=1)
for c in C:
    if c["cell_type"] == "code": ast.parse("".join(l for l in c["source"] if not l.startswith("!")))
print("spike notebook written; all code cells parse")
