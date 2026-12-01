# Render pipeline audit (adversarial)

Scope: studio/render.py, annotate.py, generated.py, ass.py, subtitles.py, timeline.py, spec.py. Python 3.13, Pillow 13.0.0, ffmpeg 6.1.1.
No file under /home/user/voice-studio-core was edited. All scripts are in `/tmp/audit_render/` and are re-runnable as `cd /tmp/audit_render && python3 <name>.py`.
Existing suite: `python3 tests/run_all.py` -> 27 of 27 pass (none of the bugs below is covered by it).
Every item below was reproduced; things I could not reproduce are listed at the end as suspicions.

Severity scale: **WRONG VIDEO** (renders, but output is wrong), **CRASH** (render or timeline raises), **COSMETIC**.

---

## Ranked findings

### 1. [WRONG VIDEO] Auto-split of a portrait/panorama scene shows the blurred "fit" canvas, not the picture
- Where: render.py:160-163 (`_render` replaces `image_paths[scene]` by the fit JPEG) + timeline.py:319-334 (`_split` gives parts 2..n an explicit crop of the original) + render.py:165-167 (every shot of that scene now uses the fit path).
- Why: `needs_fit` is evaluated only for the first part (no crop). The dict entry is then overwritten for the whole scene, so parts 2..n crop 0.62 sized windows out of the 3840x2160 blurred composite instead of out of the real image.
- Repro: `python3 /tmp/audit_render/fitsplit.py` (900x1600 portrait, 12 s scene, defaults). Montage of one frame per shot: `/tmp/audit_render/fitsplit.png`.
  ```
  [(0.0, 4.0, None), (4.0, 8.0, {'x': 0, 'y': 0, 'w': 0.62, 'h': 0.62}), (8.0, 12.0, {'x': 0.38, 'y': 0.38, 'w': 0.62, 'h': 0.62})]
  ```
  Shot 1 = picture over blur (correct). Shot 2 = only dark-red blurred background, no picture at all. Shot 3 = a hard-edged slice of the composite.
- Expected: shots 2..n show crops of the real picture (or the scene is not split when it needs fit).
- Fix: key the fit image per segment (`fit{k}`) and apply it only to segments with no crop; or skip `_split` for scenes where `needs_fit` is true; or have `_split` ask the same predicate.

### 2. [CRASH] `timeline.resolve` raises TypeError when a scene without a matched start precedes a matched one
- Where: timeline.py:367 `starts.append(max(P["words"][idx][1], starts[-1] + 0.5))`; `starts[-1]` is `None` when the previous scene had empty or unmatched `starts_at` (appended at timeline.py:372).
- Repro: `python3 /tmp/audit_render/tl2.py`
  ```
  === A. unmatched starts_at followed by a matched one
  RAISED TypeError unsupported operand type(s) for +: 'NoneType' and 'float'
  === A2. no starts_at on scene 2, matched on scene 3
  RAISED TypeError unsupported operand type(s) for +: 'NoneType' and 'float'
  ```
  A2 is the plainest plan imaginable (scene 1, scene 2 with no `starts_at`, scene 3 with `starts_at`). The docstring promises "Never raises on content problems"; the exception propagates out of `Session.timeline()` / `check_ready()`.
- Fix: resolve the even-spacing runs first, or use `prev = next(s for s in reversed(starts) if s is not None)`.

### 3. [CRASH / WRONG VIDEO] JPEGs with EXIF orientation: ffmpeg autorotates, Pillow-based code does not
- Where: render.py:13-16 `_size` (Pillow size ignores EXIF), render.py:46-57 `region_px`, render.py:88 (`crop=` on the rotated frame), annotate.py:160, render.py:27 (`make_fit`). assets.py:176-190 stores the downloaded bytes unchanged, so EXIF survives.
- Repro: `python3 /tmp/audit_render/exif2.py` (1600x900 left-red/right-blue JPEG, EXIF Orientation set):
  ```
  orient 1 plain: OK  left px [253 0 0] right px [0 0 254]
  orient 3 plain: OK  left px [0 0 254] right px [253 0 0]        <- rotated 180 by ffmpeg
  orient 3 annotated: OK  left px [252 0 0] right px [0 0 252]    <- NOT rotated (Pillow)
  orient 6 plain: CRASH ffmpeg failed on a shot: [Parsed_crop_0] Invalid too big or non positive size for width '1600' or height '898'
  orient 8 plain: CRASH (same)
  orient 6 annotated: OK (unrotated)
  ```
  So any portrait phone/scan JPEG (Orientation 5-8) aborts the whole render at the clip stage; orientation 3 renders upside down in plain shots and upright in annotated shots of the same scene.
- Fix: normalise once at download (`ImageOps.exif_transpose`, re-save without the tag) in `assets.fetch`; belt and braces: add `-noautorotate` to the still input in `shot_cmd`.

### 4. [CRASH] Two shots with the same `clip_key` race on the same `.part.mp4`
- Where: render.py:96-103 (key has no scene/shot identity), render.py:167-168 (`todo` keeps both duplicates), render.py:108 (`part` path derived from key), render.py:120 `os.replace`.
- Repro: `python3 /tmp/audit_render/collide.py` -> `ok 0 failed 10 FileNotFoundError(2, 'No such file or directory')` (10 of 10). Also `python3 /tmp/audit_render/collide2.py`: two image-less (placeholder) scenes of equal length:
  ```
  workers 1 ok
  workers 2 -> FileNotFoundError [Errno 2] No such file or directory: '.../clips/e50fa7b160e0f366b1cc...part.mp4' -> ...mp4
  ```
  Triggers whenever two shots share image, crop, motion and frame count, or are two empty placeholders of equal length. Default worker count is `min(4, cpu//2)` so a 1-2 CPU machine hides it (workers=1 renders the duplicate twice, wasting time).
- Fix: de-duplicate `todo` by output path before submitting (`{j[3]: j for j in todo}.values()`); optionally add a per-process random suffix to `part`.

### 5. [WRONG VIDEO / SYNC] Scene starts pushed past the paragraph end; shots shorter than one frame add frames
- (a) timeline.py:367 forces each matched start to be at least 0.5 s after the previous. Several `starts_at` anchors inside a fast sentence push later scenes beyond `t1`. No clamp, no warning.
  Repro: `python3 /tmp/audit_render/tl4.py` (paragraph 0-1.2 s, scenes anchored on four consecutive words 0.2 s apart):
  ```
  seg sc=4 1.50-2.00 dur=0.50
  seg sc=5 2.00-1.20 dur=-0.80 frames@30=1
  seg sc=6 1.20-4.20 dur=3.00
  frames 151 expected 126  -> every shot after is late by 25 frames
  ```
  Scenes overlap the next paragraph, a segment has negative duration, and the cumulative frame count exceeds the timeline by 25 frames (0.83 s), so everything after is late relative to the audio.
- (b) render.py:78 `shot_frames` = `max(1, ...)`: every shot shorter than a frame (or zero length, e.g. `tl.py` case 4: `seg sc=3 1.00-1.00`) adds a whole frame, and nothing subtracts it.
  Repro: `python3 /tmp/audit_render/subframe.py` (30 shots of 0.01 s then 1 s shots, 30 fps):
  ```
  frames in output nb_frames=309 expected 309
  shot 31 appears at frame [30] -> t=1.000 s ; timeline says 0.300 s
  ```
  The frame total still matches only because `-t` truncates the tail: the long shot is 0.7 s late and the final shot is cut.
- Fix: in `resolve`, clamp `starts[k]` to `[starts[k-1], t1]` (drop the 0.5 s floor when it does not fit, and warn); in `shot_frames`/`_render`, assign frames by cumulative rounding with zero-frame shots dropped (merge them into the neighbour) so total frames == `round(total*fps)`.

### 6. [WRONG VIDEO] 16-bit images become pure white in every Pillow path
- Where: annotate.py:160 `.convert("RGB")`, render.py:27 (`make_fit`), assets.py:182 (any non-PNG/JPEG converted to JPEG, e.g. 16-bit TIFF). Pillow's `I;16 -> RGB` saturates at 255.
- Repro: `python3 /tmp/audit_render/modes.py`:
  ```
  16-bit gray png   plain  OK  px [200 200 200] [39 39 39]
  16-bit gray png   annot  OK  px [255 255 255] [255 255 255]
  ```
  and a direct check: a 0..65535 ramp saved as TIFF/PNG converts to `(255, 255, 255)` at 25 %, 50 % and 75 %. Plain ffmpeg shots are right; annotated shots, fit shots and fetched 16-bit TIFFs are blown out.
- Fix: for mode `I;16*`/`I`, scale before converting (`np.asarray(im)/257` or `im.point(lambda v: v/257)` after `convert("I")`).

### 7. [CRASH] `ass_filter` quoting fails for paths containing `'`, `=` or `\`
- Where: render.py:40-43.
- Repro: `python3 /tmp/audit_render/asspath.py`, real ffmpeg run, only the directory name changes:
  ```
  "it's"        FAIL Error opening output files: Invalid argument
  'equals=1'    FAIL Error opening output files: Option not found
  'back\\slash' FAIL (backslash is rewritten to '/', file not found)
  "a'b,c[d]:e"  FAIL
  ```
  (`,` `[` `]` `:` `;` `%` space and unicode are fine.) The existing test only compares the produced string, never runs ffmpeg. Project folders are slugged, but the store root is user-chosen ("John's videos" on Drive) and the failure comes only after every clip is rendered. `Session.style_preview` uses the same function.
- Fix: run ffmpeg with `cwd=os.path.dirname(ass)` and pass the bare file name, or copy the ASS to a temp file with a safe name; do the same for `fontsdir` (or symlink).

### 8. [CRASH / MEMORY] `make_fit` resizes the whole image to the background size before cropping
- Where: render.py:29-31: `k = max(CW/w, CH/h)`; `bg = im.resize((w*k, h*k))` then crop.
- Repro: `python3 /tmp/audit_render/fit.py 300 12000` -> peak RSS 2485 MB; `fit.py 100 12000` -> 6997 MB, 23 s. Under an 8 GB address-space limit `fit.py 20 5000` and `fit.py 2 1000` raise `MemoryError`. A tall scroll or column scan (very plausible for a history channel) can exhaust a 12 GB Colab. Runs serially in the main thread before the pool starts.
- Fix: crop the source to the area that survives the centre crop first (`box = centre window of size CW/k x CH/k`), then resize that.

### 9. [WRONG VIDEO vs documentation] `hold_s` never changes timing
- Where: timeline.py:3-4 docstring ("caps a scene; the remaining time goes to the next scene") and spec.py:188 ("Fixed seconds on screen"); code at timeline.py:388-391 only emits a warning.
- Repro: `python3 /tmp/audit_render/tl.py` case 2: one scene `hold_s=2` in a 10 s paragraph -> segments 10-15 and 15-20, warning "stays on screen until the paragraph ends". The scene is on screen 10 s.
- Expected: either honour `hold_s` or reword the schema and docstring (it is a no-op, so people will rely on it and be surprised).

### 10. [WRONG VIDEO] Annotation `at` matches the first occurrence in the whole paragraph, not in the scene
- Where: timeline.py:399-401 `find_phrase(P["words"], an.at)` (no `after` argument).
- Repro: `python3 /tmp/audit_render/tl6.py`: words `The cat saw the dog ...`, scene 2 = `saw ...` (1.2-3.0 s), cue `at="the"`:
  ```
  seg sc=2 1.20-3.00 pull ann=[(1.2, 3.0)]     # wanted 1.8 (the 'the' inside the scene); got the scene start
  ```
  The first "the" (0.0 s) is before the scene and is clamped to the scene start, so a repeated phrase never lands on the occurrence the author meant.
- Fix: search from the scene's first word index (keep the word index of each scene start) and fall back to the whole paragraph with a warning.

### 11. [COSMETIC, visible] Text overflow and missing glyphs
- annotate.py:136-147 label: `x0` is clamped with `min(max(...), W-w-margin)`; when the pill is wider than the frame the clamp pushes it off both sides. A 60-character label (schema max): pill about 2540 px at 720p, outline columns 0..1215 of 1280 (`python3 /tmp/audit_render/label.py`, picture `/tmp/audit_render/labels.png`). Shrink the font to fit.
- Inter has no CJK/Arabic/emoji glyphs: labels and generated cards render tofu boxes (see `labels.png`, rows 1-3). RTL text is not an issue only because there is no glyph at all.
- generated.py:100-105 `_card`: schema allows an 80-char title and 120-char text. `python3 /tmp/audit_render/gen.py` -> `1920x1080 ... ink spans x=0..1919`, `854x480 ... x=2..853` (clipped at both edges).
- ASS captions: schema allows `size` 140 with default `max_chars` 42 and no cross-check; `WrapStyle: 2` means no wrapping. `python3 /tmp/audit_render/asscap3.py`: `size 140 default max_chars 42: ink x=0..1919` (a 41-character line clipped). With `uppercase: true` at defaults a 42-char line spans 81..1838 px at 1080p, outside the 120 px margin the style promises (measured via `capwidth.py`: 1757 px of 1680 available).
- Fix: measure with the font, scale down to fit (labels, cards); in ass.py derive the effective max_chars from `size`, `margin_h` and font metrics or validate the combination.

### 12. [PERFORMANCE / RESUME] Clip cache defeated in three ways
- (a) render.py:163,167: for fit shots the clip key is computed from a temp file `fit{scene}_{id(sg)}.jpg` (memory address, new mtime every run) so these shots re-render every time. `python3 /tmp/audit_render/cache1.py`: `render #2: shots re-rendered [1]` (the portrait shot, nothing changed).
- (b) render.py:217-223 prunes everything not used by the current render, and session.py:247 shares one `render_cache` between draft and final. `python3 /tmp/audit_render/cache2.py`:
  ```
  480p clips re-rendered: [(1, 854), (2, 854)]
  720p clips re-rendered: [(1, 1280), (2, 1280)]
  480p clips re-rendered: [(1, 854), (2, 854)]      <- the draft clips were deleted by the final render
  480p clips re-rendered: []
  ```
  Alternating draft and final (the normal workflow) re-renders every shot each time. Fix: prune only same-(W,H,fps) clips, or keep two cache folders.
- (c) render.py:101-102 the manual `5` is the only code-version input: editing annotate.py/generated.py drawing code, fonts or Pillow does not change the key (`python3 /tmp/audit_render/key.py` -> `key unchanged after annotate.IN_S / font file change: True`). Fix: hash the source of annotate.py, generated.py and the font file into the key.

### 13. [DIAGNOSABILITY] Real ffmpeg error is lost when the encoder dies early
- Where: annotate.py:169-185, generated.py:~130-145: `p.stdin.write` raises `BrokenPipeError` before `p.stderr` is read; the `except BaseException: p.kill(); raise` re-raises the pipe error.
- Repro: `python3 /tmp/audit_render/earlyfail.py` (fake ffmpeg that prints `Unknown encoder 'libx264'` and exits 1):
  ```
  annotate -> BrokenPipeError [Errno 32] Broken pipe
  generated -> BrokenPipeError [Errno 32] Broken pipe
  ```
  The UI would show "[Errno 32] Broken pipe" instead of ffmpeg's message.
- Fix: on `BrokenPipeError` read stderr and raise the `RuntimeError("... failed: " + err)`.

### 14. [RESOURCE] Killed ffmpeg children are never waited on
- Where: annotate.py:184, generated.py:144, render.py:201 (`p.kill()` with no `wait()`; stderr pipe not closed).
- Repro: `python3 /tmp/audit_render/cancel.py` (5 annotated 12 s shots, cancel after 2 s): `raised RuntimeError render cancelled after 2.1s`, `ffmpeg procs after cancel: 0`, `zombies: 3` (defunct until the next Popen call reaps them). Also, plain-still `subprocess.run` clips cannot be interrupted, so cancel waits for the slowest running zoompan clip. The final-pass loop (render.py:199-206) has no try/finally: an exception from `on_progress` leaves ffmpeg running.
- Fix: `p.kill(); p.wait(); p.stderr.close()` in a finally.

### 15. [COSMETIC] Audio comes out at 96 kHz after loudnorm; single-pass level is within about 1 LU
- Where: render.py:130. `loudnorm` upsamples to 192 kHz; ffmpeg then negotiates the AAC encoder maximum. `python3 /tmp/audit_render/loud.py`:
  ```
  speechlike_quiet_4s  in -43.4 LUFS  out I=-13.1 TP=-3.5  sr 96000
  speechlike_loud_10s  in -15.1       out I=-13.9 TP=-4.0  sr 96000
  short_1.5s           in -23.9       out I=-13.9 TP=-4.6  sr 96000
  speechlike_30s       in -29.1       out I=-13.9 TP=-3.1  sr 96000
  ```
  (target -14 / TP -1.5.) Input was 24 kHz; without loudnorm the output stays 24 kHz. 96 kHz AAC is unusual for web video and some players/editors handle it badly; the quiet clip lands 0.9 LU hot. Fix: append `aresample=48000` after loudnorm (and consider a two-pass measure for short clips).

### 16. [COSMETIC] Hold warning uses a clobbered `t0`
- Where: timeline.py:398 `t0 = None` inside the annotation loop overwrites the paragraph start `t0` set at timeline.py:354; the "hold ignored" message at timeline.py:391 then prints `e - t0` for the wrong origin.
- Repro: `python3 /tmp/audit_render/tl.py` case 1 vs 1b: same plan, only difference is an annotation on scene 1:
  ```
  with annotation:    scene 2: hold 1.0s ignored, next scene starts at 2.7s into the paragraph
  without annotation: scene 2: hold 1.0s ignored, next scene starts at 4.2s into the paragraph
  ```
- Fix: rename the inner variable (`at0`).

### 17. [COSMETIC] Overlapping caption cues from `_retime`
- Where: subtitles.py:187-188 when a cue is shorter than `min_gap + 0.05` the "never overlap" branch sets `c.end = c.start + 0.05`, which can be after the next cue's start.
- Repro (also flagged by `validate_cues`):
  ```
  python3 /tmp/audit_render/overlap.py   # words No.(0.40-0.42) Never(0.42-0.9) again.(0.95-1.4)
  1  00:00:00,400 --> 00:00:00,450  No.
  2  00:00:00,420 --> 00:00:01,400  Never again.
  [(1, '60.0 characters per second'), (1, 'overlaps the next cue')]
  ```
  (word timings from the aligner are floored at 20 ms in jobs.py, so a quick one-word cue can occur.)
- Fix: if no room, merge the cue into the next one, or end it at `next.start - min_gap` and accept a shorter min duration.

### 18. [COSMETIC] Annotation outside the visible window is silently invisible
- A 16:9 band of a portrait image shows only y 0.35..0.65 (`region_px(None, 900, 1600)` -> `(0, 547, 900, 506)`); an annotation at y=0.9 is never drawn and no warning exists (timeline does not know image sizes). Add a check in `annotate.render_clip` or in the app readiness list.

### 19. [COSMETIC] Casing thickness changes with resolution
- annotate.py:63 uses the module constant `SS` (2) while `draw_cues` uses `ss = 1` at 1440p (annotate.py:72). `python3 /tmp/audit_render/casing.py`:
  ```
  1920x1080: yellow stroke 6px, dark casing 2px total ; casing/stroke = 0.33
  2560x1440: yellow stroke 8px, dark casing 6px total ; casing/stroke = 0.75
  ```
- Fix: pass `ss` into `_stroke`.

### 20. [SCHEMA] Validation holes and mismatches
- `channel_look.licences` accepts `CC-BY-SA` but `scene_plan.asset.licence` rejects it (spec.py:74 vs spec.py:109): an image the finder may offer can never be put into a plan.
  ```
  channel_look accepts CC-BY-SA: ['CC-BY-SA']
  scene_plan REJECTS the same licence -> scenes.0.asset.licence: Input should be 'CC0', 'PD', 'CC-BY' or 'GENERATED'
  ```
  (`python3 /tmp/audit_render/specfuzz.py`.)
- Cross-field values accepted: `shot_target_s` 15 with `shot_max_s` 2; `min_dur` 3 with `max_dur` 2; `size` 140 + `max_chars` 70 + `margin_h` 500 (text clipped, finding 11). None crashed.
- A crop of `w = h = 1e-9` is accepted and renders a flat 2x2 px region (`region_px -> (800, 450, 2, 2)`); suggest a minimum of about 0.02 per side.
- `Annotation.duration_s` minimum 1.5 and `hold_s` minimum 1 reject legitimate short values (a 1 s check mark). Judgment call.
- NaN / +-inf: rejected by every float field I tried (see held-up list).

### 21. [ROBUSTNESS] `ass.build_ass` word/token alignment assumes one whitespace-free token per `Word`
- Where: ass.py:240-243 (`n = len(c.flat.split())` then `cw = words[k:k+n]`).
- Repro: `python3 /tmp/audit_render/assw.py`. A `Word("")` (or `Word("New York")`) makes the cue's token count differ from the word count and every following karaoke duration shifts by one word (`{\k50}beta` is timed from the empty word's start; `again` gets `\k1`). The aligner probably never yields such words (not verified), hence low severity; `_clean` also silently turns `{}` into `()` and `\` into `/` in the burned text while the SRT keeps the original.
- Fix: consume `cw` by word, not by token; or filter empty words up front.

### 22. [COSMETIC] A one-frame text card is blank
- generated.py:~130 `pr = f / max(frames-1, 1)` is 0 for a single frame and the card fades in from 0 (`_ease(p/0.25)`). `gen.py`: `1-frame text card ... max pixel value 22 (text invisible if ~23)`. Only reachable via the sub-frame shots of finding 5.

---

## Things I tried that held up
- Sync over many shots: 150 shots at 30 fps and at 24 fps, random fractional boundaries, each shot a distinct solid colour. Decoding every output frame and comparing to the expected shot per frame -> 0 mismatches (`sync2.py`). 250-shot runs: frame count equals `round(total*fps)` exactly at 30/25/24 fps; video and audio stream durations agree to 5 ms; start_time 0.0 for both (`sync1.py`). Concat demuxer shows no drift.
- Final `-t`, `apad`, outro: audio 5.37 s with outro 3 s -> video 8.3667, audio 8.370; no outro 5.37/5.37; timeline shorter than audio -> both cut at 4.000 (`outro.py`, with and without loudnorm).
- `region_px` fuzz, 200k random images (1 px to 9000 px) and crops (1e-6 .. 1): result always inside the image and even-sized once the image is at least 8 px. Only tiny images (under about 10 px) can overshoot because of the `max(2, ...)` floor.
- Annotation geometry: box centre vs a known dot, all four motions, with and without a crop, non-16:9 source -> worst error 1.2 px at 480p across 13 frames each (`annmap.py`). The `f/frames` progress in annotate.py matches zoompan's `on/frames`.
- `annotate.draw_cues` fuzz, 2774 valid random annotations (all kinds, all anims, extreme sizes, off-frame coordinates, boundary times) -> no exception. 4 threads sharing the font cache -> 0 mismatching frames of 1200 (annotate) and 360 (generated) (`threads.py`).
- Image modes through both renderers: CMYK JPEG, palette PNG, transparent RGBA PNG, grey PNG, 1x1, 3x2, 64x36 and odd 1601x901 images all render with correct colours (`modes.py`; the only failure in that file is the 16-bit case, finding 6).
- ASS rendering checked on pixels with libass: karaoke flips each word to the highlight colour at its start, `highlight_mode: none` stays white, box mode draws the box colour, `shift` moves the whole cue (`asspx.py`). `\k` sums are consistent with the cue length.
- Subtitle builder fuzz (300 random monotonic word streams, line limits 1-3, max_chars 16-70): every word appears exactly once and in order. 20,000 words: 2159 cues in 3.9 s (`subs.py`).
- Cancel: no live ffmpeg left, no `.part` or `render_*` directory left, cache clean (`cancel.py`; zombies aside, finding 14).
- Schema: NaN, +inf, -inf rejected by every float field in scene_plan, channel_look, subtitle_style and render. Bad hex colours rejected.
- Output geometry and progress: `onProgress` monotonic, output sizes and fps as documented (existing tests plus mine).

## Suspicions (not reproduced)
- Same-size/same-second image replacement keeping the same `clip_key`: my attempt changed the file size (PNG), so the key changed. Needs an equal-size, same-second swap.
- Long 100+ megapixel scans with 4 workers on the annotated path (full-size RGB copy per worker): arithmetic says about 1 GB per worker at 300 MP, but Pillow's decompression-bomb guard in `assets.fetch` probably rejects most of those; not measured.
- Captions in scripts Inter lacks (Arabic, CJK): depends on the fontconfig fallback on the render machine; not testable here.

---

## Top 10 (one line each)
1. Auto-split of a portrait or panorama scene shows the blurred fit canvas for shots 2..n, with no picture on screen (render.py:160-163).
2. `timeline.resolve` raises TypeError for "scene without starts_at, then scene with starts_at" (timeline.py:367).
3. JPEGs with EXIF orientation 5-8 crash the render; orientation 3 renders upside down in plain shots and upright in annotated ones (render.py:46-88, annotate.py:160).
4. Shots with identical clip_key (equal-length placeholders, repeated image) collide on one `.part.mp4` and crash with FileNotFoundError (render.py:96-176).
5. Min 0.5 s spacing of `starts_at` anchors yields negative/overlapping scenes and a 25-frame audio/video offset; sub-frame shots add whole frames (timeline.py:367, render.py:78).
6. 16-bit PNG/TIFF turns pure white in annotated, fit and fetched images (annotate.py:160, render.py:27, assets.py:182).
7. `ass_filter` breaks for store paths containing `'` or `=` (or `\`), failing the render only at the final pass (render.py:40-43).
8. `make_fit` resizes the whole image before cropping: 100x12000 px needs 7 GB, 20x5000 raises MemoryError (render.py:29-31).
9. `hold_s` is a no-op despite "Fixed seconds on screen"; annotation `at` matches the paragraph's first occurrence instead of the scene's (timeline.py:388, 400).
10. Clip cache is wiped by every draft/final alternation, never hits for fit shots, and ignores drawing-code/font changes (render.py:163, 217-223, 102).

Report file: /home/user/research/audit_render.md (scratch scripts: /tmp/audit_render/)
