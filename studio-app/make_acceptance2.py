"""Generates colab_acceptance2.ipynb: pre-build checks G (Gradio via Colab proxy), H (timing bias across clips), I (voice clip), E again."""
import ast, json, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import make_acceptance as m        # reuse the setup / model / Whisper+aligner / engine cells
md, code = m.md, m.code
C = [md("""
# Voice Studio core: pre-build checks (round 2)

Upload the NEW `voice-studio-core.zip` to `My Drive/VoxCPM_Studio/` (replace the old one), then Runtime > Run all (T4).
Tests: **G** custom Gradio page through Colab's private proxy (you click two buttons), **H** timing check across several clips,
**I** quality check of your voice clip, **E** full pipeline again with the real Whisper differences printed.
At the end copy the RESULTS block back to Claude, and tell me what you saw in the box from test G.
"""), m.C[1], m.C[2], m.C[3], m.C[6]]
C.append(code('''
# TEST G: a custom Gradio page (our architecture) opened through Colab's private proxy. YOU click the two buttons.
try:
    import gradio as gr, time
    SERVE = '/content/serve'; os.makedirs(SERVE, exist_ok=True)
    def ping(_=None): return {'server_time': round(time.time(), 1), 'gradio': gr.__version__}
    def make_tone(_=None):
        x = (0.2 * np.sin(2 * np.pi * 440 * np.linspace(0, 1.0, 24000))).astype(np.float32)
        p = f'{SERVE}/tone_{int(time.time()*1000)}.wav'; audio.write_wav(p, x, 24000)
        return {'url': '/gradio_api/file=' + p}
    HTML = '<div style="font:14px sans-serif;color:#222;background:#fff;padding:12px"><button id="b1">1. Ping the server</button> <button id="b2">2. Make a tone and play it</button><pre id="out">(nothing yet)</pre><audio id="au" controls></audio></div>'
    JS = """
      const out = element.querySelector('#out'), au = element.querySelector('#au');
      element.querySelector('#b1').onclick = async () => { try { out.textContent = JSON.stringify(await server.ping(null)); } catch (e) { out.textContent = 'ERROR ' + e; } };
      element.querySelector('#b2').onclick = async () => { try { const r = await server.make_tone(null); out.textContent = JSON.stringify(r); au.src = r.url; await au.play(); } catch (e) { out.textContent = 'ERROR ' + e; } };
    """
    with gr.Blocks() as demo:
        gr.HTML(HTML, js_on_load=JS, server_functions=[ping, make_tone])
    demo.launch(server_port=7860, share=False, prevent_thread_lock=True, allowed_paths=[SERVE], quiet=True)
    from google.colab import output
    output.serve_kernel_port_as_iframe(7860, height='300')
    record('G_gradio_through_proxy_launched', True, note='now click both buttons in the box above and tell Claude what each shows')
except Exception as e:
    record('G_gradio_through_proxy_launched', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
# TEST H: is the 0.25 s subtitle shift stable? Compare our aligner with Whisper's own word times on several clips.
try:
    import difflib, statistics
    from studio import align
    from studio.align import enforce_order
    PARAS = ['The Han court wanted those horses badly enough to go to war for them, and silk became the currency of that ambition.',
             'Caravans did not cross the desert as one road. They followed oases, rivers and the rumor of water.',
             'Rome was paying a fortune for fabric it believed grew on trees, while the merchants who carried it never saw either empire.',
             'He was captured twice, and he returned thirteen years later with news of cities, horses and a kingdom far to the west.']
    d_start, d_end, combined, offset, disp_all = [], [], [], 0.0, []
    for k, text in enumerate(PARAS):
        x, sr = tts(text, 10, 2.0, 200 + k, lambda n: None, lambda: False)
        path = f'/content/H_{k}.wav'; audio.write_wav(path, x, sr)
        part = textprep.prepare_paragraph(text)[0]; words = part.align_words
        times = aligner(path, words); enforce_order(times)
        out = asr({'raw': audio.resample(x, sr, 16000), 'sampling_rate': 16000}, return_timestamps='word', chunk_length_s=30)
        wh = [(align.normalize_script_words(c['text'])[:1], c['timestamp']) for c in out['chunks']]
        wh = [(w[0], ts) for w, ts in wh if w and ts and ts[0] is not None and ts[1] is not None]
        sm = difflib.SequenceMatcher(a=words, b=[w for w, _ in wh], autojunk=False)
        for tag, a0, a1, b0, b1 in sm.get_opcodes():
            if tag == 'equal':
                for i in range(a1 - a0):
                    d_start.append(times[a0 + i].start - wh[b0 + i][1][0]); d_end.append(times[a0 + i].end - wh[b0 + i][1][1])
        k0 = 0
        for tk in part.tokens:
            n = len(tk.align)
            if n: disp_all.append([tk.display, times[k0].start + offset, times[k0 + n - 1].end + offset]); k0 += n
        combined += [x, audio.silence(0.6, sr)]; offset += len(x) / sr + 0.6
    audio.write_wav('/content/testB.wav', np.concatenate(combined[:-1]), sr)
    from studio.preview import build_preview
    open('/content/preview_B.html', 'w').write(build_preview(disp_all, 'testB.wav'))
    import shutil; shutil.copy('/content/testB.wav', f'{ROOT}/testB.wav'); shutil.copy('/content/preview_B.html', f'{ROOT}/preview_B.html')
    f = lambda v: dict(n=len(v), mean=round(statistics.mean(v), 3), median=round(statistics.median(v), 3), stdev=round(statistics.pstdev(v), 3))
    print('Our aligner minus Whisper word times (seconds; positive = ours is later):')
    print('  starts:', f(d_start)); print('  ends  :', f(d_end))
    print('Open preview_B.html + testB.wav (in My Drive/VoxCPM_Studio/) like before; with the slider at 0.25 do ALL four paragraphs look right?')
    record('H_timing_crosscheck', len(d_start) > 20, starts=f(d_start), ends=f(d_end))
except Exception as e:
    record('H_timing_crosscheck', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
# TEST I: quality check of your saved voice clip(s)
try:
    from studio.clipcheck import check_clip
    for r in refs:
        x, sr = audio.read_wav(r); res = check_clip(x, sr); print(os.path.basename(os.path.dirname(r)), res['duration'], 's ->', res['issues'] or 'no issues', '| speech dB', res['speech_db'], 'noise dB', res['noise_db'])
    record('I_voice_clip_check', True, first_clip=check_clip(*audio.read_wav(refs[0])))
except Exception as e:
    record('I_voice_clip_check', False, error=repr(e)); traceback.print_exc()
'''))
C.append(code('''
# TEST J: automatic pronunciations. For 14 hard names: PLAIN spelling vs the pronunciation the app would look up automatically.
# LISTEN to each pair and note which is better. This decides whether automatic lookup is switched on by default.
try:
    import urllib.request
    from IPython.display import Audio, display
    from studio import lookup
    urllib.request.urlretrieve('https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict', '/content/cmudict.dict')
    cmu = lookup.load_cmudict('/content/cmudict.dict')
    NAMES = ['Ferghana', 'Nebuchadnezzar', 'Herculaneum', 'Thermopylae', 'Seleucid', 'Bukhara', 'Khwarazm', 'Mycenae', 'Tutankhamun', 'Hatshepsut', 'Teotihuacan', 'Atahualpa', 'Sumerian', 'Belisarius']
    cache = {}; t0 = time.time()
    auto = lookup.auto_pronunciations(' '.join(NAMES), cmu, lookup.http_fetcher(), cache)
    print(f'lookup took {time.time()-t0:.0f}s; found {len(auto)}/{len(NAMES)}:', {k: cache[k.lower()]["source"] for k in auto})
    for w in NAMES:
        if w not in auto: print(w, '-> nothing trustworthy found, would stay plain'); continue
        for label, txt in (('PLAIN', f'The story of {w} begins here.'), ('AUTO ', f'The story of {auto[w]} begins here.')):
            y = model.generate(text=txt, reference_wav_path=REF, cfg_value=2.0, inference_timesteps=10, normalize=False)
            print(f'{w:15s} {label} ({cache[w.lower()]["ipa"] if label == "AUTO " else "spelling"})'); display(Audio(np.asarray(y, dtype=np.float32), rate=model.tts_model.sample_rate))
    record('J_auto_pronunciation_pairs_generated', True, found=len(auto), of=len(NAMES), note='listen: for each name which sounded better, PLAIN or AUTO?')
except Exception as e:
    record('J_auto_pronunciation_pairs_generated', False, error=repr(e)); traceback.print_exc()
'''))
C.append(m.C[7])
C.append(code("""
print('=== COPY EVERYTHING BELOW BACK TO CLAUDE ===')
print(json.dumps(RESULTS, indent=1, default=str))
print('GPU max memory GB:', round(torch.cuda.max_memory_allocated()/1e9, 2))
"""))
nb = {"cells": C, "metadata": {"colab": {"provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"}, "accelerator": "GPU", "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open("colab_acceptance2.ipynb", "w"), indent=1)
for c in C:
    if c["cell_type"] == "code":
        ast.parse("".join(l for l in c["source"] if not l.lstrip().startswith("!")))
print("colab_acceptance2.ipynb written;", sum(c["cell_type"] == "code" for c in C), "code cells parse")
