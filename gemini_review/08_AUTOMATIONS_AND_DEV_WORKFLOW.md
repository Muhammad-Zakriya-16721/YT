# 08 — Automations, CI/CD & Dev Workflow Audit

**Branch:** `GEMINI_REVIEW_POSSIBLE_BUGS` (`VERIFIED`: `git status -sb`)
**Scope:** `.gitignore`, `studio-app/tests/run_all.py`, `studio-app/tests/playwright_*.py`, `studio-app/tests/shots_*.py`, `studio-app/README.md`, `studio-app/make_*.py`, `studio-app/studio/app.py`, `.github/` (absent), and Python/setup manifests (absent).

---

## 1. Current State & Root-Cause Findings

### 1.1 Missing CI, Dependency, and Pre-Commit Infrastructure
- **No `.github/` directory or workflows:** `[VERIFIED]` There is no `.github/` directory in the repository root (`ls -la .github/` returned not found). No automated CI checks run on push or pull request.
- **No `requirements.txt`, `pyproject.toml`, `setup.py`, `package.json`, or `Makefile`:** `[VERIFIED]` Repository search found none of these files; the only dependency/version pin in code is `gradio==6.32.0` inside `studio-app/make_app.py` (and `voxcpm`, `soundfile` in `studio-app/make_acceptance.py`). Local VM inspection shows `Python 3.11.2`, `ffmpeg 5.1.9`, `Pillow 11.1.0`, `Gradio 6.32.0`, and `playwright` installed `[VERIFIED]`.
- **No pre-commit configuration:** `[VERIFIED]` No `.pre-commit-config.yaml` exists in the repository root.

### 1.2 Test Runner (`studio-app/tests/run_all.py`)
- **Excludes all 32 Playwright suites:** `[VERIFIED]` `studio-app/tests/run_all.py` (lines 4–9) globs only `test_*.py` (`105` files) and never executes `playwright_*.py` (`32` files) or `shots_*.py` (`3` files).
- **Strictly sequential execution:** `[VERIFIED]` `run_all.py` (lines 4–8) runs each `test_*.py` one at a time via `subprocess.run([sys.executable, f], capture_output=True, text=True)` with no `ProcessPoolExecutor`, no sharding, and no per-test timeout.

### 1.3 Playwright Suites: Browser Launch, Ports, Screenshots, and Timeouts
- **Reported timeouts:** `[REPORTED]` 17 Playwright suites timed out in prior review runs.
- **Hardcoded Chromium binary path (32/32 `playwright_*.py`, 3/3 `shots_*.py`):** `[VERIFIED]` Every single `playwright_*.py` file (`32/32`) and `shots_*.py` file (`3/3`) hardcodes `executable_path="/opt/pw-browsers/chromium"` (e.g., `playwright_home.py:58`, `playwright_shell.py:36`, `playwright_package.py:28`, `playwright_render.py:33`). None (`0/32`) read an environment variable for the browser binary. On this VM, `/opt/pw-browsers/chromium` does not exist (`No such file or directory`), whereas `/usr/bin/chromium` and `/usr/bin/google-chrome` are present `[VERIFIED]`.
- **Fixed and colliding ports (0/32 use dynamic ephemeral ports):** `[VERIFIED]`
  - `0/32` `playwright_*.py` files use `socket` to bind port `0`.
  - `8/32` files hardcode `server_port` directly in code (`playwright_picks_bugs.py`: `7891`, `playwright_media.py`: `7893`, `playwright_shell.py`: `7894`, `playwright_fix.py`: `7895`, `playwright_script.py`: `7896`, `playwright_qol.py`: `7897`, `playwright_qol_import.py`: `7898`, `playwright_ui_a.py`: `7898` — direct collision on `7898`).
  - `24/32` files read inconsistent per-suite environment variables (`VS_PORT`, `CARD_PORT`, `DIAGRAM_PORT`, `GIF_PORT`, `LOOK_PORT`, `PK_PORT`, `RN_PORT`, `REV_PORT`, `VOICE_PORT`, etc.) with fixed defaults (`7881`–`7963`) that also overlap with the hardcoded ports above (e.g., `7893`, `7895`, `7897`). Docstrings explicitly warn: `suites run ONE AFTER ANOTHER`.
- **Screenshots written into git-tracked `studio-app/design_shots/`:** `[VERIFIED]`
  - `6/32` `playwright_*.py` files (`playwright_home.py`, `playwright_inspector.py`, `playwright_library_settings.py`, `playwright_script_step.py`, `playwright_shell3.py`, `playwright_storage.py`) and `2/3` `shots_*.py` files (`shots_inspector.py`, `shots_v324.py`) default their screenshot output directory to `studio-app/design_shots/...` when no CLI `OUTDIR` argument is passed.
  - `studio-app/design_shots/` is **not** in `.gitignore` and currently contains **763 git-tracked files** (**757** media files) consuming **127 MB** on disk `[VERIFIED]`.
- **2,419 `time.sleep()` calls & sequential wait bottlenecks:** `[VERIFIED]`
  - Across the `32` `playwright_*.py` files, there are **2,362** `time.sleep(...)` calls (**1,738.9 s** / ~29.0 min of pure unconditional sleep from `2,349` constant-argument calls, plus `13` variable-argument calls).
  - Adding the `3` `shots_*.py` files (`shots_hardening.py`: `2`, `shots_inspector.py`: `33`, `shots_v324.py`: `22` = **57** calls) yields **2,419** `time.sleep()` calls total. Across all `147` files in `studio-app/tests/*.py`, there are **2,502** `time.sleep()` calls (**1,919.5 s** constant sleep sum).
  - Heaviest `playwright_*.py` offenders (`time.sleep` count / constant seconds):
    - `playwright_voice.py`: `202` calls (`143.3s`)
    - `playwright_script_step.py`: `190` calls (`203.2s`)
    - `playwright_gif.py`: `137` calls (`79.1s`)
    - `playwright_styles.py`: `130` calls (`63.7s`)
    - `playwright_shell3.py`: `121` calls (`82.1s`)
    - `playwright_inspector.py`: `118` calls (`61.0s`)
    - `playwright_storage.py`: `116` calls (`117.6s`)
    - `playwright_look.py`: `109` calls (`97.1s`)
    - `playwright_card.py`: `101` calls (`50.7s`)
    - `playwright_diagram.py`: `100` calls (`54.8s`)
  - Compounding factors: each suite cold-starts its own Gradio server (`studio/app.py:225` `launch()`), seeds fixtures (e.g., `home_fixture.build(PORT, extra=92)` builds 100 videos and runs `voice_all()`), launches a fresh Chromium process, and runs multi-viewport `shot()` loops (`1100`, `1440`, `1920`) with `time.sleep(0.8)` + `0.2` + `0.6` per capture (`playwright_home.py:35-38`).

### 1.4 `.gitignore` Gaps
`[VERIFIED]` `.gitignore` contains only 11 lines (`__pycache__/`, `*.pyc`, `.pytest_cache/`, `*.zip`, `*.mp4`, `*.wav`, `*.mp3`, `*.safetensors`, `.env`, `studio-app/settings.json`). It does **not** ignore `studio-app/design_shots/`, test screenshot output folders, `.ruff_cache/`, `.venv/`, or `*.log`.

---

## 2. Concrete Automations to Implement

### 2.1 GitHub Actions CI Workflow (`.github/workflows/ci.yml`)
Split CI into a fast Python unit matrix and a sharded headless Playwright matrix. `[VERIFIED]` `studio-app/studio/*.py` uses `PIL.Image.LANCZOS` and `ImageFont`/`textbbox` (`annotate.py`, `cards.py`, `gif_core.py`, `media.py`, `render.py`) and FFmpeg filters `ass=`, `loudnorm`, `zoompan`, `libx264`, `aac` (`ass.py`, `gif_core.py`, `media.py`, `render.py`), which require `Pillow>=10.0,<12` and `ffmpeg>=6.0` (standard in `ubuntu-24.04` `apt`).

```yaml
name: Studio CI

on:
  push:
    branches: [main, GEMINI_REVIEW_POSSIBLE_BUGS]
  pull_request:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

jobs:
  unit-tests:
    runs-on: ubuntu-24.04
    strategy:
      fail-fast: false
      matrix:
        python-version: ["3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
          cache: pip
      - name: Install system deps (FFmpeg 6+)
        run: sudo apt-get update && sudo apt-get install -y --no-install-recommends ffmpeg
      - name: Install Python deps
        run: |
          python -m pip install --upgrade pip
          pip install gradio==6.32.0 "Pillow>=10.4,<12" numpy requests pydantic ruff
      - name: Lint & syntax check
        run: |
          python -m compileall -q studio-app/studio studio-app/tests
          ruff check studio-app/studio studio-app/tests
      - name: Run unit test suite
        working-directory: studio-app
        run: python3 tests/run_all.py

  playwright-e2e:
    needs: unit-tests
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    strategy:
      fail-fast: false
      matrix:
        shard: [1, 2, 3, 4]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: pip
      - name: Install system deps & Playwright Chromium
        run: |
          sudo apt-get update && sudo apt-get install -y --no-install-recommends ffmpeg
          pip install gradio==6.32.0 "Pillow>=10.4,<12" numpy requests pydantic playwright
          python -m playwright install chromium --with-deps
      - name: Run Playwright shard ${{ matrix.shard }}/4
        working-directory: studio-app
        env:
          PW_SHOT_DIR: ${{ runner.temp }}/pw_shots
        run: python3 tests/run_playwright.py --shard ${{ matrix.shard }}/4 --jobs 2
      - name: Upload failure screenshots
        if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: pw-shots-shard-${{ matrix.shard }}
          path: ${{ runner.temp }}/pw_shots
          retention-days: 7
```

---

### 2.2 Pre-Commit Checks (`.pre-commit-config.yaml`)
Catches syntax errors, lint issues, schema regressions, accidental `settings.json` / secret commits, and large screenshot additions locally before push.

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-ast
      - id: check-json
      - id: check-yaml
      - id: detect-private-key
      - id: check-added-large-files
        args: ["--maxkb=500"]

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.4
    hooks:
      - id: ruff
        args: [--fix]

  - repo: local
    hooks:
      - id: studio-schema-and-spec-checks
        name: Studio schema & spec fast checks
        entry: bash -c 'cd studio-app && python3 tests/test_schemas.py && python3 tests/test_spec.py'
        language: system
        pass_filenames: false
        files: ^studio-app/(studio|tests)/.*\.py$

      - id: forbid-tracked-design-shots
        name: Block new screenshots in studio-app/design_shots/
        entry: bash -c 'echo "Do not commit generated screenshots to studio-app/design_shots/"; exit 1'
        language: fail
        files: ^studio-app/design_shots/
```

---

### 2.3 Playwright Runner & Suite Improvements

Create a shared helper `studio-app/tests/pw_common.py` and a sharded runner `studio-app/tests/run_playwright.py`:

1. **Env-var browser path (`launch_chromium`):**
   - Replace hardcoded `executable_path="/opt/pw-browsers/chromium"` across all `32` `playwright_*.py` and `3` `shots_*.py` files with a shared helper:
     ```python
     def launch_chromium(pw):
         exe = os.environ.get("PW_CHROMIUM_PATH") or os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
         if not exe and os.path.exists("/opt/pw-browsers/chromium"):
             exe = "/opt/pw-browsers/chromium"
         kw = {"args": ["--no-sandbox"]}
         if exe:
             kw["executable_path"] = exe
         return pw.chromium.launch(**kw)
     ```
   - Allows Playwright's managed Chromium in CI (`exe=None`), `/opt/pw-browsers/chromium` in Colab/containers, or `/usr/bin/chromium` via `PW_CHROMIUM_PATH`.
2. **Dynamic ephemeral ports (`free_port`):**
   - Replace hardcoded `7891..7898` and per-suite env var defaults with `free_port()` (binding `127.0.0.1:0` with `socket.SOCK_STREAM`) unless `VS_PORT` is explicitly set. Eliminates the `7898` collision (`playwright_qol_import.py` vs `playwright_ui_a.py`) and unblocks parallel execution.
3. **Output-dir isolation:**
   - Change the `6` `playwright_*.py` and `2` `shots_*.py` files that default `OUT` to `studio-app/design_shots/...` so they default to `os.environ.get("PW_SHOT_DIR") or tempfile.mkdtemp(prefix="vs_shots_")`. Keep `sys.argv[1]` override for intentional visual-review captures.
4. **Sharding & parallel runner (`run_playwright.py` + `run_all.py`):**
   - Update `run_all.py` to support `--jobs N` via `concurrent.futures.ProcessPoolExecutor` and per-suite timeouts (e.g., `timeout=60` for `test_*.py`).
   - Add `run_playwright.py --shard K/N --jobs J --timeout 180` to run `playwright_*.py` in parallel across ephemeral ports with deterministic modulo sharding (`idx % N == K - 1`).
5. **Replace `time.sleep()` with event-driven `wait_for`:**
   - Prioritize the top 10 suites accounting for `1,250` of the `2,362` `time.sleep()` calls (`playwright_voice.py`, `playwright_script_step.py`, `playwright_gif.py`, `playwright_styles.py`, `playwright_shell3.py`, `playwright_inspector.py`, `playwright_storage.py`, `playwright_look.py`, `playwright_card.py`, `playwright_diagram.py`):
     - Navigation/route changes (`go(pg, ...)`): replace `time.sleep(t)` with `pg.wait_for_function("(p) => Studio.view().page === p", arg=page)` or `pg.wait_for_selector(...)`.
     - Popovers/modals/drawers: replace `time.sleep(0.5..1.0)` with `pg.locator(sel).wait_for(state="visible")` / `state="hidden"`.
     - Viewport resize (`shot()`): replace `time.sleep(0.8)` + `time.sleep(0.2)` + `time.sleep(0.6)` with `pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")`.
     - Server readiness: poll `GET /healthz` (`studio/app.py:226`) with a 50 ms backoff instead of fixed sleeps.

---

### 2.4 Repository-Hygiene Automations
- **`.gitignore` additions:**
  ```gitignore
  studio-app/design_shots/
  .ruff_cache/
  .venv/
  *.log
  ```
- **Untrack `studio-app/design_shots/` (user-confirmed):** Removing the `763` tracked files (`127 MB`) from git index via `git rm -r --cached studio-app/design_shots/` (preserving local files if needed, or moving reference baselines to release artifacts) immediately cuts repo checkout size.
- **Pin dependencies in `studio-app/requirements.txt` and `studio-app/requirements-dev.txt`:**
  - `requirements.txt`: `gradio==6.32.0`, `Pillow>=10.4,<12`, `numpy`, `requests`, `pydantic`.
  - `requirements-dev.txt`: `-r requirements.txt`, `playwright`, `ruff`, `pre-commit`.
- **Clean up `make_zip.py` / `build` artifacts:** Keep `studio-app/voice-studio-core.zip` out of git (`*.zip` is already in `.gitignore` `[VERIFIED]`) and add a CI check verifying `python3 studio-app/make_zip.py` succeeds without bundling `tests/` or `settings.json`.

---

## 3. Verification Summary & Unverified Items
- **What was verified directly:** `.gitignore`, `studio-app/tests/run_all.py`, `studio-app/README.md`, `studio-app/make_zip.py`, `studio-app/studio/app.py`, `studio-app/tests/insp_common.py`, `studio-app/tests/home_fixture.py`, `studio-app/tests/test_check.py`, and static analysis across all `32` `playwright_*.py`, `3` `shots_*.py`, `105` `test_*.py`, and `studio-app/studio/*.py` files.
- **What was NOT run / remains `[UNVERIFIED]`:**
  - Did not execute the `32` `playwright_*.py` suites (blocked by missing `/opt/pw-browsers/chromium` and not modifying core files per review rules).
  - Did not execute `studio-app/tests/run_all.py` (`105` `test_*.py` files) to measure live wall-clock runtime.
  - Exact suite names for the `[REPORTED]` 17 timed-out Playwright suites were not present in `gemini_review/` (directory was empty at audit time).
