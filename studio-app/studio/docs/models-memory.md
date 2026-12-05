title: AI models and memory
The voice model (VoxCPM2), the speech check (Whisper) and the caption aligner (wav2vec2) are loaded once for the whole app and use GPU memory.

- **Unload now** drops the model, runs garbage collection and empties the CUDA cache. The next job that needs it loads it again; the app says *Loading voice model…* and shows how long it took last time.
- **Manual** never unloads by itself. **Ask** shows a small card after the idle time. **Auto** unloads on its own and logs it.
- **Unload when the work is done** frees them as soon as no job runs.
- Models never unload while a job runs. The measured GPU number needs a GPU; without one it says so.
