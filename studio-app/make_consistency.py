"""Generates colab_consistency.ipynb: why does each paragraph sound different, and which setting fixes it?"""
import json, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import make_acceptance as m
md, code = m.md, m.code
C = [md("""
# Voice consistency experiment

**Problem:** separate paragraphs came out with different speed/style (measured 12.2 to 18.1 characters/second on similar text).
This notebook generates the SAME 4 paragraphs five ways and measures pace and pitch, then you listen.

Steps: upload the new `voice-studio-core.zip` to `My Drive/VoxCPM_Studio/` (replace), Runtime > Run all (T4 GPU, not TPU).
Takes roughly 10 to 15 minutes. At the end, copy the RESULTS block back to Claude **and tell which condition (1 to 5) sounded most consistent**.

Conditions: **1** reference only, different seed per paragraph (what the app did so far) | **2** reference only, same seed |
**3** prompt-continuation (clip + its exact transcript), different seeds | **4** same as 3 with cfg 1.6 | **5** same as 3 but paragraphs merged into longer chunks.
"""), m.C[1], m.C[2]]
C.append(code('''
# Transcript of your reference clip (Whisper). The model needs the EXACT words spoken in the clip for prompt-continuation.
from transformers import pipeline
asr = pipeline('automatic-speech-recognition', model='openai/whisper-small.en', device=0, dtype=torch.float16)
heard = adapters.make_whisper_checker(asr)(REF).strip()
print('Whisper heard in your reference clip:\\n\\n  ' + heard)
print('\\nIf this is NOT exactly what you say in the clip, fix it here (edit the string) and re-run this cell + the ones below:')
PROMPT_TEXT = heard
'''))
C.append(code('''
from studio import voicecheck
import numpy as np
from IPython.display import Audio, display
xr, srr = audio.read_wav(REF)
REFSTAT = voicecheck.voice_stats(xr, srr, chars=len(PROMPT_TEXT))
print('Reference clip stats:', REFSTAT)
PARAS = [
 "In the second century before the common era, the Han court sent an envoy named Zhang Qian into the unknown west. He expected to find allies against the nomads who raided the northern border.",
 "Instead he was captured, held for ten years, and married into the very people who held him. Yet he never gave up his orders, and in the end he escaped and pressed on across the mountains.",
 "What he brought home was worth more than any alliance. He had seen tall horses in Ferghana, grapes, alfalfa, and cities that traded in goods no one at court had ever heard of.",
 "Within a generation, caravans were following his route. That road, later called the Silk Road, would carry silk, ideas, and disease between empires for fifteen hundred years.",
]
def run(label, tts_fn, texts, seeds, cfg):
    outs, rows = [], []
    for t, s in zip(texts, seeds):
        t0 = time.time(); x, sr = tts_fn(t, 10, cfg, s, lambda n: None, lambda: False)
        st = voicecheck.voice_stats(x, sr, chars=len(t)); st['wall'] = round(time.time() - t0, 1)
        outs.append((x, sr)); rows.append(st)
    cps = [r['cps'] for r in rows]; f0 = [r['f0_med'] for r in rows if r['f0_med']]
    summary = dict(cps=[round(c, 1) for c in cps], cps_spread_pct=round(100 * (max(cps) - min(cps)) / np.mean(cps), 1),
                   f0=[round(f) for f in f0], f0_spread_pct=round(100 * (max(f0) - min(f0)) / np.mean(f0), 1) if f0 else None,
                   flags=[[k for k, _ in voicecheck.compare(r, REFSTAT)] for r in rows])
    gap = np.zeros(int(0.5 * outs[0][1]), dtype=np.float32)
    whole = np.concatenate([np.concatenate([x, gap]) for x, _ in outs]); audio.write_wav(f'/content/cond_{label}.wav', whole, outs[0][1])
    print(f'--- condition {label}:', summary); display(Audio(f'/content/cond_{label}.wav'))
    return summary
tts_ref = adapters.make_voxcpm_tts(model, REF)
tts_cont = adapters.make_voxcpm_tts(model, REF, prompt_text=PROMPT_TEXT)
'''))
C.append(code('''
try:
    record('cond1_ref_only_varying_seeds', True, **run('1', tts_ref, PARAS, [1000, 1001, 1002, 1003], 2.0))
    record('cond2_ref_only_same_seed', True, **run('2', tts_ref, PARAS, [7, 7, 7, 7], 2.0))
except Exception as e:
    record('cond1_2', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
try:
    record('cond3_prompt_continuation', True, **run('3', tts_cont, PARAS, [1000, 1001, 1002, 1003], 2.0))
    record('cond4_prompt_continuation_cfg1.6', True, **run('4', tts_cont, PARAS, [1000, 1001, 1002, 1003], 1.6))
except Exception as e:
    record('cond3_4', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
try:
    merged = [PARAS[0] + ' ' + PARAS[1], PARAS[2] + ' ' + PARAS[3]]
    record('cond5_prompt_continuation_merged', True, **run('5', tts_cont, merged, [1000, 1001], 2.0))
except Exception as e:
    record('cond5', False, error=repr(e)); traceback.print_exc()
print('\\n===== RESULTS (copy this to Claude) =====\\nReference:', REFSTAT, '\\nPROMPT_TEXT:', PROMPT_TEXT)
for k, v in RESULTS.items(): print(k, v)
print('\\nNow listen to the 5 players above (each is all 4 paragraphs in a row). Tell Claude which condition sounded most like ONE voice at ONE pace.')
'''))
nb = {"cells": C, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open("colab_consistency.ipynb", "w"), indent=1)
import ast
for c in C:
    if c["cell_type"] == "code": ast.parse("".join(l for l in c["source"] if not l.startswith("!")))
print("consistency notebook written; all code cells parse")
