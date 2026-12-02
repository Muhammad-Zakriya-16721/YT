# 06-package: upload package (title, description, tags, chapters, comment, thumbnail, Shorts)

Checked 2026-12-02. **[O id]** = official page opened that day (`support.google.com/youtube/answer/<id>`; **API** = `developers.google.com/youtube/v3/docs/videos`). **[R id]** = opened earlier that day in `research/youtube_policy_ai_media.md`. **[APP]** = enforced by Voice Studio code. **[J]** = judgement, not evidence. Not legal advice; re-open pages before quoting.

## 1. What the app does (do not fight it)
- `package` has only `title`, `description`, `tags`, `chapters[{at_s, title}]`; unknown keys are rejected [APP]. Hashtags go inside `description`. Everything else goes in a plain-text **Upload sheet**.
- `package_text()` builds: your `description` + chapters (`m:ss Title`) + `Sources:` (from `script.sources`) + `Images (cropped...)` credits (from scene_plan assets). Your text must contain none of the four.
- It checks: 3+ chapters, first at 0, each 10 s+, last 10 s+ before the end, title 100 chars, assembled description 5000 chars, sources and pictures exist. It does NOT check tag length, `<` `>`, bytes, hashtags or honesty.

## 2. Inputs (stop and ask if 1-3 are missing)
1. Script: title, `sources`, paragraphs.
2. Beat list with real start seconds from the final timeline/SRT. Never estimate from word counts.
3. Claim status per beat: documented / disputed / legend / speculation.
4. AI-media list: per item kind (ARCHIVE, DIAGRAM, AI_IMAGE, AI_VIDEO, DRAMATISATION), photorealistic yes/no, on-screen label; narration synthetic yes/no.
5. Credit entries (derived from scene_plan: source, id, title, creator, licence, credit, page_url). Read only.
6. `render.aspect`, duration. A Short is its own project with its own script, sources, package.

## 3. Output
A. JSON, exactly: `{"section":"package","name":"<slug>","data":{"title":"","description":"","tags":[],"chapters":[{"at_s":0,"title":""}]}}`
B. Upload sheet: AI use (Yes/No + why), pinned comment, thumbnail brief (+ up to 2 test variants), Shorts (one JSON each).

## 4. Procedure
1. Write the one-sentence thesis and its weakest claim status.
2. Write 5 titles, apply R1-R4, pick one.
3. Chapters: one per topic shift in the beat list (5-9 for 10 minutes [J]).
4. Description: lines 1-2 topic and status; 2-4 summary lines; disclosure lines (R11); 3 hashtags last. Then tags, comment, thumbnail, Shorts.
5. Validate: `cd studio-app && python3 -c "import json,sys;from studio.spec import validate;from studio.package import assemble;p=validate('package',json.load(open(sys.argv[1]))['data']);print(assemble(p,[],['x'],float(sys.argv[2]))[1])" pkg.json <seconds>` must print `[]`. Then the checklist.

## 5. Hard rules
- **R1** Title 1-100 characters, one line, no `<` `>` [O 57407, API]. Aim for 60 or less, key words first [J; O 12340300 gives no number, only "most important words near the beginning"].
- **R2** Title, thumbnail, description deliver what they promise [O 2801973 "maliciously misleading titles, thumbnails, descriptions"; O 9229980 "misleads viewers"].
- **R3** The title takes the weakest claim status it asserts [J]: documented = plain statement; disputed = question or "debate"; legend = "legend/myth/story"; speculation = "theory/could". Banned in title, thumbnail text, pinned comment unless documented AND in `script.sources`: proven, proof, solved, revealed, secret, hidden truth, lost technology, impossible, shocking, finally explained. Test: grep.
- **R4** Every number, date, name in the title appears in the script and its sources.
- **R5** Assembled description 4500 characters or less, ASCII punctuation, no `<` `>`: Help says 5000 characters [O 12948449], the API says 5000 bytes [API]. Your own text 2000 or less [J].
- **R6** No chapter lines, "Sources", "Images" or credits in your description text.
- **R7** Lines 1-2 (shown before "Show more") give topic and status; every video's description is unique [O 12948449].
- **R8** Chapters: 3+, first `at_s` 0, ascending, 10 s+ each [O 9884579, APP]; `at_s` from the timeline; titles describe content; legend/disputed segments say "(legend)"/"(disputed)". The app prints `0:00 Title`; the official page shows only `00:00`: UNVERIFIED that both parse, so confirm markers in the player. Under 3 valid chapters: `[]`.
- **R9** Tags optional; 500 characters total including commas, +2 per multi-word tag [API]; "a minimal role" in discovery [O 146402]. 8 or fewer [J], topic terms or common misspellings only.
- **R10** Hashtags: exactly 3 [J], no spaces, directly related; over 60 and all are ignored; unrelated ones risk removal; 3 show above the title [O 6390658].
- **R11** Studio Attributes > "AI use" = Yes if any AI image/video is photorealistic ("a realistic scene that didn't actually occur") or if unsure; disclosure "won't limit a video's audience or impact its eligibility to earn money" [O 14328491]. Historical reconstructions: page silent (UNVERIFIED), so Yes when photorealistic [J]. Description lines [J, not required]: "Some visuals are AI-generated reconstructions, labelled on screen." and "Narration: AI-generated voice." Never write "no AI" when AI media exists; never call AI media a photo or evidence.
- **R12** Credits: never write, edit or paraphrase; the app generates them; CC-BY needs a non-empty `credit` [APP]. Thumbnail pictures come from scene_plan assets or app diagrams, so the credits block covers them [J].
- **R13** Sources only from `script.sources`; never add one you have not opened. Missing: add to the script, not the description.
- **R14** Pinned comment [J]: 3 lines or less: status, what is uncertain, "sources are in the description"; no new facts. Post after publish, then pin; needs advanced features, replaces the old pin [O 6000964].
- **R15** Thumbnail brief: 16:9; YouTube recommends 3840x2160, 640 px wide minimum, JPG/PNG, under 50 MB [O 72431]; readable font, simple design [O 12340300]. 4 words or fewer, one focal subject; AI imagery means R11 = Yes [J]. Obeys R2-R3. A/B test: up to 3 titles/thumbnails, computer only, not Shorts, editing mid-test stops it [O 16391400]; each variant obeys R2-R4.
- **R16** Short: square/vertical and 3 minutes or less; 16:9 is never a Short [O 15424877]. Title 100 characters [O 10059070]. `chapters` `[]` [J]. Status spoken inside the Short; hook matches content. Description: 1-2 lines, status, AI line, 3 hashtags; the app adds sources and credits. After upload set a related video (the long version; advanced features) [O 14075157]. Thumbnail 9:16 [O 72431]. `#Shorts` is not in the official rule [O 15424877].
- **R17** Versus the last 3 packages, title pattern, description lines 1-2 and thumbnail layout all differ (mass production risks monetisation [R 1311392]).

## 6. Checklist
- [ ] Validate prints `[]`; `package_text()` problems empty.
- [ ] R3 grep clean on title, thumbnail text, pinned comment.
- [ ] Final description shows chapters, Sources, Images once each.
- [ ] AI use set per R11; thumbnail uploaded (own thumbnails need a verified account [O 72431]).
- [ ] After processing: chapter markers visible, 3 spot-checked.
- [ ] End screens only if wanted: 25 s+ video, last 5-20 s free, so `render.outro_s` 10-20 [O 6388789].
- [ ] Pinned comment posted; each Short has a related video.

## 7. Example A: engineering, documented
Placeholder timings (real ones come from the timeline); 580 s.
```json
{"section":"package","name":"roman-siphon","data":{"title":"How Roman Aqueducts Crossed Valleys: The Inverted Siphon","description":"How Roman engineers carried water across a deep valley in a pressurised pipe, and what the sources and surviving remains show.\nStatus: documented. Where the evidence is thin, the video says so.\n\nSome visuals are AI-generated reconstructions, labelled on screen. Narration: AI-generated voice.\n\n#RomanEngineering #Aqueducts #AncientEngineering","tags":["roman aqueduct","inverted siphon","roman engineering","ancient engineering"],"chapters":[{"at_s":0,"title":"The valley problem"},{"at_s":62,"title":"Why water needs a slope"},{"at_s":170,"title":"The siphon: pressure instead of arches"},{"at_s":340,"title":"What survives and what the texts say"},{"at_s":470,"title":"Limits and open questions"}]}}
```
Sheet: AI use Yes (two photorealistic clips). Pinned: "Status: documented. Open questions are flagged in the video. Sources are in the description." Thumbnail: generated valley cross-section, text "Valley siphon". Short: "How Romans Sent Water Across a Valley".

## 8. Example B: legend, honest labels
Status comes from input 3. 600 s.
```json
{"section":"package","name":"archimedes-mirrors","data":{"title":"Archimedes' Burning Mirrors: Legend or Real Weapon?","description":"The story says Archimedes burned a Roman fleet with mirrors. This video separates the legend from what the sources document and how well the idea holds up.\nStatus: LEGEND (the event), DISPUTED (whether it could work). Not documented fact.\n\nSome visuals are AI-generated illustrations, labelled on screen. Narration: AI-generated voice.\n\n#Archimedes #AncientHistory #Legend","tags":["archimedes","archimedes heat ray","syracuse legend"],"chapters":[{"at_s":0,"title":"The legend"},{"at_s":55,"title":"Where the story comes from"},{"at_s":190,"title":"What counts as evidence"},{"at_s":340,"title":"Could it work? (disputed)"},{"at_s":480,"title":"Verdict: legend"}]}}
```
Sheet: AI use Yes if any illustration looks photoreal. Pinned: "Status: legend. This video does not claim the mirror weapon was real. Sources are in the description." Thumbnail: illustration, text "LEGEND?". Short: "Did Archimedes Really Burn Ships With Mirrors?", first spoken line "This is a legend."

## 9. Failure list
- Clickbait lies: "PROVEN", "Scientists stunned"; a title more certain than its weakest claim; legend or dispute worded as fact.
- Keyword stuffing: tag walls, hashtag lists, repeated keywords [O 146402, O 6390658].
- Invented timestamps or chapters from word counts; chapters under 10 s; no 0:00.
- Hand-written or duplicated credits ("Image: Wikipedia"); edited app credits.
- Invented or unopened sources; sources in the description but not the script.
- ALL CAPS and emoji overuse [O 12340300]; one template for every video.
- "No AI" claims; AI image shown as a photo; AI use left at No when unsure.
- A Short whose hook is not delivered, or that defers the status to the long video.

## 10. Not verified (never state as fact)
`0:00` vs `00:00`; title hashtags toward 60; rules for historical reconstructions; lines before "Show more"; any CTR or length benchmark; links in Shorts descriptions.
