"""Generates colab_full_test.ipynb: every remaining Colab test in one run (machine, sources, voice import check, real-voice demo at 1080p and 1440p
with Drive sync, a vertical Short, restore after a simulated reset, long-video memory stress, optional click-through of the app)."""
import json, ast, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from make_app import SETUP, md, code, write

C = [md("""
# Full Colab test (everything left to check, one run)

Set the runtime to a **GPU** (Runtime > Change runtime type > T4 or L4), upload the newest `voice-studio-core.zip` to `My Drive/VoxCPM_Studio/` (replace), then Runtime > Run all.
Needs the voice `narrator_v2` (from the integration test). Takes roughly 60-90 minutes; the long part is rendering a 4-minute video twice on the CPU.
What it checks: machine and fonts, the four image sources, Whisper on your real voice clip, the demo video with your real voice (diagrams, annotations, 1080p and 1440p),
that the app's own files reach Drive and come back after a simulated reset, memory and time for a long video, and (last cell, optional) the app itself in the notebook page.
At the end copy the **RESULTS** block to Claude and open `My Drive/VoxCPM_Studio/app_test/` (demo_1080p.mp4, demo_1440p.mp4, demo_short.mp4, style_preview.png).
"""), SETUP]

C.append(code('''
import subprocess, shutil, requests, threading, difflib, re, numpy as np, psutil
RESULTS = {}
def record(name, ok, **info):
    RESULTS[name] = dict(ok=bool(ok), **info); print(('PASS ' if ok else 'FAIL ') + name, info)
def sh(cmd): return subprocess.run(cmd, shell=True, capture_output=True, text=True)
def total_rss(proc):
    t = proc.memory_info().rss
    for c in proc.children(recursive=True):
        try: t += c.memory_info().rss
        except psutil.Error: pass
    return t
def measured(fn, *a, **k):
    """Runs fn and returns (result, extra_MB_peak_above_start, seconds). Samples this process plus all child processes (ffmpeg) every 0.4 s."""
    proc = psutil.Process(); base = total_rss(proc); peak = [base]; stop = threading.Event()
    def sample():
        while not stop.is_set():
            try: peak[0] = max(peak[0], total_rss(proc))
            except psutil.Error: pass
            time.sleep(0.4)
    th = threading.Thread(target=sample, daemon=True); th.start(); t0 = time.time()
    try: r = fn(*a, **k)
    finally: stop.set(); th.join()
    return r, round((peak[0] - base) / 1e6), round(time.time() - t0, 1)
DRY = globals().get('DRY', False)
'''))

C.append(code('''
# PRE-FLIGHT (about 10 seconds): is this account set up right? Stops here with a plain message instead of failing after the long steps.
from studio import voices
problems = []
print('GPU:', torch.cuda.get_device_name(0))
vroot = f'{ROOT}/voices'
if not os.path.isdir(vroot):
    problems.append(f'There is no folder {vroot}. Copy your voices folder (with narrator_v2: voice.json and its clip) into My Drive/VoxCPM_Studio of THIS account.')
else:
    print('voice folders found:', sorted(os.listdir(vroot)))
    try:
        usable = [v for v in voices.list_voices(ROOT) if not v['needs_transcript'] and os.path.exists(v['path'])]
    except Exception as e:
        usable = []; problems.append(f'Could not read the voices folder: {e!r}')
    print('usable voices (clip present, transcript confirmed):', [v['id'] for v in usable])
    if not usable:
        problems.append('No usable voice: each voice folder needs voice.json (with a confirmed transcript) AND its clip file. Copy the whole narrator_v2 folder, not only the wav.')
    elif 'narrator_v2' not in [v['id'] for v in usable]:
        print('NOTE: narrator_v2 was not found, so', usable[0]['id'], 'will be used instead.')
try:
    free = shutil.disk_usage(ROOT).free / 1e9
    print(f'Drive free space: {free:.1f} GB (this test writes about 0.5 GB)')
    if free < 1.0: print('WARNING: Drive is nearly full; the Drive-sync step may fail.')
except OSError: pass
assert not problems, 'PRE-FLIGHT FAILED:\\n - ' + '\\n - '.join(problems)
print('PRE-FLIGHT OK: the long steps start now.')
'''))

C.append(code('''
# T1: machine
try:
    ff = sh('ffmpeg -version | head -1').stdout.strip(); ass_ok = 'Render ASS' in sh('ffmpeg -hide_banner -filters').stdout
    vm = psutil.virtual_memory(); du = shutil.disk_usage('/content' if os.path.isdir('/content') else '/')
    record('T1_machine', ass_ok, ffmpeg=ff, libass=ass_ok, cpus=os.cpu_count(), ram_gb=round(vm.total / 1e9, 1), ram_free_gb=round(vm.available / 1e9, 1), disk_free_gb=round(du.free / 1e9, 1))
except Exception as e: record('T1_machine', False, error=repr(e))
'''))

C.append(code('''
# T2: image sources from Colab, using the app's own search code
try:
    from studio import assets
    res = {}
    for name, fn in (('cleveland', assets.search_cleveland), ('aic', assets.search_aic), ('wellcome', assets.search_wellcome), ('wikimedia', assets.search_commons)):
        try:
            t0 = time.time(); r = fn('Pont du Gard', 8); res[name] = f'{len(r)} usable in {time.time()-t0:.1f}s' + (f"; first: {r[0]['title'][:40]} [{r[0]['licence']}]" if r else '')
        except Exception as e: res[name] = 'ERR ' + str(e)[:120]
    record('T2_sources', not any(res[k].startswith('ERR') for k in ('wellcome', 'cleveland', 'aic')), **res)   # Wikimedia is reported but a rate-limit answer (429) does not fail the test
except Exception as e: record('T2_sources', False, error=repr(e))
'''))

C.append(code('''
# models + T3: Whisper suggestion on YOUR real voice clip must roughly match the transcript you confirmed earlier
try:
    from studio import voices, store, models as M, session as SS
    models = M.Models(); t0 = time.time(); models.load(); load_s = round(time.time() - t0, 1)
    vlist = [v for v in voices.list_voices(ROOT) if not v['needs_transcript']]
    assert vlist, 'no voice with a confirmed transcript found in ' + ROOT + '/voices (pre-flight should have caught this)'
    voice = next((v for v in vlist if v['id'] == 'narrator_v2'), vlist[0])
    guess = voices.suggest_transcript(voice, models.checker)
    norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower().replace('-', ' ')).split()
    sim = difflib.SequenceMatcher(None, norm(guess), norm(voice['prompt_text'])).ratio()
    record('T3_voice_clip_whisper', sim >= 0.75, model_load_s=load_s, voice=voice['id'], similarity=round(sim, 2), whisper_heard=guess[:160], confirmed_transcript=voice['prompt_text'][:160])
except Exception as e: record('T3_voice_clip_whisper', False, error=repr(e)); traceback.print_exc()
'''))

C.append(code('''
# T4: the demo with your real voice, saved to Drive in the background like the app does. 1080p (medium, 3 s end card) and 1440p (veryfast).
try:
    script = json.load(open('/content/core/demo/demo_script.json'))['data']; plan_text = open('/content/core/demo/demo_scene_plan.json').read()
    LOCAL = '/content/apptest_local'; shutil.rmtree(LOCAL, ignore_errors=True); os.makedirs(LOCAL)
    SYNCS = []
    def sync_factory(d):
        q = store.SyncQueue(d, os.path.join(ROOT, 'apptest_sync', os.path.relpath(d, LOCAL))); q.start(interval=2.0); SYNCS.append(q); return q
    S = SS.Session(LOCAL, models.engine_factory(ROOT, sync_factory), shared=ROOT)
    S.new_video('History', 95, 'Full test', script['paragraphs'], voice['id'], settings={'steps': 10, 'cfg': 2.0, 'pause': 0.6, 'sub_format': 'srt'}, voice_sig=voices.signature(voice))
    t0 = time.time(); S.engine.start(); S.engine.join(1200); gen_s = round(time.time() - t0, 1)
    snap = S.engine.snapshot(); assert snap['state'] == 'done', snap['error']
    S.apply_paste(plan_text); segs, warns = S.timeline(); audio_s = round(sum(p['duration'] for p in snap['paragraphs']), 1)
    os.makedirs(f'{ROOT}/app_test', exist_ok=True); out = {}
    for tag, cfg in (('1080p', {'resolution': '1080p', 'x264_preset': 'medium', 'outro_s': 3}), ('1440p', {'resolution': '1440p', 'x264_preset': 'veryfast', 'outro_s': 3})):
        S.apply_paste(json.dumps({'section': 'render', 'data': cfg}))
        r, mb, secs = measured(S.render, 'final', True)
        assert r['state'] == 'done', r
        shutil.copy(r['out'], f'{ROOT}/app_test/demo_{tag}.mp4')
        pr = lambda sel, ent: sh(f"ffprobe -v error -select_streams {sel} -show_entries stream={ent} -of default=nw=1:nk=0 {r['out']}").stdout.split()
        out[tag] = dict(render_s=secs, extra_ram_mb=mb, video_s=round(__import__('studio.render', fromlist=['x']).probe_duration(r['out']), 1), audio_and_colour=pr('a:0', 'sample_rate') + pr('v:0', 'color_space,color_primaries,color_transfer'))
    shutil.copy(S.style_preview(), f'{ROOT}/app_test/style_preview.png')
    assert all('sample_rate=48000' in v['audio_and_colour'] and 'color_space=bt709' in v['audio_and_colour'] for v in out.values()), out
    record('T4_demo_real_voice', True, generation_s=gen_s, audio_s=audio_s, shots=len(segs), shots_per_10s=round(len(segs) / max(audio_s, 1) * 10, 1), renders=out, warnings=warns)
except Exception as e: record('T4_demo_real_voice', False, error=repr(e)); traceback.print_exc()
'''))

C.append(code('''
# T7: a SHORT (vertical 9:16, 1080x1920) from the same demo with your real voice: image windows that drift, drawn diagrams centred, captions sized for a phone.
try:
    S.apply_paste(json.dumps([{'section': 'render', 'data': {'aspect': '9:16', 'resolution': '1080p', 'x264_preset': 'medium', 'outro_s': 0}},
        {'section': 'subtitle_style', 'name': 'shorts-test', 'data': {'size': 74, 'max_chars': 22, 'max_lines': 3, 'margin_v': 330, 'margin_h': 70, 'highlight_color': '#F0E442'}}]))
    notes = [t for lv, t in S.check_ready()]
    r, mb, secs = measured(S.render, 'final', True)
    assert r['state'] == 'done' and r['out'].endswith('final_vertical.mp4'), r
    shutil.copy(r['out'], f'{ROOT}/app_test/demo_short.mp4')
    dims = sh(f"ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 {r['out']}").stdout.strip()
    from studio import render as R7
    record('T7_short_vertical', dims == '1080,1920', size=dims, render_s=secs, extra_ram_mb=mb, video_s=round(R7.probe_duration(r['out']), 1), notes=notes)
    S.apply_paste(json.dumps({'section': 'render', 'data': {'aspect': '16:9', 'resolution': '1080p', 'x264_preset': 'medium', 'outro_s': 3}}))      # back to landscape for the next steps
except Exception as e: record('T7_short_vertical', False, error=repr(e)); traceback.print_exc()
'''))

C.append(code('''
# T5: the app's own files reached Drive, and a brand-new runtime could bring the video back (simulated reset: new local folder, restore, reopen)
try:
    for q in SYNCS: assert q.flush(900), 'Drive copy did not finish'
    remote = os.path.join(ROOT, 'apptest_sync', os.path.relpath(S.dir, LOCAL))
    have = sorted(os.listdir(remote)); need = ['project.json', 'sections.json', 'rights.json', 'episode.wav', 'final.mp4']
    missing = [f for f in need if f not in have]
    imgs = os.listdir(os.path.join(remote, 'images')) if os.path.isdir(os.path.join(remote, 'images')) else []
    LOCAL2 = '/content/apptest_restored'; shutil.rmtree(LOCAL2, ignore_errors=True)
    rel = os.path.relpath(S.dir, LOCAL); copied = store.restore_project(remote, os.path.join(LOCAL2, rel))
    S2 = SS.Session(LOCAL2, models.engine_factory(ROOT), shared=ROOT); S2.open_video('History', 95, 'Full test')
    states = [p['audio'] for p in S2.engine.snapshot()['paragraphs']]
    same_plan = S2.get_json('scene_plan') == S.get_json('scene_plan'); same_tl = len(S2.timeline()[0]) == len(S.timeline()[0])
    record('T5_drive_sync_restore', not missing and len(imgs) >= 4 and same_plan and same_tl and set(states) == {'done'}, missing_on_drive=missing, images_on_drive=len(imgs), restored_files=len(copied),
           audio_states_after_restore=states, same_scene_plan=same_plan, same_timeline=same_tl, sections_dropped=S2.dropped)
except Exception as e: record('T5_drive_sync_restore', False, error=repr(e)); traceback.print_exc()
'''))

C.append(code('''
# T6: long video, memory and time. 4 minutes (45 s in a dry run) of 3.3 s shots: real images, every 6th shot annotated, every 12th a drawn diagram, word-timed captions.
# Built directly as timeline shots (no voice needed) so it tests the renderer only. 1080p medium and 1440p veryfast.
try:
    from studio import render as R, spec, ass as A, assets
    from studio.timeline import Seg
    from studio.subtitles import Word
    work = '/content/stress'; shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    plan_assets = [sc['asset'] for sc in json.load(open('/content/core/demo/demo_scene_plan.json'))['data']['scenes'] if sc.get('asset')]
    paths = [assets.fetch(a, work + '/img') for a in plan_assets]
    dur = 45.0 if DRY else 240.0; step = 3.3; n = int(dur / step); total = n * step
    box = dict(kind='box', x=0.3, y=0.3, w=0.3, h=0.3, color='yellow', anim='draw', at='', start_s=0.2, duration_s=2.5, text='', n=1, x2=None, y2=None)
    segs, imgmap = [], {}
    for i in range(n):
        s_ = Seg(i * step, (i + 1) * step, i // 3 + 1, i + 1, {'x': 1}, ['push', 'pull', 'pan'][i % 3])
        if i % 12 == 11: s_.asset, s_.generated = None, {'kind': ['siphon', 'slope'][i // 12 % 2], 'title': '', 'text': '', 'phase': 'all'}
        else:
            imgmap[i + 1] = paths[i % len(paths)]
            if i % 6 == 5: s_.annotations = [dict(box, t0=s_.start + 0.2, t1=s_.start + 2.7)]
        segs.append(s_)
    sh(f'ffmpeg -y -loglevel error -f lavfi -i anullsrc=r=24000:cl=mono -t {total:.2f} {work}/silence.wav')
    words = [Word(w, 0.3 + k * 0.33, 0.3 + k * 0.33 + 0.28) for k, w in enumerate(('Engineers had two choices go around the valley or build across it ' * int(total / 4 + 5)).split()) if 0.3 + k * 0.33 < total]
    out = {}
    for tag, cfg in (('1080p_medium', {'resolution': '1080p', 'x264_preset': 'medium', 'loudness_lufs': None}), ('1440p_veryfast', {'resolution': '1440p', 'x264_preset': 'veryfast', 'loudness_lufs': None})):
        rs = spec.validate('render', cfg); W, H = R.SIZES[rs.resolution]
        open(f'{work}/c.ass', 'w').write(A.build_ass(words, spec.validate('subtitle_style', {}), W, H))
        o = f'{work}/{tag}.mp4'; _, mb, secs = measured(R.render, segs, f'{work}/silence.wav', f'{work}/c.ass', o, rs, imgmap)
        out[tag] = dict(render_s=secs, extra_ram_mb=mb, video_s=round(R.probe_duration(o), 1), size_mb=round(os.path.getsize(o) / 1e6, 1), speed_x_realtime=round(secs / total, 2))
    record('T6_long_video_stress', all(abs(v['video_s'] - total) < 1 for v in out.values()), shots=n, video_seconds=round(total, 1), annotated=sum(1 for g in segs if g.annotations), diagrams=sum(1 for g in segs if g.generated), runs=out, ram_total_gb=round(psutil.virtual_memory().total / 1e9, 1))
except Exception as e: record('T6_long_video_stress', False, error=repr(e)); traceback.print_exc()
'''))

C.append(code('''
print('\\n===== RESULTS (copy this to Claude) =====')
for k, v in RESULTS.items(): print(k, v)
print('\\nNow open My Drive/VoxCPM_Studio/app_test/ : watch demo_1080p.mp4, demo_1440p.mp4 and demo_short.mp4 on a PHONE if you can (diagrams appear when the narrator says those words? annotations clear? captions clean?), look at style_preview.png.')
print('Optional last step: run the next cell to open the app itself in this page and follow its checklist.')
'''))

C.append(code('''
# OPTIONAL: the app itself, in this notebook's page. Skip this cell if you only want the automatic results above.
if not DRY:
    from studio import app
    S_app, demo = app.launch(LOCAL, models.engine_factory(ROOT, sync_factory), models=models, shared=ROOT, server_port=7860, share=False, prevent_thread_lock=True, quiet=True)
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
    print("""
CLICK-THROUGH CHECKLIST (tell Claude which step fails and what the page shows):
 1. The page loads, dark, with tabs Script / Voices / Subtitles / Visuals / Preview / Package.
 2. Top: pick 'history/EP95_Full_test' and press Open. Status says 'Opened ...'. The Subtitles tab JSON box fills in.
 3. Subtitles tab: press 'Preview look' -> a picture with captions appears (clean font?).
 4. Open 'Paste JSON', paste {"section":"render","data":{"crf":99}} and Apply -> an ERROR message naming render.crf appears in Status.
 5. Press the browser's reload button. Select the video again. It must still be there (nothing lost).
 6. Visuals tab: 'Show timeline' lists the shots; search 'Pont du Gard' with all four sources and see pictures with licences.
 7. Script tab: create a NEW video (Title 'Click test', two short paragraphs, pick the voice) and press 'Generate voice'. While it runs the table and progress line update about once a second.
 8. While it runs, reload the browser tab, reopen the video: progress must continue, not restart.
""")
'''))

C.append(code('''
# OPTIONAL: a public full-tab link (gradio share=True), protected by a random password. Set SHARE = True and run this cell. Default: off.
# Anyone who has BOTH the link and the password can use the app and download files of the project folder. The password is only printed here, never saved.
SHARE = False
if SHARE:
    assert not DRY, 'the app cell above did not run in this mode'
    import secrets
    PASSWORD = secrets.token_urlsafe(9)
    demo.close()
    S_app, demo = app.launch(LOCAL, models.engine_factory(ROOT, sync_factory), models=models, shared=ROOT,
                             server_port=7860, share=True, auth=('studio', PASSWORD), prevent_thread_lock=True, quiet=True)
    print('Open this link in a new tab:', getattr(demo, 'share_url', None) or '(no share link was created: tell Claude what this cell printed above)')
    print('Username: studio    Password:', PASSWORD)
    print('Open your video again from the list at the top of the page (this is a new session of the app).')
'''))

if __name__ == "__main__":
    write("colab_full_test.ipynb", C)
