# Step 7: Render
Tab: **Render**. Spec: `design/ia_v3/spec/render.md`; schema `../schemas/render.md`. Built and merged 2026-12-10 (v3-16, minimal scope: Draft/Final, 16:9/9:16, blockers, progress, cancel, retry, result player). Automated tests pass; UNVERIFIED on a real Colab. NOT built yet: per-beat progress bar, out-of-date chip, beat range, fades, 540p draft. Trust what the page shows and correct this file.
## Goal
A draft video file first (fast, check it), then optionally a final.
## Questions to ask
1. Draft first? (Yes, always (Recommended).) 2. Format: 16:9 (Recommended) / 9:16 Short (a Short must be 3 minutes or less; the app warns). 3. Burn subtitles in? (match step 5.) 4. Final settings: resolution (1080p default), fps 30, crf 20, loudness -14 LUFS, outro seconds (10-20 if you will use end screens). Defaults are fine unless the person has a reason.
## Clicks
**Render draft** (one primary button per state), watch progress (per-beat bar, elapsed, ETA only after measured beats), **Cancel** (confirm; no half file), play the result, **Render final** only after the draft is approved. Settings beyond the common ones: Advanced (`Alt .`) > render. Failure names the beat; **Retry beat** / **Retry all**.
## Done when
A draft or final file exists; Package unlocks (draft is enough).
## Pitfalls
Do not render while voice jobs run; do not close Colab while rendering; the run happens on the GPU machine and can take minutes: say "I do not know how long" unless the app shows a measured ETA.
