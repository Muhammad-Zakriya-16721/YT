# Renderer deep dive: Hyperframes vs Python+FFmpeg (2026-11-29)

Nothing installed or downloaded. Everything read via web fetch (a summarising fetcher, so wording is paraphrase unless quoted). Nothing measured on the T4. FFmpeg's full filter manual page was truncated by the fetcher, so xfade/zoompan/scale/subtitles manual text was NOT read; I used FFmpeg source files instead (labelled).

## 1. Findings

### A. Hyperframes (heygen-com/hyperframes, Apache-2.0)
- VERIFIED install/prereqs: Node.js 22+ and FFmpeg (+ffprobe); Chrome is fetched by the tool. Commands: `npx hyperframes init my-video`, `preview`, `render`; `npx hyperframes browser ensure`, `doctor`, `lint`, `check`. https://github.com/heygen-com/hyperframes ; https://hyperframes.heygen.com/packages/cli.md (read 2026-11-29)
- VERIFIED authoring: a composition is plain HTML. Root has `data-composition-id`, `data-start`, `data-width`, `data-height`; clips have `class="clip"` + `data-start`, `data-duration`, `data-track-index`; animation is a paused GSAP timeline registered in `window.__timelines[id]` (also CSS, Lottie, Three.js, WAAPI). Same README. A composition with no GSAP timeline needs `data-no-timeline` or the render waits 45 s (https://hyperframes.heygen.com/help.md).
- VERIFIED audio: `<audio src=... data-start data-duration>`, README shows `data-volume`. Narration WAV uses the same element: INFERRED, the page does not say so. Ducking: docs only say music "dips under the voice" and point to an audio-effects reference I did not read. Audio output codec/sample rate: not found. https://hyperframes.heygen.com/guides/voice-and-audio.md
- Captions / word timings: NOT FOUND in docs I read. Caption blocks exist (caption-highlight = one word highlighted at a time, caption-pill-karaoke, etc.) but the input file format and fields are not documented on the pages I read. `transcribe` imports SRT, VTT, whisper.cpp JSON, OpenAI Whisper JSON. Whether our `[{text,start,end}]` is accepted directly: not found; likely needs a converter or a hand-written HTML/GSAP caption. https://hyperframes.heygen.com/prompting/captions-catalog.md
- VERIFIED non-interactive render: `npx hyperframes render --output final.mp4`; unattended mode auto-detected when stdout not a TTY / CI; prompts exit with code 2. Flags: `--format mp4|mov|webm|gif|png-sequence|hls`, `--fps`, `--quality draft|looks|high` (looks = CRF 16 default), `--crf`, `--video-bitrate`, `--max-bitrate`, `--keyframe-interval`, `--docker`, `--gpu`. Default fps = `data-fps` or 30. https://hyperframes.heygen.com/guides/rendering.md
- Output specs: MP4 4:2:0 by default. Whether it is H.264 High/BT.709/AAC 48 kHz: not found in the pages I read. Must be checked with ffprobe on the test file.
- Data-driven path: VERIFIED but limited. Variables declared in `data-composition-variables` (JSON array: string/number/color/boolean/enum/font/image), bound with `data-var-text`, `data-var-src`; CLI `--variables '{...}'`, `--variables-file`, `--batch rows.json` (one output file per row). Docs do NOT say a variable can generate a list of scenes inside one video. Therefore for a 10-min video from our JSON we must generate the HTML ourselves from a template (plain string generation; fine, since it is plain HTML). https://hyperframes.heygen.com/concepts/variables.md
- Telemetry: VERIFIED opt-outs: `npx hyperframes telemetry disable`, env `HYPERFRAMES_NO_TELEMETRY`, `DO_NOT_TRACK` (can be set in project `.env`); env opt-out is checked first in `policy.ts`. Default-on: NOT determinable (config default not in the file read); first-run notice implies on. Event contents per earlier pass (PostHog, hardware/OS fields): REPORTED, not re-read. Plan: set both env vars before the first command. https://hyperframes.heygen.com/help.md ; https://github.com/heygen-com/hyperframes/blob/main/packages/cli/src/telemetry/policy.ts
- Determinism: VERIFIED claim "same input, identical output", frame time = floor(frame)/fps, seek-driven. Caveat: fonts and Chrome version differ per machine, pixel shifts possible; `--docker` pins them. Docker on Colab: UNVERIFIED (generally unavailable). https://hyperframes.heygen.com/concepts/determinism.md
- Root / no-sandbox on Colab: NOT FOUND in official docs. REPORTED (SSD Nodes guide, version 0.8.192): Chrome is launched with `--no-sandbox` hard-coded and a download as root is not visible to a non-root render user. https://www.ssdnodes.com/learn/run-hyperframes-on-a-vps . Risk: Colab is root; browser cache path `~/.cache/hyperframes`.
- Chrome-version issues: VERIFIED #294 (closed 2026-04-16): system Chromium 147 lacked `HeadlessExperimental.beginFrame`; fixed by auto-fallback to screenshot mode (PRODUCER_FORCE_SCREENSHOT=true workaround). https://github.com/heygen-com/hyperframes/issues/294. Open: #8888 (BeginFrame on Linux?), #8463 (`--start/--end` hang with system Chrome and `<img>` in sub-composition), #9032 (shader transitions broken on Chrome 157+, closed). #8527 (closed 2026-11-22): on a no-GPU low-CPU host, adding `--disable-gpu` cut 164 s to 20 s. Issue list page only showed 7 matches; I did not read open+closed exhaustively.
- Memory/long videos/frame count limits: NOT FOUND. Only limit: composition HTML 16 MB (`COMPOSITION_TOO_LARGE`). A 10-min 30 fps video = 18,000 frames; HTML with 100+ image clips is far below 16 MB if images are referenced by path, not inlined.
- Performance: only n=1 REPORTED numbers (computingforgeeks, 2026-10-25, 4 cores: 300 frames 1080p in 9.6 s tuned, about 26 s default). T4 VM CPU count unknown (UNVERIFIED). Docs give no per-minute figure.
- Version: v0.9.x, rapid releases (0.9.106 on 2026-11-29 per earlier pass; REPORTED). Pin it.
- Other: cloud/share/auth features are HeyGen services; do not sign in.

### B. Python + FFmpeg + libass
- Ken Burns options:
  - `zoompan` (VERIFIED from source libavfilter/vf_zoompan.c): zoom clamped to [1,10]; crop window w,h truncated to int; x,y evaluated as double then truncated to int and masked to chroma grid; scaling is `SWS_BICUBIC` from that integer crop. Integer crop origin per frame is the cause of the shake. Defaults z=1, x=0, y=0, d=90, s=hd720, fps=25. https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavfilter/vf_zoompan.c
  - `crop` with expression (VERIFIED source): x,y go through `lrint()` to int, and without `exact=1` are masked to chroma grid. So `scale+crop` pan is also integer-stepped; it only hides jitter if the source is pre-upscaled a lot (REPORTED/standard workaround, ticket text unreadable, see below).
  - `scale` has `eval=frame` (VERIFIED source: init default, frame = per-frame); variables `in_w/iw`, `in_h/ih`. Scaling with eval=frame is subpixel-ish in size but crop after it is still integer.
  - `perspective` filter interpolates with 8 sub-pixel bits (VERIFIED source, 1/256 px). Candidate for true subpixel pan/zoom; I did not read its option table (eval=frame expression options UNVERIFIED), so test before relying.
  - Most robust: Python float affine (e.g. OpenCV/PIL, Lanczos/bicubic) per frame, raw frames piped to `ffmpeg -f rawvideo`. This is my inference from the source analysis, UNVERIFIED as a measured result.
- Trac #4298 "zoompan shaky": page returned an Anubis access-denied for me; content NOT READ this pass. Earlier pass reported it open about 10 years with upscale mitigation (REPORTED).
- `xfade` (VERIFIED source vf_xfade.c): options `transition`, `duration` (default 1 s, range 0..60 s), `offset` (start relative to first input), `expr`. Transitions include fade, wipeleft/right/up/down, slide*, dissolve, fadeblack, fadewhite, circleopen, pixelize, zoomin, fadefast, fadeslow, etc. Requirement that both inputs share size/fps/timebase and offset = cumulative length minus duration: from memory, UNVERIFIED. https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavfilter/vf_xfade.c
- `ass` filter (VERIFIED, filters doc 11.5): same as `subtitles` but only ASS files, `filename` or inline `script`, `shaping=auto|simple|complex`. It needs libass at build time (UNVERIFIED in this pass; check `ffmpeg -filters | grep -w ass`). `\kf` sweep tag VERIFIED earlier: https://aegisub.org/docs/latest/ass_tags/ (durations in centiseconds, sequential, fill from `\2c` to `\1c`; not re-read this pass). Fonts: put a TTF in a `fontsdir` (subtitles filter option; not re-read, UNVERIFIED here).
- `sidechaincompress` (VERIFIED): two inputs, first compressed by second; options level_in, mode, threshold, ratio, attack, release. Doc example: `-filter_complex "[1:a]asplit=2[sc][mix];[0:a][sc]sidechaincompress[compr];[compr][mix]amerge"`. For ducking music under narration: music is input 0, narration is the sidechain, then `amix` narration + ducked music (my construction, test it). https://ffmpeg.org/ffmpeg-filters.html section 8.105.
- `loudnorm` (VERIFIED, section 8.97): single and double pass; first-pass measurements `measured_I`, `measured_LRA`, `measured_TP`, `measured_thresh`, `linear` reverts to dynamic if conditions unmet. The manual has NO two-pass command example; flow = pass 1 with `print_format=json` then pass 2 with measured values (earlier pass). Target -14 LUFS is REPORTED only (no official YouTube statement found).
- YouTube encode settings (from earlier pass, not re-read; lead): MP4, moov at front, H.264 High, 4:2:0, BT.709, closed GOP half fps, AAC-LC 48 kHz, 8 Mbps at 1080p30. https://support.google.com/youtube/answer/1722171
- Colab ffmpeg build: UNVERIFIED. Debian/Ubuntu rules file not reachable (404). A search found an Ubuntu 20.04 ffmpeg 4.2.4 config with both libx264 and libass (blog, REPORTED), and an Ubuntu 22.04 ffmpeg 4.4.2 config with libx264 but no libass listed (REPORTED, may be a custom build). Conflict; run `ffmpeg -buildconf`. Python 3.13 is irrelevant to ffmpeg.

## 2. Other candidates
- MoviePy 2.x (MIT per earlier pass, repo page): releases page shows v2.2.1 on "21 May" with no year (if 2025, it is 6+ months stale; year NOT shown). Python-only, moves frames through numpy so slower than raw ffmpeg (README, earlier pass). Fine for glue, not for speed. https://github.com/Zulko/moviepy/releases
- Remotion: free for individuals, for-profit orgs up to 3 employees, non-profits, evaluation; otherwise a Company License (VERIFIED). Prices: REPORTED only. React/Node/Chrome so same operational risk as Hyperframes. https://raw.githubusercontent.com/remotion-dev/remotion/HEAD/LICENSE.md
- Revideo: MIT (page), headless `renderVideo()` documented, no archive notice; commit/release dates not shown, maintenance in 2026 UNVERIFIED. https://github.com/redotvideo/revideo
- Motion Canvas: MIT; README describes editor/player and no headless render; dates not shown. Not a fit. https://github.com/motion-canvas/motion-canvas
- editly: MIT; Linux needs headless-gl extras with known build errors; dates not shown; single maintainer (earlier pass). https://github.com/mifi/editly
- Manim Community: stable v0.22.1 on "27 Oct" (year not shown) and pre-release v0.30.0a1 on "22 Nov"; Python >=3.11; licence not on the page (MIT per earlier pass only). Useful for animated vector map drawing, not for photo Ken Burns. https://github.com/ManimCommunity/manim/releases

## 3. Comparison
| | A Hyperframes | B Python+FFmpeg |
|---|---|---|
| Install on Colab | Node 22 + Chrome download, root/no-sandbox unproven | apt ffmpeg, libass unproven |
| Our JSON to video | Must generate HTML ourselves; variables don't loop | Direct |
| Word captions | Caption blocks, input format undocumented | `\kf` ASS, documented |
| Smoothness | Browser transforms (subpixel) | Needs float-affine frames, not zoompan |
| Telemetry | Opt-out env var, default likely on | None |
| Reproducibility | Claimed deterministic, fonts/Chrome caveat | Deterministic if build pinned (UNVERIFIED) |
| Speed | n=1 reported 10-26 s per 10 s on 4 cores | Unknown |
| Licence | Apache-2.0 | ffmpeg build GPL/LGPL (check) |

## 4. Test plan (60 s scene, run each separately; nothing coded yet)
Fixed inputs: same 3 images (about 20 s each), 60 s narration WAV 48 kHz, words.json (about 150 words), one music track, 1080p30, same caption style (white text, current word highlighted).
Record for both: wall-clock render seconds (R), render seconds per video minute (= R), peak RAM (`/usr/bin/time -v` max RSS; include Chrome children for A), output size, `ffprobe` of codec/profile/pix_fmt/colour/audio rate, `nproc`, ffmpeg `-buildconf`, versions.
Setup checks (before timing): A: `node -v`, `doctor`, `browser ensure`, run as root and note whether Chrome launches; set telemetry opt-out env vars first and confirm `telemetry status`. B: `ffmpeg -filters` shows ass, xfade, sidechaincompress, loudnorm, perspective; `-buildconf` shows libass, libx264.
Look at (frame-step at 100% on 1080p, plus a 0.25x playback): 
- Smoothness: pan/zoom with no 1-px stair-steps or shimmer on image edges and fine detail (scene with text/map lines). Method: extract every frame of a 5 s slice, compute per-frame translation of a feature; second-difference of position should be monotone/smooth (max deviation under 0.5 px). B must be tested with zoompan as a control to prove the jitter exists on our images.
- Caption sync: pick 10 words spread over 60 s; compare highlight onset to the word's `start` in words.json by frame count. Pass: median offset within 1 frame (33 ms), max within 3 frames (100 ms).
- Transitions: 2 crossfades, no frame drops, no flash.
- Audio: narration intact, music ducked by audibly clear amount during speech and recovering, loudnorm measured integrated loudness within 1 LU of target, true peak at or below -1 dBTP, 48 kHz AAC.
Proposed pass thresholds (my picks, user may move them):
- R at most 180 s per video minute (so 15 min of video renders in under 45 min). Hard fail above 600 s per minute.
- Peak RAM at most 10 GB on the Colab T4 VM (RAM size UNVERIFIED), no OOM kill.
- File size 40 to 80 MB per minute at the YouTube-recommended bitrate; fail if the output exceeds 15 MB per minute x 1.5 of the 8 Mbps target ie roughly 90 MB.
- Zero crashes in 2 consecutive runs; A additionally: second render byte-identical or frame-identical (`ffmpeg framemd5`) to prove determinism.
- Output plays: `ffprobe` shows H.264 High, yuv420p, bt709, moov at front, AAC 48 kHz.
Extrapolation caveat: a 60 s test does not exercise 18,000-frame memory growth. If time allows, one extra 5 min run of the winner at the end.
Falsifiers: A is rejected if Chrome will not start as root without manual hacks, or captions cannot take words.json without custom code that costs more than the ASS script. B is rejected if libass is missing and cannot be apt-installed, or if the float-affine approach exceeds the R threshold.

## 5. Objections to my own conclusion (no winner picked; the lean is B for the pipeline)
1. Hyperframes has a large ecosystem and daily releases; hand-writing frame code may cost more time than a template system. Open: unmeasured.
2. My smoothness claim for B rests on source reading, not an image test; subpixel alternatives (`perspective`) are unread, and ffmpeg trac text was unreadable. Open: control test with zoompan in the plan.
3. Hyperframes issues were sampled from one filtered page (7 items), not exhaustively read; a root/Colab blocker could be in unread issues or fixed in later versions. Open.

## 6. Open questions for the user
- Do you want only pan/zoom stills plus captions, or animated maps/title cards (favours A for those)?
- Is the caption look fixed (colour, size, position)? Needed before the caption test.
- Are you willing to run Node 22 + a ~100+ MB Chrome download on Colab for A (I will not install without your yes)?
- Is the 180 s per video minute ceiling acceptable?

## Sources
https://github.com/heygen-com/hyperframes ; https://hyperframes.heygen.com/guides/rendering.md ; /packages/cli.md ; /concepts/variables.md ; /concepts/determinism.md ; /help.md ; /guides/voice-and-audio.md ; /prompting/captions-catalog.md ; https://github.com/heygen-com/hyperframes/issues/294 ; .../packages/cli/src/telemetry/policy.ts ; https://www.ssdnodes.com/learn/run-hyperframes-on-a-vps ; https://computingforgeeks.com/install-hyperframes-linux/ ; https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/libavfilter/{vf_zoompan,vf_crop,vf_scale,vf_xfade,vf_perspective}.c ; https://ffmpeg.org/ffmpeg-filters.html ; https://aegisub.org/docs/latest/ass_tags/ ; https://support.google.com/youtube/answer/1722171 ; https://raw.githubusercontent.com/remotion-dev/remotion/HEAD/LICENSE.md ; https://github.com/Zulko/moviepy/releases ; https://github.com/redotvideo/revideo ; https://github.com/mifi/editly ; https://github.com/motion-canvas/motion-canvas ; https://github.com/ManimCommunity/manim/releases ; https://trac.ffmpeg.org/ticket/4298 (unreadable).
