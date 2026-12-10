# Step 2: Voice
Tab: **Voice** (voice library is the global **Voices** tab). Spec: `design/ia_v3/spec/voice.md`.
## Goal
Every paragraph has a clip that sounds right (names pronounced correctly, pauses sensible).
## Questions to ask
1. Which voice? Name the saved voice (e.g. `narrator_v2`) or "I need a new one" (then Voices tab > **New voice**: import a real 5-30 s WAV or record with the mic; the person must confirm they have the rights; the AI must never suggest cloning someone else's voice).
2. Speed/pace preference? (Default (Recommended) / slower / faster.) Changes go in Advanced > voice section (speed, pause after, pronunciation list, seed).
3. Pronunciation: which names from the pronunciation list from step 1 are hard? (Test them first.)
4. Listen to everything yourself, or only spot-check? (Listen through (Recommended) / spot-check.) Hearing back is optional but the app warns.
## Procedure and clicks
1. Pick the voice (custom select; changing it later marks clips **stale**). 2. First **Make clip** loads the voice model: about 2 minutes on the first call (a warm-up state shows). 3. **Make clip** (`G`) per paragraph, or **Make all that are left**; **Remake stale** for stale ones; **Stop queue** exists. 4. Per clip: **Heard back**: Sounds right / Redo this one / Not heard yet. **Takes**: up to 3 per paragraph, **Use this**. **Edit text** (`E`) edits inline and marks stale. 5. **Listen through** plays in order, stops at a flagged paragraph, `H` marks heard, speed 0.75-2x. 6. Wrong pronunciation: add a respelling in Advanced (`Alt .`) > voice > pronunciation list (schema in the Inspector Docs tab; use the plain respelling from the step-1 list; no IPA) then Remake.
## Done when
Every paragraph shows fresh audio, none stale/failed/generating; Look unlocks. (Tab title shows "Making audio 3/6" while running.)
## If not
Failed row: chip "failed" + Retry + reason. Offline: server buttons disabled "Needs the server": check the Saved/connection chip and Colab; clips already made are not lost. Never claim a clip "sounds right" yourself: only the person can hear it.
## Hand-off
Record: voice name, pronunciation fixes, paragraphs remade.
