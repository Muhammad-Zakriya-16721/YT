# Track repos: public repos to learn from (2026-12-07)

Checked against origin/main **a0fe532**. Read-only research; nothing installed, no code copied.
Labels: **VERIFIED** = read on the cited page (fetch tool; most GitHub pages were the fetcher's stored copy, date given). **UNVERIFIED** = not on a page I read, or needs a real Colab trial.
Limits: `gh api` is scoped to our repo only, so star counts / dates come from page text, and "latest release/commit date" was blank on most GitHub pages (marked "not shown"). Already covered elsewhere and NOT redone: TTS model alternatives (`research/tts_alternatives.md`, 2026-11-29), aligners/subtitle tools (`research/alignment_subtitles.md`), diagram renderers (`research/drawn_visuals.md`).
Rulings respected (notes/ORCHESTRATION_V3.md + research/master_plan_v3.md): no big diagram engine; good animations are made OUTSIDE the app and imported; any new dependency needs the USER's OK; AI checks by copy/paste, no API key.

## TOP 10

| # | id | sev | one line |
|---|----|-----|----------|
| 1 | R1 | high | Nano-vLLM-VoxCPM is the only real speed lever for narration, but it needs flash-attn and shows no T4 support: one Colab trial cell decides it |
| 2 | R2 | high | VoxCPM needs Python <3.13; our install cell does not check the Colab Python version |
| 3 | R3 | high | Do NOT adopt tldraw (watermark + licence-key check) or Remotion (not open source, telemetry on, 3-person cap) |
| 4 | R4 | medium | For the "made outside the app" animation hatch, Motion Canvas (MIT) is the licence-clean choice; GPL switch was shelved |
| 5 | R5 | medium | VoxCPM ships an official `voxcpm[timestamps]` extra (stable-ts): a possible cross-check for our wav2vec2 aligner |
| 6 | R6 | medium | Keep pip in Colab: TTS-WebUI removed uv from its Colab notebook |
| 7 | R7 | medium | Stamp the notebook with "last tested on Colab: date + versions" (Fooocus pattern) |
| 8 | R8 | medium | Alexandria-audiobook UI shows "Render pending / Merge all / selective regen": our Voice page already has the core; one shortcut worth copying |
| 9 | R9 | low | pysubs2 (MIT, pure Python) as a test oracle for our hand-written ASS, not as a runtime dependency |
| 10 | R10 | low | Excalidraw (MIT) only as an outside tool whose PNG/SVG we import; not embeddable without React |

## Full ranked list

**R1 (high) Nano-vLLM-VoxCPM: big speedup, T4 fit unknown.**
Proof: VERIFIED https://voxcpm.readthedocs.io/en/latest/deployment/nanovllm_voxcpm.html (stored copy 2025-12-07): "GPU-centric (CUDA + Triton + FlashAttention)", examples "RTX 4090, H100, A100"; RTF_per_req_mean 0.0805 (100-word prompt, 4090). VERIFIED https://pypi.org/project/nano-vllm-voxcpm/1.0.1/: MIT, Python >=3.10,<3.13, "flash-attn is required"; newer 2.0.5 released Oct 12, 2026. Ours: `studio-app/studio/models.py:117` loads plain `VoxCPM.from_pretrained(..., optimize=False)`; our measured RTF ~2 on T4 (`research/tts_alternatives.md`, n=1).
Failure/evidence: a 10-min video costs ~20 min of T4 time; this is the slowest step. UNVERIFIED: FlashAttention 2 on Turing (T4) — no page I read says T4 works; if it does not, this path is dead on free Colab.
Fix: one throwaway Colab cell (USER runs): `pip install nano-vllm-voxcpm` + import + 1 paragraph; record ok/fail + RTF. Adopt only on a pass and with USER approval. Cost M.

**R2 (high) Python version guard.**
Proof: VERIFIED https://github.com/OpenBMB/VoxCPM (stored copy 2026-10-26): "Python ≥ 3.10 (<3.13), PyTorch ≥ 2.5.0, CUDA ≥ 12.0". Ours: `studio-app/make_app.py:8` installs `voxcpm` with no Python check (grep for `sys.version` in make_app.py/app.py: no hit).
Failure: if a Colab runtime image moves to Python 3.13 (UNVERIFIED when), pip fails or resolves an old voxcpm and the app breaks with a long pip error the user cannot read.
Fix: first notebook cell prints Python version and stops with one plain sentence if >=3.13 (tell the user to pick an older runtime version, if Colab offers one: UNVERIFIED). Cost S. (Overlaps the colab track; listed here because the evidence is the upstream README.)

**R3 (high) Do-not-adopt list for editors/renderers.**
Proof: VERIFIED https://tldraw.dev/legal/tldraw-license: commercial use allowed but "Not to disable, hide, remove, or alter the Watermark" and not to interfere with "license key validation"; no watermark only with a paid Business License (the Dec 20, 2023 blog post is marked "out of date"). VERIFIED https://www.remotion.dev/docs/license/faq (stored copy 2026-12-07): free for an individual or team "up to 3 people"; "source-available ... not open source"; client-side rendering telemetry "enabled by default which cannot be disabled".
Failure: a future session (11 diagram, 12 GIF, 15/16) picks one of these from a search and ships a watermark or a licence trap.
Fix: add these two to the standing OSS-check rule's "rejected" list in the session 11/12/15/16 briefs. Cost S.

**R4 (medium) Motion Canvas for outside-made animations.**
Proof: VERIFIED https://www.github.com/motion-canvas/motion-canvas (stored copy 2026-10-27): MIT, 19.5k stars. VERIFIED https://github.com/orgs/motion-canvas/discussions/1015: GPL idea (Mar 29, 2024) "postponed indefinitely" (Apr 4, 2024). Our plan already names it as reference (`research/drawn_visuals.md`) and rules the hatch "made OUTSIDE the app ... imported through the media path" (`research/master_plan_v3.md`).
Evidence: MIT, code-driven (Claude can write it), output MP4 fits our media import. Latest release date: not shown.
Fix: in skills 02-05 (visuals skill), name Motion Canvas as the default tool for Claude-made animations, Remotion only if the user accepts its licence. Cost S (docs only). Risk: needs Node outside Colab; user has to run it somewhere (UNVERIFIED where).

**R5 (medium) Official timestamps extra.**
Proof: VERIFIED VoxCPM README (stored copy 2026-10-26): optional `pip install "voxcpm[timestamps]"` with stable-ts. Ours: own CTC Viterbi aligner (`studio-app/studio/align.py:32`, loaded via `adapters.load_wav2vec2_aligner`, `models.py:134`).
Evidence: an upstream-supported path exists; whether it beats our aligner on our narration is unknown (UNVERIFIED). Our aligner is tested and works without it.
Fix: no change now. Optional A/B on video 1's audio (word-boundary drift vs ours), only if subtitle timing is a real complaint. Adds a dependency: USER decision. Cost M.

**R6 (medium) uv in Colab: wait.**
Proof: VERIFIED https://docs.astral.sh/uv/ (page date March 13, 2026): "10-100x faster than pip", drop-in `uv pip`. VERIFIED https://raw.githubusercontent.com/rsxdalv/TTS-WebUI/main/README.md (stored copy 2026-10-26): changelog "chore: remove uv from google colab" (year not shown; reason not shown).
Evidence: a large Colab-targeted TTS app backed out of uv. Our install is one pip line (`make_app.py:8`), its time cost is small next to model load.
Fix: keep pip. Revisit only if install time is measured as a pain point. Cost S (no work).

**R7 (medium) "Last tested" stamp.**
Proof: VERIFIED Fooocus readme (stored copy 2026-11-27): "### Colab ... (Last tested - 2024 Aug 12 by mashb1t)"; project "Limited Long-Term Support (LTS) with Bug Fixes Only".
Evidence: Colab changes under you; a dated stamp tells the user (and a later AI) how stale the notebook is. Ours: no such stamp in `make_app.py` (UNVERIFIED in the generated .ipynb; not opened).
Fix: notebook header line "Last full Colab test: <date>, gradio 6.32.0, fastapi <0.140, python x.y". Cost S.

**R8 (medium) Batch shortcuts from audiobook tools.**
Proof: VERIFIED https://github.com/Finrandojin/alexandria-audiobook (stored copy 2026-11-08; MIT, 1.1k stars): "Smart Chunking ... up to 500 chars", "Selective Regeneration", "Render Pending" / "Merge All", 500 ms between speakers / 250 ms same speaker. VERIFIED https://github.com/DrewThomasson/ebook2audiobook (stored copy 2026-10-15; Apache-2.0, 20.4k stars): `--session` resumes after "interruption, crash" (from summary part of the page).
Evidence: ours already has per-paragraph state incl. `redo` and `stale` (`studio-app/studio/static/voice_page.js:17-18`). Whether we have a one-click "make all redo + stale" is UNVERIFIED (not traced in code).
Fix: check Voice page for a "remake all flagged" action; if missing, it is a QoL idea (see I2). Cost S.

**R9 (low) pysubs2 as an oracle.**
Proof: VERIFIED https://github.com/tkarabela/pysubs2: MIT, "pure Python, with no additional dependencies", reads/writes ASS, SRT, WebVTT, "OpenAI Whisper captions"; 443 stars. Ours: hand-built ASS with `\k` karaoke tags (`studio-app/studio/ass.py:30`, `:69`).
Evidence: a parser could catch malformed ASS in tests; karaoke support not shown on the page.
Fix: optional test-only use (parse our output, assert event count/timings). Test dependency still = USER decision. Cost S.

**R10 (low) Excalidraw as an outside tool only.**
Proof: VERIFIED https://github.com/excalidraw/excalidraw/ (stored copy 2026-10-25): MIT, 134.5k stars, `npm install react react-dom @excalidraw/excalidraw` (no vanilla JS use shown), "Export to PNG, SVG & clipboard", open `.excalidraw` JSON.
Evidence: embedding means React inside our Gradio page and a large editor: conflicts with "NO big diagram engine".
Fix: none in-app. Skill docs may say "hand-drawn style diagram: make in excalidraw.com, export PNG, import". Cost S.

**R11 (low) MoneyPrinterTurbo: ideas only.**
Proof: VERIFIED https://www.github.com/harry0703/MoneyPrinterTurbo/blob/main/README-en.md (stored copy 2026-11-21): subtitles from "TTS timestamps" (edge) or faster-whisper; word-by-word display with "spring animation"; ffmpeg; licence not named on the README (dev.to article https://dev.to/creeta/101k-stars-and-cant-do-long-form-moneyprinterturbos-limit-26jk says MIT, v1.3.3 July 24, 2026 — secondary).
Evidence: built for short stock-footage clips, not long-form; nothing to adopt. One idea: a word-pop subtitle preset for Shorts (I4).
Cost —.

**R12 (low) auto-editor: not needed now.**
Proof: VERIFIED https://github.com/wyattblue/auto-editor: Unlicense/public domain, 5.9k stars; default `--edit audio:threshold=0.04`, `--margin` 0.2 s; exports premiere/resolve/final-cut-pro/shotcut/kdenlive/edl.
Evidence: our narration is generated, so long silences are rare; NLE export is a nice-to-have (I6). Cost —.

**R13 (low) Gradio share + upload size: we are ahead of Fooocus.**
Proof: VERIFIED Fooocus readme: `--share` "registers an endpoint at .gradio.live", unauthenticated by default, `--web-upload-size` flag. Ours: login gate `studio-app/studio/gate.py`, `max_file_size` "500mb" at `studio-app/studio/app.py:262`.
Evidence: nothing to copy. Cost —.

**R14 (low) TTS-WebUI: licence hygiene lesson.**
Proof: VERIFIED TTS-WebUI README: code MIT, but deps encodec/diffq CC BY-NC 4.0, lameenc/unidecode GPL; models as pip "extensions".
Evidence: shows how a permissive app silently picks up NC/GPL deps. Fix: the OSS check in briefs should list transitive licences, not only the top package. Cost S.

**R15 (low) VoxCPM ecosystem pages are not Colab-relevant.**
Proof: VERIFIED https://voxcpm.readthedocs.io/en/latest/_sources/index.rst.txt: ecosystem = nanovllm, vllm_omni, cpp, onnx, ane, mlx_audio, rknn, rs, ComfyUI, tts_webui; "Accepts 16kHz reference audio and outputs 48kHz audio".
Evidence: only R1 matters for us. The usage_guide/cookbook/finetune pages were NOT fetched (they may hold long-form and LoRA guidance; voice research `notes/research/voice_2026.md` covers parameters). Cost —.

Not checked (time-box): Konva/Fabric.js (MIT canvas libs; only matter if session 11 needs a canvas lib), whisperX/ctc-forced-aligner updates since 2026-11-29, Colab-specific tunnel alternatives (cloudflared). UNVERIFIED.

## Ideas (proposals only; nothing built without USER approval)

| # | idea | cost | risk |
|---|------|------|------|
| I1 | One "speed trial" Colab cell for Nano-vLLM-VoxCPM (R1), results pasted back | S | low (throwaway cell) |
| I2 | Voice page: "Remake all flagged (redo + stale)" button with count and time estimate | S | low |
| I3 | Notebook first cell: Python/GPU/versions check with plain-language stop (R2) + "last tested" stamp (R7) | S | low |
| I4 | Shorts subtitle preset: one word at a time with a short pop (MoneyPrinterTurbo pattern) using our existing `\k` timing | M | medium (libass animation tags, needs real render check) |
| I5 | Skill note: outside-animation recipe with Motion Canvas (MIT), export MP4, import via media path | S | low |
| I6 | Export an EDL/FCPXML of the scene plan so the user can finish in a free editor (auto-editor shows the formats) | M | medium |
| I7 | Briefs' OSS check: add "rejected: tldraw, Remotion" and "list transitive licences" (R3, R14) | S | low |

## Sources
https://github.com/OpenBMB/VoxCPM · https://voxcpm.readthedocs.io/en/latest/deployment/nanovllm_voxcpm.html · https://voxcpm.readthedocs.io/en/latest/_sources/index.rst.txt · https://pypi.org/project/nano-vllm-voxcpm/1.0.1/ · https://github.com/DrewThomasson/ebook2audiobook · https://github.com/Finrandojin/alexandria-audiobook · https://raw.githubusercontent.com/rsxdalv/TTS-WebUI/main/README.md · https://www.github.com/harry0703/MoneyPrinterTurbo/blob/main/README-en.md · https://dev.to/creeta/101k-stars-and-cant-do-long-form-moneyprinterturbos-limit-26jk · https://github.com/tkarabela/pysubs2 · https://github.com/wyattblue/auto-editor · https://github.com/excalidraw/excalidraw/ · https://tldraw.dev/legal/tldraw-license · https://tldraw.dev/blog/license-update-for-the-tldraw-sdk · https://www.github.com/motion-canvas/motion-canvas · https://github.com/orgs/motion-canvas/discussions/1015 · https://www.remotion.dev/docs/license/faq · https://raw.githubusercontent.com/lllyasviel/Fooocus/main/readme.md · https://github.com/camenduru/Fooocus-colab · https://github.com/gradio-app/gradio · https://docs.astral.sh/uv/
