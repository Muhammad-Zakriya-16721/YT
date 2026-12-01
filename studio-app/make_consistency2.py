"""Generates colab_consistency2.ipynb: chunk-size sweep, chaining vs fixed prompt, speed, word accuracy, cancel safety (all with prompt-continuation)."""
import json, ast, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import make_acceptance as m
md, code = m.md, m.code
C = [md("""
# Voice consistency experiment 2 (prompt-continuation settings)

Round 1 showed prompt-continuation (clip + exact transcript) fixes the voice drift. This round answers what is still open, on your T4:
**X1** how long may a chunk be (about 200 / 380 / 560 characters) before pace, pitch or word accuracy get worse, and how slow is each call;
**X2** whether chaining (previous chunk as the next prompt) helps or drifts; **X4** whether writing the clip transcript in spoken form ("fourteen fifty-three" instead of "1453") sounds better; **X3** whether cancelling mid-chunk leaves the model healthy.
Upload the new `voice-studio-core.zip` (replace), Runtime > Run all (T4 GPU). About 15-20 minutes.
At the end copy the RESULTS block to Claude and say which of the audio players sound best / worst.
"""), m.C[1], m.C[2]]
C.append(code('''
from transformers import pipeline
from studio import voicecheck, check, splitter
from IPython.display import Audio, display
asr = pipeline('automatic-speech-recognition', model='openai/whisper-small.en', device=0, dtype=torch.float16)
whisper = adapters.make_whisper_checker(asr)
PROMPT_TEXT = whisper(REF).strip()          # edit this string if it is not EXACTLY what you say in the clip
print('Transcript of your reference clip:\\n ', PROMPT_TEXT)
xr, srr = audio.read_wav(REF); REFSTAT = voicecheck.voice_stats(xr, srr, chars=len(' '.join(p.tts_text for p in textprep.prepare_paragraph(PROMPT_TEXT))))
print('Reference stats (pace uses SPOKEN characters):', REFSTAT)
TEXT = (
 "In the second century before the common era, the Han court sent an envoy named Zhang Qian into the unknown west. He expected to find allies against the nomads who raided the northern border. "
 "Instead he was captured, held for ten years, and married into the very people who held him. Yet he never gave up his orders, and in the end he escaped and pressed on across the mountains. "
 "What he brought home was worth more than any alliance. He had seen tall horses in Ferghana, grapes, alfalfa, and cities that traded in goods no one at court had ever heard of. "
 "Within a generation, caravans were following his route. That road, later called the Silk Road, would carry silk, ideas, and disease between empires for fifteen hundred years. "
 "The emperor Wu saw the value at once. He sent armies to guard the passes and officials to tax the traffic, and the western regions slowly became part of the empire's economy. "
 "But the road was never one road. It was a web of tracks, wells, and markets, and no single power ever controlled all of it for long.")
tts_cont = adapters.make_voxcpm_tts(model, REF, prompt_text=PROMPT_TEXT)
def spoken(t): return ' '.join(p.tts_text for p in textprep.prepare_paragraph(t))
def stats_for(chunks, outs, walls):
    rows = []
    for t, (x, sr), w in zip(chunks, outs, walls):
        st = voicecheck.voice_stats(x, sr, chars=len(spoken(t)))
        p = f'/content/_chk.wav'; audio.write_wav(p, x, sr)
        res = check.compare([w_ for pt in textprep.prepare_paragraph(t) for w_ in pt.align_words], whisper(p))
        st['hard_diffs'] = len(res['hard']); st['rtf'] = round(w / max(0.1, st['dur']), 2); rows.append(st)
    cps = [r['cps'] for r in rows]; f0 = [r['f0_med'] for r in rows if r['f0_med']]
    return dict(n_chunks=len(rows), cps=[round(c, 1) for c in cps], cps_spread_pct=round(100 * (max(cps) - min(cps)) / np.mean(cps), 1),
                f0_spread_pct=round(100 * (max(f0) - min(f0)) / np.mean(f0), 1) if f0 else None, hard_word_diffs=sum(r['hard_diffs'] for r in rows),
                gen_s_per_audio_s=round(float(np.mean([r['rtf'] for r in rows])), 2), flags=[[k for k, _ in voicecheck.compare(r, REFSTAT)] for r in rows])
def play(label, outs):
    gap = np.zeros(int(0.15 * outs[0][1]), dtype=np.float32)
    audio.write_wav(f'/content/{label}.wav', np.concatenate([np.concatenate([x, gap]) for x, _ in outs]), outs[0][1])
    print('  audio:', label); display(Audio(f'/content/{label}.wav'))
'''))
C.append(code('''
# X1: chunk-size sweep, SAME text and SAME seeds policy (1000+k), prompt-continuation cfg 2.0
for cap in (200, 380, 560):
    try:
        chunks = [c for c, _ in splitter.gen_parts(TEXT, cap)]
        outs, walls = [], []
        for k, c in enumerate(chunks):
            t0 = time.time(); outs.append(tts_cont(c, 10, 2.0, 1000 + k, lambda n: None, lambda: False)); walls.append(time.time() - t0)
        r = stats_for(chunks, outs, walls); record(f'X1_cap{cap}', True, chars=[len(c) for c in chunks], **r); play(f'X1_cap{cap}', outs)
    except Exception as e:
        record(f'X1_cap{cap}', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
# X2: chaining. Chunk k is generated with chunk k-1 (its audio + its text) as the prompt; chunk 0 uses your clip. Same 380-char chunks as X1.
try:
    chunks = [c for c, _ in splitter.gen_parts(TEXT, 380)]
    outs, walls, prev = [], [], None
    for k, c in enumerate(chunks):
        pw, pt = (REF, spoken(PROMPT_TEXT)) if prev is None else prev
        adapters._seed_all(1000 + k); t0 = time.time()
        w = model.generate(text=c, prompt_wav_path=pw, prompt_text=pt, reference_wav_path=REF, cfg_value=2.0, inference_timesteps=10, normalize=False)
        x = np.squeeze(np.asarray(w, dtype=np.float32)); sr = model.tts_model.sample_rate
        walls.append(time.time() - t0); outs.append((x, sr))
        p = f'/content/_prev{k}.wav'; audio.write_wav(p, x, sr); prev = (p, spoken(c))
    r = stats_for(chunks, outs, walls); record('X2_chained_cap380', True, **r); play('X2_chained_cap380', outs)
except Exception as e:
    record('X2_chained_cap380', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
# X4: prompt text as Whisper wrote it ("1453", "21-year-old") versus spoken form ("fourteen fifty-three"). Same 380-char chunks, same seeds.
try:
    chunks = [c for c, _ in splitter.gen_parts(TEXT, 380)]
    for label, ptxt in (('raw_digits', PROMPT_TEXT), ('spoken_form', spoken(PROMPT_TEXT))):
        outs, walls = [], []
        for k, c in enumerate(chunks):
            adapters._seed_all(1000 + k); t0 = time.time()
            w = model.generate(text=c, prompt_wav_path=REF, prompt_text=ptxt, reference_wav_path=REF, cfg_value=2.0, inference_timesteps=10, normalize=False)
            outs.append((np.squeeze(np.asarray(w, dtype=np.float32)), model.tts_model.sample_rate)); walls.append(time.time() - t0)
        r = stats_for(chunks, outs, walls); record('X4_prompt_' + label, True, prompt_text=ptxt[-60:], **r); play('X4_prompt_' + label, outs)
except Exception as e:
    record('X4_prompt_text', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
# X3: cancel mid-chunk with prompt-continuation, then generate again. Does it stop quickly, and does GPU memory return?
try:
    import threading
    torch.cuda.synchronize(); before = torch.cuda.memory_allocated() / 1e9
    flag = {'stop': False}; threading.Timer(2.0, lambda: flag.update(stop=True)).start(); t0 = time.time(); aborted = False
    try: tts_cont(TEXT[:380], 10, 2.0, 5, lambda n: None, lambda: flag['stop'])
    except Cancelled: aborted = True
    stop_delay = time.time() - t0 - 2.0; torch.cuda.synchronize(); after = torch.cuda.memory_allocated() / 1e9
    y, sr = tts_cont('Rome fell in four hundred seventy six C E.', 10, 2.0, 6, lambda n: None, lambda: False)
    record('X3_cancel_then_reuse', aborted and len(y) / sr > 1.0, aborted=aborted, seconds_to_stop_after_click=round(stop_delay, 2),
           gb_before=round(before, 2), gb_after=round(after, 2), next_audio_s=round(len(y) / sr, 2))
except Exception as e:
    record('X3_cancel_then_reuse', False, error=repr(e)); traceback.print_exc()
print('\\n===== RESULTS (copy this to Claude) =====\\nPROMPT_TEXT:', PROMPT_TEXT, '\\nReference:', REFSTAT)
for k, v in RESULTS.items(): print(k, v)
print('\\nListen to the 6 players above: X1_cap200, X1_cap380, X1_cap560 (same 6 paragraphs), X2_chained, X4_prompt_raw_digits, X4_prompt_spoken_form (3 chunks each). Tell Claude which sounds best, and whether any has skipped words, robotic parts, or a pace change.')
'''))
nb = {"cells": C, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open("colab_consistency2.ipynb", "w"), indent=1)
for c in C:
    if c["cell_type"] == "code": ast.parse("".join(l for l in c["source"] if not l.startswith("!")))
print("notebook 2 written; all code cells parse")
