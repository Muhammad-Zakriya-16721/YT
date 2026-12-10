# Step 1: Script (story writing)
Tab: **Script**. Writing rules live in `../../skills/01-script.md` (R1-R23, claim statuses, JSON + claim sheet). Read it fully before writing; this file only adds the app flow and the questions.
## Goal
A true, well-structured narration (default 8-12 min: 20-32 paragraphs, about 1,050-1,600 spoken words; or a Short of 60 s) pasted into the app and turned into a video with **Start process**.
## Questions to ask (round 1, before research)
1. Format? (Long video 8-12 min (Recommended) / Short 60 s / other length: say it.)
2. Topic: what exactly, and why this one? (free text; offer 3 options only if the person has no idea: then ask the channel brief niche first.)
3. Our claim (thesis): one sentence that is OUR comparison/argument, not a summary. Offer 2-3 drafted theses from the topic after the sources exist; never before.
4. Sources: which will you or I open? (I search and open pages and list them / you give links / both (Recommended).) Never use a source nobody opened.
5. Last 3 videos' hook type + chapter count (for originality rule R22), if any exist.
6. Hard names/words the voice may mispronounce (list; you will test them in the Voice step).
## Procedure
1. Round 1 questions, repeat back, confirm. 2. Build the **source sheet** (fact | source | status) BEFORE prose, per skills/01 section 3. Show it; ask the person to confirm or remove claims. 3. Write the script as ONE JSON object `{"section":"script",...}` (schema: `../schemas/script.md`) PLUS the claim sheet and pronunciation list. If any [CHECK] is open: return a DRAFT with no JSON. 4. Run skills/01's check (if the person can run Python) or re-read the self-check list (section 6 there) and report yes/no per item.
## Where to click (tell the person)
Script tab > paste: either paste the plain paragraphs into the editor (blank line between paragraphs), or **Paste JSON** (top row) with your JSON (validated per field). Set Title, Format, Voice, Look in the fields if asked. Optional helpers: **Clean quotes & spaces**, **Split long paragraphs** (suggests, never cuts automatically). Then **Start process** (or `Ctrl Enter`); the button shows "Creating 2 of 3". Drafts autosave every 2 s ("Saved"/"Saving"). Import limit 1 MB, UTF-8 only. Do not close the tab while Start runs (warning appears).
## Done when
The footer on Script says Done in green and Voice unlocks. Before Start it says Ready, never Done.
## Pitfalls
`[CHECK]` or markdown/symbols left in text (spoken aloud); digits starting sentences; abbreviations that stop splitting (skills/01 R14-R16); title over 120 chars; empty `sources`. Save the claim sheet: it feeds Package (step 8) and Scenes labels (step 4).
## Hand-off to next step
Give the person: claim sheet, pronunciation list, the final script. Record in PROJECT_NOTES: title, thesis, number of paragraphs, open checks, voice name chosen.
