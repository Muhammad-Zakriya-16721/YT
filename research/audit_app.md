# Adversarial audit: voice-studio-core (app / session / assets / package / sync)

Scope: /home/user/voice-studio-core at 2026-12-01. Nothing under the repo was edited. All scripts are in /tmp/audit_app/ (t1_fetch.py ... t20_prev.py, mut.py, mut2.py). Baseline `python3 tests/run_all.py`: 27 of 27 pass. Gradio 6.32 was pip-installed into the sandbox to exercise the real app.
"Repro" = script name; "Output" is copied from the run. Anything I could not reproduce is labelled SUSPICION.
Ranking: SECURITY > LICENCE RISK > DATA LOSS > WRONG OUTPUT > CRASH > COSMETIC. Within a class, most dangerous first. Because the owner monetises the videos, I rank "silently ships a wrong video" and "silently misses a CC-BY credit" above the pure security items that need a hostile JSON.

---------------------------------------------------------------------------------------------------
## A. SECURITY

### A1. assets.fetch has no host/IP policy and follows redirects, including https -> http and into private space (SSRF)
- File: studio/assets.py:159-166 (`startswith("https://")` only, then `requests.get(url, stream=True)` with default redirects); studio/spec.py:66 (`pattern=r"^https?://"`, any host).
- Repro: /tmp/audit_app/t1_fetch.py (self-signed https "museum" that 302s to an http service on 127.0.0.1).
- Output:
  ```
  fetched via https->http redirect to internal service: cleveland-x-876b436a.jpg internal server saw: ['/latest/meta-data/iam']
  schema accepts https://127.0.0.1 and any host with source=cleveland, licence=CC0
  schema accepts http://169.254.169.254/latest/meta-data/        (fetch then refuses it only because of allow_http=False)
  requests.get was called for: ['https://169.254.169.254/latest/meta-data/', 'https://10.0.0.5/', 'https://localhost:8080/', 'https://[::1]/']
  ```
- Expected: only the museum hosts for the declared source, no redirect to another scheme/host, no private/link-local/loopback address after DNS resolution (so DNS rebinding is covered too).
- Actual: any host, any redirect chain, any resolved IP. file://, ftp://, gopher:// are correctly rejected by the schema (held up).
- Real impact, honestly: a response is only kept if it decodes as an image, and GCE metadata needs a `Metadata-Flavor` header the app does not send, so token theft is not demonstrated. What is real: blind GETs against anything the Colab VM can reach, and an error oracle (the `ERROR:` text distinguishes "connection refused" / "not a readable image" / HTTP status), i.e. a port scanner driven by a pasted JSON. Severity: medium for a tool where the JSON is "pasted from an AI assistant".
- Fix: per-source host allowlist (cleveland: openaccess-cdn.clevelandart.org; aic: www.artic.edu; wellcome: iiif.wellcomecollection.org; wikimedia: upload.wikimedia.org). Use `allow_redirects=False` and follow manually (max 3 hops), re-checking scheme and host each hop. Resolve the host, reject non-global IPs (`ipaddress.ip_address(x).is_global`), and connect to the checked IP.

### A2. Decoder attack surface: no Pillow format allowlist, pixel cap only warns between 89 and 178 MP
- File: studio/assets.py:175-180 (`Image.open(buf)` with no `formats=`; `im.load()`), 169-173 (60 MB cap is on compressed bytes only).
- Repro: t2_bomb.py, t2b.py, t15_eps.py.
- Output:
  ```
  p100.png 100 MP file 120366 B -> ACCEPTED (10000, 10000)  warnings: ['Image size (100000000 pixels) exceeds limit of 89478485 pixels ...']
  p150.png 150 MP file 172953 B -> ACCEPTED (12500, 12000)
  p200.png 210 MP -> REFUSED not a readable image: Image size (210000000 pixels) exceeds limit of 178956970 ...
  144 MP RGB PNG, file 445030 B: fetch peak RSS 604 MB; render.make_fit peak RSS 1153 MB
  EPS served as x.jpg -> "not a readable image: Unable to locate Ghostscript on paths"   (sandbox has no gs)
  ```
- Expected: only JPEG/PNG/WEBP, and a hard pixel ceiling (e.g. 40 MP) checked from the header before `load()`.
- Actual: a 445 KB file costs 0.6 to 1.1 GB per scene, and the renderer decodes up to 4 scenes in parallel (render.py:174), so a hostile or just huge asset can OOM the Colab runtime mid-render. Pillow will also hand EPS bytes to Ghostscript where `gs` exists. SUSPICION: whether Colab images ship `gs` I could not check. The point is that attacker bytes reach the call.
- Also: the original bytes are stored verbatim (assets.py:185-188), so a JPEG+ZIP/HTML polyglot is kept as-is in the cache and synced to Drive (repro: "polyglot kept verbatim in cache: b'\xd9PK\x03\x04<script>alert(1)</script>'"). Not executed anywhere, low.
- Fix: `Image.open(buf, formats=("JPEG","PNG","WEBP"))`; `Image.MAX_IMAGE_PIXELS = 40_000_000` and `warnings.simplefilter("error", Image.DecompressionBombWarning)`; re-encode instead of storing original bytes.

### A3. ASS script injection through `subtitle_style.font`
- File: studio/spec.py:41 (`font: str`, no pattern); studio/ass.py:429 (f-string straight into the `Style:` line).
- Repro: t7_ass.py.
- Output:
  ```
  schema accepted newline-bearing font name
  Dialogue: 0,0:00:00.00,9:59:59.00,Main,,0,0,0,,SUBSCRIBE TO MY OTHER CHANNEL
  ffmpeg rc 0 ; non-black pixels in frame (injected line drawn?): 12612
  Style: Main,Inter, Bold,42.6667,&H004EC1F2,...            <- a comma in the font name also shifts every following style field
  ```
- Expected: font name validated. Actual: a pasted style can add arbitrary on-screen text for the whole video, or silently misalign every style field.
- Not exploitable beyond that: text goes to PIL for annotations/cards, ASS word text is cleaned (`{ } \`), the concat list and ass-filter paths only contain slugged names (held up below).
- Fix: `Field(pattern=r"^[A-Za-z0-9 ._-]{1,60}$")`.

### A4. Error text shown to the user leaks absolute paths and raw exceptions (low)
- app.py:20-27 returns `ERROR: {e}`; OSError and ffmpeg messages contain `/content/...` paths and the ffmpeg stderr tail (session.py:273 `r.stderr[-400:]`). No secrets are logged (grep for token/environ/getenv: nothing). Low.

---------------------------------------------------------------------------------------------------
## B. LICENCE RISK

### B1. The licence gate is self-declared: nothing ties `licence`, `source` or `id` to the URL, and channel_look.licences/sources are never enforced
- File: studio/spec.py:64-77 (Asset: `source`, `url`, `licence` are free), spec.py:73-76 (channel_look.sources/licences). `grep` for any reader of `look.licences` / `look.sources` in studio/: none. Only `search_*` filters licences, and the scene_plan path never goes through search.
- Repro: t3b.py.
- Output:
  ```
  asset {"source":"cleveland","id":"1985.35","url":"https://www.gettyimages.com/photo/stock-1234.jpg","licence":"CC0"}  -> validates, licence=CC0
  asset {... "source":"own","licence":"GENERATED"} -> validates
  no code reads channel_look.licences / .sources
  ```
  fetch_images then downloads it and rights.json records `cleveland / CC0` for a Getty URL.
- Expected: for non-"own" sources the host must belong to that source, and the asset must be one the app itself found (or re-verify against the source API by id); licence must be within channel_look.licences; "GENERATED" must be refused for any asset with a fetchable URL.
- Actual: one hallucinated or malicious JSON item from an AI assistant gives a non-free image a CC0 label, and the app's rights record and credits then assert it is CC0. This is the most important licence hole because the spec promises "Verified licence".
- Fix: host allowlist per source (same table as A1), reject `GENERATED` unless `source == "generated"`, enforce `look.licences` in `Session.set_section("scene_plan")`, and require `own` assets to carry an explicit `credit`/rights note.

### B2. Package credits are read from a possibly absent or stale rights.json; a CC-BY credit can be silently missing
- File: studio/session.py:282-285 (reads rights.json; never compares to scene_plan); rights.json only written by fetch_images (session.py:183), i.e. by a render.
- Repro: t8_pkg.py.
- Output:
  ```
  no render yet -> credits present? False | problems: ['no sources listed: ...']
  plan swapped to a different CC-BY image, no re-render -> new credit present? False | old credit still listed? True | problems: [same, no credit warning]
  ```
- Expected: a CC-BY asset in the plan without a credit line in the built description is a blocking problem. Actual: no warning at all.
- Fix: build the entries from `scene_plan` assets in `package_text` (no network needed), and add a problem for any plan asset missing from the credits.

### B3. credits_text dedups by (source, id) only
- File: studio/package.py:359-363.
- Repro: t8_pkg.py. Input: two entries, same `cleveland`/`1`, different url and licence (CC0 and CC-BY "Real Author"). Output: only `- A, cleveland, CC0. p1` is printed; the CC-BY credit is dropped.
- Combined with B1 (id is free text) the second asset's credit vanishes. Fix: key on the URL (or url+licence).

### B4. commons_licence accepts any label that merely starts with "public domain", "pd", "pd-", "pd " or "cc0"
- File: studio/assets.py:97-100.
- Repro: t3_lic.py.
- Output (labels I made up to show the rule, since Commons is unreachable from here):
  ```
  'Public domain in the US only' -> PD     'PD-USonly' -> PD     'PD-textlogo' -> PD     'PD-Russia-2008' -> PD
  'CC0-ish, non-commercial only' -> CC0    'cc0 but see description' -> CC0     'Public domainish (NC)' -> PD
  'CC BY-SA 4.0 or later' -> None (good)   'Copyrighted free use' -> None (good)   'CC0 1.0 Universal' -> CC0 (good)
  ```
- Also ignored: extmetadata `NonFree`, `Restrictions` (trademark, personality rights), `Copyrighted`. A PD-in-one-country or trademark-restricted file passes, and a worldwide monetised video needs worldwide PD.
- SUSPICION (cannot verify without Commons access): the exact short names Commons uses for US-only or logo PD templates. The code's prefix rule would pass them whichever way they are spelled.
- Also SUSPICION: a CC-BY credit line has no licence URL (extmetadata `LicenseUrl` is available); CC BY asks for a licence link.
- Fix: exact allowlist of short names; reject when `NonFree` is true or `Restrictions` is non-empty; add `LicenseUrl` to the credit.

### B5. Credit text is inserted unsanitised into the YouTube description
- File: studio/package.py:365-368. A `credit`, `title` or `creator` containing a newline plus `0:15 text` produces a fake chapter line; `<` `>` are not stripped (see D4/D5).

---------------------------------------------------------------------------------------------------
## C. DATA LOSS / STATE / CONCURRENCY

### C1. apply_paste is not all-or-nothing (the docstring says it is)
- File: studio/session.py:111-129. The dry run (114-120) checks the script paragraph count only; the scene_plan paragraph range is checked later inside set_section (104-106), after earlier items were applied. An invalid preset name or non-string name (C6) fails after the section is applied.
- Repro: t4_session.py. List = [subtitle_style named "Keep", script with edited paragraph 1, scene_plan paragraph 9].
- Output:
  ```
  error shown: ValueError scene_plan refers to paragraph 9 but the script has 2
  subtitle size now: 90 | presets: ['Keep']
  para1 text: CHANGED first paragr | audio_file before/after: audio/p01.wav None | audio status: queued
  ```
- Expected: nothing applied. Actual: style applied, preset written, script changed, and paragraph 1's finished audio discarded (re-generation costs GPU time), while the UI says only "ERROR: scene_plan refers to paragraph 9".
- tests/test_session.py:40-43 only covers the pydantic-validation phase, so this is untested.
- Fix: run every `set_section` pre-check (including scene_plan range, preset name slug) in the dry run, then apply; or snapshot sections, project and presets and roll back.

### C2. Render uses the live `self.dir` / `self.engine`, so opening another video during a render writes into the wrong video
- File: studio/session.py:225-252 (`self.timeline()`, `self.fetch_images()`, `self.engine.global_words()`, `self.dir` all read at different moments); `_attach` (44-57) swaps them with no render check.
- Repro: t6_switch.py (render A, open B while images are fetching).
- Output:
  ```
  render_state: done None /tmp/tmpo9bcyc11/channels/H/EP02_Bravo/draft.mp4
  EP01_Alpha []
  EP02_Bravo ['captions_draft.ass', 'draft.mp4', 'rights.json']
  out duration 3.54 A audio 3.54 B audio 7.23
  ```
  Alpha's timeline and rights.json were written into Bravo's folder; the status says `done`.
- Fix: capture `(dir, engine, project, sections)` at `render()` start and pass them to the job; refuse `open_video/new_video` while a render or the engine runs.

### C3. Opening or creating another video leaves the previous engine running and unstoppable
- File: studio/session.py:44-57 (no `request_stop` on the old engine; Stop/Pause buttons only talk to `S.engine`).
- Repro: t16_conc.py. Output: `old engine still generating after UI switched; state: done ; UI Stop button now targets video Two's engine`. The old engine kept consuming the GPU and writing its project.json, with no handle to stop it.
- Fix: stop (`request_stop("now")`) and join the old engine in `_attach`, or refuse the switch while running.

### C4. Sections that fail validation on open are reported once, then deleted by the next save
- File: studio/session.py:49-56 and 68-70 (`_save_sections` writes only `self.sections`).
- Repro: t5.py. Output: `dropped on open: ['render']` then after saving an unrelated section: `sections.json keys after unrelated save: ['subtitle_style']`. The user's invalid-but-recoverable `render` object is gone from disk while the info card still says it was "dropped".
- Fix: keep the raw dict of dropped sections and write it back (or to sections.rejected.json).

### C5. Corrupt sections.json: open_video raises, yet the session is already attached
- File: studio/session.py:46-53 (`json.load` after `self.dir/engine` assigned). Repro t5.py: `open error: JSONDecodeError ...` / `but session is attached to it anyway: dir set = True engine= True`. The next save overwrites the corrupt file with only the new section. Low.

### C6. Preset name handling after the section is already applied
- File: studio/session.py:124-125, spec.py:131 (`name` is not type-checked), store.py:279-282.
- Repro: t5.py. `name: 5 / ["a"] / {"x":1}` -> `AttributeError 'int' object has no attribute 'translate'` with render.crf already changed; `"!!!"` -> `ValueError preset needs ... letters or digits`, section already applied; `"Bold!"` then `"Bold?"` -> one preset `['Bold?']` (slug collision overwrites silently).
- Path traversal through preset names held up (`"../../etc/x"` slugs to a safe file name).

### C7. A stale episode.wav makes check_ready pass and the render ships mismatched audio and visuals (silent wrong video)
- File: studio/session.py:194-203 (only tests `os.path.exists(episode.wav)`), jobs.py:357-364 (`_offsets` only counts finished paragraphs), jobs.py:446-456 (episode.wav is only rebuilt at the end of a full run).
- Repro: t4_session.py. Generate, render fine (7.14 s). Edit paragraph 1 through the Script paste (audio queued again, as intended), do not regenerate, render.
- Output:
  ```
  ready check after edit (no regeneration): [('warn','scene 1: paragraph 1 does not exist or has no finished audio yet'), ('warn','scene 2: no image yet ...')]   <- warnings only
  spans: [(1, 0.0, 3.62)]            <- spans now start with the OLD paragraph 2 at t=0
  render state: done duration 3.62 (episode.wav on disk still holds OLD audio: 7.14 s)
  ```
  The video is the first 3.62 s of the OLD paragraph-1 audio with paragraph 2's images and captions, and it overwrites draft.mp4/final.mp4. The same happens with a paragraph whose audio flag is off, or after Redo.
- Expected: block. Fix: store in project.json a fingerprint of episode.wav (list of per-paragraph `fingerprint`s and durations) and have check_ready block on mismatch, on any flagged paragraph not `done`, and when `engine.state == "running"`.

### C8. redo / paragraph info with Number box = 0 hits the LAST paragraph; other out-of-range values give raw IndexError
- File: studio/app.py:88 (`gr.Number(1, precision=0)`), 194 and 206 (`int(n) - 1`), jobs.py:190-196 (negative index accepted), session.py:300.
- Repro: t4_session.py.
  ```
  info(-1): {'paragraph': 0, 'characters': 47}  (para 2 text len 47)
  audio status before redo(-1): ['done', 'done'] -> after redo(-1): ['done', 'queued']
  redo(99): IndexError list index out of range
  ```
  Typing 0 and pressing "Redo voice" silently discards the last paragraph's audio and bumps its seed. Clearing the box gives None -> TypeError.
- Fix: bounds-check `1 <= n <= len(paragraphs)` in Session and Engine.

### C9. SyncQueue (store.py) failure modes
All reproduced in t9_sync.py / t9b.py.
- (a) Lost update: `enqueue` is a no-op when the file is already pending (store.py:195-197) and the post-copy check only compares sizes (211). A same-size edit that lands during an in-flight copy is never re-copied. Output: `pending: [] | local: {"crf":22} | Drive: {"crf":18}`. The window is small for sections.json, larger for project.json while the engine saves every paragraph. (A different-size edit is caught by the size check and retried; that variant did NOT lose data.)
- (b) A file deleted locally after being queued is retried forever: `failed counter {'gone.png': 76849} state copying flush ok? False took 2.0s`. `flush(60)` then always burns its full 60 s and the info card shows "copying" for ever.
- (c) Only OSError is caught (216). Any other exception from `_copy` kills the sync thread silently: `thread alive: False pending ['a.txt']` with a traceback on stderr only; Drive stops syncing and the UI still shows drive_sync "copying".
- (d) Not atomic on Drive: `shutil.copy2(src, dst)` writes straight to the final name (210). An interrupted copy leaves a truncated file that looks final: `Drive project.json after failed copy: {"sch`, and `restore_project` then copies that truncated file back to local on the next start. Fix: copy to `dst + ".part"` then `os.replace`.
- (e) restore_project (store.py:259-274) overwrites a local file whose size differs from Drive's, so it can replace newer local data with older Drive data: `restored: ['sections.json'] -> local now: {"old":1}`. Mitigated because the notebook (make_app.py:40-44) only calls it when local project.json is absent; but the same condition means a partially restored folder (project.json copied before the runtime died again) is never completed on the next start. SUSPICION on that last point (read from code, not run).
- (f) SUSPICION (code read): the pending list is in memory only, so a kernel restart that keeps /content loses it; and make_app.py:47-48 builds a new SyncQueue plus a never-stopped thread per `open_video`.

### C10. The finished video is re-hashed and copied by Gradio every second (rtick); caches grow
- File: studio/app.py:285-289 (`timer.tick(rtick, ..., [rstat, video])` returns the output path every second while state is done).
- Repro: t13_tick.py. Output: `small mp4 (first) 0.54s`, `400MB mp4 (first) 3.92s`, `400MB mp4 (again, same file) 3.46s`, and two separate 400 MB copies in /tmp/gradio.
- A real final.mp4 of 1 GB means seconds of disk I/O per tick, tick backlog, and a full extra copy in /tmp/gradio per new render. Fix: return the path only once (store it in a gr.State and use `gr.skip()`/`gr.update()` when unchanged).

### C11. The shot-clip cache is thrashed by alternating draft and final renders
- File: studio/render.py:217-223 (prune everything not used by this job) with the W/H in clip_key (96-103).
- Repro: t14_cache.py. Output: `final: reused 0 of 1; draft: reused 0, deleted 1; final: reused 0, deleted 1; draft: reused 0, deleted 1`. The documented "a small edit re-renders only the changed shots" never holds across Draft then Final. Fix: prune per resolution, or keep both.
- SUSPICION (code read): a killed render leaves `render_*` work dirs (render.py:145, with 4K fit JPEGs) and `*.part.mp4` in the video folder; nothing sweeps them.

### C12. style_preview picks up a half-downloaded `.part` image
- File: studio/session.py:268 (`sorted(os.listdir(imgs))[0]`, includes `*.jpg.part` that fetch leaves after a kill). Repro t20_prev.py: `style_preview -> preview failed: ... Error opening input: Invalid data found`. Fix: filter on `.jpg/.png`.

---------------------------------------------------------------------------------------------------
## D. INPUT VALIDATION / WRONG OUTPUT AT THE app.py BOUNDARY

### D1. Script paragraph split only knows "\n\n"
- File: studio/app.py:181. Repro: t12_api.py through the real Gradio endpoint: `create ok: ... paragraph count after \r\n\r\n: 1`. Also `"a\n \nb"` and `"\n \n"` give 1 paragraph. A script pasted from Windows/Docs becomes a single 380-char-chunked blob with no per-paragraph scenes. Fix: `re.split(r"\n\s*\n", txt.replace("\r\n", "\n"))`.

### D2. Number box: None / NaN / float / negative / 0 / huge
- File: studio/app.py:76,180-186; studio/store.py:38-39 (`int(number)`).
- Repro: t10_input.py.
  ```
  number=None -> TypeError: int() argument must be a string, a bytes-like object or a real number, not 'NoneType'   (shown verbatim in the UI)
  number=1.9  -> OK EP01_Title        1.2 and 1 collide: "EP01 'Rome Rise' already exists"
  number=0 -> EP00_  number=-1 -> EP-1_Title   number=1e30 -> EP1000000000000000019884624838656_Title   nan -> ValueError cannot convert float NaN to integer
  ```
- Fix: validate a whole number 1..999 with a readable message.

### D3. "Open" with nothing selected: `ERROR: not enough values to unpack (expected 2, got 1)` (app.py:172). Gradio's Dropdown validation blocks forged values, so path traversal through Open does not work (held up).

### D4. No size caps on a new video
- studio/store.py:100,131 define 2000 paragraphs / 20000 chars, but only `validate_project` (import) uses them; `new_video` does not. Repro: t10_input.py: one 250k-char paragraph accepted, engine estimate `306 min`; 5000 paragraphs accepted.

### D5. Paste parser UX and tab mismatch
- File: studio/spec.py:130-135. An AI envelope with any extra key (`"comment"`, `"description"`) is treated as bare data when a tab default exists or reported as `root: missing "section" and "data"` otherwise, although both are present. Repro t5.py: `ERR: root: missing "section" and "data". ...` for `{"section":"render","name":"x","data":{},"comment":"hi"}`.
- The tab's default section is ignored when the paste is an envelope: a script envelope pasted into the Visuals box applied and reset audio (`['script: applied']`); `{}` in the Subtitles box silently resets every caption setting to defaults.

### D6. JSON Infinity is accepted for chapter times and breaks package_text
- File: studio/spec.py:223 (`at_s: float, ge=0`) with `json.loads` accepting `Infinity`; studio/package.py:331 `int(round(s))`.
- Repro: t5.py: `applied inf chapter` then `ERR OverflowError cannot convert float infinity to integer`. Fix: `allow_inf_nan=False`.

### D7. text_card titles overflow the frame
- File: studio/spec.py (Generated.title max_length=80), studio/generated.py:275 (no wrap). 80 chars measure 5630 px wide on a 1920 px frame; text is cut at both edges. Roughly >35 chars clips at 1080p. (Measured with the bundled font.)

---------------------------------------------------------------------------------------------------
## E. package.py (YouTube text)

All reproduced in t8_pkg.py:
- E1. Tags are not validated at all (spec.py:231): 600-char tag, a tag containing a comma, a tag `<script>` pass with `problems: []`. YouTube's total tag limit is 500 characters (from my knowledge of the Data API reference; I could not fetch it here).
- E2. Whitespace-only title `'   '` passes (min_length=1 counts spaces) with `problems: []`. `<` and `>` in title/description pass; the Data API rejects them (same source caveat).
- E3. A chapter title with a newline injects a chapter: title `"Intro\n0:15 Fake chapter"` -> description lines `0:00 Intro / 0:15 Fake chapter / 0:20 B / 0:40 C`.
- E4. Chapters beyond the video are not detected: package_text never passes `duration` to chapter_problems (session.py:285, package.py:340-349). Chapters at 600 s and 1200 s on a 3 s video -> only the "no sources" problem.
- E5. SUSPICION (units): length checks count Python code points (package.py:377,379). 3000 "é" = 3000 chars / 6000 UTF-8 bytes with no warning; 100 emoji = 100 chars / 200 UTF-16 units. The Data API reference describes the description limit in bytes and the title in characters (my recollection; unverified here). If the byte rule applies, non-ASCII credits (Rijksmuseum, Wellcome titles) can push a "4900 character" description over.
- E6. The 5000 / 100 checks are correct as written (`>` 5000, `>` 100, boundary not off by one), but nothing pins them (see tests, G).

---------------------------------------------------------------------------------------------------
## F. Estimates, info cards, messages

- F1. Overall progress never reaches 100% when any paragraph has audio switched off, even when state is "done" (jobs.py:113-119 counts the off paragraph in `total`). Repro t17_est.py: `state: done overall: 63% ['done','off','done']`. The episode is then built from 2 of 3 paragraphs with only a timeline warning.
- F2. `info(paragraph)["characters"]` counts the raw text including `[pause 5]` markers (26 for a 20-char sentence), not the spoken characters the estimate uses (session.py:301). Cosmetic.
- F3. Non-actionable messages seen in the UI: `int() argument must be ... NoneType`, `not enough values to unpack (expected 2, got 1)`, `list index out of range`, `AttributeError 'int' object has no attribute 'translate'`, `ERROR: scene_plan refers to paragraph 9 but the script has 2` (good) vs `root: missing "section" and "data"` (misleading).
- F4. Concurrency is otherwise sound where tested: 8 threads x 15 `apply_paste` calls gave no error, a valid sections.json and 120 presets; 5 simultaneous `render()` calls gave 1 start and 4 `a render is already running`.

---------------------------------------------------------------------------------------------------
## G. Tests that cannot fail (mutation results)

Method: mut.py / mut2.py copy the repo to /tmp/audit_app/mut/<id>, apply one change, run the relevant test files (mut.py) or the whole `tests/run_all.py` (mut2.py). "SURVIVED" means every test still passed with a deliberately broken implementation.

| Mutant (code under /tmp copy) | tests/test_assets.py | tests/test_spec.py | tests/test_session.py | whole suite |
|---|---|---|---|---|
| Drop 60 MB cap (assets.py:171) | SURVIVED | - | - | SURVIVED |
| Drop `im.load()` truncated-image check (assets.py:177) | SURVIVED | - | - | SURVIVED |
| Ignore HTTP status (assets.py:167) | SURVIVED | - | - | SURVIVED |
| JUNK list cut to coin/medal | SURVIVED | - | - | (not run) |
| AIC query licence filter removed (assets.py:50) | SURVIVED (canned `get` ignores params) | - | - | (not run) |
| Package description max 5000 -> 50000 (spec.py:229) | - | SURVIVED | SURVIVED | SURVIVED |
| Package title max 100 -> 1000 | - | SURVIVED | SURVIVED | SURVIVED |
| Scene `_exclusive` (generated xor asset) removed | - | SURVIVED | SURVIVED | SURVIVED |
| parse_paste envelope strictness removed | - | SURVIVED | - | SURVIVED |
| Crop `_inside` removed | - | SURVIVED | SURVIVED | killed by test_timeline.py |
| `len(desc) > 5000` -> `> 5001` / `>= 5000` (package.py:377) | - | - | SURVIVED | SURVIVED (test_package too) |
| Chapter gap `< 10` -> `< 9` (package.py:345) | - | - | SURVIVED | SURVIVED (test_package too) |
| Title `> 100` check removed (package.py:379) | - | - | SURVIVED | SURVIVED (dead code behind pydantic) |
| "a render is already running" guard removed (session.py:212) | - | - | SURVIVED | SURVIVED |
| `_cancel.clear()` removed (session.py:214) | - | - | SURVIVED | SURVIVED |
| info `audio_done` -> 0 | - | - | SURVIVED | SURVIVED |
| info `characters` -> 0 / `eta_s` -> 0 | - | - | SURVIVED | (not run) |
| Draft preset 480p ignored (session.py:230) | - | - | SURVIVED | SURVIVED |
| Script-count check removed in set_section (session.py:93) | - | - | SURVIVED | (redundant with the dry run) |

Killed as intended (the tests do their job): https-only check, BY-SA/NC/unknown licence mapping, Cleveland non-CC0 filter, AIC non-PD filter, Commons mime filter, credit HTML-unescape, cache reuse, rights_entry size, CC-BY credit required, extra=forbid, licence enum, missing-images render stop, scene-plan paragraph bound, sections.json/rights.json/preset enqueue and save, dropped-sections report, soft-image warning, outro, sources in description, style preview follows style.

Specific weak or vacuous assertions:
- tests/test_session.py:87-88 `i["paragraphs"] == 2 and i["render"]["state"] == "idle"` and `S3.info(0)["paragraph"] == 1`: the info card's audio_done, eta_s, characters and sync fields are never asserted (item 6 of the brief).
- tests/test_session.py:66-67 draft render: only `state == "done"` and duration are asserted; resolution, the draft preset and the file written are not.
- tests/test_session.py:40-43 "bad paste changes nothing" only exercises pydantic validation, not the apply phase (C1).
- tests/test_session.py has no test for double render, cancel, open-during-render (C2/C3), stale episode.wav (C7), package with no rights.json (B2).
- tests/test_assets.py:190 `assert not [... endswith(".part")]` is placed after only failing downloads, so by itself it cannot catch a leaked .part from a failure path (the success path does exercise it; the check is only half useful).
- tests/test_assets.py: `get=lambda *a, **k: canned` ignores request params, so the API-side licence filters (`cc0=1`, `is_public_domain`, `locations.license`) cannot regress visibly; only the second-layer result filters are tested. Commons gate cases (test_assets.py:203-204) contain no jurisdiction/logo PD labels (B4).
- tests/test_spec.py:34 `bad(..., "url")`: needle "url" matches the field path, so it only proves "some error on url"; no test for `http://` (allowed by schema) or for any host policy (A1/B1).
- Package boundaries: tests/test_package.py:17 uses 4990 chars plus credits (far over 5000), and 5000 vs 5001, the 10 s chapter gap at 9.9 vs 10.0, and the 100-char title are not pinned (mutants survive).

---------------------------------------------------------------------------------------------------
## Things I tried that held up

- Gradio file serving: `/gradio_api/file=secret.txt` (cwd), absolute paths, `/etc/passwd`, the videos root all returned 403 (`File not allowed`); `/file=` 404. (t11_gradio.py, Gradio 6.32.)
- Path traversal through titles, channels, preset names and asset ids: `title '../../../tmp/pwn'` -> `EP12_tmp_pwn` inside channels/Ch; `channel '../..'` -> refused; preset `"../../etc/x"` -> slugged; `_fname` for cached images is `[a-z0-9-]` plus a hash; `safe_join` guards project paths; Open with a forged `../..` value is rejected by Gradio's Dropdown validation (t12_api.py).
- file://, ftp://, gopher://, scheme-relative URLs are rejected by the schema; plain `http://` is refused by `fetch` unless `allow_http` (t1_fetch.py). (The hole is redirects/hosts, A1.)
- Filter injection into ffmpeg: caption text, labels and card titles are never put into filter strings (PIL or ASS-escaped `{ } \`); the concat list and `ass=` filter only receive slug-derived paths. The font name is the one exception (A3). (`ass_filter` escapes `'` in a way ffmpeg does not honour, but the inputs are slugged so I found no way to reach it.)
- Commons gate: `CC BY-SA 4.0 or later`, `CC BY-SA`, `CC BY-NC`, `CC BY-ND`, `GFDL`, `Fair use`, `Copyrighted free use`, `Attribution`, empty -> all blocked (t3_lic.py). `CC0 1.0 Universal` -> CC0 as expected. Cleveland non-"CC0" and AIC non-public-domain are filtered in code; Wellcome unknown licences dropped.
- Paragraphs that are only `[pause 3]`, `...`, emoji or `12:30` generate, report done and survive reopen (t19_edge.py).
- Concurrency: 8 threads of `apply_paste` (no corruption), 5 simultaneous `render()` (one starts) (t16_conc.py).
- Atomic JSON writes use temp + fsync + replace; presets and project files survive; fingerprinting discards audio edited during generation (jobs.py:298-305, read).
- Package arithmetic: `>5000` and `>100` are the right comparisons; chapter rounding cannot make a >=10 s gap display as <10 s (checked by reasoning: round(x+10) == round(x)+10 including ties).
- finder.py is not wired into the app (only tests import it), so the `contact_{id}.png` path pattern is not reachable from pasted JSON; even so `contact_../x.png` fails on a missing directory.
- No secrets are read, stored or logged by studio/ (grep).

Not checked: real Commons/Wellcome/AIC/Cleveland API replies (sandbox cannot reach them), the real voice/Whisper/alignment engine, Google Drive semantics, a real Colab proxy, YouTube's current limits.

---------------------------------------------------------------------------------------------------
## Top 10 (one line each)

1. C7  A stale episode.wav passes check_ready: after editing a paragraph and not regenerating, the render succeeds with old audio under new captions/images (session.py:194, jobs.py:360).
2. B1  Licence is self-declared: any URL with `source` "cleveland" + `licence` "CC0" (or "GENERATED") is downloaded and recorded as free; channel_look.licences/sources are never enforced (spec.py:64-77).
3. B2  package_text takes credits from rights.json, which is absent or stale until a render, so a CC-BY credit is silently missing from the description (session.py:282).
4. C2  Opening another video during a render writes the first video's timeline, captions and rights.json into the second video's folder and reports "done" (session.py:225-252).
5. C1  apply_paste is not all-or-nothing: a list that fails on item 3 has already changed styles, presets and the script, and discarded paragraph audio (session.py:111-129).
6. A1  assets.fetch has no host/IP policy and follows https->http and private-address redirects (SSRF; blind, plus an error-message port-scan oracle) (assets.py:159-166).
7. C9  SyncQueue: same-size lost updates, non-atomic Drive copies leaving truncated project.json, files retried forever, and a non-OSError silently kills the thread (store.py:194-237).
8. A2  Pillow accepts any format and 89-178 MP images: a 445 KB PNG costs 0.6-1.1 GB, 4 at once in the renderer; EPS reaches Ghostscript where installed (assets.py:175-180).
9. C4/C3  Invalid-on-open sections are erased by the next save, and switching videos leaves the old engine generating with no way to stop it (session.py:44-70).
10. D1/D2/C8  Input boundary: "\r\n\r\n" script becomes one paragraph; empty Number box shows a raw TypeError; Number 0 in "Redo voice" resets the last paragraph (app.py:181,186,206).

Honourable mentions: C10 (Gradio re-hashes the finished video every second), A3 (ASS injection via font), B4 (Commons prefix match), E1-E4 (tags, `<>`, newline chapter injection, chapters past the video end), G (test gaps).

Report file: /home/user/research/audit_app.md
