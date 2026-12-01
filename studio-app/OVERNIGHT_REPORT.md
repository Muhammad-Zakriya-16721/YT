# Overnight report (2026-11-27): research, review of our own work, and what to do next

Legend: **[official]** read on an official page; **[summary]** the fetch tool gave only a model summary of part of the page, so treat as less certain; **[mine]** my reasoning or default, not from a source; **[unverified]** needs your Colab to confirm.

## 1. The short version
- I researched subtitle timing, Colab, Gradio 6, VoxCPM2 and accessibility from official pages, then used it to review everything we built.
- Built and tested (all on CPU, with fakes): a safe script splitter, text preparation (years, BCE/CE, pronunciations, pause markers), CTC word aligner, subtitle builder (SRT/WebVTT), estimates and progress model, project store with Drive sync, and the job engine. 8 test files pass (10 clean repeat runs). The prototype UI passes 0 accessibility violations and 75+ behavior checks.
- **Nothing here has touched the real models.** `colab_acceptance.ipynb` is the test you run on your T4 to confirm the unverified parts.

## 2. Decisions and why
| Topic | Decision | Why | Status |
|---|---|---|---|
| Word timing for subtitles | Our own CTC forced alignment of the *known script* using `facebook/wav2vec2-base-960h` (Apache-2.0, 94.4M params, 16 kHz) | Aligns what we meant to say, not what an ASR heard; runs fast; no extra heavy install | model card [official]; accuracy on real VoxCPM audio **[unverified]** |
| Whisper | Only for the *check* stage, via the Transformers pipeline with `openai/whisper-small.en` (Apache-2.0) | Already installed with voxcpm; supports `dtype=float16`; avoids CTranslate2 | pipeline docs [official]; works on your Colab **[unverified]** |
| Not chosen: faster-whisper | CTranslate2 lists only CUDA 12.4; your Colab is CUDA 13; latest faster-whisper release Oct 2025; it transcribes but has no documented known-text alignment | Install risk | [official] |
| Not chosen: WhisperX | Aligns Whisper's output (not your script), README asks CUDA toolkit 12.8, PyPI page unreadable so pins unknown | Install risk | [official]/[summary] |
| Not chosen: stable-ts | Has `align()` for known text but its GitHub repo was **archived May 30, 2026** | No maintenance | [official] |
| Not chosen: ctc-forced-aligner | Default model is CC-BY-NC (non-commercial); PyPI name belongs to a different project | Monetized channel | [official] |
| Not chosen: MFA, aeneas, torchaudio `forced_align` | MFA needs conda/Kaldi; aeneas is AGPL and from 2017; torchaudio is in "maintenance" since 2.8 and the page says "Old version (stable)" | Risk / maintenance | [official]/[summary] |
| Subtitle rules | 42 chars/line, max 2 lines, up to 20 chars/second (adult), break after punctuation and before conjunctions/prepositions, never split names | Netflix English guide | [official]/[summary] |
| Subtitle formats | SRT (plain UTF-8, no markup) and WebVTT (`WEBVTT` header, `.` before ms, escape `&` `<`) | YouTube accepts both | [official]/[summary] |
| Min cue 0.8 s, max 7 s, min gap 0.04 s, new cue after a 0.5 s pause | My defaults, all configurable | Sources gave no numbers | **[mine]** |
| torch.compile | Keep OFF permanently, remove the toggle | Measured slower on your T4, and the docs warn running inference in a background thread with compile on raises an AssertionError | [official] + your benchmark |
| Speed up VoxCPM2 | No cheap path | Nano-vLLM needs FlashAttention, whose main package does not support T4; vLLM-Omni wants Python 3.12 and a CUDA 13 driver and has conflicting version notes | [official] |
| Numbers/years | We expand them ourselves ("476" -> four hundred seventy-six, 1066 -> ten sixty-six, BCE -> B C E) | VoxCPM says phoneme input needs `normalize=False`, so digits would otherwise be mis-read | docs [official]; heuristics **[mine]** |
| Pronunciation | Editable list: respelling ("Fur-gah-na") or CMUdict-style braces `{F ER1 G AA1 N AH0}` | Both are documented ways to control English names | braces mixed into plain English **[unverified]** (docs say not shown) |
| Paragraph splitting | Your paragraph breaks are final; long blocks only get *suggested* cuts at sentence ends | A wrong cut is worse than a missed one | tested |
| Long-form voice | Reuse the same `reference_wav_path` for every chunk (we do); docs say 5-30 s reference clips; cfg 1.5-1.6 is "often more stable" for long text | Official guidance | [official]; whether 1.6 sounds better **[unverified]** |

## 3. Colab and Gradio findings that change the plan
- **Colab FAQ [official]:** it bans "file hosting, media serving, or other web service offerings not related to interactive compute", "connecting to remote proxies", and, on free tier **or without a positive compute-unit balance**, "bypassing the notebook UI to interact primarily via a web UI". It never mentions Gradio or share links. **Keep your compute-unit balance above zero.** Whether a Gradio share link is acceptable on a paid plan is not stated.
- **Session limits [official]:** notebooks run at most 12 h (Pro+ up to 24 h with units); idle timeouts are not published; whether a tab must stay open is not stated. The FAQ says Google AI plans "may include background execution", so check whether yours does: that would let long jobs run with the tab closed.
- **Drive [official]:** slow from Colab, quota errors happen, "reduce read/writes", interrupted moves can lose data. Our design writes locally first and copies to Drive one verified file at a time, with retries.
- **Gradio share links [official]:** public to anyone with the link, **expire after 1 week**, auth "does not offer robust security". Whether `auth=` protects the `server_functions` and file routes is **not shown**.
  - **My earlier notebook was wrong here:** it launched with `allowed_paths=[ROOT]`, which exposes your saved voices and all outputs. The new design must serve only a dedicated folder of finished audio, never the voices.
  - Alternative to test: Colab's own port proxy (`google.colab.output.serve_kernel_port_as_window`). I believe it exists but it is **[unverified]**, and I did not find it in the docs I could read.
- **server_functions [official]:** call semantics are documented, but thread-pool behaviour, blocking, async and errors are **not shown**. We call only fast functions (start, poll), as in the architecture test.
- **gr.HTML re-render [official]:** changing `props.value` re-renders the template; listeners attach once. Our UI never changes `value`, it polls.
- **Escape all user text** in templates (XSS warning, [official]). The prototype did not; fixed and tested.

## 4. Review of our own work: bugs found and fixed
1. A CSS class clash gave selected rows a stray box (found in my own render of the prototype).
2. Accessibility audit found 7 rule failures (unnamed switches/sliders/lists, unnamed icon buttons, no landmarks, no h1). Now **0** on every screen and wizard step. I also added real keyboard behavior per the W3C patterns: tabs (arrows/Home/End), select-only combobox, radio groups, modal dialog (focus moves in, traps, returns), Stop menu, keyboard seeking, spoken status messages, tooltips that can be dismissed with Escape, and a **Reduce motion** setting.
3. Script text was inserted as raw HTML (a `<` in a script could break or run code). Fixed; an injection test now passes.
4. Engine: after "Stop now" the aborted paragraph stayed marked "running"; failures were not marked "failed". Found by tests, fixed.
5. Years 1000-1099 were read as "one thousand sixty-six"; fixed to "ten sixty-six".
6. The splitter refused to cut after plain "BCE."; fixed (only dotted B.C./A.D. stay ambiguous).
7. Speed estimates were tied to your T4; the engine now learns a per-GPU factor.
8. Two flaky tests found by repetition (a test race in the preview page); fixed, 10 clean repeats.

## 5. What is still weak or unknown (ranked)
1. **Real-audio checks never run:** hook on the real model, abort mid-generation ("Stop now" might leave GPU state dirty), Whisper on your Colab (Transformers 5.x, torch 2.14), wav2vec2 alignment accuracy. CTC timing is "peaky" and can be biased by tens of milliseconds; the sync-preview page has a nudge slider to find that bias and `sub_shift` to correct it.
2. **Whisper can hallucinate** [official card says so], so "check" results are advice for you to listen to, never automatic fixes.
3. **Number/year rules are heuristics** (4-digit numbers are read as years unless followed by a counting word like "men"). The pronunciation list overrides them. The UI should show "how it will be read" before generating (not built).
4. **The real Gradio app is not built.** The core is done and tested; the UI prototype is simulated. Porting is the next build step.
5. **Compute-unit and plan facts:** the Colab pricing and I/O pages would not load, so T4 hourly burn is only your own 1.87/h figure.
6. The WCAG sentences I quote are from a summary, not verbatim; the axe audit and the W3C patterns are the real checks.

## 6. Suggested additions (not built)
- "How it will be read" preview, plus a one-word pronunciation test button (2 s sample).
- Persist the per-voice calibration; show measured pace in the Voice screen.
- Voice screen quality check: warn under 5 s or over 30 s (official VoxCPM range), not the 3-10 s I showed in the mockup.
- Chapters file from paragraph offsets for the YouTube description.
- `words.json` is already written for Hyperframes captions or text animation.
- Optional: a Kokoro adapter so the TTS can be swapped (the engine only needs a function).

## 7. Your checklist tomorrow
1. Upload `voice-studio-core.zip` and open `colab_acceptance.ipynb` in Colab (T4). Run all; paste back the RESULTS block. It checks tests A-E from section 5.1.
2. Download `preview_A.html` and `testA.wav` (written to `My Drive/VoxCPM_Studio/`) into one folder, open the page, press play, and tell me whether highlights feel early, late or right.
3. Listen to test C (pronunciation variants) and tell me which of plain, respelling and braces sounds right.
4. Run the earlier listening cell (Quality steps 4/6/10/16) and tell me the lowest step count you accept.
5. Open `prototype.html` and judge the look and feel.

## 8. Decisions I need from you
1. Approve CTC alignment (wav2vec2-base-960h) for subtitle timing and Whisper-small.en for checks?
2. Subtitle defaults: 42 characters, 2 lines, 20 characters/second. My own: minimum 0.8 s, maximum 7 s. OK?
3. Number style: "476" -> four hundred seventy-six; "1066" -> ten sixty-six; BCE/CE spelled as letters. OK?
4. Launch mode: test Colab's own proxy first (private, no 1-week expiry) with the share link as fallback?

## 9. Files
`voice-studio-core.zip` (package + tests), `colab_acceptance.ipynb`, `prototype.html`, `OVERNIGHT_REPORT.md`, plus `/home/user/yt-history-channel-notes.md` (running notes).
