# Video assembly research (2026-11-29)

Nothing was installed or downloaded. Everything below was read via web fetch. Source pages were read through a summarising fetch tool, so exact wording should be re-checked before it is relied on. Nothing was measured on the user's T4.

## 1. Findings

### Hyperframes
- VERIFIED: the repo is github.com/heygen-com/hyperframes, owned by the HeyGen org. https://github.com/heygen-com/hyperframes (read 2026-11-29)
  - Page shows 92.4k stars, 8.6k forks, 8,315 commits, 128 open issues, 202 open PRs.
  - CONFLICT: a search snippet showed 58,246 stars. I take the repo page as current; the snippet is likely stale.
  - Many forks and mirrors exist under other owners (gitee, js0980420, etc.). Use only heygen-com.
  - One fork claimed a "Remotion licence". That is wrong for the official repo (see licence below).
- VERIFIED: licence is Apache-2.0. The raw LICENSE file at heygen-com/hyperframes (main) is the standard Apache text. Commercial use is allowed with notice/attribution; no trademark grant. https://raw.githubusercontent.com/heygen-com/hyperframes/HEAD/LICENSE
- VERIFIED: very fast release cadence and still 0.x. Latest is v0.9.106, dated 2026-11-29; v0.9.92 was 2026-11-24. https://hyperframes.heygen.com/changelog. Expect breaking changes, so pin the version. GitHub's own releases section showed empty to me.
- VERIFIED: how it renders (README, docs).
  - HTML is loaded in headless Chrome via Puppeteer. Each frame is seeked and captured, then FFmpeg encodes. https://hyperframes.heygen.com/concepts/determinism.md
  - It uses Chrome's `HeadlessExperimental.beginFrame`, with a screenshot fallback.
  - Requirements: "Node.js 22+ and FFmpeg".
  - It downloads its own pinned chrome-headless-shell (158.0.8127.88 per changelog v0.9.92) to `~/.cache/hyperframes`. This is REPORTED as 114 MB download, 261 MB cached, and needs `unzip`. https://computingforgeeks.com/install-hyperframes-linux/ (updated 2026-10-25, tested on v0.8.197, Ubuntu 26.04/24.04)
  - Pointing `HYPERFRAMES_BROWSER_PATH` at a system Chrome forces slower screenshot mode (REPORTED, same article).
- VERIFIED: CLI.
  - Commands: `init`, `lint`, `check`, `doctor`, `preview`, `render`, `browser ensure`, `telemetry disable`. https://hyperframes.heygen.com/guides/rendering.md
  - Render flags: `--format` (mp4 default, mov, webm, gif, png-sequence, hls), `--fps` (30 default), `--quality draft|looks|high|delivery` (`looks` = CRF 16), `--crf`, `--video-bitrate`, `--docker`, `--gpu`.
  - Node API: `@hyperframes/producer`. https://hyperframes.heygen.com/packages/producer.md
- VERIFIED: determinism.
  - Claim: same input gives the same frames. Rules: paused timeline, no wall-clock, no unseeded random, no fetching during render.
  - Caveat in docs: fonts and Chrome versions differ across machines, so a local render can shift by a pixel. Docker pins Chromium, fonts and the encoder. Motion blur is an exception. https://hyperframes.heygen.com/concepts/determinism.md
- Performance.
  - VERIFIED (docs): one example of 25.0 s vs 9.8 s for 300 frames at 1080p, a CSS-cost example, not a benchmark. https://hyperframes.heygen.com/guides/performance.md
  - REPORTED, n=1 and not on a T4:
    - A 300-frame 1080p comp took 9.6 s on 4 cores with `--no-low-memory-mode --workers 4`.
    - The default took about 26 s.
    - Docker took about 31 s.
    - Low-memory mode is on by default at 8 GB RAM or less. It pins one worker and forces screenshot capture.
    - Source: computingforgeeks (above).
  - Rough extrapolation (my arithmetic): 9.6 s per 10 s of video, so a 10-minute video is about 10 to 25 min on a few cores. This is UNVERIFIED for our content (large images with transforms and captions).
  - No per-minute figure is documented.
- Telemetry: VERIFIED in source. https://github.com/heygen-com/hyperframes/tree/main/packages/cli/src/telemetry (read 2026-11-29)
  - The CLI sends events to PostHog at `https://us.i.posthog.com/batch/` (`transport.ts`). Client IP is suppressed.
  - Each event carries: cli_version, os, arch, node_version, cpu_count, cpu_model, cpu_speed, memory_total_mb, is_docker, is_ci, ci_name, is_wsl, agent_runtime, sandbox_runtime, and canary experiment assignments. A random install id and invocation id are also attached.
  - If you sign in to HeyGen, the events are linked to your email and username.
  - First-run notice says file paths and composition content are never collected. I did not read the full event list in `events.ts`, so this is the notice's claim, not independently checked.
  - Disable with any of: `npx hyperframes telemetry disable`, env `HYPERFRAMES_NO_TELEMETRY`, or `DO_NOT_TRACK` (names from `policy.ts` and the CLI docs). It is also off in dev builds.
  - Whether it is on by default: not determinable from the files I read. The first-run notice implies on.
  - Whether CI or Colab auto-disables it: not found.
  - Studio feedback is a separate setting (https://hyperframes.heygen.com/help.md).
  - Other network features: `auth login`, `share`, `cloud render` and `media-use` are HeyGen services. Do not sign in or use them.
- Colab / headless Linux feasibility.
  - Not found: no Colab-specific doc or issue.
  - HeyGen says its production renders run in Docker on Linux. Docker on Colab is generally not available (UNVERIFIED).
  - Known issue (REPORTED, via a third-party troubleshooting page): a system Chromium 147+ breaks `beginFrame`. Fix is chrome-headless-shell, and the CLI falls back to screenshot mode (since 0.4.2). Issue #294 exists; I could not read it. https://download.hermesedi.duckdns.org/.hermes/hermes-agent/optional-skills/creative/hyperframes/references/troubleshooting.md
  - Colab runs as root. Chrome needs `--no-sandbox` as root. I found no doc on how Hyperframes handles that. UNVERIFIED.
  - Colab Node version and whether Node 22 can be installed: not checked.

### Alternatives
- VERIFIED: Remotion licence. https://raw.githubusercontent.com/remotion-dev/remotion/HEAD/LICENSE.md
  - Free for individuals, for-profit orgs with up to 3 employees, non-profits, and evaluation. Everyone else needs a paid Company License. The licence changes slightly in 5.0.
  - Pricing (search snippet of the official pricing page, REPORTED until read directly): Creators $25 per seat per month, Automators $0.01 per render with a $100 monthly minimum, Enterprise from $500 per month. https://www.remotion.dev/docs/pricing
  - Verdict: a solo channel can use it free. A team of 4 or more, or an LLC with employees, cannot. Whether the user's setup qualifies is a legal question; the user's call.
- Others, from repo pages (stars and licence only; I did not verify maintenance):
  - MoviePy: 15.2k stars, MIT, Python 3.9+. README itself says it is slower than raw ffmpeg because it moves frames through numpy. https://github.com/Zulko/moviepy
  - editly: 5.7k stars, MIT, one maintainer. Needs headless-gl on Linux, with known build errors in its troubleshooting. https://github.com/mifi/editly
  - Revideo: 4.2k stars, MIT, headless via Node and a browser. https://github.com/redotvideo/revideo
  - Motion Canvas: 20.6k stars, MIT. Headless rendering not mentioned on the repo page. https://github.com/motion-canvas/motion-canvas
  - Manim Community: 43.1k stars, MIT. Good for diagrams and maps drawn as vectors. Its README says it is in a major refactor and not taking new features. Needs Cairo, Pango and often LaTeX. https://github.com/ManimCommunity/manim
  - VidGear: not checked.
  - New 2026 tools (VideoFlow, Rendervid, MotionForge): only vendor and promo pages. Not evaluated.
  - GitHub trending: not found.
- FFmpeg zoompan is jittery.
  - FFmpeg trac #4298 "zoompan filter creates shaky image" has been open about 10 years. Pre-scaling up reduces the jitter but does not remove it, and it is slow. A 2025 sub-pixel patch fork exists, merge status unknown. https://trac.ffmpeg.org/ticket/4298
  - Likely fix (UNVERIFIED): render the pan/zoom in Python (PIL/OpenCV, float-precision affine with Lanczos) and pipe raw frames to ffmpeg. That avoids both zoompan jitter and a browser.
- Speed/quality evidence across tools: no benchmarks found, apart from the Hyperframes numbers above.

### Captions and audio
- VERIFIED: ASS karaoke tags. https://aegisub.org/docs/latest/ass_tags/
  - `\k` is a hard switch per word, with the duration in centiseconds. `\kf` (identical to `\K`) sweeps left to right.
  - The fill goes from the secondary colour (`\2c`, before the word) to the primary colour (`\1c`).
  - Durations are sequential, not absolute.
  - Our words.json becomes one `{\kf<cs>}word` per word.
  - libass renders it. FFmpeg's `subtitles`/`ass` filter was confirmed to exist, but I did not read its option text.
- UNVERIFIED: ASS versus an HTML overlay. ASS needs no browser, which is better on Colab. HTML gives richer styling. I did not test either.
- VERIFIED: YouTube upload settings. https://support.google.com/youtube/answer/1722171
  - MP4 with moov at front, H.264 High profile, 4:2:0, BT.709, closed GOP of half the frame rate.
  - AAC-LC at 48 kHz.
  - Bitrate for 1080p SDR: 8 Mbps at 24/30 fps, 12 Mbps at 60 fps, variable.
- Loudness: official YouTube statement not found.
  - The Help page for the loudness article returned 404, and a search of support.google.com returned only the Stable volume pages.
  - -14 LUFS is REPORTED by third parties only (e.g. https://productionadvice.co.uk/youtube-loudness/). They also say YouTube turns loud audio down.
  - Whether it also turns quiet audio up is in conflict between sources.
  - Measurement is VERIFIED: ffmpeg `loudnorm` has I (default -24), LRA (7), TP (-2), `measured_*`, `linear`, `print_format=summary|json`, and supports single and double pass. https://ffmpeg.org/ffmpeg-filters.html (section 8.97)
  - Plan: pass 1 with `print_format=json`, pass 2 with `measured_*` and `linear=true`.
- Not found: caption safe-area numbers for YouTube. I did not source this. Do not state numbers from memory.

### Maps and licences
- VERIFIED: Natural Earth is public domain, with no attribution required. https://www.naturalearthdata.com/about/terms-of-use/
- VERIFIED: OpenStreetMap needs credit, and the ODbL must be made clear. "If you alter or build upon our data, you may distribute the result only under the same license." https://www.openstreetmap.org/copyright
  - OSM does not provide free tiles for third parties.
  - Whether a rendered map image is a Produced Work is not answered on that page. Not found. Prefer Natural Earth and public-domain historical maps to avoid the question.
- Image motion guidance (pan/zoom speed, hold time, crossfade length): not sourced. Anything I would give is UNVERIFIED taste. Test with the user.

## 2. Conflicts with our plan
- Hyperframes is not Python and needs Node 22 plus a downloaded Chrome. Colab install cost and risk are unproven.
- Telemetry is real and probably on by default. It must be disabled before the first command, via env var. It is not the same as "no telemetry".
- The user says "Python 3.13" on Colab. Hyperframes does not use Python, so that does not matter for it.
- Hyperframes needs `--no-low-memory-mode` and `--workers N` to be fast. Colab has about 2 vCPU (UNVERIFIED), so expect around the slow end.
- The Hyperframes docs call it "built for agents". The strengths in its comparison are agent authoring and HTML animation. We do not need those for a pipeline driven by fixed JSON.

## 3. Ranked recommendations
1. Python plus FFmpeg, no browser.
   - Python (PIL or OpenCV) builds Ken Burns frames and pipes them to `ffmpeg -c:v libx264`.
   - Captions come from a generated ASS file with `\kf`, burned in with libass.
   - Audio mix: narration plus music with `amix` or `sidechaincompress`, then loudnorm two-pass.
   - Why: fewest moving parts on Colab, no licence or telemetry issue, and it avoids zoompan jitter.
   - Falsified if: ffmpeg lacks libass on Colab, or Python frame generation is too slow.
2. Hyperframes only if we need HTML-designed title cards or animated map overlays.
   - Pin the version, set `HYPERFRAMES_NO_TELEMETRY=1` and `DO_NOT_TRACK=1`, do not sign in.
   - Render those pieces as short clips and composite in ffmpeg.
3. Maps: Natural Earth in geopandas or matplotlib, with Manim only if we want animated route drawing. The user can choose whether Manim's maintenance state is acceptable.
4. Avoid Remotion unless the user confirms the licence thresholds fit. Avoid editly (headless-gl on Linux).

## 4. Objections to my own conclusion
1. I did not test ffmpeg on the user's Colab. libass may be missing. Check with `ffmpeg -filters` and `ffmpeg -buildconf`.
2. Hyperframes has the better ecosystem (92k stars, daily releases, docs). Rolling our own frame code could cost more time than I assume. Open.
3. My Python-frame approach is untested for speed. Per-frame Lanczos on 1080p frames could be slower than Hyperframes's 31 fps claim. The cheapest test settles it.

## 5. Open questions for the user
- Is the output only stills with pan/zoom plus captions, or do you want animated maps and title cards? That decides between rec 1 and 2.
- Do you have 1 person or more than 3 working on this? That is the Remotion licence question.
- Are you willing to disable telemetry yourself? I will not run any install without your yes.
- What caption look do you want (word colour, size, position)? That is your choice, not a fact.

## 6. Minimal architecture and cheapest falsifying test (outline, not run)
- Input: `scenes.json` listing, per scene, image path, narration.wav, words.json, pan/zoom start and end rectangles, and caption style.
- Steps:
  1. A script writes `captions.ass` from words.json.
  2. A script renders each scene to `scene_N.mp4` through a raw-frame pipe to ffmpeg.
  3. Concatenate with a crossfade (`xfade`, or just cuts).
  4. Mix audio, loudnorm two-pass, mux to MP4 with `-movflags +faststart`, `-pix_fmt yuv420p`, bt709 tags, `-ar 48000`, AAC.
- Test on Colab with one 60 s scene (one image, one WAV):
  - Pass: `ffmpeg -filters | grep -E "ass|subtitles|loudnorm"` shows all three. Render at or above about 5 fps (i.e. 10 min of video in under about 2 h; a threshold I picked, the user may move it). Output plays in YouTube-compatible form.
  - Fail: any filter is missing, or the render is too slow. Then try Hyperframes in a separate test.

## Sources
- https://github.com/heygen-com/hyperframes
- https://raw.githubusercontent.com/heygen-com/hyperframes/HEAD/LICENSE
- https://hyperframes.heygen.com/ and its docs: guides/rendering.md, guides/performance.md, concepts/determinism.md, help.md, packages/cli.md, changelog, guides/hyperframes-vs-remotion
- https://github.com/heygen-com/hyperframes/tree/main/packages/cli/src/telemetry
- https://computingforgeeks.com/install-hyperframes-linux/
- https://raw.githubusercontent.com/remotion-dev/remotion/HEAD/LICENSE.md
- https://www.remotion.dev/docs/pricing
- https://github.com/Zulko/moviepy
- https://github.com/mifi/editly
- https://github.com/redotvideo/revideo
- https://github.com/motion-canvas/motion-canvas
- https://github.com/ManimCommunity/manim
- https://trac.ffmpeg.org/ticket/4298
- https://aegisub.org/docs/latest/ass_tags/
- https://support.google.com/youtube/answer/1722171
- https://ffmpeg.org/ffmpeg-filters.html
- https://productionadvice.co.uk/youtube-loudness/
- https://www.naturalearthdata.com/about/terms-of-use/
- https://www.openstreetmap.org/copyright
