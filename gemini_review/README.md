# Gemini Full-Repo Audit & Test Review (`GEMINI_REVIEW_POSSIBLE_BUGS`)

- **Baseline commit (`VERIFIED`):** `c2d1f632328673ef4a7f4ed2e2a53e542beb34e8` (`main` untouched)
- **Verification environment (`VERIFIED`):** Linux x86_64 (2 vCPUs, no GPU), Python `3.11.2`, Pillow `11.1.0`, FFmpeg `5.1.9-0+deb12u1`, Gradio `6.32.0`, FastAPI `0.139.2`, Playwright bundled Chromium.
- **Live test baseline (`VERIFIED`):**
  - **Unit tests (`python3 tests/run_all.py`):** `97 / 105` passed, `8` failed (3 root causes).
  - **Playwright E2E (`tests/playwright_*.py`):** `8 / 32` passed (including `playwright_home_features.py` 40/40 on clean-port rerun), `7` failed, `17` timed out (`UNVERIFIED` full completion under 85–120s per-suite cap on 2 vCPUs).

## Review Files

1. [01_VERIFIED_RUNTIME_AND_TEST_BUGS.md](01_VERIFIED_RUNTIME_AND_TEST_BUGS.md) — Exact unit-test and Playwright E2E failures, tracebacks, and minimal fixes.
2. [02_BACKEND_ENGINE_AND_MEDIA_BUGS.md](02_BACKEND_ENGINE_AND_MEDIA_BUGS.md) — `studio-app/studio/` backend, diagram, render, GIF, audio, and job-engine issues.
3. [03_FRONTEND_UI_AND_PLAYWRIGHT_ISSUES.md](03_FRONTEND_UI_AND_PLAYWRIGHT_ISSUES.md) — `studio-app/ui/` DOM/JS/CSS bugs and Playwright test fragility.
4. [04_COLAB_NOTEBOOKS_AND_PIPELINE_ISSUES.md](04_COLAB_NOTEBOOKS_AND_PIPELINE_ISSUES.md) — Colab notebooks, GPU/VRAM assumptions, dependency pins, and external pipeline gaps.
5. [05_SECURITY_PRIVACY_AND_STORAGE_SAFETY.md](05_SECURITY_PRIVACY_AND_STORAGE_SAFETY.md) — Path safety, subprocess handling, Gradio/FastAPI exposure, and storage safety.
6. [06_ARCHITECTURE_TECH_DEBT_AND_CODE_QUALITY.md](06_ARCHITECTURE_TECH_DEBT_AND_CODE_QUALITY.md) — Oversized modules, duplicated helpers, legacy compat layers, and Python 3.11 vs 3.12+ drift.
7. [07_QOL_AND_UX_IMPROVEMENTS.md](07_QOL_AND_UX_IMPROVEMENTS.md) — Concrete UX, keyboard, error-message, and workflow ergonomics improvements.
8. [08_AUTOMATIONS_AND_DEV_WORKFLOW.md](08_AUTOMATIONS_AND_DEV_WORKFLOW.md) — CI/CD matrix, Playwright sharding/wait refactoring, pre-commit checks, and screenshot isolation.
9. [09_FEATURE_ADDITIONS_AND_ENHANCEMENTS.md](09_FEATURE_ADDITIONS_AND_ENHANCEMENTS.md) — Strategic enhancements grounded in `FEATURE_CHECKLIST_V3.md` and `notes/`.
10. [10_DOCS_RULES_AND_SPEC_DRIFT.md](10_DOCS_RULES_AND_SPEC_DRIFT.md) — Contradictions and spec drift between docs, rules, and `studio-app/`.
