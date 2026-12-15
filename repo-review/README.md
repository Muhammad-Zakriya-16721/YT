# repo-review (work branch only, not for main)

Made 2026-12-15 by Claude for Batool's review. The first commit changed only this folder; the later commits add features to the app itself. **What was added and how it was tested: [CHANGELOG.md](CHANGELOG.md).**

- `REPORT.md`: every repo checked (your 109 + new finds), with stars, last commit, licence, AI use, paid API, GPU need.
- `GAP_MAP.md`: what Voice Studio lacks today and which repo could fill each gap, with what is verified and what is yours to decide.
- `prototypes/duck_mix.py`: background music that dips under the narration (ffmpeg). Run the test: `python3 repo-review/prototypes/test_duck_mix.py` (needs ffmpeg). Passed here. Not wired into the app; music must be music you own or CC0.
- `colab/voxcpm_tone_prefix_test.ipynb`: does a tone note like `(slow, solemn tone)` change your narrator voice? T4. Untested.
- `colab/wan21_broll_test.ipynb`: can Wan2.1 1.3B make a short B-roll clip on a free T4? Untested.
- `colab/broll_batch.ipynb`: B-roll clips for your own lines, using the app's `studio/broll.py`. Run after the test above. Untested.

All notebooks write only to `My Drive/VoxCPM_Studio/repo_review_tests/`, delete nothing, and end the Colab runtime in their last cell.
