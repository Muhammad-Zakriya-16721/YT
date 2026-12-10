# PROJECT_NOTES: Inana's Descent, video 1 (test video for the guide)
Working name: Inana's Descent part 1 (Chapter 1.1 only) | Last updated: 2026-12-10, before step 1 (Script)

## Step status
Script: DONE (user confirmed Voice tab opened, 2026-12-10) | Voice: in progress | Look: todo | Scenes: todo | Subtitles: todo | Review: todo | Render: todo | Package: todo

## Decisions
- USER: story = `stories/inana_descent/main_story_1.txt`, faithful retelling of ETCSL 1.4.1; published as 3 videos; this test uses ONLY Chapter 1.1 (12-14 min target).
- USER: voice = `narrator_v2`.
- USER: pictures = real museum/archive pictures + cards + diagrams; AI-generated scenes only a few, each labelled on screen.
- USER: app already open in Colab, login works. Keep the video simple.
- USER: effects only what exists (camera motion, timed annotations, animated cards, diagram reveal). NO background music / sound effects (not supported yet).
- USER (round 1, 2026-12-10): rewrite script in our own words (licence); research unsupported claims, then rewrite/remove/label; common name spellings (Inana, Ninshubur, Ereshkigala, Ur, Eridu); accept ~9-10 min length for this test; keep all claims in claim_sheet.md.
- USER (style round, via MAIN request): calm scholarly tone (user delegated, AI-chose); keep tablet-break asides; measured pacing with pauses; audience everyone (AI-decided: general curious adult); NO smoke test, full chapter now; 'bg voices/effects' = background music/ambience (not supported, not promised); USER says they hold rights to narrator_v2 (unverified; test in step 2). Details: notes/suggestions/narration_style.md.
- Guide pass: format = long video, topic fixed, hook type = scene/fact (to confirm).

## Produced
- Verification vs ETCSL translation (https://etcsl.orinst.ox.ac.uk/section1/tr141.htm, opened 2026-12-10): see "Verified" below.

## Verified against ETCSL 1.4.1 (lines 1-175, Chapter 1.1)
OK (matches the translation page):
- 412 lines (last range "411-412").
- Hook: 2 offices (en, lagar) + 7 temples (E-ana/Unug, E-mushkalama/Bad-tibira, Giguna/Zabalam, E-shara/Adab, Barag-dur-jara/Nibru, Hursaj-kalama/Kish, E-Ulmash/Agade), each followed by "and descended to the underworld". One manuscript adds 8 more (Umma, Urim, Kisiga, Jirsu, Isin, Akshak, Shuruppak, Kazallu) = 15 temples.
- Seven divine powers; 9 adornments (turban, wig, small lapis beads, twin egg beads, pala dress, mascara, pectoral, ring, rod+line) = our count, poem does not number them. 7 items removed at 7 gates; wig and mascara never removed. One ms. adds rod+line at gate 1.
- Instructions 26-72: no deadline in days given to Ninshubur; "three days and three nights" only at 173 (narrator). Absence claim holds for this translation.
- Neti, Ganzer, Gud-gal-ana (Gugalana) funeral pretext, thigh slap, lip bite, bolt seven gates, order to take clothes.
- Seven Anuna judges; look of death / speech of anger / shout of heavy guilt reused at 354-358 for Dumuzid (not Inana). Ereshkigala is made to rise by Inana; the Anuna judge.
- Step line ranges in the story's header table match the ETCSL line ranges.
WRONG or UNSUPPORTED in the story text (must fix before script):
1. "By now she has stopped asking, or the poem has stopped telling us that she asks." FALSE: "What is this?" appears at all 7 gates (129-163).
2. "Seven times" after the refrain: the refrain follows 9 items in lines 6-13 (2 offices + 7 temples). Say "nine times" or "after each of the seven temples".
3. "one OLD copy": ETCSL says "1 ms." only; "old" unverified.
4. "copied nearly four thousand years ago": not on the ETCSL page; needs a source (UNVERIFIED).
5. "a worshipper's voice breaks in" (line 4 "My mistress"): our reading, not stated by the poem.
6. "Scholars usually describe [the me] as powers that make kingship, ritual and city life work": no source opened (UNVERIFIED).
7. "In many retellings, it is Ereshkigala who strikes her down": no source (UNVERIFIED); delete or source.
8. "He opens the first door, for her alone": poem says "each of the doors ... separately"; "for her alone" is added.
9. "Nobody sends her. Nobody summons her.": inference (poem silent) -> must be spoken as our reading.
10. "Nothing she carries is a weapon", "arithmetic will not come out even": our reading/arithmetic -> label.
11. Names: story uses Ninshubur/Ereshkigala/Ur/Eridu; ETCSL spells Nincubura/Erec-ki-gala/Urim/Eridug (same names, different transliteration; fine, but pick one spelling and keep it).
Out of Chapter 1.1 scope (NOT checked now): Dina Katz two-source theory, Geshtinanna, Gabbay/Peled, Shara/Lulal not sons, half-year decree.

## Licence / originality (OPEN)
- ETCSL credits page (https://etcsl.orinst.ox.ac.uk/edition2/credits.php) shows only a copyright notice; no open licence found. Oxford Text Archive terms (via web search) restrict commercial use; whether they govern ETCSL translations is UNVERIFIED.
- Story overlaps the ETCSL translation heavily: 197 shared 4-word spans, 137 shared 5-word spans in Chapter 1.1 (script rule R21 allows 3+ consecutive words only for names and quotes). Needs rewrite in our own wording (or written permission).
- Length: Chapter 1.1 = 1,627 words, 8,673 spoken characters = about 10.6 min at the app's 13.6 chars/s, before pauses. Target is 12-14 min -> about 1.5-3 min short.
- Retention (R8): hook lists 7 Sumerian temple names in 3 sentences (R17: one unfamiliar name per sentence); first 30 s is a name list, not a tension line.
- Format: 52 paragraphs (guide range 20-32; app splits by blank lines).

## Open questions / checks
- Everything in the "WRONG or UNSUPPORTED" list.
- Licence decision. Pronunciation list. Pause numbers.

## Guide corrections (where the guide differed from reality)
- See notes/suggestions/guide.md.

## Next action
Step 1 in app: Paste JSON, Start process. Then Voice (decide 'me' respelling).

## Voice step log (2026-12-10)
- USER: default speed; test names first, then listen through everything. Clips made: 3, 11, 20, 22, 45(?) and 1, 2 + queue running (U screenshots).
- Pronunciation: Ninshubur and Neti wrong; others almost correct. First clip 56 s, others 16-34 s.
- USER problems (bugs, listen-through failure, cancel, delete beat, tone/expression, story too confusing for single narrator): see REPORT_voice_step.md (sent to MAIN).
- 2026-12-10 USER decision via MAIN: dialogue -> REPORTED SPEECH with the speaker named every time + place title cards in Scenes; no second voice/tone tags for video 1. Script rewritten (same 48 paragraphs, same claims; ~567 s speech). Earlier clips for changed paragraphs are stale. App bugs/wishes: LOG ONLY (user fixes next week; MAIN file notes/suggestions/video1_findings.md).
