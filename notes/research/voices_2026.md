# Voices page research (build session 6, 2026-12-07)
Labels: VERIFIED = read from a source today / ran in this repo; UNVERIFIED = only real Colab can prove.

## Reference-sample length (VoxCPM)
- VERIFIED (web search 2026-12-07, official VoxCPM docs: usage guide + cookbook on voxcpm.readthedocs.io): "5 to 30 seconds is a practical range for reference audio"; cookbook: at least ~5 s, "the more high-quality audio you provide, the better the clone"; exact transcript + audio gives the highest similarity. Very short inputs (~1 s) are weak.
- The spec said "warn if sample < 30 s". USER decision (AskUserQuestion 2026-12-07): "if online official says 5-30, go with that". So: warn under 5 s, note over 30 s; no warning for 5 to 30 s. Same rule as `clipcheck.py` and the New-voice drawer (one source: `clipcheck.rows`).
- Third-party guide (betterstack) agrees: a few clean seconds are enough, longer/cleaner improves fidelity. The API reference lists "Recommended: 4-30" with no context: NOT used.

## Where voices live (VERIFIED in code)
- `make_app.py` ROOT = `/content/drive/MyDrive/VoxCPM_Studio` and `shared=ROOT`: `<ROOT>/voices/<id>/{ref.wav, voice.json}` is written DIRECTLY on Drive. `storage.py` has no voice code: voices are NOT in the SyncQueue, NOT in per-video manifests. A write failure (Drive full, FUSE error) raises at once, so the page can say "Not saved: ..." honestly.
- UNVERIFIED on real Drive: write latency of a 24 s WAV (~1.1 MB at 24 kHz/16 bit), `os.rename` of a folder on Drive FUSE (used for Delete -> `voices/_trash`; if it fails the page shows the OS error and nothing moves).

## Browser behaviour used
- `<audio>`/`new Audio()` plays WAV from the Gradio file route (Range + cache headers from `audio_serving.py`, VERIFIED session 5). Autoplay only after a click: all play actions are clicks/keys.
- Microphone inside the Colab iframe, clipboard: handled by session 5's drawer (reused); UNVERIFIED on real Colab.
