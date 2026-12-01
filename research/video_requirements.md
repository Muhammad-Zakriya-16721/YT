# Video half of the wizard: requirements spec (2026-12-01)
Labels: VERIFIED = primary page read by me today; REPORTED = secondary; UNVERIFIED = my opinion/taste/arithmetic. Tags: MUST / SHOULD / NICE. YouTube Help pages were read through a summarising fetch tool; re-read exact wording before quoting it in the app UI. Nothing installed or measured on the T4.

## 1. Visual coverage
Evidence found
- VERIFIED: YouTube names "Image slideshows, templated storylines, or scrolling text with minimal or no narrative, commentary, or educational value", "minimal variation across videos", and "AI-generated content made with generic or unoriginal templates giving the impression of mass production" as inauthentic. Each video should be "materially varied" and "deliver creative, educational, or other value". Page's last dated change 2025-07-15. https://support.google.com/youtube/answer/1311392
- VERIFIED: the policy sets NO numeric rule on images per minute or hold time. YouTube publishes no recommended cut rate.
- REPORTED (vendor/editor blogs, no method disclosed): 2-4 s per visual for Shorts; "3-4 s before a still feels stale"; 10-15 s shifts for longer content; one source says edit to narration meaning, not a timer. Conflicting, none controlled. Search result summary, 2026-12-01; sources e.g. overseeros.com/blog/how-often-should-visuals-change-youtube-video, faceless.so/blog/retention-first-editing-to-increase-watch-time.
- Not found: any measured data for long-form ancient-history documentaries; pan/zoom speed numbers from a primary source. Everything below on speed is UNVERIFIED taste to be tuned on the user's own retention graph.

Requirements
- MUST: scene planner gives every narration beat its own visual (one image per sentence-group/idea), never one image held across a whole paragraph. Starting default: new visual every 6-12 s, hard warning above 15 s without any change (pan, cut, label, or diagram step). UNVERIFIED default; a falsifying test is the retention graph over the first 3 videos (dips at long holds).
- MUST: per-video coverage report: distinct assets used, assets per minute, longest hold, repeated-asset count. Block export if any asset is used >2 times without a different crop. Reason: "minimal variation" language (VERIFIED) and cheapest defence.
- MUST: every claim-bearing scene shows something that illustrates the claim (object, site, map, diagram, quoted primary-source text). Reason: policy asks for "educational value" and commentary (VERIFIED). A reviewer-visible signal is substance in narration plus matching visuals (opinion).
- SHOULD: mix of types per minute: at least one map/diagram/text-evidence card per ~2 minutes; no more than 3 consecutive photos of the same kind. UNVERIFIED.
- SHOULD: motion = slow float-precision pan/zoom; zoom total 1.00 -> 1.06-1.12 over a hold, pan <= ~4% of frame width per 10 s; alternate direction between adjacent scenes. UNVERIFIED taste; the render path should be Python float-affine (FFmpeg zoompan is known jittery, trac #4298, https://trac.ffmpeg.org/ticket/4298, VERIFIED to exist and be old). Provide a "preview 10 s" so the user can tune.
- SHOULD: use maps/diagrams for geography, routes, scale, chronology, mechanisms (how a qanat gradient works); photos for texture/evidence of the real object. Opinion.
- NICE: vary-by-video check: compare scene-structure fingerprint to previous videos and warn if identical templates repeat (supports "not repetitive across videos").
- NOT a signal: any visual-count metric alone makes content original. Narration/script quality drives the policy outcome (opinion; policy text is about value, not cut rate).

## 2. Rights log
Evidence
- VERIFIED: CC attribution best practice = title, author, source URL, licence name linked to deed (TASL); if modified, note the change (e.g. "cropped"); credit music in the video and description. http://wiki.creativecommons.org/Best_practices_for_attribution (read 2026-12-01).
- VERIFIED: Commons credit line for CC BY/BY-SA: author/pseudonym, title if supplied, URI, licence name with link; follow the author's stated preference. PD: no credit legally required, but "Public Domain" credit encouraged. https://commons.wikimedia.org/wiki/Commons:Credit_line
- VERIFIED: Commons reuse page: credit the creator, not the uploader; for modifications under share-alike licences "your modifications must also be similarly freely licensed"; attribution should be "reasonable to the medium"; no video-specific rule. https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia
- VERIFIED: CC0 deed: reuse "even for commercial purposes, all without asking permission"; do not imply endorsement. https://creativecommons.org/publicdomain/zero/1.0/
- VERIFIED: Natural Earth is public domain, credit unnecessary, optional "Made with Natural Earth." https://www.naturalearthdata.com/about/terms-of-use/
- REPORTED: Pleiades data is CC BY 3.0 (project download notes; one catalogue says 3.0 US); asks for citing numbered releases (DOIs on Zenodo). pleiades.stoa.org pages are bot-blocked for my fetcher. AWMC page gives no licence text (https://awmc.unc.edu/gis-data/); verified_plan.md says ODbL; I could not confirm on the AWMC repo (404). Treat both as "read licence file in the downloaded release".
- Legal risk: I give no legal opinion. One point from the primary text: whether a video is a CC BY-SA "adaptation" that makes the whole video share-alike is NOT answered on any page I read; verified_plan.md already says "BY-SA only unmodified". Not found: an authoritative Commons/CC statement for video. Keep BY-SA out unless the user decides.

Requirements
- MUST: per-asset record (one row per asset, stored with the project): `asset_id`, `local_file_sha256`, `source_site`, `object_id/accession_no`, `source_url` (permalink), `licence_name` (CC0 / PD-mark / CC BY 4.0 / CC BY-SA x.y), `licence_url` (deed URL), `rights_statement_quote` (text copied from the source page), `creator`, `creator_preference` (credit text asked for), `date_accessed` (ISO), `modifications` (none/cropped/colour/overlay text), `used_in_scenes`, `attribution_text` (generated), `status` (cleared/needs-review/blocked).
- MUST: block export when any used asset is missing licence_url, source_url, or creator (CC BY/BY-SA), or has status != cleared. Reason: log fields = the TASL elements above (VERIFIED) plus our verified_plan.md rule "always log object ID + licence URL".
- MUST: blocklist of sources from verified_plan.md (Penn Museum, Louvre, British Museum marked items, Rumsey) rejecting import by domain.
- MUST: generate the description credits block from the log: one line per CC BY asset `"Title" by Author, Source URL, CC BY 4.0 (licence URL). Cropped.`; PD/CC0 lines grouped as "Public domain / CC0: Institution, object IDs"; data/map credits ("Made with Natural Earth"; Pleiades CC BY citation incl. release DOI); music credit lines. Also write a plain `credits.txt`.
- SHOULD: on-screen end-card credit text for CC BY items (CC says attribute in media where reasonable, music in both places; VERIFIED).
- SHOULD: capture date accessed + a saved copy (HTML/PDF or text quote) of the rights statement, because licence pages change (Art Institute asks for caption: verified_plan.md).
- NICE: reject BY-SA unless the user toggles "allow share-alike" with a warning.

## 3. Map and diagram flow
Evidence: Natural Earth public domain (VERIFIED, above). OSM: credit required, derived databases under ODbL, no free tiles for third parties (VERIFIED, https://www.openstreetmap.org/copyright, per video_assembly.md); whether a rendered map is a "Produced Work" is not answered there: not found. Pleiades CC BY (REPORTED). cartopy/matplotlib/geopandas licences and Colab headless behaviour: NOT checked today (not found).
Requirements
- MUST: base layer = Natural Earth only (land, coast, rivers, lakes, borders optional), places and coordinates = Pleiades points, user-checked. No OSM in v1. Keeps licence trivial.
- MUST: static map per scene is the default: matplotlib figure at 1920x1080, fixed `dpi`, Agg backend (headless), one geometry file per map, place list in a small YAML (name, lon, lat, label offset, source Pleiades ID).
- MUST: legibility: label font >= 36 px at 1080p (opinion; WCAG text contrast 4.5:1 normal, 3:1 large is VERIFIED, https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html); dark halo/stroke on labels; max ~12 labels per map; no label overlapping route line; place-name spelling from the narration script.
- SHOULD: route "animation" = same static map rendered as N cumulative frames (route drawn progressively with matplotlib line truncation), piped to ffmpeg. 5-8 s per route. Low effort, no extra tool. Not tested.
- SHOULD: every map carries a small footer credit "Natural Earth; Pleiades (CC BY)" for scale of trust (opinion).
- NICE: Manim/QGIS/Mapshaper only if the user wants more; Manim is in maintenance refactor per repo README (video_assembly.md). Historical coastlines are an accuracy risk: flag "modern coastline" in a caption when the period differs (opinion; relevant to Roman/Bronze Age).
- Smallest viable test: one map of an aqueduct route, 1080p PNG in under a minute on Colab CPU; falsified if cartopy install/data download is troublesome (then use geopandas + the Natural Earth zip directly).

## 4. Captions
Evidence
- VERIFIED: ASS `\kf` word sweep, rendered by libass (aegisub.org/docs/latest/ass_tags, per video_assembly.md). YouTube supports uploaded caption files "with timing" (https://support.google.com/youtube/answer/2734796); the supported-format page was not read: not found.
- REPORTED: subtitle norms: max 2 lines; 36-42 chars/line depending on broadcaster (Clearcast 36, Melbourne 37, Channel 4 38, Netflix 42); safe area 90% x 90% title-safe (secondary guide). Official BBC page returned 404 for me; not found. https://unimelb.edu.au/accessibility/video-captioning/style-guide and search summary 2026-12-01.
- VERIFIED: WCAG 4.5:1 contrast.
- Not found: any controlled study that burned-in word highlight raises retention. Opinion only.
Requirements
- MUST: both outputs from one words.json: (a) `captions.srt` sidecar (clean, line-wrapped, uploadable to Studio), (b) `captions.ass` burned-in with word highlight, via ffmpeg/libass. Check libass exists first (`ffmpeg -filters`) per video_assembly.md.
- MUST: apply a global caption shift, default 0.0 s, adjustable 0 to +0.3 s (decision by user). Same shift applied to both files; reason: both are generated from one timeline.
- MUST: burned-in text inside 90% x 90% safe area, bottom margin ~8-10% of height, max 2 lines, <= ~38 chars/line (REPORTED norms), 1-3 s per cue, white text with dark outline/box (contrast >= 4.5:1, VERIFIED threshold).
- SHOULD: font size ~48-56 px at 1080p (UNVERIFIED), one highlight colour with a contrast check against the outline; shown preview frame in the wizard.
- SHOULD: burned-in text kept away from lower-third credit cards and from the YouTube player bar region (opinion; exact UI overlay dimensions not found).
- NICE: sidecar-only export mode for accessibility-first uploads.

## 5. Audio mix
Evidence
- VERIFIED: YouTube Audio Library: "royalty-free production music"; YPP members "can monetize videos with music and sound effects from the Audio Library"; Creative Commons-labelled tracks require crediting the artist in the description; "Attribution not required" filter exists; Audio Library tracks "won't be claimed" via Content ID; YouTube isn't responsible for other "royalty-free" sources. https://support.google.com/youtube/answer/3376882 (read 2026-12-01; terms page did not use the words "commercial use": quote-check the licence terms inside Studio).
- VERIFIED: Pixabay summary: attribution not required; cannot redistribute standalone; does not address monetization or Content ID; ToS is binding. https://pixabay.com/service/license-summary/
- VERIFIED: CC0 music = no conditions (deed). A CC0 archive's identification is the user's check; not searched.
- Loudness: official YouTube statement NOT found (Help URL 404; search returned third parties only). REPORTED: ~-14 LUFS integrated reference, normalisation is playback-side, quieter files not boosted (third parties conflict on details): productionadvice.co.uk/youtube-loudness, search summary 2026-12-01.
- VERIFIED (per video_assembly.md): ffmpeg `loudnorm` params I/LRA/TP and two-pass.
Requirements
- MUST: music only from (1) YouTube Audio Library tracks marked "Attribution not required" or CC-credited with credit in the description, (2) CC0 tracks. App stores track source URL + licence in the same rights log. Reject unknown "royalty-free" downloads (YouTube disclaims them; VERIFIED).
- MUST: loudness target: use -14 LUFS integrated (REPORTED, label "third-party; no official figure found") and true peak <= -1.5 dBTP (UNVERIFIED margin; loudnorm default TP is -2, VERIFIED), AAC 48 kHz. Two-pass loudnorm with measured values.
- MUST: music bed level around -22 to -18 dB under narration (UNVERIFIED), with sidechain ducking (ffmpeg `sidechaincompress`; listed in video_assembly.md, option text not read today) and a lower-level pre-fade. Show final LUFS/peak report in the wizard.
- SHOULD: narration high-pass/normalise first, then mix, then loudnorm once at the end.
- NICE: skip music entirely for narration-heavy sections.

## 6. Packaging checklist (generated per video)
Verified rules
- Chapters: first timestamp 00:00; at least 3 timestamps in ascending order; minimum chapter length 10 s; put in the description; manual overrides automatic. https://support.google.com/youtube/answer/9884579 VERIFIED.
- Thumbnail: 3840x2160 recommended (16:9), minimum width 640 px, JPG/PNG, up to 50 MB desktop; must follow Community Guidelines (nudity, hate, violence, harmful content) or strike risk. https://support.google.com/youtube/answer/72431 VERIFIED. Our no-AI-scene rule is a project rule, not a YouTube spec.
- End screen: video >= 25 s, runs in the last 5-20 s, up to 4 elements on 16:9, not available on "made for kids". https://support.google.com/youtube/answer/6388789 VERIFIED. Cards: page not read: not found.
- Altered content disclosure: required for realistic AI scenes, real-person fakes, altered real footage; exempt: own-voice clone for voice-overs, captions, scripts/titles/thumbnails ideas, non-realistic animation, minor aesthetic edits; lists not exhaustive. https://support.google.com/youtube/answer/14328491 VERIFIED (page undated). With open-licence images and cloned own voice, answer "No"; a coloured/restored historical photo or a reconstructed scene might count, so flag.
- Made for kids: creator must set audience; COPPA legal requirement; kids label disables comments, cards/end screens and personalised ads. https://support.google.com/youtube/answer/9527654 VERIFIED. Ancient engineering for general audience: expect "No, not made for kids" (user decides; do not use kid-directed visuals).
- Videos over 15 minutes require a verified account (https://support.google.com/youtube/answer/171664, VERIFIED). Target is 10-14 min so mostly moot; reminder if >14:30. Max length/file size: not found.
- Upload format: MP4 faststart, H.264, AAC 48 kHz, 8 Mbps 1080p (VERIFIED, https://support.google.com/youtube/answer/1722171 per video_assembly.md).
Requirements
- MUST: chapter generator from scene boundaries: 00:00 first, >= 3, each >= 10 s, merge shorter; fail the checklist otherwise.
- MUST: description builder: hook line, 2-3 sentence summary, chapters, sources/bibliography (script citations), credits block (section 2), music credits, disclosure line "Narration: my own voice, AI-assisted voice cloning of the creator's own voice" (optional, opinion; not required per VERIFIED exemption).
- MUST: pre-upload checklist screen with tick boxes: rights log cleared; coverage report pass; credits pasted; chapters valid; thumbnail >= 1280 px wide recommended, 16:9, <50 MB (1280x720 is the older commonly quoted figure: not on the page I read, so use the verified "3840x2160 preferred, min 640 wide"); altered-content = No (or reason); made-for-kids = No; captions SRT uploaded; end screen planned (needs >= 25 s); loudness report; no AI-generated scenes.
- SHOULD: title patterns that state the specific thing and a concrete claim ("How the Romans built X without Y"); avoid unsupported superlatives that facts-check flagged (see verified_plan.md section 3). Opinion.
- SHOULD: the "Studio prompts" are not automatable; the app only shows the answers to type. NICE: end-card slot reserved in last 20 s.

## 7. Time budget for one 12-minute video (UNVERIFIED estimates; reference data only n=1)
Grounding: Hyperframes report, 300 frames/1080p in 9.6-26 s on 4 cores (REPORTED, n=1; video_assembly.md). A Python/ffmpeg render is untested: assume 5-15 fps on Colab CPU, so 12 min = 21,600 frames at 30 fps = 0.4-1.2 h. Check with the 60 s test in video_assembly.md.
- Script + sources (manual): 6-10 h. Voice record/clone check (semi): 1-2 h.
- Asset selection and rights log: scene planner/search automated, human approval ~2-3 h for ~60-90 assets.
- Maps/diagrams: 3-5 maps at ~20-30 min each after template = ~1.5-2.5 h.
- Assembly render (auto): 0.5-1.5 h compute, ~15 min attended. Caption/audio pass (auto): ~15 min plus 20 min review.
- Packaging (chapters/credits auto, title/thumbnail manual): 45-90 min.
- Total ~14-22 h manual-ish; the app saves most on rights log, credits, chapters, captions, mix; cannot save script, selection judgement, thumbnail.

## Objections to my own conclusions
1. The numeric defaults (6-12 s, zoom 6-12%) rest on vendor blogs and my taste; they could be wrong for long-form history. Answer: they are only tunable defaults; the test is retention graph of videos 1-3. Open.
2. Dropping OSM and BY-SA and using Natural Earth only may produce plain maps that look like a "template". Answer: label and route design varies per video; if maps look samey, that is itself a risk under "templated" wording; user should judge on a pilot map.
3. A rights log cannot prove a "Public domain" claim by a museum is right in every jurisdiction, and Commons licence tags can be wrong. Answer: log the source's own statement and a screenshot; legal certainty is not provided; no primary source here on the video-as-adaptation question. Open.

## Open questions for the user
- Allow CC BY-SA at all (needs a legal view on whether it makes the video share-alike)?
- Caption look: colour, size, position, default shift within 0-0.3 s?
- Is Natural Earth + Pleiades enough for map style, or do you want animated routes beyond cumulative-line drawing?
- Music: silent sections only, or Audio Library "no attribution" tracks?
- Loudness: accept -14 LUFS from third parties, or measure after the first upload with "Stats for nerds"?
- Pleiades/AWMC licence files: OK to download the release and read its README (I did not download anything)?

## Not found
YouTube official loudness figure; max length/file size; cards rules; caption-format page; AWMC licence text; Pleiades site licence (bot-blocked); official BBC guideline; controlled data on images/minute and pan/zoom speed; cartopy on Colab.

## Sources
All URLs are inline above; all read 2026-12-01.
