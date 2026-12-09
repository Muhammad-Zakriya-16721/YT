# GIF tooling check (session v3-12, time-boxed). Report only: no dependency was added.
| Tool | Licence | What it gives | Fit for this app | Recommendation |
|---|---|---|---|---|
| ffmpeg palettegen + paletteuse (in use) | the ffmpeg build's licence (LGPL/GPL); already a hard dependency | two-pass palette, bayer/sierra/floyd dither, diff_mode=rectangle | works on Colab (apt ffmpeg), nothing new to ship | KEEP: it is the engine. 2-7 s per clip here |
| gifski (ImageOptim) | AGPL-3.0+ (crate metadata and README mirrors; commercial licence on request) https://docs.rs/crate/gifski/1.3.3/source/Cargo.toml.orig | best quality per MB (temporal dithering), Rust binary | licence is the problem: AGPL on a tool the app would ship/serve; needs a build or a binary on Colab | NOT ADOPTED. Ask the USER before any trial; licence needs a decision |
| gifsicle | GPL-2.0 (upstream; Debian lists GPL-2 or special) https://lcdf.org/gifsicle/ | lossy LZW (`--lossy`, since 1.92), `-O3` optimise | apt package, small; GPL binary called as a separate process, not linked | CANDIDATE for a later "smaller" button (10-30 % smaller is the usual claim, UNVERIFIED here: not installed in this container). Needs a USER yes (new dependency) |
| gifenc / gif.js (browser encoders) | gifenc MIT is UNVERIFIED (search returned nothing); gif.js MIT UNVERIFIED | encode in the page | no: the app already has a real encoder on the server; a browser encoder would give a second, different look and no cache | NOT ADOPTED |
| WebCodecs encoders | browser API | no GIF encoder in WebCodecs (video codecs only) | n/a | NOT RELEVANT |
Ideas copied: gifski's per-clip palette idea is the `palette: clip` default; gifsicle's optimise pass is logged in notes/suggestions/gif.md (item S1).
