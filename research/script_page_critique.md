# Script page critique (ui-main 378c742)

Reviewed: 12 screenshots, JS/CSS/kit code, brief. Not run live; behaviour below is from code and shots.

## 1. Brief requirements
- Fully custom page, no Gradio widgets: PARTLY. Every shot still shows the stock header (blank project dropdown, Open, reload, "i", tab bar) and a second "Paste JSON" in the header besides the page's own.
- Empty/create flow, validation inline, live counts: MET (create_errors). Create dropdown is custom, typed new channel works.
- Rail/editor/panel, collapse at 1100: MET. Frozen paragraph count respected (no Add).
- Rail chips, sliding highlight, roving keys, progress strip: MET (script_page.js 111-114, css 36).
- Editor: dimmed neighbours, cross-fade, autosave, Undo, stale banner: MET.
- Audio card with real waveform, scrub, heard-back H/R: MET. Estimates: MET but misleading (section 5).
- Generate all / Pause / Stop, eased progress, failed + Retry: MET, with defects (section 2).
- Toast stack, skeleton, count tweens, reduced motion: MET in code. Skeleton hardly seen (hides on first state).
- Keyboard "?" popover, aria-live: MET.

## 2. Visual quality
- Generating_1440: the Make audio button is an empty brown slab. Cause: `mk.disabled=running` (js 225) on top of `aria-busy` (colour transparent); no spinner or label shows. "Making audio" appears twice (card and run box), with two unrelated timers ("0:00" and "0:01"). "Not heard yet" has a bright border but no tick, so it looks focused.
- Failed_1440: the same failure is shown 4 times (banner, card note, red box, toast) and Retry twice. Raw `RuntimeError: model out of memory` is shown to the user. The rail says "to hear" on 5 failed-adjacent items while the progress strip reads 5/6.
- Toasts stack 3 deep (stale "failed" plus "ready" plus "copied") and sit over the Estimates panel. There is no safe zone, so they hide content at 1100 and 1440.
- Rail: the rail column border stops at about y=520 and the panel border at about y=850, so columns are unequal. Everything under the editor is dead space (about 40% of the screen at all widths). The rail is cramped: 7 words clipped to about 14 characters by the chip. Ellipsis on titles: NOT acceptable. Rows 2-6 start with similar text. Fix: two-line clamp, chip reduced to glyph or moved below, `title` attribute with the full text.
- Editor card renders a blank second line under one-line text (generating, 2560); the mirror likely gets a trailing newline.
- Header: eyebrow, title and tool buttons are crammed (no space between eyebrow and h1).
- Create: label style is inconsistent ("Channel" and "Voice" sentence-case, "NUMBER" caps). Dropdown_open: with no channels the list has a single "+ New channel" and covers the new-channel field. Fields turn all red together, with the Create button far from the left column.
- Help popover covers the audio card and clips against "Make audio again"; there is no arrow or anchor cue. Paste dialog: the textarea is about 95px tall (css says 240), with the stock resize grip.
- 1100: audio and heard-back are below the fold, so Play needs a scroll. 2560: content capped around 1470px with huge empty margins (fine, but the page feels small).
- Kit fidelity otherwise good (tokens, serif editor, clay accent). Mockup differences: no Saved indicator in the header, no "Make all audio" in the footer, rail titles are full in the mockup.

## 3. Motion inventory
- Dropdown open/close: opacity+translate, 220ms ease-out; highlight slide 220ms; chevron rotate.
- Buttons: press scale(.965) 80ms, spring release 220ms; ibtn .9; primary glow.
- Rail bar: transform, d-3, ease-out. Chip swap: 200ms translateY(4px). Editor cross-fade: 130ms out, then 300ms in (about 430ms in series).
- Banner: 300ms slide, 130ms out, FLIP. Progress: scaleX d-4. Waveform build: scaleY 420ms. Toasts: FLIP, timer bar. Modal: scrim+scale. Number tween 380ms. EQ bars loop. Skeleton shimmer. Heard checkbox: spring tick.
- Reduced motion: handled in kit CSS and `anim()` guards, and the rail bar has its own rule.
- Gaps:
  - No hover on the rail row background, `.sp-nb` (colour only), the waveform (no playhead or hover) or the edit card.
  - Old chip vanishes instantly (no cross-fade).
  - Waveform progress is driven by `timeupdate` (about 4 Hz), so the playhead is steppy. Use rAF.
  - Rapid arrow keys stack 430ms fades (choose, js 174) and can race `a.cancel()`.
  - Heard click and select wait on the server round trip: no optimistic UI, so on Colab the tick lags 0.3-1 s.
  - "Copy AI instructions" has no busy state.
- Loading states exist for create, make, undo, paste, pause/stop, but the Make button is broken (above).

## 4. Interaction, a11y, robustness
- `root.addEventListener('keydown', onKey)` is added on every `buildOpen` (js 122): after a rebuild Ctrl+Enter fires twice.
- Autosave: the debounced save is cleared in `choose`; a failed edit sets `dirty` with no retry timer (just "Not saved").
- Edit while that paragraph is generating: not verified. Poll apply is skipped while the textarea is focused, so a server-side change can be silently overwritten by the next save.
- Polling: setInterval 1 s forever with no in-flight guard (slow Colab calls pile up) and no backoff. It is skipped when hidden.
- `engine.error` is global: a banner for paragraph N can show another paragraph's error, or "unknown error" after restart.
- Skeleton stays if the first state returns `ok:false` (hidden only in `apply`). Create relies on clicking `#btn-reload`; silent if missing.
- XSS: OK. Rail titles, neighbours and eyebrow use textContent; toast uses textContent; `esc()` covers the HTML inserts (no single-quote escaping, but all attrs are double-quoted). Residual risk: `VS.icon` and `el(..., html)` take internal strings only.
- Prev/next neighbour buttons expose the whole paragraph as their accessible name; the rail is a listbox containing chips.
- Colab: `/gradio_api/file=` needs allowed_paths and Range for scrubbing, untested. Clipboard has a fallback. Iframe focus untested. Global ids (`sp-*`, `window.__area`) and 4 other global listeners pollute the Gradio page.

## 5. Estimates
"Audio for 6 more paragraphs: takes ~4 s" mixes meanings: with `eta_s` it is generation time (the engine's speed estimate), without it it is audio length (same row at 2560: "takes ~61 s"; stale: "~4 s"). It is plausible only for the fake voice. A real model would be minutes. Split into "Audio length to come" and "Time to generate (needs a measured speed)", and drop "takes" when the speed is unknown.

## 6. Top 12 (impact order)
1. Fix the busy-Make button: remove `mk.disabled=running` or show the spinner and "Making…" label (js 225).
2. Remove the stock header, project dropdown and duplicate Paste JSON on this tab, or restyle them.
3. Collapse failure UI to one banner plus one rail chip plus one Retry; humanise the error text; keep the raw error in a details line.
4. Rename and split the Estimates rows (length vs generation time).
5. Rail: two-line titles, glyph-only chips, full text in `title`.
6. Toasts: dedupe (replace failed with ready), cap 2, leave a safe zone, no overlap with the panel.
7. Optimistic UI for Heard and rail select; add loading to Copy AI instructions.
8. Guard polling (in-flight flag, backoff) and listener duplication (add `onKey` once).
9. Panel sticky with equal column heights; give the empty space under the editor purpose (e.g. paragraph notes or a mini timeline).
10. Hover and playhead states for rail rows, waveform (rAF playhead), neighbours; fade out the old chip.
11. Shorten the editor cross-fade (about 160ms total) and make rapid nav cancel-safe.
12. At 1100, pin a mini audio bar under the editor; fix the dialog textarea height, the create label consistency and the blank second line in the editor card.
