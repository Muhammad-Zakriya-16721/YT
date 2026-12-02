# Words-first document prototype (fake data, no real backend)

Run: `cd design/wordsfirst_proto && python3 app.py 7860` (Gradio 6.32), open http://127.0.0.1:7860
Keys: J/K or arrows step, A approve, F flag, U undo, 1-6 pick candidate, R review mode, Esc exit.
State lives in the server process and `state.json` (gitignored); "reset demo data" restores it. Reload keeps selection, review mode and picks.
Screenshots: `python3 shoot.py` needs Playwright (`CHROME=<path>` overrides the Chromium path); output in `design/screens/wf_*.png`.
Files: `app.py` (data + server functions `get_state`, `act`), `page.js` (UI), `page.css`, `assets/` (14 real public-domain thumbs <=300 px from Wellcome/Cleveland/AIC, 2 diagram PNGs rendered from `slope.json`/`siphon.json`).
Paragraphs 7-10 are invented placeholder text (marked in the UI).
