"""Generates colab_asr_bench.ipynb: which Whisper model should check our narration? Runs on the audio the integration notebook already wrote to Drive."""
import json, ast, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import make_acceptance as m
md, code = m.md, m.code
C = [md("""
# Which Whisper model should check the narration? (benchmark on audio you already generated)

Uses the finished `My Drive/VoxCPM_Studio/integration_test/` (project.json + audio/*.wav from the integration notebook). **No voice generation here**, only listening-by-machine.
Compares `whisper-small.en`, `whisper-medium.en`, `whisper-large-v3-turbo` and `whisper-large-v3` (reference): load time, speed, GPU memory, false alarms on the correct script (Set A),
and how many REAL skipped words each model notices (Set C: single words are cut out of the audio; a model that fills the word in from context misses it).
Upload the newest `voice-studio-core.zip` first, then Runtime > Run all (GPU, T4 or L4). About 10 minutes. Copy the RESULTS block to Claude.
Then, if you can, **listen to the words listed under 'DIFFERENCES' in Set A** and note which are real narration mistakes and which are just Whisper mishearing a name.
"""), m.C[1]]
C.append(code('''
import torch, numpy as np, difflib, random, gc
from transformers import pipeline
from studio import adapters, audio, check, store, textprep
REMOTE = f'{ROOT}/integration_test'
proj = store.load_project(f'{REMOTE}/project.json'); pron = {**proj.get('auto_pronunciations', {}), **proj.get('pronunciations', {})}
ITEMS = []
for i, p in enumerate(proj['paragraphs']):
    if not p.get('audio_file') or not os.path.exists(f"{REMOTE}/{p['audio_file']}") or not p.get('duration'):
        print(f'SKIPPING paragraph {i+1}: no finished audio on Drive (an interrupted redo can leave this)'); continue
    exp = [w for part in textprep.prepare_paragraph(p['text'], pron) for w in part.align_words]
    ITEMS.append(dict(i=i + 1, wav=f"{REMOTE}/{p['audio_file']}", exp=exp, dur=p['duration'], p=p))
assert ITEMS, 'no finished paragraphs found in integration_test: run the integration notebook first'
print(len(ITEMS), 'paragraphs,', round(sum(it['dur'] for it in ITEMS), 1), 's of audio. GPU:', torch.cuda.get_device_name(0))
# ---- Set B: one injected fault per case, ground truth = index in the expected word list
rng = random.Random(7)
NUMS = ['one', 'two', 'three', 'five', 'seven', 'twelve', 'twenty', 'fifty', 'hundred', 'thousand']
def mutate(w):
    v = 'aeiou'; k = next((j for j, c in enumerate(w) if c in v), 0)
    return w[:k] + rng.choice([c for c in v if c != w[k]]) + w[k + 1:-1] + rng.choice([c for c in 'bdgklmnprst' if c != w[-1]])
FAULTS = []
for it in ITEMS:
    ok = [j for j, w in enumerate(it['exp']) if len(w) >= 4]
    for kind in ('swap', 'extra', 'number'):
        j = rng.choice(ok); e = list(it['exp'])
        if kind == 'swap': e[j] = mutate(e[j])
        elif kind == 'extra': e.insert(j, rng.choice(['also', 'finally', 'suddenly', 'quietly']))
        else: e[j] = rng.choice([n for n in NUMS if n != e[j]])
        FAULTS.append(dict(p=it['i'], kind=kind, idx=j, exp=e, was=it['exp'][j]))
print(len(FAULTS), 'script-edit faults (sanity check of the comparison)')
# ---- Set C (the real test): cut single words OUT of the audio, so the narration really skips them. Does each model notice, or does it fill the word in from context?
CUTS = []
for it in ITEMS:
    p = it['p']; toks = [t for part in textprep.prepare_paragraph(p['text'], pron) for t in part.tokens]; wt = p.get('words') or []; k = 0; cands = []; pos = 0
    for t in toks:
        if t.align:
            if len(t.align) == 1 and len(t.align[0]) >= 4 and k < len(wt): cands.append((pos, wt[k][1], wt[k][2], t.align[0]))
            k += 1; pos += len(t.align)
    if len(cands) < 3: continue
    x, sr = audio.read_wav(it['wav'])
    for n, (idx, st, en, w) in enumerate(rng.sample(cands, 3)):
        a, b = max(0, int((st - 0.12) * sr)), min(len(x), int((en + 0.02) * sr))       # starts run ~0.1 s late, so cut a little earlier
        path = f"/content/cut_{it['i']}_{n}.wav"; audio.write_wav(path, np.concatenate([x[:a], x[b:]]), sr)
        CUTS.append(dict(p=it['i'], idx=idx, word=w, wav=path))
print(len(CUTS), 'audio cuts (a real word removed from the narration)')
def diffs(expected, heard_text):
    heard = check.heard_words(heard_text, pron); sm = difflib.SequenceMatcher(a=expected, b=heard, autojunk=False); out = []
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag == 'equal' or check._same_number(expected, heard, a0, a1, b0, b1): continue      # same number said another way is not an error
        e, h = ' '.join(expected[a0:a1]), ' '.join(heard[b0:b1])
        close = bool(e) and bool(h) and difflib.SequenceMatcher(None, e.replace(' ', ''), h.replace(' ', '')).ratio() >= check.SOFT_RATIO
        out.append((a0, max(a1, a0 + 1), e, h, 'soft' if close else 'hard'))
    return out
'''))
C.append(code('''
MODELS = ['openai/whisper-small.en', 'openai/whisper-medium.en', 'openai/whisper-large-v3-turbo', 'openai/whisper-large-v3']
def make_asr(mid):
    last = None
    for kw in ({'dtype': torch.float16}, {'torch_dtype': torch.float16}):
        try: return pipeline('automatic-speech-recognition', model=mid, device=0, **kw)
        except TypeError as err: last = err
    raise last
def transcribe(asr, mid, path):
    x, sr = audio.read_wav(path); inp = {'raw': audio.resample(x, sr, 16000), 'sampling_rate': 16000}
    gk = {} if mid.endswith('.en') else {'language': 'en', 'task': 'transcribe'}
    out = asr(inp, chunk_length_s=30, generate_kwargs=gk)
    return out['text'] if isinstance(out, dict) else str(out)
BENCH = {}
for mid in MODELS:
    try:
        gc.collect(); torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
        t0 = time.time(); asr = make_asr(mid); load_s = time.time() - t0
        transcribe(asr, mid, ITEMS[0]['wav'])                                   # warm-up (not timed)
        heard, t0 = {}, time.time()
        for it in ITEMS: torch.cuda.synchronize(); heard[it['i']] = transcribe(asr, mid, it['wav'])
        torch.cuda.synchronize(); run_s = time.time() - t0; audio_s = sum(it['dur'] for it in ITEMS)
        A = {it['i']: [d for d in diffs(it['exp'], heard[it['i']])] for it in ITEMS}
        hardA = sum(1 for v in A.values() for d in v if d[4] == 'hard'); softA = sum(1 for v in A.values() for d in v if d[4] == 'soft')
        hit_hard = hit_any = 0
        for f in FAULTS:
            ds = diffs(f['exp'], heard[f['p']]); hits = [d for d in ds if d[0] <= f['idx'] < d[1]]
            hit_any += bool(hits); hit_hard += any(d[4] == 'hard' for d in hits)
        cut_hard = cut_any = 0; missed = []
        for c in CUTS:
            ds = diffs(next(it['exp'] for it in ITEMS if it['i'] == c['p']), transcribe(asr, mid, c['wav'])); hits = [d for d in ds if d[0] <= c['idx'] < d[1]]
            cut_any += bool(hits); cut_hard += any(d[4] == 'hard' for d in hits)
            if not hits: missed.append(f"p{c['p']}:{c['word']}")
        sil = {}
        for label, sig in (('10s silence', np.zeros(160000, dtype=np.float32)), ('10s quiet noise', (0.003 * np.random.default_rng(0).standard_normal(160000)).astype(np.float32))):
            audio.write_wav('/content/_sil.wav', sig, 16000); sil[label] = transcribe(asr, mid, '/content/_sil.wav')[:80]
        BENCH[mid] = dict(load_s=round(load_s, 1), run_s=round(run_s, 1), rtf=round(run_s / audio_s, 3), gpu_peak_gb=round(torch.cuda.max_memory_allocated() / 1e9, 2),
                          setA_hard=hardA, setA_soft=softA, scriptEdit_recall=f'{hit_hard}/{len(FAULTS)}', CUT_recall_hard=f'{cut_hard}/{len(CUTS)}', CUT_recall_any=f'{cut_any}/{len(CUTS)}', CUT_missed=missed, silence_output=sil, _A=A, _heard=heard)
        record('ASR_' + mid.split('/')[1], True, **{k: v for k, v in BENCH[mid].items() if not k.startswith('_')})
        del asr; gc.collect(); torch.cuda.empty_cache()
    except Exception as e:
        record('ASR_' + mid.split('/')[1], False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
print('\\n===== DIFFERENCES on the CORRECT script (Set A). Listen to these places in the audio and tell Claude which are real narration mistakes =====')
for mid, b in BENCH.items():
    print('\\n###', mid)
    for pi, ds in b['_A'].items():
        for a0, a1, e, h, kind in ds: print(f'  paragraph {pi}: {kind.upper():4s} script="{e}"  heard="{h}"')
print('\\n===== RESULTS (copy this to Claude) =====')
for k, v in RESULTS.items(): print(k, v)
'''))
nb = {"cells": C, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open("colab_asr_bench.ipynb", "w"), indent=1)
for c in C:
    if c["cell_type"] == "code": ast.parse("".join(l for l in c["source"] if not l.startswith("!")))
print("asr bench notebook written; all code cells parse")
