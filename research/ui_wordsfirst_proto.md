# Words-first prototype: findings (2026-12-02)
Code: `design/wordsfirst_proto/` (run: `python3 app.py`). Screens: `design/screens/wf_{doc,selected,review,flagged}.png`. Gradio 6.32, local Chromium, n=1, loopback (not Colab).

## What works
- 10 paragraphs / 14 beats (6 demo + 4 invented placeholders), beat visuals inline at each beat's first word: real PD thumbs, drawn diagram PNGs, CSS title cards. Chips: status (icon + colour + label), source/licence, duration.
- Click a beat -> side panel: narration, large pick, numbered candidates (click or keys 1-6), picture/diagram/card switch, flags with origin (app/AI/you), note, search again (fake 0.5 s), approve/flag/undo.
- Review mode: J/K/arrows, A/F/U, "n of N reviewed" progressbar, aria-live announcements, roving tabindex (exactly one beat has tabindex 0), visible focus ring, auto-advance after approve, undo jumps back to the undone beat.
- Server-side state: every action is one `server.act({...})` call that returns only the changed beat; selection and review mode are stored too, so a reload restores the exact view (tested).
- Typing in the note field does not trigger shortcuts (tested). Console clean.

## Measured (headless Chromium, localhost)
- Page load: 45 requests (20 script, 12 stylesheet, 1 font, 1 fetch = `get_state`, 10 images), ~490 KB transferred, 403 DOM nodes.
- Gradio shell first-contentful-paint 116-140 ms; our document rendered 200 ms after navigation warm, 1.17 s wall on the very first cold load (Gradio JS chunks dominate). One server round trip is on the critical path (`get_state`), then images lazy-load (`loading=lazy`, <=22 KB each).
- Not measured: Colab proxy latency, long documents (14 beats only), real screen reader.

## What does not work / limits
- **Gradio chrome fights the layout**: needed `fill_width=True`, global CSS to remove padding and footer, `apply_default_css=False`; a 100vh app inside Gradio's wrapper has no guarantee on Colab's iframe height.
- **No push from server**: `server_functions` are request/response only; progress (search, render) needs polling or `gr.Timer`. State sync with a second tab is not live.
- **Server functions take one argument and return JSON**; no streaming, no binary. Latency per action = one HTTP round trip (instant locally; unmeasured on Colab, so use optimistic UI for approve/flag in the real build).
- **Keyboard**: no interception by Gradio seen on a normal page. Not testable here: Colab's own notebook shortcuts and the iframe focus (the page must have focus; first J/K after load needs a click or Tab). Keep button equivalents (done).
- Thumbnails are 300 px, so the large pick in the panel is upscaled and soft; the real build needs an ~800 px preview made at pick time.
- Iframe/proxy (reasoned only): file route needs `allowed_paths`; URL built from `gradio_config.root`; fullscreen is unavailable (see gradio_feasibility.md).

## Recommended approach for the real stages
- **B (read-only doc)**: same shell. `get_state` returns paragraphs + beats + thumb filenames only (no data URLs). Render the document once; patch single beats in place. Generate 400 px thumbs and 800 px previews when a candidate is fetched.
- **C (edit)**: reuse `act` as one dispatcher that writes `visual_plan` JSON and returns the changed beat. Undo stack on the server; make it persistent in `review.json`-style app files, not in memory.
- **D (AI check + review)**: flags come from the check results (by=AI), review marks in an app-only `review.json`; keep the review keys as in the prototype; block export until N of N reviewed. Add optimistic updates plus a "saving..." indicator.
- Add stable beat ids before editing scripts (prototype uses array index).
- Split `page.js` into a real file served from `allowed_paths` if it grows past ~600 lines; test with the same Playwright script (`shoot.py`).
