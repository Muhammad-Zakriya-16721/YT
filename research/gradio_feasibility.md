# Gradio 6.32.0 front-end feasibility for the VIDEO wizard (2026-12-01)

Setup: Gradio 6.32.0, page inside `gr.HTML(js_on_load, server_functions)`, headless Chromium 158 (Playwright, `--no-sandbox`, software raster, 4 cores, 16 GB), localhost (no proxy, no network latency). All numbers are MEASURED by us, **n=1 per cell, local loopback**, so read them as relative comparisons, not Colab latency. Scripts and assets: `/tmp/feasibility/` (`srv.py`, `page.js`, `bench1..5.py`). Colab claims are labelled; nothing was tested on Colab.

## 1. Results table (measured)

| Test | Result |
|---|---|
| 200 thumbs 400x300 (2.2 MB total), Gradio file route, eager | all loaded 0.74 s; first image 26 ms; RSS +32 MB; scroll p95 16.8 ms, 0 frames >33 ms |
| same, `loading=lazy` | 65 requests at load, 200 after scrolling; first image 33 ms; scroll 0 slow frames |
| same, IntersectionObserver (rootMargin 400px) | only 40 requests at load (200 after full scroll); scroll 0 slow frames |
| same, base64 data URLs via `server.b64s()` | one 35 ms call, ~2.9 MB JSON (+33%), all shown 0.38 s; heap +5 MB JS (strings); not cacheable, re-sent every call |
| same, custom static route `/static_thumb/{n}` | fastest (0.3 s, first 3 ms); same scroll result |
| 200 ORIGINALS (2500x1875, 1.7 MB each, 340 MB total) as `<img>` scaled to 200 px, eager | settle 2.1 s; **RSS +885 MB** (850 -> 1735); scroll smooth only because all were already decoded |
| originals, `loading=lazy` | RSS +656 MB at load, then 1747 MB after scroll; **scroll p95 167 ms, max 267 ms, 13 frames >33 ms** |
| originals, IntersectionObserver | RSS +616 MB, 1799 MB after scroll; **p95 183 ms, 23 frames >33 ms** |
| Peaks computed server-side (numpy, 10 min 24 kHz mono WAV) | 51 ms compute; round trip 59 ms (1000 pts, 39 KB JSON) / 64 ms (4000 pts, 158 KB); canvas draw 1-2 ms; RSS +3-5 MB |
| Browser `decodeAudioData`, 10 min 24 kHz mono 28.8 MB WAV | fetch 113 ms + decode 623 ms (+45 ms peaks loop); decoded to 44.1 kHz float32 = 106 MB PCM; RSS +205 MB |
| same, 10 min 44.1 kHz **stereo** 106 MB WAV | fetch 382 ms + decode 716 ms; 212 MB PCM; RSS +217 MB |
| `<audio>` on file route: seek to 300 s | 8 ms; plays (advance 1.46 s in 1.5 s); click at 25 % of canvas gave `currentTime` 150.2 s (expected 150) |
| Playhead via rAF reading `currentTime` | 120 samples, monotonic, moves with playback |
| MP4 H.264 480p 20 s, 3 MB, faststart | metadata 26 ms; 5 seeks 11-54 ms; 0 dropped of 80 frames; 40 rapid scrub seeks ended at the right time (1.4 s) |
| WebM VP9 same | metadata 6 ms; seeks 17-39 ms; 0 dropped |
| MP4 padded to **213 MB** (moov at front; padding is a trailing `free` atom, so decode cost is not 200 MB-real) | metadata 22 ms; seeks 21-45 ms; Chromium made ~12 range requests, all 206 |
| MP4 without faststart (moov at end) | works: 2 range requests (`bytes=0-`, then tail `bytes=3014656-`); metadata 20 ms locally |
| Storyboard DnD (HTML5, 8 cards) | Playwright `drag_to` and raw mouse down/move/up both reorder correctly |
| Storyboard keyboard | Alt+Down/Up moves the focused card; focus stays on the moved card; live region says "Scene 3 moved to position 4 of 8"; Up/Down buttons reachable by Tab, Enter works, focus stays on the button |
| axe-core (wcag2a/aa/21aa/22aa + best-practice) | 0 violations on the prototype subtree; whole Gradio page: 3x `color-contrast` (serious), from Gradio chrome, not our markup |

## 2. Findings per task

**Images.** The URL form is `<root>/gradio_api/file=<absolute path>` (VERIFIED, works; I read `root` from `window.gradio_config.root`, do not hard-code `location.origin` because Colab serves under a proxy). Rules (VERIFIED, https://www.gradio.app/guides/file-access, fetched today): the folder must be in `allowed_paths` (else 403, measured: `/etc/passwd` and `..` traversal both 403); `blocked_paths` wins; returned files are copied into the cache only if in allowed_paths, cwd or temp dir. Measured quirks: dotfiles under an allowed directory ARE served (200), contrary to what the doc says about the cache path; spaces, `#`, `%` and non-ASCII must be percent-encoded by us (`a%20b%23c%25d%20%C3%A9.jpg` works; unencoded `#` fails with 000/broken); the route sends `ETag` and `Last-Modified` but **no `Cache-Control`**, and it ignored `If-None-Match` and `If-Modified-Since` (always 200 with full body). So browsers can only use heuristic caching; every reload may re-download. Our own route can send `Cache-Control: max-age`.
The big result is not the transport, it is decode size: showing 2500 px originals at 200 px costs ~0.65-0.9 GB RSS for 200 images and janks scrolling; thumbnails cost ~30 MB and never janked. Lazy loading with originals made scrolling worse (decode happens while scrolling). Lazy/IO reduces initial requests 200 -> 40-65. Base64 works but is the worst for payload, caching and repeated polls.

**Custom static route.** `app, url, _ = demo.launch(prevent_thread_lock=True)` returns the FastAPI app; `@app.get('/static_thumb/{name}')` added afterwards worked (VERIFIED). A `@app.get` route answers HEAD with 405, use `api_route(methods=['GET','HEAD'])`. Whether this still works through the Colab proxy and with `server_functions` is not tested (open).

**Waveform.** Server-side peaks win: 40-160 KB, 60 ms, near-zero browser memory, and the peaks can be cached per take at synthesis time (a 10-minute decode is 0.6-0.7 s and 105-212 MB in the browser tab, which is acceptable once but multiplies per take). Use min/max pairs, 1000-2000 points for a 1200 px canvas; 4000 is only useful for zoom. Click-to-seek and playhead worked with `<audio src=file-route>` (range supported, see below). Draw the playhead as a separate absolutely-positioned element or second canvas, not by redrawing the waveform.

**Storyboard.** HTML5 DnD plus keyboard (Alt+Arrows, Up/Down buttons, aria-live) both work inside a `gr.HTML` page and pass axe. Gotchas: move the existing `<li>` node (do not re-render) so focus is kept; restore focus to the clicked button; HTML5 DnD does not fire on touch in all browsers (UNVERIFIED for iOS; the keyboard/button path is the touch fallback). Not tested: persisting the order via a server function (the one-argument rule applies: send `{order:[...]}`).

**Video.** `/gradio_api/file=` returns `206` with correct `Content-Range` for `bytes=a-b`, `a-` and `-n` (VERIFIED by curl and by Chromium). Multi-range (`bytes=0-9,20-29`) gives 500, browsers do not send it. `HEAD` works and reports Content-Length. A 213 MB file seeks as fast as a 3 MB one (the server reads from the offset). Server throughput: full-body 213 MB in 0.57 s (371 MB/s), but **ranged reads are about 30 MB/s** (50 MB range 1.72 s, 10 MB 0.33 s; three parallel 50 MB ranges 6 s total). Fine for playback (video bitrate is 0.3-1 MB/s), slow for bulk ranged downloading. No size limit on the serve route is documented (`max_file_size` covers uploads only; doc does not mention Range or video: "not found" for any official statement). I found no Gradio-documented limit; the real limit on Colab will be the proxy (open). Moov at the end still works, but costs a second range request, use `-movflags +faststart` anyway. This Chromium has H.264 (`canPlayType` "probably"); Playwright's build is not the typical open Chromium, real Chrome has it too, Firefox on Linux may not (UNVERIFIED).

## 3. Colab iframe differences

- VERIFIED (colabtools source, https://raw.githubusercontent.com/googlecolab/colabtools/main/google/colab/output/_util.py, fetched today, file date not shown): `serve_kernel_port_as_iframe` creates `<iframe>` with `src = new URL(path, proxyPort(port))`, `allow = accelerometer; autoplay; camera; clipboard-read; clipboard-write; gyroscope; magnetometer; microphone; serial; usb; xr-spatial-tracking`; **no `sandbox` attribute, no `allowfullscreen`**. The `allow` list has no `fullscreen`.
- MEASURED in a local cross-origin iframe built with exactly those attributes (parent `localhost:7901`, child `127.0.0.1:7900`): localStorage works; `navigator.clipboard.writeText` works from a click (fails without a user gesture, and fails with NotAllowedError if `allow=clipboard-write` is missing); blob download and `<a download>` of a file-route URL both download; a synthetic file drop reaches the page's own `drop` handler; **`requestFullscreen()` is rejected: "Disallowed by permissions policy"** (consistent with MDN, https://developer.mozilla.org/en-US/docs/Web/API/Fullscreen_API, modified 2026-10-30: cross-origin iframes need `allow="fullscreen"`). So an in-page "fullscreen preview" button will not work on Colab; use a large in-page modal instead, or `serve_kernel_port_as_window` (new tab, where fullscreen works).
- UNVERIFIED on Colab (the outer Colab output frame is `https://<id>-0-colab.googleusercontent.com/outputframe.html` per a 2023 write-up, REPORTED, https://ndevtk.github.io/writeups/2023/06/23/outputframes/; that page lists no sandbox flags): whether the outer frame's own sandbox flags propagate to this nested frame, whether Colab's notebook keyboard shortcuts steal keys (Alt+Arrow, Space, arrows) when the iframe has focus (keys go to the focused iframe document, but Colab's parent listens only in its own document; REPORTED-level reasoning, not tested), third-party storage partitioning/blocked 3rd-party cookies in Safari/Firefox (localStorage may throw: wrap every access in try/catch), real drag of files from the laptop into the iframe (synthetic drop worked, OS-level drag not testable headless).
- Web search found no Colab issue or doc listing these items; "not found", not "does not happen".

## 4. Recommended patterns and budgets

1. **Thumbnails**: generate a 400x300 (or 320x240) JPEG q80 per image at upload/generation time, store next to the original, show only that in the grid (it can be 2x the displayed size for retina). Serve with the file route (works, simplest) or a tiny static route with `Cache-Control: max-age` if reload cost matters. Never `<img src=original>` in a grid. Full image opens in a modal on click.
2. **Grid**: `loading="lazy" decoding="async"` plus explicit `width/height` (or CSS aspect-ratio) to stop layout shift; IntersectionObserver only if you need to cancel or prioritise. Budget: <=300 thumbs on screen, <=60 KB each, <=15 MB total, tab RSS growth <=100 MB, 0 frames >33 ms in a scroll test. Beyond ~500 images paginate or virtualise.
3. **Waveform**: server peaks (min/max, 1000-2000 pts, rounded to 3 decimals), cached per take; canvas 1 layer + playhead layer; seeks through `<audio>` on the file route. Budget: peaks payload <=200 KB, <=100 ms.
4. **Storyboard**: HTML5 DnD with handle + Alt+Arrow + Up/Down buttons + `aria-live="polite"`, a single list rendered once and updated in place; send `{order:[...]}` to a server function on drop/move (debounce 300 ms). Budget: <=100 cards; reorder frame time <16 ms.
5. **Video**: H.264 480p/720p MP4 with `+faststart`, short preview clips, `<video preload="metadata" controls>` on the file route; do not use base64 for video. Budget for preview <=100 MB; larger files work technically (213 MB tested) but depend on the Colab proxy.
6. **General**: all localStorage in try/catch; no fullscreen API; every URL built from `gradio_config.root` and `encodeURIComponent` per path segment; poll payloads must not carry images/audio, only ids and paths.

## 5. Risks needing a real Colab test (one cell each)

Run each after `output.serve_kernel_port_as_iframe(PORT)`; the server is the `srv.py`-style Gradio app on PORT.
1. **Proxy and file route**: in the page, `fetch(fileURL, {headers:{Range:'bytes=0-99'}})` on a 100 MB file, print status, Content-Range, time; then the same for a 200 MB MP4 in `<video>` and seek to 50 %. Falsifies "large video works on Colab".
2. **Thumbnail grid load**: build the 200-thumb grid with `loading=lazy`, print time-to-settle and `performance.getEntriesByType('resource')` count/failures (Colab proxy may throttle many parallel requests).
3. **Static route**: after `launch(prevent_thread_lock=True)` add `app.get('/ping')`, then `fetch('/ping')` in the page; confirms custom routes survive the proxy.
4. **Permissions snippet** (print results in the page): `[location.origin, window.self!==window.top, document.featurePolicy.allowsFeature('fullscreen'), typeof navigator.clipboard, (()=>{try{localStorage.x=1;return 'ls ok'}catch(e){return String(e)}})()]`, plus a `requestFullscreen()` click test and `<a download>` test.
5. **Keyboard**: a page that logs `keydown` with `key/altKey` for Alt+Arrow, Space, Ctrl+S, Esc and `defaultPrevented`; confirms Colab does not intercept them.
6. **OS file drop**: a drop zone logging `dataTransfer.files`; drag a file from the laptop onto the iframe (cannot be automated).
7. **Reload and tab sleep**: start a long job, reload the cell output and the browser tab; with the server-side engine this should hold, check the proxy URL stays valid (Colab proxy URLs can change per output).

## 6. Objections (and answers)

1. *"Headless loopback numbers say nothing about Colab."* True for network time; the decode-memory and jank results (originals vs thumbs) are CPU/RAM bound and transfer. Colab proxy latency/throughput is open (tests 1-2 above).
2. *"Software raster in headless makes frame times meaningless."* Frame times were capped at vsync 16.7 ms and the thumbs case never exceeded it; the originals case janked even without GPU, but a laptop GPU would likely do better (UNVERIFIED), so treat as upper bound for jank and lower bound for memory risk.
3. *"The 213 MB file is padding, not real video."* Correct. It tests serving, range and seeking, not decode; real 200 MB H.264 at high bitrate decodes at the same rate as the 3 MB sample only if bitrate is realistic. Test with a real file.
4. Also open: Safari/Firefox, mobile touch DnD, screen-reader testing (axe finds ~30-40 % of issues only; a manual NVDA/VoiceOver pass is needed for the live-region announcements).

## 7. What would falsify these recommendations

Colab proxy blocks or throttles ranged requests (video recommendation falls back to short clips or a download link), parallel image requests get serialised (use sprite sheets or fewer thumbs), or keyboard shortcuts are intercepted (change shortcut to buttons-only).
