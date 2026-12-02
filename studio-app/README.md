# voice-studio-core

Backend for the narration studio (pure Python + numpy, no GPU needed to test). Everything is injected, so it runs here with fakes
and on Colab with the real models.

| module | what it does |
|---|---|
| `splitter.py` | Safe paragraph/sentence handling: your breaks are respected, long blocks only get *suggested* cuts at sentence ends |
| `textprep.py` | Pause markers `[pause 0.8s]`, editable pronunciation list, years/numbers/BCE spoken out (VoxCPM phoneme mode needs normalize off) |
| `estimate.py` | Duration + generation-time estimates from speeds measured on your T4 (and one L4 run: ~1.1-1.2 s per audio second); learns this GPU's factor; progress model |
| `progress_hook.py` | Counts the model's loop iterations and can abort between iterations |
| `align.py` | CTC forced alignment of the known script to speech-model output (our own numpy Viterbi) |
| `subtitles.py` | Word times -> cues (42 chars/line, 2 lines, reading speed, no bad breaks) -> SRT / WebVTT |
| `store.py` | Project JSON (atomic), folder names, resume scan, local-to-Drive sync queue |
| `jobs.py` | The engine: audio -> Whisper check -> subtitles -> export; per-stage switches read at stage start; pause/stop/resume |
| `adapters.py` | Glue to VoxCPM2, a Transformers Whisper pipeline, and wav2vec2 (run on real Colab GPUs; see notes) |
| `preview.py` | Page that plays the episode and highlights each word, to check timing by ear |

Run all tests: `python3 tests/run_all.py`. Real-model checks: upload the zip to Drive and run `colab_acceptance.ipynb`.

## Release zip for the Colab notebooks
1. `cd studio-app && python3 make_zip.py` writes `voice-studio-core.zip` (studio/, fonts, demo/, make_*.py; no tests, no settings.json).
2. Upload it to Google Drive: `My Drive/VoxCPM_Studio/` (replace the old file).
3. Put `settings.json` (`{"wikimedia_contact": "<throwaway email>"}`) in the same Drive folder; it is never in the zip or the repo.
4. In Colab: Runtime > Run all (the notebook unzips to `/content/core`).
5. Rebuild and re-upload the zip after every code change.
