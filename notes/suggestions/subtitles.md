# Suggestions from v3-13 (what, why, cost, risk, where). Section 4.2 status first.
| # | Item | Status |
|---|---|---|
| 1 | Re-align one paragraph from an amber word | BUILT (word editor + banner; replaces that paragraph's edits with a notice; aligner run on real GPU UNVERIFIED) |
| 2 | Accept audio timing: word / line / whole video | BUILT |
| 3 | Shorts style from the chosen style | BUILT (size x1.35, middle, 1 line of 24) |
| 4 | Contrast check on the real picture + one-click box | BUILT (region mean colour, WCAG ratio, 4.5) |
| 5 | AI label / claim tag / title card overlap check | BUILT (block size is an estimate; see docs) |
| 6 | SRT / VTT / ASS download | BUILT |
| 7 | Find and replace one word everywhere (text only) | BUILT |
| 8 | Next amber word key + counter | BUILT |
| 9 | Swatches from the Look palette | BUILT |
| 10 | Reading-speed heat strip | BUILT |
| 11 | Per-word emphasis | NOT BUILT: needs per-word ASS events and a layout-stable preview; cost M, risk medium |
Other ideas
- Underline / Pop highlight: NOT BUILT (reflow, see research). Could do Underline with per-word events if the USER wants it (M).
- Inspector presets for subtitle_style still use the old folder; the page copies them once. Unify with the Styles page (session 14), then delete markers.
- Estimated timing for paragraphs without alignment is preview-only; the render shows no captions there. Using the estimate in the render is a behaviour change: ask the USER (S).
- The SRT/VTT files written by the engine use `sub_options`, not the style's pacing; downloads from this page use the style. Make the engine use the style (S, low risk).
- Undo for find-and-replace (it writes paragraph edits; Reset paragraph / Accept all undo it). S.
- Waveform from episode.wav only; no playback when episode.wav is missing.
