# 05. Security, Privacy & Storage Safety Audit

**Branch / Scope:** `GEMINI_REVIEW_POSSIBLE_BUGS` (`<sandbox-workspace>/YT`)  
**Audit Date:** 2026-12-14  
**Label Legend (per `AGENT_RULES.md` Rule 2):**
- **VERIFIED**: Directly observed in a primary source file opened or a command/test run executed in this audit.
- **REPORTED**: Found in `audit_notes/pass1/` or `audit_notes/pass2/` notes only; not independently re-verified in primary sources.
- **UNVERIFIED**: Not executed or not verifiable in this static/CPU-sandbox environment (e.g., live Colab/Gradio tunnel/FFmpeg runtime).

---

## 1. Scope & Verification Boundary

- **Lead Notes Reviewed (`VERIFIED`):** `audit_notes/pass1/P1-12.md`–`P1-15.md` and `audit_notes/pass2/P2-01.md`–`P2-20.md`.
- **Primary Files Opened & Verified (`VERIFIED`):**
  - App & Auth: `studio-app/studio/app.py`, `studio-app/studio/gate.py`, `studio-app/studio/login.html`, `studio-app/studio/audio_serving.py`, `studio-app/make_app.py`, `studio-app/make_full.py`
  - Storage & Backup: `studio-app/studio/store.py` (lines 1–250), `studio-app/studio/storage.py` (lines 1–1238), `studio-app/studio/storage_api.py` (lines 1–425), `studio-app/studio/backup.py`, `studio-app/studio/library.py` (lines 310–383), `studio-app/studio/library_api.py`, `studio-app/studio/package_api.py` (lines 300–345)
  - Network, Privacy & Subprocesses: `studio-app/studio/assets.py` (lines 1–250), `studio-app/studio/net.py`, `studio-app/studio/diag.py`, `studio-app/studio/settings_api.py` (lines 1–120), `studio-app/studio/visual/search.py`, `studio-app/studio/visual/job.py` (lines 80–130), `studio-app/studio/media.py` (lines 1–195), `studio-app/studio/media_api.py` (lines 1–60), `studio-app/studio/render.py` (lines 1–140, 230–335), `studio-app/studio/subtitle_api.py` (lines 310–350), `studio-app/studio/voice_api.py` (lines 515–590)
  - Tests: `studio-app/tests/test_storage_safety.py`, `studio-app/tests/test_storage_safety2.py`, `studio-app/tests/test_storage_safety3.py`, `studio-app/tests/test_gate.py`, `studio-app/tests/test_fix_3_file_routes.py`
- **Absent Requested Targets (`VERIFIED`):**
  - `studio-app/studio/server*.py`: Does not exist in `studio-app/studio/`.
  - `yt-dlp` / `yt_dlp`: Not present anywhere in `studio-app/studio/`.
- **Runtime Checks Executed (`VERIFIED`):**
  - `python3 tests/test_storage_safety.py`: 117 checks passed.
  - `python3 tests/test_storage_safety2.py`: 43 checks passed.
  - `python3 tests/test_storage_safety3.py`: 25 checks passed.
- **Not Executed (`UNVERIFIED`):** Live Gradio share-tunnel server, live Colab Drive FUSE mount, live FFmpeg/GPU execution, and Playwright browser suites.

---

## 2. Verified Strengths

### 2.1 Authentication, Gate & Bind/Launch Controls
- **Mandatory auth for public share tunnels (`VERIFIED`):** `studio/app.py:227-228` raises `ValueError` if `kw.get("share")` is truthy without a non-empty 2-tuple `(user, password)` in `login`. `studio/app.py:261` sets `ssr_mode=False` so Gradio's Node SSR proxy cannot sit in front of the ASGI gate.
- **Pure-ASGI HTTP + WebSocket gate (`VERIFIED`):** `studio/gate.py:76-104` intercepts both HTTP and WebSocket connections (closing unauthenticated WebSockets with code `4401` at `gate.py:80-83`). Only `/gradio_api/startup-events` (GET), `/healthz`, `/login`, and `/logout` are unauthenticated (`gate.py:85-97`).
- **Strong credential & session handling (`VERIFIED`):** Passwords are hashed on init with `hashlib.scrypt(n=2**14, r=8, p=1, dklen=32)` and a 16-byte random salt (`gate.py:14-15, 21-22`); plaintext passwords are not retained. Both username and password hash are compared with `hmac.compare_digest` (`gate.py:118-119`). Session tokens use `secrets.token_urlsafe(32)` and are stored in-memory only as SHA-256 hex digests (`gate.py:23, 126-127`). Cookie `vs_session` sets `HttpOnly; SameSite=Lax` and adds `; Secure` on HTTPS/WSS or `x-forwarded-proto: https` (`gate.py:50-52, 130`).
- **Brute-force lockout, CSP & open-redirect guard (`VERIFIED`):** `gate.py:10, 110-124` enforces a global exponential backoff lockout (`FAIL_LIMIT = 5`, `LOCK_BASE = 30` s doubling up to `LOCK_MAX = 900` s) with `429` + `Retry-After`. `POST /login` caps request bodies at 2,048 bytes (`gate.py:65-73, 107`). `GET /login` sets a strict CSP including `frame-ancestors 'none'` (`gate.py:90`), and `login.html:1-80` is self-contained with zero external assets. Redirect target `next` is restricted to relative `/...` paths excluding `//` and `\` (`gate.py:131-132`).
- **Ephemeral Colab password generation (`VERIFIED`):** `make_app.py:72` and `make_full.py:244` generate per-run passwords via `secrets.token_urlsafe(9)`.

### 2.2 Subprocess & Media Safety
- **Zero `shell=True` calls (`VERIFIED`):** Repo-wide search of `studio-app/studio/` found zero `shell=True` subprocess invocations (`subprocess.run` / `Popen` use argument lists across `diag.py`, `gif_core.py`, `jobs.py`, `media.py`, `render.py`, `session.py`, `settings_api.py`, `styles_lib.py`, `subtitle_api.py`).
- **FFmpeg / FFprobe untrusted-input hardening (`VERIFIED`):** `studio/media.py:31, 51, 70, 164, 181` passes `SAFE = ["-protocol_whitelist", "file"]` and `stdin=subprocess.DEVNULL`, strips audio and metadata (`-an -map_metadata -1`), and enforces container/codec allowlists (`_FORMATS`, `_STILL_CODECS`, `media.py:36-41`) plus size (`500 MB`), duration (`120 s`), dimension (`4096 px`), FPS (`60`), and GIF frame (`3600`) caps (`media.py:21-25, 125-140`) before decoding.
- **FFmpeg filtergraph path allowlist (`VERIFIED`):** `studio/render.py:83-94` validates `ass_path` and `fonts_dir` against `^[A-Za-z0-9_./+-]+$` before constructing `ass=...:fontsdir=...`.

### 2.3 Network, SSRF & Privacy / Secret Controls
- **No hardcoded secrets or personal PII (`VERIFIED`):** Primary files inspected contain zero hardcoded API keys, tokens, passwords, or personal email addresses.
- **SSRF IP & redirect validation (`VERIFIED`):** `studio/assets.py:166-181, 196-214` restricts downloads to `https` by default, resolves DNS via `socket.getaddrinfo`, rejects non-global IPs (`ipaddress.ip_address(...).is_global`), re-validates every redirect up to `MAX_REDIRECTS = 3`, enforces a `60 MB` streaming cap, and restricts decoding to `("JPEG", "PNG", "WEBP")`.
- **Contact email isolation (`VERIFIED`):** `studio/net.py:70-73, 149-150` attaches `wikimedia_contact` to `User-Agent` *only* for `wikimedia.org` / `wikipedia.org` hosts and ignores caller-supplied headers in `get_raw`. `studio/visual/job.py:104-105` scrubs `self.contact` to `<contact>` in persisted job errors.
- **Backup & diagnostics redaction (`VERIFIED`):** `studio/backup.py:23, 32` excludes `settings.json` (and dotfiles, `voices/`, `cache/`) from backup zips. `studio/diag.py:1-2, 44-45` never reads `settings.json`, drops log lines containing `"password"`, and replaces email addresses with `<email>`.
- **Notebook URL validation (`VERIFIED`):** `studio/settings_api.py:88-103` restricts `notebook_url` to `https://colab.research.google.com/` with no embedded username/password, non-443 port, or control/whitespace characters.

### 2.4 Path Confinement & Storage Durability
- **Path traversal & symlink guards (`VERIFIED`):** `studio/store.py:44-50` (`safe_join`) resolves `os.path.realpath` and rejects escapes outside `root`. `studio/media_api.py:24-31` (`safe_upload`) confines client upload paths to `upload_root()`. `studio/storage.py:127, 147, 376, 1064` ignores symlinks in `list_files`, `all_files`, `_remove_local`, and `file_path`. `studio/storage.py:729-738` (`_trash_dir`) rejects `.`, `..`, `/`, `\`, and `\x00` in `trash.json` `local` names.
- **Atomic writes & project import validation (`VERIFIED`):** `studio/store.py:93-123` uses `tempfile.mkstemp` + `fsync` + `os.replace`. `studio/store.py:160-209` (`validate_project`) validates types, numeric bounds (`_RANGES`), paragraph limits (`<= 2000`, `<= 20000` chars), and calls `safe_join("/project", af)` on `audio_file`.
- **Drive mount & archive/restore safety (`VERIFIED`):** `studio/storage.py:71-94` (`drive_ok`) checks non-overlapping `realpath`, `.voice_studio_drive` sentinel, and distinct `st_dev` / `os.path.ismount`. `archive_video` (`storage.py:389-449`) verifies read-back SHA-256 on Drive, re-checks `drive_ok` and `_unchanged` immediately before deletion, refuses to delete unknown/dot/conflict files (`storage.py:410-414`), and removes `project.json` first (`storage.py:365-367`). `purge` (`storage.py:931-950`) enforces `PURGE_DAYS = 30`, typed `"DELETE"` or title, and `"DELETE ONLY COPY"` when any file is unverified on Drive.

---

## 3. Verified Gaps, Bugs & Potential Vulnerabilities

### 3.1 Critical / High Severity
1. **Path Traversal & Arbitrary Directory Deletion in `library.undo_delete()` (`VERIFIED` — `studio/library.py:351-368`, `studio/library_api.py:29`):**
   - `library.undo_delete(shared, lid)` constructs `trash = os.path.join(_dir(shared), ".trash", lid)` at `library.py:353` without `store.safe_join` or path-separator/`..` validation (unlike `storage._trash_dir` at `storage.py:729-738`).
   - If an authenticated caller supplies a `lid` containing `..` pointing to any directory that contains an `item.json`, `library.py:368` executes `shutil.rmtree(trash, ignore_errors=True)` on that directory outside `.trash`.
   - **Remediation:** Validate `lid` with `store.safe_join(os.path.join(_dir(shared), ".trash"), lid)` and reject `/`, `\`, `..`, and `\x00`.

2. **`make_full.py` Passes `auth=` Instead of `login=` with `share=True` (`VERIFIED` — `studio-app/make_full.py:246-247`, `studio/app.py:227-228`):**
   - `make_full.py:247` calls `app.launch(..., share=True, auth=('studio', PASSWORD), ...)`. Because `app.launch()` expects `login=`, `auth=` is swallowed into `**kw` and `login` remains `None`, causing `app.py:227-228` to raise `ValueError`.
   - *Note:* `colab_full_test.ipynb` is also `REPORTED` in `P2-03.md:21` and `P2-11.md:14` to carry the same `auth=` call and omit the `fastapi<0.140` pin.

3. **No-Op Checksum Verification for Archived Videos in `storage.file_rows()` (`VERIFIED` — `studio/storage.py:1047-1049`):**
   - When `check_sha=True` (`sto_verify`) and the local file `lp = os.path.join(vdir, r["path"])` does not exist (as in an archived stub), `storage.py:1049` evaluates `sha256_file(rp) == (sha256_file(lp) if os.path.isfile(lp) else sha256_file(rp))`, comparing the Drive file's hash to itself rather than the manifest's `sha256`. Corrupted Drive files are therefore reported as `verified: True`.

### 3.2 Medium Severity
4. **Unconfined Client-Supplied File Paths in `voice_api.py` (`VERIFIED` — `studio/voice_api.py:523-527, 545-552, 563-565, 576-581`):**
   - `check_clip`, `transcribe_clip`, `check_words`, and `save_new_voice` accept `a.get("path")` directly and pass it to `os.path.isfile(path)`, `audio.read_wav(path)`, Whisper, and `voices.save_voice` without `media_api.safe_upload(path)` confinement to `upload_root()`. An authenticated client can read/transcribe/save `.wav` files from arbitrary filesystem paths outside Gradio's upload directory.

5. **Destructive Pre-Write Deletion in `backup._build()` & `package_api.make_zip()` (`VERIFIED` — `studio/backup.py:149-154`, `studio/package_api.py:312-317`):**
   - Both functions delete existing backup/package `.zip` files *before* creating and atomically renaming the new `.part` zip. Any failure during zip creation (e.g., disk full, I/O error) leaves the user with zero zips.
   - Additionally, `backup.collect()` (`backup.py:45`) skips video folders without a local `project.json`, silently omitting archived (Drive-only) videos from full backups.

6. **DNS Rebinding (TOCTOU) Window in `assets.check_url` / `assets.fetch` (`VERIFIED` — `studio/assets.py:166-181, 197`):**
   - `check_url()` resolves DNS via `socket.getaddrinfo` and checks `is_global`, then `requests.get()` performs a separate DNS resolution (acknowledged in `assets.py:167-168`). Safe while URLs come from trusted museum APIs, but vulnerable to DNS rebinding if arbitrary user URLs are ever fetched.

7. **Gradio `allowed_paths` & Dotfiles Exposure Risk (`VERIFIED` in `studio/app.py:259`; `REPORTED` in `P2-07.md:83, 121-122`):**
   - `app.py:259` adds `root`, `<shared>/library`, `<shared>/voices`, and `studio/fonts` to `allowed_paths`.
   - `P2-07.md:83, 121-122` reports that Gradio 6.32.0's `/gradio_api/file=` route serves dotfiles with `200 OK` (`UNVERIFIED` live here). If hidden state or credential files are placed under `root` or `<shared>/library` / `<shared>/voices`, they would be downloadable by any authenticated session (or unauthenticated when `login=None`).

8. **Auth Gate Edge Cases (`VERIFIED` — `studio/gate.py:19, 55-57, 94-97`):**
   - `GET /logout` (`gate.py:94-97`) accepts `GET` without an origin/CSRF check (allowing cross-site logout CSRF) and omits `; Secure` on the clearing `Set-Cookie` header.
   - `_same_origin` (`gate.py:55-57`) allows requests with no `Origin` header (`o is None`) and strips the scheme (`o.split(b"://", 1)[-1] == hd.get(b"host", b"")`), accepting `http://` origins even on HTTPS.
   - `public_extra=()` in `Gate.__init__` (`gate.py:19`) is unused.

9. **Unsafe Path Handling & Uncaught Timeout in `subtitle_api.true_frame()` (`VERIFIED` — `studio/subtitle_api.py:316-331`):**
   - `true_frame()` passes `assy` directly to `render.ass_filter(assy)` (`subtitle_api.py:325`) without `render.safe_copy`, causing `ValueError` whenever `S.dir` or `FONTS_DIR` contains spaces or special characters.
   - `subprocess.TimeoutExpired` (`timeout=60` at `subtitle_api.py:327`) is uncaught, and `assy` / `tmp` are not cleaned up on failure.

### 3.3 Low Severity / Test & Hardening Observations
10. **Storage Safety Test Assertions (`VERIFIED` — `tests/test_storage_safety.py:9, 87, 134`):**
    - `test_storage_safety.py:87` ends with `or True`, turning the directory-emptiness assertion into a tautology.
    - `test_storage_safety.py:134` uses `di[0]["purged"] is False or di[0]["local"] is False`, weakening the assertion.
    - `test_storage_safety.py:9`, `test_storage_safety2.py:8`, and `test_storage_safety3.py:8` mutate `storage.ALLOW_SAME_DEVICE = True` globally without `try/finally` restoration (relying on `run_all.py` subprocess isolation).

---

## 4. Unverified / Out-of-Scope Items
- Live Gradio `6.32.0` + `fastapi<0.140` server behavior, `/gradio_api/file=` dotfile serving, and Colab share-tunnel / Drive FUSE behavior (`UNVERIFIED`).
- `CORS` / FastAPI middleware defaults inside Gradio 6.32.0 itself (`UNVERIFIED` at runtime; no custom `CORSMiddleware` or `0.0.0.0` bind exists in `studio-app/studio/` — `VERIFIED` via grep).
