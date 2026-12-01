"""Generates colab_integration.ipynb: the whole studio core on the real GPU with the decided settings (voice library, prompt-continuation,
380-char chunks, Whisper check, alignment, subtitles, Drive sync in background, Drive restore after a simulated reset, redo of one paragraph)."""
import json, ast, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import make_acceptance as m
md, code = m.md, m.code
C = [md("""
# Integration test: the whole studio core on the real GPU (T4 or L4)

Everything decided so far, together, on a ~4-minute script: voice library with confirmed transcript, prompt-continuation, 380-character chunks,
Whisper check, word alignment, subtitles (shift 0), episode.wav, background Drive sync, **a simulated Colab reset + restore from Drive**, and redo of one paragraph.

Steps: (1) upload the newest `voice-studio-core.zip` to `My Drive/VoxCPM_Studio/` (replace). (2) Runtime > Run all.
(3) **The notebook stops at cell 3** and asks you for two things: a consent note (whose voice the clip is) and a check of the transcript. Fill them in, then Run all again from cell 3.
(4) At the end: copy the RESULTS block to Claude, **listen to `My Drive/VoxCPM_Studio/integration_test/episode.wav`** and open `preview.html` from the same folder.
Takes about 10-15 minutes. Nothing here is shared publicly.
"""), m.C[1]]
C.append(code('''
import torch, numpy as np
from studio import adapters, audio, estimate, textprep, voices, store, jobs, voicecheck
from voxcpm import VoxCPM
print('GPU:', torch.cuda.get_device_name(0), '| torch', torch.__version__)
t0 = time.time(); model = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False); print(f'model loaded in {time.time()-t0:.0f}s')
from transformers import pipeline
asr = None
for kw in ({'dtype': torch.float16}, {'torch_dtype': torch.float16}):
    try: asr = pipeline('automatic-speech-recognition', model='openai/whisper-small.en', device=0, **kw); break
    except TypeError as err: last = err
assert asr is not None, last
whisper = adapters.make_whisper_checker(asr); aligner = adapters.load_wav2vec2_aligner(device='cuda')
print('Whisper + aligner loaded')
'''))
C.append(code('''
# ---- YOU FILL THESE TWO (then run from here to the end) ----
CONSENT = ''            # e.g. 'my own voice' or 'voice of <name>, who agreed in writing'. Cannot be empty.
VOICE_NAME = 'narrator_v2'   # a NEW library entry (your older voice folders are not touched)
voice = voices.save_voice(ROOT, VOICE_NAME, REF, prompt_text='', consent_note=CONSENT or ' ') if CONSENT.strip() else None
assert voice, 'Fill CONSENT above, then run this cell again'
guess = voices.suggest_transcript(voices.load_voice(ROOT, voice['id']), whisper)
print('Whisper heard in your clip (it writes digits where you say words; the studio converts them):\\n\\n  ' + guess)
print('\\nclip check:', voice['clip_issues'])
# Your older voice folder has meta.json with the transcript you saved earlier. Use it as the starting text.
old = {}
try: old = json.load(open(os.path.join(os.path.dirname(REF), 'meta.json'), encoding='utf-8'))
except (OSError, ValueError): pass
saved = (old.get('transcript') or '').strip()
print('\\nTranscript saved in your old voice folder (meta.json):\\n\\n  ' + (saved or '(none found)'))
TRANSCRIPT = saved or guess      # edit this string if it is NOT exactly what is said in the clip (compare it with the Whisper text above)
CONFIRMED = False       # set to True ONLY after you compared TRANSCRIPT with the clip
'''))
C.append(code('''
assert CONFIRMED, 'Compare TRANSCRIPT with the clip, then set CONFIRMED = True and run this cell again'
voice = voices.set_transcript(ROOT, voice['id'], TRANSCRIPT, True)
tts = voices.make_tts(model, voice)
t0 = time.time(); adapters.warm_up(tts); print(f'warm-up {time.time()-t0:.1f}s; voice {voice["id"]}, signature {voices.signature(voice)}, profile {voice["profile"]}')
PARAS = [
 "In 331 BCE, Alexander III of Macedon faced the army of Darius III at Gaugamela, on a plain in what is now northern Iraq. Ancient writers say the Persian army was far larger. Alexander won anyway, and within a few years the Persian empire was gone.",
 "Around 138 BCE, the Han emperor Wu sent an envoy named Zhang Qian into the unknown west. He was captured, held for about ten years, and did not return until 126 BCE. What he brought home changed how the Han court saw the world.",
 "[pause 1.5s] Rome was founded, by its own tradition, in 753 BCE. By 27 BCE it had an emperor, Augustus, and by the second century CE it ruled from Britain to Syria.",
 "The fifth century CE was a hard one. In 476 CE, the last western emperor, Romulus Augustulus, was removed from power. A city more than 1,200 years old was no longer the center of its own empire.",
 ("In the second century before the common era, the Han court sent an envoy named Zhang Qian into the unknown west. He expected to find allies against the nomads who raided the northern border. "
  "Instead he was captured, held for ten years, and married into the very people who held him. Yet he never gave up his orders, and in the end he escaped and pressed on across the mountains. "
  "What he brought home was worth more than any alliance. He had seen tall horses in Ferghana, grapes, alfalfa, and cities that traded in goods no one at court had ever heard of. "
  "Within a generation, caravans were following his route. That road, later called the Silk Road, would carry silk, ideas, and disease between empires for fifteen hundred years. "
  "The emperor saw the value at once. He sent armies to guard the passes and officials to tax the traffic, and the western regions slowly became part of the empire's economy. "
  "But the road was never one road. It was a web of tracks, wells, and markets, and no single power ever controlled all of it for long."),
 "Constantinople fell on 29 May 1453, after a siege of about fifty-three days. A 21-year-old sultan, Mehmed II, had decided to do what no one else had managed.",
 "Ptolemy II ruled Egypt from about 285 BCE, and the Library of Alexandria grew under his rule. The Sanskrit scholar Nāgārjuna lived around the second century CE. And the Persian Royal Road, built c. 500 BCE, ran for about 2,500 kilometers.",
]
print(len(PARAS), 'paragraphs,', sum(len(p) for p in PARAS), 'characters')
'''))
C.append(code('''
# THE RUN: engine with real models, background Drive sync
try:
    LOCAL, REMOTE = '/content/integration_local', f'{ROOT}/integration_test'
    import shutil; shutil.rmtree(LOCAL, ignore_errors=True)
    proj = store.new_project('History', 98, 'Integration test', PARAS, voice['id'], settings={'steps': 10, 'cfg': 2.0, 'pause': 0.6, 'sub_shift': store.DEFAULT_SUB_SHIFT,
                             'max_chunk_chars': store.DEFAULT_MAX_CHUNK_CHARS, 'sub_format': 'both'}, voice_sig=voices.signature(voice))
    sync = store.SyncQueue(LOCAL, REMOTE); sync.start(interval=2.0)
    eng = jobs.Engine(proj, LOCAL, tts, whisper, aligner, sync)
    t0 = time.time(); eng.start()
    while eng.state == 'running':
        s = eng.snapshot(); print(f"\\r{s['state']:8s} overall {s['overall']*100:5.1f}%  eta {s['eta_s']:5.0f}s  sync {s['sync']} ({s['sync_pending']})   ", end=''); time.sleep(1)
    eng.join(); wall = time.time() - t0; print()
    s = eng.snapshot()
    for m_ in s['log']: print(m_['t'], m_['msg'])
    rows = []
    for i, p in enumerate(proj['paragraphs']):
        chars = voices.spoken_chars(p['text']); st = voicecheck.voice_stats(audio.read_wav(f"{LOCAL}/{p['audio_file']}")[0], audio.read_wav(f"{LOCAL}/{p['audio_file']}")[1], chars=chars)
        cr = p.get('check_result') or {}
        rows.append(dict(p=i + 1, dur=round(p['duration'], 1), cps=round(st['cps'], 1) if st['cps'] else None, f0=round(st['f0_med']) if st['f0_med'] else None,
                         flags=[k for k, _ in voicecheck.compare(st, voice['profile'], target_cps=None)], hard=cr.get('hard'), soft=cr.get('soft'), heard=cr.get('heard')))
    for r in rows: print(r)
    ok_all = s['state'] == 'done' and all(p['subs'] == 'done' for p in s['paragraphs'])
    cps = [r['cps'] for r in rows if r['cps']]
    record('I1_engine_end_to_end', ok_all, wall_s=round(wall, 1), audio_s=round(sum(r['dur'] for r in rows), 1), cps_spread_pct=round(100 * (max(cps) - min(cps)) / np.mean(cps), 1),
           checks=[p['check'] for p in s['paragraphs']], subs=[p['subs'] for p in s['paragraphs']], calibration=eng.calib.to_dict(),
           gpu_peak_gb=round(torch.cuda.max_memory_allocated() / 1e9, 2), error=s['error'], rows=rows)
    print(open(f'{LOCAL}/subtitles.srt').read()[:700])
except Exception as e:
    record('I1_engine_end_to_end', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
# I2: simulated Colab reset. Wait for Drive sync, delete the local folder, restore from Drive, and check that NOTHING is regenerated.
try:
    print('flushing to Drive...', sync.flush(300)); sync.stop()
    shutil.rmtree(LOCAL); os.makedirs(LOCAL)
    copied = store.restore_project(REMOTE, LOCAL)
    p2 = store.load_project(f'{LOCAL}/project.json'); calls = []
    def counting_tts(*a, **k): calls.append(1); return tts(*a, **k)
    e2 = jobs.Engine(p2, LOCAL, counting_tts, whisper, aligner)
    st2 = [p['audio'] for p in e2.snapshot()['paragraphs']]
    e2.start(); e2.join()
    record('I2_restore_after_reset', st2 == ['done'] * len(PARAS) and not calls and e2.state == 'done', restored_files=len(copied), audio_states=st2, regenerated_calls=len(calls))
except Exception as e:
    record('I2_restore_after_reset', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
# I3: redo one paragraph (new seed) -> only that one regenerates; then publish episode + preview to Drive
try:
    calls = []
    def counting_tts2(*a, **k): calls.append(a[0][:30]); return tts(*a, **k)
    e3 = jobs.Engine(p2, LOCAL, counting_tts2, whisper, aligner, store.SyncQueue(LOCAL, REMOTE)); e3.redo(2, 'audio'); e3.start(); e3.join(900)
    e3.sync.flush(120)
    record('I3_redo_one_paragraph', e3.state == 'done' and len(calls) == 1 and 'Rome was founded' in calls[0], regenerated_chunks=len(calls), first=calls[:1], state=e3.state)
    print('Drive files:', sorted(os.listdir(REMOTE)))
except Exception as e:
    record('I3_redo_one_paragraph', False, error=repr(e)); traceback.print_exc()
print('\\n===== RESULTS (copy this to Claude) =====\\nTRANSCRIPT:', TRANSCRIPT)
for k, v in RESULTS.items(): print(k, v)
print('\\nNow listen to My Drive/VoxCPM_Studio/integration_test/episode.wav and open preview.html there. Tell Claude: does it sound like ONE voice at one pace? any robotic words, skipped words, wrong number/date readings, wrong pauses? does the highlight in preview.html follow the words?')
'''))
nb = {"cells": C, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open("colab_integration.ipynb", "w"), indent=1)
for c in C:
    if c["cell_type"] == "code": ast.parse("".join(l for l in c["source"] if not l.startswith("!")))
print("integration notebook written; all code cells parse")
