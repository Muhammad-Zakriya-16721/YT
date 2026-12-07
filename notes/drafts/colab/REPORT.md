# Track colab: Colab notebooks + app vs current official docs

Checked: origin/main **a0fe532** (2026-12-07 18:28 UTC). Read-only audit, no code changed. Branch `audit-colab-2026-12-07`.
Labels: VERIFIED = file:line or official URL quoted below; UNVERIFIED = no official source, or needs a real Colab run.
Sources (fetched 2026-12-07; dates as shown):
- [FAQ] https://research.google.com/colaboratory/faq.html (no page date; stored copy 2026-12-07)
- [DRIVEPY] https://github.com/googlecolab/colabtools/blob/main/google/colab/drive.py (stored copy 2026-11-24)
- [GSHARE] https://www.gradio.app/guides/sharing-your-app ; [GLAUNCH] https://www.gradio.app/docs/gradio/blocks (no version shown)
- [MDN-FA] https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors (modified 2026-08-27)
- [MDN-COOKIE] https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie (modified 2026-09-01)
- [MDN-CLIP] https://developer.mozilla.org/en-US/docs/Web/API/Clipboard_API (modified 2026-11-27)
- [PYPI] https://pypi.org/pypi/{gradio,fastapi,starlette,voxcpm}/json (read 2026-12-07)
- [UTIL] https://github.com/googlecolab/colabtools/blob/main/google/colab/output/_util.py (stored copy 2026-09-18; module docstring "Private utility functions.", so not a public contract)
Not reachable: `colab.research.google.com/notebooks/io.ipynb` returned only a sign-in stub; the colabtools `output/` folder listing refused (robots.txt). `files.upload/download` limits stay UNVERIFIED. Plain curl to google/gradio hosts is blocked by this sandbox's proxy; pages were read with the web-fetch tool.

## TOP 10

| id | sev | finding | cost |
|---|---|---|---|
| C1 | high | Main launch path (share link, use in a separate tab) matches what the FAQ says gets free-tier runtimes terminated | S (decision) |
| C2 | high | Backup "app inside this page" cell cannot work with the login on: login page forbids framing, cookie is Lax | S |
| C3 | high | Launch cell returns at once, so Colab's idle timeout applies while you work in the app tab | S |
| C4 | high | Closing cell never calls `drive.flush_and_unmount()`; "verified on Drive" only reads the local FUSE copy | S |
| C5 | high | Install line is not reproducible: `fastapi<0.140` + unpinned starlette 1.x, unpinned voxcpm (pulls torch/torchcodec) | S |
| C6 | medium | Login through the gradio.live tunnel never tested; Origin-vs-Host check could reject every login | S |
| C7 | medium | Server errors are invisible on Colab: `quiet=True`, no `debug`, no log file | S |
| C8 | medium | One Drive I/O error at start stops the whole app from launching | S |
| C9 | medium | `colab_full_test.ipynb` is stale: no fastapi pin | S |
| C10 | low | GPU checked only after the multi-minute install | S |

## Full ranked list

### C1 (high) Web UI on Colab vs FAQ disallowed list
- Ours: `studio-app/make_app.py:51-55` launches with `share=True` and tells the user to work in a NEW tab; `make_app.py:27-28`.
- Official [FAQ], VERIFIED quotes: disallowed on all managed runtimes: "connecting to remote proxies", "file hosting, media serving, or other web service offerings not related to interactive compute with Colab". Free tier / no positive compute-unit balance, "may be terminated at any time without warning": "bypassing the notebook UI to interact primarily via a web UI". And: "Users in our free of charge tier commonly experience runtime terminations when attempting to bypass the notebook UI and using a web UI on a Colab managed runtime for content generation."
- Gradio share links go through "the default FRP server at https://gradio.live" [GLAUNCH share_server_address]. Whether that counts as "connecting to remote proxies" is UNVERIFIED (FAQ names no tool).
- Already known: notes/yt-history-channel-notes.md:89,154,168 (keep a positive compute-unit balance). The share link was then adopted because proxyPort links 404 in a new tab (notes/ui_ideas.md:25). I respect that ruling; see Question Q1.
- Failure: free-tier runtime killed mid-generation; local files not yet copied are lost.
- Fix: notebook first cell states the plan requirement in one line; C3+C4 reduce loss when it happens.

### C2 (high) Backup iframe cell is dead whenever the login is on
- Ours: `make_app.py:57-60` says the iframe "also shows the login page first (same password)". But `studio/gate.py:90` serves /login with `frame-ancestors 'none'`, and `gate.py:130` sets the session cookie `SameSite=Lax`.
- Official: [MDN-FA] 'none' = "This resource may not be embedded." [MDN-COOKIE] Lax excludes "navigations inside <iframe> elements" and fetch() requests when cross-site.
- VERIFIED: the login page cannot render in any iframe. UNVERIFIED: the iframe's origin (colabtools source not readable), so whether the cookie would also be dropped depends on it being cross-site to colab.research.google.com.
- Failure: share link fails, user runs the backup cell, sees a blocked frame; no way in.
- USER ruling 2026-12-07 (Q2): option A with conditions: the no-login copy is its OWN instance, never `share=True`; the public share link keeps the login gate.
- What that means in code (proposal, not built): today the backup cell only frames the SAME instance (port 7860, share + gate). A no-login backup must be a separate `app.launch(..., share=False, login=None, server_port=7861)`. Two live instances on one project folder = two Sessions writing the same files (UNVERIFIED as safe), so the backup cell should first `demo.close()` the share instance (make_full.py:243 already does the reverse: close, then relaunch with share).
- Who can reach the Colab proxy URL: the only official sentence found is in [UTIL], docstring of the DEPRECATED `serve_kernel_port_as_window`: "The URL will only be valid for the current user while the notebook is open in Colab." The iframe helper creates nothing unless `google.colab.kernel.accessAllowed` is true ([UTIL] JS). No Colab doc states the proxy URL is reachable ONLY by the signed-in owner for the iframe path: **UNVERIFIED**. User decides whether the backup cell stays.
- USER-REPORTED (2026-12-07, real Colab, last test): the proxy links that open the app in a NEW tab did not open (error the user recalls as "420"; exact code UNVERIFIED); only `share=True` + login in a new tab worked. Matches [UTIL]: `serve_kernel_port_as_window` is "DEPRECATED; Browser security updates have broken this feature." and notes/ui_ideas.md:25 (proxyPort links 404). The IN-PAGE iframe did work on real Colab in round 2 (notes/yt-history-channel-notes.md:128, Test G, 2026-11): different path.
- USER TEST 2026-12-07 (real Colab, CPU runtime, tiny gradio echo app, screenshots in the project thread): (1) `share=False`, port 7861, `serve_kernel_port_as_iframe(7861)`: the app RENDERED inside the cell output (VERIFIED by screenshot); (2) its proxy URL `7861-...prod.r.colab.dev` opened in a new tab: "404 Not Found" (VERIFIED); (3) `share=True`: gradio.live link opened full-window in a new tab (VERIFIED). One cropped screenshot shows the echo working; which of the two pages it came from is not visible (UNVERIFIED). Not tested: GPU runtime, the real app, the login gate over gradio.live (C6 still open).
- Evidence (user screenshots, folder `evidence/`): `2026-12-07-1-inpage-iframe-7861.png` = share=False app rendered inside the cell; `2026-12-07-2-proxy-newtab-404.png` = the 7861 proxy URL in a new tab, 404 Not Found; `2026-12-07-3-share-true-cell.png` = share=True cell printing the gradio.live URL (the in-page box there still shows the 7861 app); `2026-12-07-4-share-link-fullwindow.png` = gradio.live link full window; `2026-12-07-5-echo-cropped.png` = echo working, page not identifiable.
- FINAL (user ruling + test): share link WITH login stays the primary way in (full window). Backup = in-page box only, as its OWN no-login instance (`share=False`, own port, close the share instance first), never a new-tab proxy link. Owner-only access of the in-page proxy stays UNVERIFIED (no official source).
- [GLAUNCH] also says: "When localhost is not accessible (e.g. Google Colab), setting share=False is not supported." Yet the share=False iframe run passed on real Colab 2026-12-02 (CLAUDE.md Status): works in practice, not supported on paper.

### C3 (high) Idle timeout runs while you use the app
- Ours: `make_app.py:52` `prevent_thread_lock=True`: the cell ends right after launch.
- Official [FAQ]: "Runtimes will time out if you are idle." "Idle timeouts only apply if code execution terminates." Idle length not published.
- VERIFIED (code + quote). Failure: user works in the share-link tab (no notebook activity), runtime idles out; unsynced files lost.
- Fix: last launch step keeps a cell executing, e.g. `try: demo.block_thread() finally: hub.flush(300); drive.flush_and_unmount()`. Stopping that cell = the safe close. Combine with C4 and C7.

### C4 (high) Drive writes not flushed at close; "verified" checks the local cache
- Ours: closing cell `make_app.py:61-65` only runs `hub.flush(300)` (copies into the /content/drive mount). No `flush_and_unmount` anywhere in studio-app (grep).
- Official [DRIVEPY]: `flush_and_unmount(timeout_ms=24*60*60*1000)`: "Unmount Google Drive and flush any outstanding writes to it." (runs `--push_changes_and_quit`).
- `storage.py:306-323` `_copy_verified` re-reads the file it just wrote through the mount to compare sha256. UNVERIFIED (inference): that read can be served from the FUSE local cache, so "on Drive" means "accepted by the mount", not "uploaded".
- Failure: user runs the last cell, sees "all copied: True", stops the runtime at once; outstanding uploads lost.
- Fix: closing cell adds `drive.flush_and_unmount()` and prints its result; UI wording "copied to Drive (upload finishes at close)". S.

### C5 (high) Install line is not reproducible
- Ours: `make_app.py:8` `pip install -q voxcpm soundfile gradio==6.32.0 "fastapi<0.140" pydantic psutil`.
- [PYPI] VERIFIED: gradio 6.32.0 needs `starlette<2.0,>=1.0.1`, `fastapi<1.0,>=0.115.2`. fastapi 0.139.0 (released 2026-07-01) needs `starlette>=0.46.0` (no upper cap). starlette latest 1.10.0 (2026-10-24). So the pin yields fastapi 0.139.x on starlette 1.10: a pair fastapi never shipped with. Works or not: UNVERIFIED. The original breakage (fastapi 0.165.1 + opentelemetry) is from the parked item, ORCHESTRATION_V3.md:81. fastapi latest is 0.165.2: whether it fixes that, UNVERIFIED.
- voxcpm unpinned: latest 2.0.3 (2026-05-11) requires `torch>=2.5.0`, `torchaudio>=2.5.0`, `torchcodec`, `gradio<7,>=6`, `funasr`, `modelscope>=1.22.0`, `datasets<4,>=3`. A new voxcpm release or a torchcodec that wants another torch can change the stack on the next run (UNVERIFIED whether it re-installs torch on current Colab).
- Fix: after the first good real-Colab run, save `pip freeze` and ship it as `constraints.txt` in the zip; install with `-c constraints.txt` and pin `voxcpm==2.0.3`. S.

### C6 (medium) Login over the share tunnel is untested; Origin check may block it
- Ours: `gate.py:55-57` login is refused unless the Origin host equals the Host header; `gate.py:108-109`.
- UNVERIFIED: what Host header the gradio.live FRP tunnel forwards. ORCHESTRATION_V3.md:56,59: session-1 login "stays unproven on Colab". If the tunnel rewrites Host (e.g. to localhost:7860), every login returns 403 "bad origin".
- Fix: first item of the real-Colab test; if it fails, also accept `X-Forwarded-Host`. S.

### C7 (medium) Server-side errors are invisible on Colab
- Ours: `make_app.py:52` `quiet=True`, no `debug`/`show_error`; no `logging` in studio/*.py (grep: none).
- Official [GLAUNCH] debug: "If running in Google Colab, this is needed to print the errors in the cell output."
- Failure: a 500 in the app tab; the user has nothing to copy to Claude.
- Fix: a rotating log file under the local folder (copied to Drive at close) or `debug=True` in the blocking cell from C3. S.

### C8 (medium) A Drive I/O error at start stops launch
- Ours: `storage.py:625-627` `os.listdir` on Drive with no try; called from `app.py:246` before `demo.launch`.
- Official [FAQ]: "Accessing items in any folder containing many items can cause errors like `OSError: [Errno 5] Input/output error`." "Google Drive operations can time out..."
- Failure: one flaky Drive listing = no app at all, instead of "Drive videos could not be listed".
- Fix: catch OSError per channel, show a banner, continue. S.

### C9 (medium) Committed full-test notebook is stale
- `studio-app/colab_full_test.ipynb:22` installs without `"fastapi<0.140"`; generator `make_full.py:5` imports SETUP from `make_app.py:8`, which has it. Notebook last built d0acc25 (2026-12-04), make_app changed f0a0e95 (2026-12-07).
- Fix: rebuild with `python3 make_full.py` at the next Colab checkpoint (MAIN's job). S.

### C10 (low) GPU checked after the long install
- Ours: `make_app.py:8` install runs first, GPU assert at `make_app.py:20`; notebook metadata asks for T4 (`make_app.py:147`).
- Official [FAQ]: "The types of GPUs and TPUs that are available in Colab vary over time." "Colab resources are not guaranteed".
- Fix: `nvidia-smi` check as the first line of SETUP. S.

### C11 (low) make_full SHARE cell uses Gradio's own auth, not the gate
- Ours: `make_full.py:247` `auth=('studio', PASSWORD)`; make_app uses `login=` (gate).
- Official [GSHARE]: built-in auth "does not offer robust security features..."; it needs third-party cookies, "not the case by default for Safari or for Chrome Incognito Mode".
- Fix: same `login=` as make_app. S.

### C12 (low) Clipboard inside the iframe: fallbacks present, grant unknown
- Official [MDN-CLIP]: "The HTTP Permissions-Policy permissions clipboard-read and clipboard-write must be granted for <iframe> elements that access the clipboard." Firefox/Safari: writing needs transient activation.
- VERIFIED [UTIL]: `serve_kernel_port_as_iframe` sets `iframe.allow` to a list that includes 'clipboard-read' and 'clipboard-write'. Share-link tab is top-level https, so not affected either.
- Ours: every API call also has a manual fallback: `inspector.js:354`, `look_page.js:56-61`, `prompts_page.js:205-207`, `script_page.js:83`, `media_cards.js:19-22`, `scenes_page.js:375-380`; image paste uses the paste event (`scenes_page.js:582`). No fix needed.

### C13 (low) 500 MB uploads through the tunnel unproven
- Ours: `app.py:262` `max_file_size="500mb"`; `media.py:21`. [GLAUNCH] "If None, no limit is set." Tunnel request limits: no official source found, UNVERIFIED.
- Fix: one 300 MB upload in the Colab test. S.

### C14 (low) Flat Drive folder can pass 10k items
- Ours: `library.py:262,281` every Library file (+ poster) in one `library/files/` folder on Drive.
- Official [FAQ]: "each folder should not contain more than ten thousand items."
- Failure: around 5,000 items with posters, listing/mount errors. Far off. Fix later: shard by sha prefix. M.

### C15 (low) Data passes through gradio.live
- [GSHARE]: share servers "are only a proxy... and do not store any data". Voice samples and videos still transit a third party. Self-hosted FRP is possible ([GSHARE]). Info only.

OK (checked, no finding): gate session 12 h (`gate.py:9`) matches the free 12 h max ([FAQ] "at most 12 hours"); share links last 1 week ([GSHARE]); `drive.mount` default timeout 120 s and "already mounted" handling ([DRIVEPY]) are fine for a re-run; `mark_drive` uses `os.path.ismount` (`storage.py:60`).

## Questions for the user (rulings I will not override)
- Q1: Do you keep a paid plan with a positive compute-unit balance when using the share link? If not, C1 is the top risk of the whole setup.
- Q2: ANSWERED 2026-12-07: (a) separate no-login instance, never share=True; share link keeps the gate. Open part: owner-only access of the proxy URL is UNVERIFIED (see C2); user decides whether the backup cell stays.
- Q3: `library.py:345-347` deletes Library files from Drive for good after one day in `.trash`. Rulings for videos and styles say the Drive copy is never deleted. Is the Library meant to differ?

## Ideas (proposals only; nothing built)
1. "Close safely" cell = `hub.flush` + `drive.flush_and_unmount()` + `demo.close()`, with one clear result line. S, low risk.
2. Blocking launch cell (C3) that also prints server errors (C7); interrupt = safe close. S, low risk (user must not run other cells meanwhile).
3. `constraints.txt` from a working Colab `pip freeze`, shipped in the zip (C5). S, low risk.
4. Pre-flight first cell: GPU type, Drive mounted, settings.json present, plan reminder, in 5 s before any install. S, low.
5. App header shows "runtime up for X h" (Colab does not publish exact limits, [FAQ]), warning at 11 h on free tier. M, low.
6. Colab test sheet items from this report: login over share link (C6), iframe backup (C2), 300 MB upload (C13), clipboard in iframe (C12), close-and-reopen data check (C4). S, none.
