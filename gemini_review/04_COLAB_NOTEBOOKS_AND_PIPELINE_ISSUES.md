# 04 — Colab, Notebooks & External Pipeline Audit

- **Auditor:** Agent 4 (Colab, Notebooks & External Pipeline Auditor)
- **Branch:** `GEMINI_REVIEW_POSSIBLE_BUGS` (read-only audit; zero core project files modified)
- **Date:** 2026-12-14
- **Labeling Standard (`AGENT_RULES.md` Rule 2):** Every claim is tagged `VERIFIED` (observed directly in an opened primary file or command output), `REPORTED` (stated in secondary audit notes or external/historical logs inside docs), or `UNVERIFIED` (cannot be executed or confirmed in this CPU-only, non-Colab VM).

---

## 1. Verified Bugs in Notebooks, Generators & `deliver/`

1. **`make_full.py` / `colab_full_test.ipynb` Crashes Immediately on `SHARE = True` (`auth=` vs `login=`)** — `VERIFIED`
   - `studio-app/make_full.py:247` (and `studio-app/colab_full_test.ipynb` / `deliver/colab_full_test.ipynb` Cell 13) calls `app.launch(..., share=True, auth=('studio', PASSWORD), ...)`.
   - `studio-app/studio/app.py:225-228` defines `launch(..., login=None, ...)` and explicitly raises `ValueError("share=True needs a login (user, password), both not empty...")` whenever `share=True` and `login` is not a non-empty 2-tuple. Passing `auth=` leaves `login=None` and crashes immediately when `SHARE = True`.

2. **Stale Test Notebooks vs Their Generators (`colab_app_test.ipynb`, `colab_full_test.ipynb`, and `deliver/` Drift)** — `VERIFIED`
   - `studio-app/colab_app.ipynb` and `deliver/colab_app.ipynb` are byte-identical (`ac57a45b0427`) and match `studio-app/make_app.py`.
   - `studio-app/colab_full_test.ipynb` and `deliver/colab_full_test.ipynb` are byte-identical (`83a0acf928fb`), **but stale** vs `studio-app/make_full.py` (which imports `SETUP` from `make_app.py`): Cell 1 still runs `!pip install -q voxcpm soundfile gradio==6.32.0 pydantic psutil`, omitting `"fastapi<0.140"`, GPU/Python pre-checks, and the `constraints.txt` fallback.
   - `studio-app/colab_app_test.ipynb` (`45274f432481`) and `deliver/colab_app_test.ipynb` (`45ba57f83eca`) are **neither** up to date with `make_app.py` **nor** identical to each other: `studio-app/colab_app_test.ipynb` runs `!pip install -q voxcpm soundfile gradio==6.32.0 "fastapi<0.140" pydantic psutil`, whereas `deliver/colab_app_test.ipynb` omits both `"fastapi<0.140"` and `psutil` (`!pip install -q voxcpm soundfile gradio==6.32.0 pydantic`).

3. **`make_full.py` Cell 12 Emits Banned `proxyPort(7860)` Link & Legacy v2 Checklist** — `VERIFIED`
   - `studio-app/make_full.py:218-221` calls `output.eval_js("google.colab.kernel.proxyPort(7860)")` and renders a `target="_blank"` link—the exact pattern banned in `colab_app.ipynb` (`studio-app/tests/test_fix_7_notebooks.py:41` asserts `proxyPort` and `_blank` must not appear in `colab_app.ipynb` because it returns 404).
   - `studio-app/make_full.py:225-234` lists legacy v2 tabs (`Script / Voices / Subtitles / Visuals / Preview / Package`) and live archive search (`Pont du Gard`), which conflict with IA v3.1 and `studio-app/studio/app.py:92` (*"Archive search is switched off in this version"*).

4. **`make_app.py` / `colab_app.ipynb` Cell 8 `NameError` & Cells 7–8 Drive-Unmount Crash** — `VERIFIED`
   - Cell 3 (`studio-app/make_app.py:103`) calls `drive.flush_and_unmount()` in `finally:` when stopped.
   - Cell 6 (`studio-app/make_app.py:130`) instructs users: *"Press Stop on the launch cell first (cells run one after another), or use these before it."*
   - Neither Cell 7 (`studio-app/make_app.py:134`, executing `colab_smoke.py:80-96,112`) nor Cell 8 (`studio-app/make_app.py:138-139`) remounts `/content/drive` (unlike Backup Cell 4 at `make_app.py:111`). Running Cells 7 or 8 after stopping Cell 3 writes to an unmounted `/content/drive`.
   - Furthermore, running Cell 8 *before* Cell 3 (as Cell 6's *"or use these before it"* suggests) raises `NameError: name 'S' is not defined` because `S` is only bound in Cell 3 (`make_app.py:79,138`).

5. **`make_link.py` (`colab_link.ipynb`) Unkillable Timed-Out Daemon Thread** — `VERIFIED`
   - `studio-app/make_link.py:50-51` joins `th.join(900)` and marks `TIMEOUT after 900 s`, but leaves the daemon thread running and mutating shared global namespace `G` while the poller continues accepting new jobs.

6. **`make_acceptance.py` Tautology in Test F** — `VERIFIED`
   - `studio-app/make_acceptance.py:171` checks `bool(fn) and 'proxy test ok' != ''`, which always evaluates to `bool(fn)` regardless of whether the iframe actually rendered `"proxy test ok"`.

7. **`deliver/demo_scene_plan.json` Missing Paragraph 5** — `VERIFIED`
   - `deliver/demo_script.json` contains `6` paragraphs, whereas `deliver/demo_scene_plan.json` has `8` scenes covering paragraphs `[1, 2, 2, 3, 3, 4, 6, 6]`—omitting paragraph `5`.

---

## 2. Verified Bugs in Model Lifecycle & External Pipeline (`studio/`)

1. **`models._load_kind()` Leaves `self.status` Stuck on Load Failure** — `VERIFIED`
   - `studio-app/studio/models.py:81-92`: `finally: self.loading = None` clears `self.loading`, but if `self.loaders[kind]()` raises an exception, `self.status` remains stuck at `f"loading {kind}"` and `self.loading_t0` is never cleared.

2. **`models.checker` Property Has Hidden Side Effects** — `VERIFIED`
   - `studio-app/studio/models.py:60-62`: Unlike `model` and `aligner` (passive reads of `self._objs[...]`), accessing `models.checker` calls `self.get("checker")`, acquiring `self.lock`, mutating `last_used["checker"]`, and firing `on_use("checker")`.

3. **`modelload.ensure()` Single-Slot Concurrency Bug & Perpetual `elapsed_s`** — `VERIFIED`
   - `studio-app/studio/modelload.py:32-40`: `S.mload` is a single dict slot. Calling `ensure(S, "checker")` while `"voice"` is loading sees `running(S) == True`, skips starting `"checker"`, and returns `"voice"`'s loading status.
   - `studio-app/studio/modelload.py:20,43-49`: `_run()` mutates `S.mload["state"]` and `S.mload["error"]` without acquiring `_lk`, and `S.mload` is never cleared on `"done"`/`"error"`, so `_snap(S)` continues returning an ever-increasing `elapsed_s`.

4. **`script_step_api.create()` Triggers ~100s Model Reload Before Validating Inputs** — `VERIFIED`
   - `studio-app/studio/script_step_api.py:321-329`: `modelload.ensure(S)` runs at line 321 before `_check_new(S, root, a)` at line 327. Invalid form inputs still trigger a full background voice-model reload if unloaded.

5. **`voices_api._run()` Skips `textprep` & Misclassifies User Cancel as Error** — `VERIFIED`
   - `studio-app/studio/voices_api.py:251-262`: Passes raw `text` directly to `_tts(S, v)(text, ...)` without `textprep.prepare_paragraph()`, and does not catch `progress_hook.Cancelled` before `except Exception as e:`, marking user-stopped test/compare jobs as `status="error"`.

---

## 3. Colab Runtime, GPU & VRAM Fragility

1. **T4 12.7 GB Host RAM OOM (`SIGKILL` Exit 137) on Voice Reload & Warm-Up** — `VERIFIED` (documented in primary code/notes) / `REPORTED` (measurements)
   - `studio-app/studio/models.py:35-37` documents that without `gc.collect()` + `torch.cuda.empty_cache()` + `ctypes.CDLL("libc.so.6").malloc_trim(0)`, unloading `"voice"` leaked 1–2 GB host RAM per cycle (`1.2 -> 2.3 -> 4.5 GB`). `VERIFIED`
   - Even with `malloc_trim(0)` returning idle RSS to `~2.4 GB`, `notes/COLAB_CLI.md:30` reports that in the live app on a 12.7 GB Colab T4, reloading `"voice"` after an unload hit `12.0 GB` RSS (`0.4 GB` free) and was `SIGKILL`ed (`exit 137`) in `3/3` runs (`REPORTED`).
   - Mitigation in place: `studio-app/studio/idle.py:12` and `studio-app/studio/app.py:235` set `idle.NEVER_AUTO = ("voice",)` for real models (`models.real == True`), preventing idle auto-unload. Manual *"Free GPU memory"* (`storage_api.py:204-216`) still unloads `"voice"`, leaving manual unload + subsequent reload fragile on T4 (`VERIFIED`).
   - Background `adapters.warm_up()` (`studio-app/studio/adapters.py:98-100`) is **not called anywhere** in `studio/`; `notes/COLAB_CLI.md:26,36` reports that an attempted background warm-up thread after voice load also triggered `SIGKILL` (`exit 137`, n=1), so the ~25 s first-clip cold-start penalty remains (`VERIFIED` unused in code; `REPORTED` SIGKILL).

2. **`bfloat16` Performance Penalty on T4 & `optimize=False` Constraint** — `VERIFIED` (code/research) / `REPORTED` (benchmarks)
   - `studio-app/studio/models.py:124` loads `openbmb/VoxCPM2` with `load_denoiser=False, optimize=False`. `studio-app/studio/adapters.py:6-7` documents that `torch.compile` (`optimize=True`) was measured slower on T4 and raises `AssertionError` when inference runs from a background thread (`VERIFIED`).
   - `research/colab_warnings.md:30-37` verifies that `openbmb/VoxCPM2` defaults to `"dtype": "bfloat16"` with no `is_bf16_supported` guard and no `dtype=` kwarg in `from_pretrained()`. T4 (Turing `sm_75`) lacks native `bf16` tensor cores; secondary benchmarks report a ~4.3x slowdown vs `fp16` (`REPORTED`), though switching to `fp16` is untested and risks diffusion-loop glitches (`UNVERIFIED`).

3. **Colab Idle Timeouts, Policy Risks & No Background Execution on AI Pro** — `VERIFIED` (docs/research)
   - `research/colab_gradio.md:8-14,41-46`: Colab FAQ prohibits *"connecting to remote proxies"* and *"web service offerings not related to interactive compute"* across all tiers, and restricts *"bypassing the notebook UI to interact primarily via a web UI"* on free/zero-unit accounts.
   - `research/colab_gradio.md:14` (2026-09-22 Google blog): *"uninterrupted background execution"* is restricted to Google AI Ultra; AI Pro (`200 compute units/month`) has no background execution, so closing the browser tab stops the session (`VERIFIED` from blog quote; T4/L4 unit burn rate `1.87 / 2.33 units/h` is `REPORTED` in `P2-07.md:118` / `notes/yt-history-channel-notes.md`).
   - `studio-app/studio/app.py:76-79` replaced the old always-on `gr.Timer(1.0)` (which `research/login_colab_gif.md:27` proved caused 8 *"Could not parse server response"* toasts in 8 s on 502 tunnel replies) with hidden trigger buttons driven by the shell connection manager (`VERIFIED`).

---

## 4. Dependency & Environment Conflicts

1. **Unpinned Core Packages & Unverified `constraints.txt` Mechanism** — `VERIFIED`
   - `studio-app/make_app.py:30` sets `PKGS = ['voxcpm', 'soundfile', 'gradio==6.32.0', 'fastapi<0.140', 'pydantic', 'psutil']`. Only `gradio` and `fastapi` have version bounds; `voxcpm`, `soundfile`, `pydantic`, `psutil`, `torch`, `transformers`, and `datasets` are unpinned.
   - `make_app.py:29,31-38,88-91` implements a `constraints.txt` fallback and writes `VoxCPM_Studio/constraints.candidate.txt` via `pip freeze`, explicitly marked `# UNVERIFIED on Colab` (`VERIFIED`).

2. **Pre-installed `gcsfs` / `fsspec` Conflict (`voxcpm` -> `datasets<4,>=3`)** — `VERIFIED` (PyPI metadata in `research/colab_warnings.md:5-13`)
   - `voxcpm 2.0.3` requires `datasets<4,>=3`; `datasets 3.6.0` requires `fsspec[http]<=2025.3.0,>=2023.1.0`, downgrading Colab's `fsspec` from `2025.12.0` and triggering a `pip` dependency warning for pre-installed `gcsfs 2025.12.0`. Assessed harmless for `huggingface-hub` (`>=2023.5.0`), but `google.colab.drive` interaction with `fsspec` is `UNVERIFIED` (`research/colab_warnings.md:10`).

3. **Python 3.13 vs VoxCPM Declared 3.10–3.12 & CUDA 13.0 (`torch 2.14.1+cu130`)** — `VERIFIED` (code) / `REPORTED` (CLI GPU test)
   - `studio-app/make_app.py:14-18` hard-stops only `< (3, 10)` and prints a non-blocking note for `>= (3, 13)`. `notes/COLAB_CLI.md:18` reports `voxcpm 2.0.3` + `torch 2.14.1+cu130` installed and ran on Colab Python `3.13.16` (`REPORTED`).
   - `research/colab_warnings.md:45-49`: CUDA 13.0 keeps Turing (`sm_75`, T4), while `torch.cuda.get_arch_list()` and Colab's exact NVIDIA driver (`>= R580` required) were not checked (`UNVERIFIED`).

4. **Harmless Startup Warnings Documented in `research/colab_warnings.md`** — `VERIFIED` (code inspection)
   - `wav2vec2.masked_spec_embed MISSING` (`facebook/wav2vec2-base-960h`): unused in `eval()` mode when `mask_time_indices` is not passed (`studio-app/studio/adapters.py:88` calls `.eval()`).
   - `FutureWarning: torch.jit.script deprecated`: triggered by `@torch.jit.script def snake` in VoxCPM `audio_vae_v2.py`.
   - Unauthenticated HF Hub warning: anonymous per-IP rate limits (`3,000` resolver calls / 5 min) risk `429` on shared Colab IPs without `HF_TOKEN` in Colab Secrets.

---

## 5. Drive Sync, Resume & Configuration Pitfalls

1. **Unclosed File Handles Before `os.replace` on Buffered Drive FUSE** — `VERIFIED`
   - `studio-app/make_link.py:40,53` executes `json.dump(info, open(tmp, 'w'))` immediately followed by `os.replace(tmp, ...)` without a `with` context manager or `.flush()`/`.close()`. On Drive FUSE, renaming before flush/close risks truncated or empty JSON files. `make_app.py:224` and `make_acceptance.py:181` likewise omit context managers when writing notebooks.

2. **`takes._sig()` Drift on Drive Restore Causes Duplicate Take Records** — `VERIFIED`
   - `studio-app/studio/takes.py:43-45` computes `_sig(path)` as `f"{st.st_size}:{int(st.st_mtime * 1000)}"`. Because `store.restore_project` (`studio-app/studio/store.py:452-467`) and Drive FUSE sync can alter `mtime` on restored WAV files, `takes.sync()` sees a changed signature and creates duplicate take copies.

3. **Notebook Markdown vs Actual Restore & Folder Layout** — `VERIFIED`
   - `studio-app/make_app.py:56` tells users *"If Colab resets, run the notebook again: your videos are brought back from Drive automatically"*, whereas `make_app.py:62-63` and `studio/app.py:248-254` only restore the **last-opened** video automatically; other videos appear as `"On Drive only"` stubs and restore lazily on open.
   - `studio-app/make_app.py:53` states saved styles live in `VoxCPM_Studio/presets`, conflicting with IA v3 (`studio-app/studio/styles_lib.py:4-7`: `styles/{looks,subtitles,cards,diagrams}/`).
   - `studio-app/make_app.py:78` and `studio/settings_api.py:85` store `wikimedia_contact` and `notebook_url` in `VoxCPM_Studio/settings.json` on Drive, whereas `notes/COLAB_CLI.md` and `P2-03.md:38` note `guide/APP_REFERENCE.md` claims Wikimedia contact is asked again each session.

---

## 6. `UNVERIFIED` Runtime Aspects (No GPU, Drive Mount, or Colab Tunnel in This VM)

All live Colab/GPU/Drive runtime behaviors remain `UNVERIFIED` in this audit VM:
- **Colab App Launch & Tunnel (`colab_app.ipynb`):** Live `gradio==6.32.0` `share=True` + `login=('studio', PASSWORD)` ASGI gate (`gate.py`), `X-Forwarded-Proto` cookie `Secure` flag behind Gradio's tunnel, `hub.flush(300)` + `drive.flush_and_unmount()` on Cell 3 Stop, backup Cell 4 `serve_kernel_port_as_iframe(7861)` owner-isolation, and `constraints.txt` / `constraints.candidate.txt` round-trip (`make_app.py:29,47,109`).
- **Smoke Test & Diagnostics (`colab_smoke.py`, `diag.py`):** Live execution of `colab_smoke.py` (`SMOKE {...}` + `smoke_<date>.json` on Drive) and `diag_dump` (`make_app.py:133,138`).
- **GPU Model & Render Performance:** Real T4/L4 load times, actual VRAM drop on `unload("voice")`, `bfloat16` vs `fp16` RTF and audio quality on T4, `torch.cuda.get_arch_list()` / NVIDIA driver `>= R580` for `torch 2.14.1+cu130`, `ffmpeg` + `libass` + Inter font rendering speed, and large-file downloads (`final.mp4`, `package.zip`) over Gradio's share tunnel (`research/colab_warnings.md:37,49`, `P2-02.md:78`).
- **Colab CLI Untested Paths (`notes/COLAB_CLI.md:5,13-14,20`):** `colab drivemount`, `colab exec -f colab_full_test.ipynb`, and `playwright_shell4` `.sp-arc` race under slow Colab page loads.
- **Pipeline Skills & Voice Assumptions (`skills/02-narration-craft.md:161,166`, `skills/06-package.md:37,40`):** Prompt-continuation style pinning by ear, `(style)` voice-design prefix with cloned voices, YouTube `0:00` vs `00:00` chapter parsing, and YouTube AI disclosure on historical reconstructions.
