# Suggestions from the Voices page (session 6). Nothing here is built unless marked BUILT.
1. BUILT (small): first saved voice becomes the default automatically (the person can change it at once; chip says Default). Why: a new user otherwise starts videos with "No voice yet". Risk: none (no video changes).
2. BUILT: "Check all voices" health badge on the page (from cached clip checks); drop a WAV anywhere on the page; last selected voice remembered; toast with Undo for delete; copy voice id.
3. Multi-sample voices (USER: later). Data shape: `voices.py` stays one `clip`; the page API already returns `samples: [{file, duration, url}]`. Extending = add `samples` to voice.json, keep `clip` as the first (read-compatible). Cost: M. Risk: voice signature must include all samples.
4. Pronunciation set in Voice defaults: the Inspector DEFAULT scope drops `pronunciations` on save (session 5 design); the shared `pronunciations.json` is a separate store. A "channel pronunciations" editor on this page would need a decision (one list per channel vs per voice). Cost: M.
5. "Used in N videos" counts only videos present on THIS machine (project.json). Videos that exist only on Drive are not counted until restored. Fix: write `voice_id` into the per-video Drive manifest (storage.py, session 19). Cost: S. Risk: manifest schema bump.
6. Link "used in N videos" to the Home list filtered by that voice (needs a Home filter by voice). Cost: S-M (home.js).
7. Voices on Drive are not queued/synced by SyncHub (written directly to Drive). If the app ever runs with a LOCAL shared folder, add voices to the SyncQueue. Cost: M.
8. Trash housekeeping: show size of `voices/_trash` and a copyable path so the user can empty it on Drive; or "Delete for good" with the typed-confirmation pattern of session 19. NOT built: the app never deletes Drive data (user rule).
9. Compare: allow 3+ voices (A/B/C) and a "blind" shuffle. Cost: S. Risk: GPU time.
10. Test sentence presets (a numbers sentence, a long sentence, a names sentence) to hear weak spots. Cost: S.
11. Record a replacement sample for an existing voice from the detail panel (keeps id, asks "Replace?" with the used-in count). Today: New voice with the same name does it (guarded). Cost: S.
12. Waveform of the sample drawn on demand (peaks from the WAV, cached like the Voice step) instead of only the progress bar; the user said no fake waveforms, a real one is fine. Cost: S.
