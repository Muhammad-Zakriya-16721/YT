# Login, Colab lifetime, parse error, GIF (2026-12-03)
TESTED = run here (Gradio 6.32, Chromium/Playwright, ffmpeg). OPENED = read in source/official page. UNVERIFIED = reasoning. Code and screenshots: `design/login_proto/`.

## 1. Login page
**Gradio (OPENED).** With `auth=`, `GET /` returns index.html with a stub config (`auth_required`, `auth_message`); a Svelte Login form POSTs `/login`. `auth_message` is injected as HTML; `head`/`css`/`js` are not in the stub config, so they do not reach the login page. `/login` has no rate limit; passwords sit in plain text in a dict; tokens never expire. TESTED with `auth=`: `/config`, file routes, `queue/join`, `upload`, `component_server` give 401; open without login: login shell, static assets, `theme.css`, `manifest.json`, `/gradio_api/heartbeat/*`.

**Options**
- (a) `auth_message` CSS: only a `<style>` block, no control over the form, scripts do not run. Not built; rejected.
- (b) Own gate: **built, TESTED.** `launch(share=True, app_kwargs=gate.app_kwargs(user, pw), ssr_mode=False)`. `app_kwargs` goes to the FastAPI constructor, so a pure-ASGI middleware sees every HTTP and WebSocket request before any Gradio route. Gradio runs without `auth`. The share tunnel forwards to the same local port, so it is covered (reasoned from `networking.setup_tunnel`; tunnel not testable). No `mount_gradio_app` needed. (`auth_dependency=` exists but gives only a 401 JSON page.)
- (c) In-app overlay: rejected; the app, `/config` and files are already served to the browser.

**Results (TESTED).** 24 unauthenticated probes (`/config`, `/gradio_api/file=`, `queue/join`, `upload`, `component_server`, heartbeat, static, theme, openapi, mcp...) all 401; browser `GET /` gets 302 to `/login?next=/`. Wrong password 401; 5 failures then 429 with `Retry-After` 30 s, doubling to 15 min (global, since behind a tunnel the client IP is the tunnel's; the owner can be locked out by an attacker). Right password: cookie `vs_session` HttpOnly, SameSite=Lax, Secure when https or `X-Forwarded-Proto: https` (whether the tunnel sends it is UNVERIFIED; add a force-secure flag if not). Password only in the POST body; scrypt hash, constant-time compare, plain text dropped after start; session tokens stored as SHA-256, 12 h; cross-origin login 403; open redirect blocked; logout works; forged cookie 401. Chromium end to end: login, then Gradio queue/SSE button works through the gate.
- Gotcha: `launch()` calls `/gradio_api/startup-events` on itself and aborts on 401; the gate lets that one GET pass (Gradio leaves it open with `auth=` too). Keep `ssr_mode=False` (Node proxy sits in front otherwise).
- Page: `login.html`, 14 KB, no external requests, CSP set. Warm dark tokens, serif heading; voice waveform that speeds up on focus, self-drawing aqueduct line art, sun ring, two slow gears, dust motes; floating labels, focus bar, shake, lockout countdown, card lift on success. Reduced motion: all animation off, final state shown (TESTED). Screenshots 24-60 KB, looked at them.
- Not done: Inter font inlined (~100 KB); sessions reset on kernel restart.

## 2. Colab idle/timeout (OPENED: research.google.com/colaboratory/faq.html)
- "Runtimes will time out if you are idle"; VMs "are deleted when idle for a while, and have a maximum lifetime". Idle values unpublished. Free: at most 12 h "depending on availability and your usage patterns"; Pro+: up to 24 h with compute units. Restricted activities may end "without warning".
- Not stated: what happens to a share link on reclaim. Reasoned: the VM is deleted, so process and tunnel vanish and the link errors.
- Keep-alive: not mentioned in the FAQ. Listed as disallowed: "bypassing the notebook UI to interact primarily via a web UI", "file hosting, media serving, or other web service offerings", "remote control such as SSH shells", "connecting to remote proxies". **Risk: using a share-link web app as the main UI may fall under the web-UI rule.** Recommend: no keep-alive hacks; keep the cell running and tab open; everything already saves to Drive.

**Detecting a dead runtime.** The browser gets a fetch rejection or an HTTP error with an HTML/text body. One connection manager:
- Heartbeat `GET /healthz` (public, tiny, `no-store`, 4 s abort) every 5 s; do not use Gradio server functions for liveness.
- States: `connected`; `reconnecting` after 2 fails (banner, backoff 2/4/8/15 s with jitter); `stopped` after ~90 s or 8 fails: ONE banner "The server has stopped. Colab probably timed out or was closed. Open the notebook, run the last cell, open the new link", with "Check again". Health ok but API 401 means logged out: go to `/login`. On recovery: one "Back online" toast and reload state.

**Why the same error repeats for 10-15 min (OPENED: app.py, shell.js, script_page.js).**
1. `app.py:142` `gr.Timer(1.0)` + `timer.tick(rtick...)` fires a Gradio event every second forever. Each tick POSTs `queue/join`; a dead tunnel answers non-JSON; Gradio raises "Could not parse server response" and an Error toast. **TESTED: with the tunnel faked as a 502 HTML reply, 8 ticks gave 8 toasts in 8 s** (`shots/g_timer_toasts.png`).
2. `pollLoop` backs off to 8 s but never stops; `shell.js` `refresh` every 2.5 s and `showRecon` every 500 ms have no failure cap or stopped state.
3. Gradio's `component_server` client swallows HTTP errors (returns `undefined`), so `server.act` fails as a bare "no answer".
**Fix:** drop the always-on Timer (`gr.Timer(active=False)`, enabled only during a render, or fold render progress into `poll`); one `Studio.conn` owns the state; pollers skip while not `connected`, stop in `stopped`, resume on "Check again" or a good `/healthz`.

## 3. "Could not parse server response: SyntaxError ... line 2 column 1"
OPENED: Gradio's client `post_data` turns any response whose body `.json()` cannot parse into exactly this toast. Firefox "unexpected character at line 2 column 1" means a blank first line then non-JSON, i.e. a gateway/tunnel error page (which proxy: UNVERIFIED).
Ranked causes:
1. **The 1 Hz Timer (or any Gradio event) hit the tunnel while the server stalled**, and the `queue/join` POST got an error page. Matches the toast text, the blank button and the repetition (TESTED, section 2). Likely stall: models are loaded before launch (`make_app.py:45`), so the "2 minutes" is first-inference warm-up in the engine thread, which may starve the web server (UNVERIFIED; needs the GPU).
2. A request that blocks for minutes: not our case, `make()` only starts a thread and returns (OPENED). TESTED: a 130 s server function returned normally locally, and faked 504/reset replies on `server.*` give `undefined`, not this toast. So Gradio itself does not break at 130 s.
3. Tunnel read/idle timeout on a long request (value UNVERIFIED); only relevant to cause 2.
**Design that cannot produce it:** every action returns in under 1 s (start job, return id); progress only through the `poll` + `/healthz` loop with a timeout; no Gradio events on timers; warm up TTS (one dummy generation) before showing the link, with a "Warming up" UI state; client treats `undefined`/non-JSON as "not delivered" and retries via the connection manager, never as a toast.

## 4. GIF
- TESTED (1280x720, 30 fps, 4 s synthetic clip): `fps=15,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle -loop 0`. Sizes: default palette 0.85 MB; two-pass bayer 1.30 MB; 128 colours no dither 1.10 MB; 480 px at 10 fps 0.59 MB. Size follows width x fps; dither effect depends on content, so test per clip. Per-clip palette is the quality win (GIF max 256 colours). Practical caps: 480-640 px, 10-15 fps, under ~10 MB. Images to GIF (`-framerate 1/1.5 -i im%d.png` + same chain): 3 frames, 8 KB.
- YouTube (OPENED, support.google.com/youtube/troubleshooter/2888402): lists MOV, MP4, MPEG, AVI, WMV, FLV, 3GPP, WebM; GIF is not listed, convert first. GIF to MP4 works (TESTED: `-stream_loop 2 -pix_fmt yuv420p`, even size, 0.58 MB).
- "Whole GIF" could mean (A) a card/diagram animation exported as a looping GIF, (B) a GIF from several images, (C) an uploaded clip converted to GIF (or GIF to MP4 for use in the video). Ask the user which.
- Minimal feature: one "Make GIF" panel; source = scene/diagram, picked images (order, seconds each) or a clip (start, length up to 10 s). Controls: width 320/480/640, fps 8/12/15, loop on, Small/Balanced/Best presets, live size estimate with a cap warning. Preview, download, "use in this video" (stored as MP4). Background job with progress.

## Top 3 recommendations
1. Use the own-gate login (`gate.py` + `login.html`) with `share=True`, `ssr_mode=False`.
2. Remove the always-on `gr.Timer`; add one heartbeat connection manager (backoff, stop at ~90 s, one banner).
3. Make every action return at once, warm up TTS before the link is shown, and never block or use Gradio events for progress.
