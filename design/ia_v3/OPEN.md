# Open questions (recommended default first) and known gaps
1. Docs and Activity tabs? Default: no tabs; Docs live inside each inspector, Activity = bell history. Library/Settings need a design pass before build.
2. Look proposals: automatic (AI proposes 3 per video) or only from saved looks? Default: AI proposes 3 + saved looks.
3. Footer combo buttons ("Search missing", "Make rest then listen"): keep as secondary? Default yes.
4. Strict forward with Preview on locked steps (read-only): default yes.
5. Default scope of inspector Apply: This video (default) vs channel default. Default: this video.
6. Login shows "Server reachable" before auth; reveals server state to anyone with the link. Default: remove it from the public login, keep after login.
7. Rate limit is global behind the tunnel, so an attacker can lock the owner out (tested in login research). Default: accept, show lockout countdown; add owner reset by restarting the cell.
8. Where is Whisper alignment shown when it fails? Default: word track banner "Timing from script estimate" + Re-align.
## Known gaps after verification (not fixed in mockups)
- Card editor: empty lower-left and small JSON box at 1440 (spec asks full JSON editor tab).
- "Copy these steps" check state and recording-checks-pending state are specified, not drawn.
- Inspector: per-field reset appears on hover (specified, not drawn); Docs tab content not drawn; Render drawer used 480 px for the 1100 demo only.
- Scenes centre column does not stretch to use all of 1920 (drop zone aspect-capped).
- Verified only in Chromium static mockups; no real Gradio/Colab test.
