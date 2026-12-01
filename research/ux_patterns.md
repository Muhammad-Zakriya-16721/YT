# UX patterns for the VIDEO wizard (research, 2026-12-01)

Labels per WORKING_RULES: VERIFIED = primary/official page I opened; REPORTED = secondary/search-snippet; UNVERIFIED = other. "Not found" = I looked and could not confirm. This pass used ~30 fetches/searches, not exhaustive: CapCut, Canva, InVideo, VEED, Clipchamp, Premiere, Resolve, Runway and Hyperframes Studio are only partly confirmed (see gaps). Nothing here was tested on your app; all tool behaviour is as documented, n=0 for hands-on use.

## 1. Survey: how tools map script to scenes, assets, captions, preview, export

| Tool | Script/transcript to scenes | Asset pick | Captions | Preview / export | Label + source |
|---|---|---|---|---|---|
| Descript | Script panel = editable doc; "add a scene whenever visuals should change"; Timeline view is secondary; Underlord (AI) edits via transcript, changes reviewable/undoable | Sidebar tabs: Media, Elements, Layer | Not covered by the page I opened | Scene editor = canvas preview | VERIFIED editor layout (help.descript.com/hc/en-us/articles/37585546799757, undated); Underlord behaviour REPORTED (search summary of descript.com pages) |
| Pictory | Script auto-split into storyboard scenes; scene = text + background + optional inset visuals | Select scene, then layer, then Visuals: stock search / uploads / AI Studio; preview candidate, then Replace; choose the right layer first | Scene text with font, size, colour, keyword highlight colour (`<strong>` words) | Storyboard preview job, then separate render step; preview uses lower-res `visualUrl`, final uses full-res `url`; API cannot add elements, only edit existing | VERIFIED (docs.pictory.ai/guides/video-storyboard/update-storyboard-elements, undated); UI wording REPORTED (pictory.ai/academy) |
| Adobe Express | Scenes strip; drag to reorder, drag handles to trim; "All layers" timeline shows per-element timing | Per scene | In-editor caption generation (Feb 2026), Transcript panel, resize on canvas, apply to all; a Jan 2026 user request says no true caption track/word highlight | Not found | REPORTED (helpx.adobe.com/express/create-and-edit-videos/create-videos/add-scenes.html, search snippets; I did not open release notes) |
| Kapwing | Not script-driven (transcript/subtitle layers) | n/a | Magic Subtitles, manual, or import SRT/VTT; per-caption timing by typing times or arrow-key nudge; word animations; Safe Zones; styles saved to Brand Kit; export SRT/VTT/TXT or burned-in | Not covered | VERIFIED (kapwing.com/help/add-captions/, last updated 2026-08-19) |
| Clipchamp | Not script-driven | n/a | One-click autocaptions; select caption text in preview to style in property panel | Not covered | REPORTED (support.microsoft.com/clipchamp/how-to-use-autocaptions-in-clipchamp, snippet only) |
| VEED | not found | not found | Styles menu: font, size, colour, background, animation, spacing, alignment, capitalisation | not found | REPORTED (veed.io/learn/how-to-add-subtitles-or-captions-to-a-video, snippet) |
| CapCut | Script to video: flow is settings, then brief/scene review, then edit, then export; can review script before assembly | not found (no official page on media matching) | not found | Aspect ratio controllable | REPORTED (capcut.com/create/ai-video-generator/capcut-script-to-video-guide, snippet; vendor marketing) |
| Canva | Official help describes Magic Video as 1-10 clips/photos to a 60 s video, not a script storyboard; scripting via Magic Write | n/a | n/a | n/a | REPORTED (canva.com/help/magic-video/, snippet). Native script-to-scenes: not found |
| InVideo | Self-description: AI splits text into scenes and assigns visuals; storyboard-review blog; newer multitrack editor (2026) | Chat command ("replace scene 3 with...") | not found | not found | UNVERIFIED (vendor/affiliate pages, search snippets; no official changelog found) |
| Premiere Pro | Text-Based Editing: not found (help page returned 403). Rush: end of life 2026-09-30, replaced by Premiere mobile/desktop | n/a | n/a | n/a | VERIFIED for Rush EOL via Adobe notice (helpx.adobe.com/premiere-rush/premiere-rush-discontinuation.html, snippet) |
| DaVinci Resolve | Cut page: Source Tape, Smart Insert (insert at nearest edit), highlights landing spot from playhead; Edit page: explicit in/out, Ripple Overwrite; 20.2 added ripple-trim sync across tracks | n/a | n/a | n/a | VERIFIED 20.2 (documents.blackmagicdesign.com/SupportNotes/DaVinci_Resolve_20.2_New_Features_Guide.pdf, snippet); Cut/Edit details REPORTED (Larry Jordan, OWC) |
| Runway | Timeline Studio replaced legacy editor; Edit Studio + Aleph 2.0 (2026-05-21); Workflows: cheap 480p drafts, then upscale chosen one to 1080p/4K before final | AI generation (out of scope for you) | n/a | Draft-then-final render | VERIFIED announcement date (runway.com/news/introducing-aleph-2-and-edit-studio, snippet), changelog claim REPORTED |
| HeyGen Hyperframes Studio | Compositions are HTML; "HTML is the timeline"; Studio is a browser preview you open with `npx hyperframes preview` to tweak text/colours before encode | n/a | n/a | Local render, Apache-2.0 | HeyGen docs (developers.heygen.com/hyperframes-overview) VERIFIED only for "composition/HTML is the timeline"; Studio UI, timeline with GSAP keyframe diamonds, and licence are REPORTED (third-party snippets). Studio UI on official docs: not found |
| Not covered at all | Adobe Rush UI, Premiere TBE, VEED/Clipchamp export settings | | | | not found |

### Nameable patterns extracted
1. **Document-first** (Descript): script is the primary surface, timeline secondary.
2. **Storyboard card** (Pictory): one card per scene, text + visual layer, "replace" opens a search/uploads/AI drawer, candidate previewed before commit.
3. **Draft-then-final split** (Pictory low-res `visualUrl` vs final `url`; Runway 480p drafts): cheap preview, explicit final render.
4. **Scene strip with drag-trim** (Adobe Express).
5. **Smart insert / ripple** (Resolve): the tool picks the landing spot; user overrides in the Edit page. Smart defaults first, full control one page deeper.
6. **Caption panel with save-as-style** (Kapwing Brand Kit, safe zones, SRT export alongside burn-in).
7. **Review-before-assemble gate** (CapCut brief/scene review).
8. **Undoable AI changes** (Descript Underlord).
Pattern I did not find in any source: a per-asset licence badge. It is common in stock sites but I have no 2026 evidence for video editors; treat as your own differentiator.

## 2. Fit for a solo creator, 10-14 min, audio fixed first

Facts that drive the choice (yours, not researched): ~10-14 min is roughly 70-150 paragraphs/scenes; audio is already timed to words; visuals must fit audio, never the reverse; one user, desktop.

| | A. Linear wizard + storyboard step | B. Persistent workspace, stage tabs | C. Transcript-first document, image per sentence |
|---|---|---|---|
| Evidence | CapCut flow settings, review, edit, export (REPORTED); Pictory preview then render (VERIFIED) | Descript sidebar/panels (VERIFIED); Resolve Cut vs Edit pages (REPORTED) | Descript script panel (VERIFIED) |
| Pros | Clear order; defaults carry user through; good for the first video | Matches your audio screen; stage switches while jobs run; revisit any paragraph | Direct map from narration to image; durations come free from word timings |
| Cons | Hard to revisit and to run background jobs; 100+ scene storyboard as one step is long; wizards are the exact pattern one 2026 critique lists as generic (3-step onboarding with progress dots, builtin.com, 2026-11-25) | Less guided; empty-state problem on first run | Sentences are too fine for a map or diagram that spans several; sentence-level images give frantic pacing; weak for scene-level pan/zoom and transitions |
| Fits "fixed audio" | OK | Best | Good for matching, poor for pacing |

**Recommendation (UNVERIFIED as a design judgement; argued from the above):** B as the home, with a short A-style "New video" wizard only for setup (script, voice, style, licence policy, then "Auto-build visuals"), and C's per-paragraph row as the scene unit inside B (a scene = one or more consecutive paragraphs/sentences, default one per paragraph, split/merge allowed). Do not make sentence-level the default.

**What would falsify it / cheapest test:** if a 12-minute script takes the creator more than ~30 minutes to review picks in B, or they keep abandoning at the first empty state, the guided path is too weak. Cheapest test: a clickable mock of one 12-min script with 90 scene rows, timed with the user doing "approve all, fix 10".

## 3. Accessibility and interaction (W3C / WAI)

Note: APG pages show only "Copyright 2026", no revision date; listbox example shows "last updated 12 Aug 2025".

- **Reorder without drag.** WCAG 2.2 SC 2.5.7 Dragging Movements (AA): anything done by dragging needs a single-pointer, non-drag alternative; a text input or click buttons qualify; keyboard-only dragging alone is not enough. VERIFIED (w3.org/WAI/WCAG22/Understanding/dragging-movements.html). So give every scene card "Move up / Move down / Move to..." buttons or a position field.
- **Rearrangeable listbox example.** Alt+Up/Alt+Down moves an option, moved option keeps focus, Delete removes, Home/End/typeahead navigate. VERIFIED (w3.org/WAI/ARIA/apg/patterns/listbox/examples/listbox-rearrangeable/). Use this key set for the scene rail.
- **Image grid.** APG Grid: use when cells hold interactive content; only one element in the tab sequence; arrows move, Home/End within row, Ctrl+Home/End ends, Page Up/Down by rows; wrap only in layout grids. VERIFIED (w3.org/WAI/ARIA/apg/patterns/grid/). Candidate-image picker = layout grid.
- **Scrubber/trim handles.** Slider: Right/Up +1 step, Left/Down -1, Home/End min/max, optional PageUp/Down larger step; use `aria-valuetext` for human text (e.g. "01:23.4, paragraph 7"). VERIFIED (w3.org/WAI/ARIA/apg/patterns/slider/ and slider-multithumb). Provide a typed timecode field as an alternative.
- **Stage tabs.** Tab enters the list, arrows move between tabs, Home/End optional; automatic activation only if panels show without latency, else manual (Enter/Space). VERIFIED (w3.org/WAI/ARIA/apg/patterns/tabs/). Because your stages may start jobs, use manual activation.
- **Wizard progress/focus.** Put "Step 2 of 6" first in `<title>` and in the h1; ordered list for steps; save the current step before navigating back; avoid time limits; mark optional steps skippable. VERIFIED (w3.org/WAI/tutorials/forms/multi-page/, last updated 2019-07-27, so old). That page says nothing about focus; for focus on step change, I infer: move focus to the new step's heading (tabindex -1) -- UNVERIFIED inference. For the final render confirmation as a modal, APG says focus the least destructive action, restore focus to opener on close. VERIFIED (apg dialog-modal).
- **Reduced motion.** SC 2.3.3 Animation from Interactions is AAA (not required); sufficient techniques include CSS `prefers-reduced-motion` (C39) and an in-page control. VERIFIED (w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html). Plan: pan/zoom previews and UI transitions respect the media query; add an on-page toggle; also offer a "no pan/zoom" render option (that is a content decision, not WCAG).
- Live job status (render progress) via `aria-live="polite"` region: standard ARIA practice, not verified in this pass: UNVERIFIED.

## 4. Anti-patterns (AI-slop and wizard friction)

Sources are opinion pieces; the term has no standard (REPORTED).
- Purple-blue gradients named the top tell; glass cards/glow borders as decoration; centred hero + three rounded cards; emoji icons; placeholder names. REPORTED (search summary of world.hey.com/kostac, impeccable.style, github Laith0003 ban list; these are community lists, 2026).
- "Technically correct, no point of view"; three-step onboarding with progress dots, stock-illustration empty states, gradient blobs, donut-chart dashboards. VERIFIED that the article says this (builtin.com/articles/ai-design-slop-era, 2026-11-25, Tanya Donska); it is an opinion.
- Friction: replacing a visual on the wrong layer (Pictory docs warn, VERIFIED); chat-only edits you cannot predict (InVideo, UNVERIFIED).

Do instead: one accent (your clay), solid surfaces with hairline borders, mono numerals for timecodes, real data in empty states (the user's own script, not illustrations), dense rows instead of cards for 100 scenes, every automatic decision shown with a reason and an undo, a stage you can leave while it runs.

## 5. Spec: VIDEO wizard + workspace

**Flow (6 setup steps, then workspace).** Keep to your existing 6-step shape; each step skippable by "Use defaults".
1. **Script and audio.** Pick finished audio + word-timed subtitles (already done). Shows duration, scene count preview. Auto: paragraph split. Manual: none.
2. **Visual style.** Era/region hints, aspect 16:9, pan/zoom strength (None / Gentle default / Stronger), caption style (one preset, saved style). Default: gentle, one caption style.
3. **Sources and licence policy.** Checkboxes: Wikimedia Commons, Library of Congress, Met/other open collections (choose list with the user); allowed licences (PD, CC0, CC BY, CC BY-SA toggled), "require attribution tracking" on. Default: PD + CC0 + CC BY.
4. **Auto-build.** One button "Find visuals for all paragraphs". Runs as a job; user may leave to the workspace; per-paragraph status chips (queued/found/needs you).
5. **Review.** Opens workspace (below), filtered to "needs you" first.
6. **Preview and render.** Low-res full-length preview, then final 1080p; then Package.

**Workspace (screen B).** Same 3-column logic as audio: left paragraph/scene rail (listbox, reorderable, status chip per row, licence badge dot), centre scene editor, right settings. Bottom dock: waveform with scene blocks (slider handles = scene boundaries; arrow nudge 0.1 s, PageUp 1 s; typed timecode field). Stage tabs along the top: Visuals / Timing / Captions / Preview / Package; whole-script stage switch plus per-paragraph stage chip, changeable while jobs run (tabs with manual activation).
- **Scene editor** contains: 3-5 candidate images in a layout grid (each with source, licence badge, attribution text, resolution, crop-fit warning), "Use", "Search again" (text field prefilled from the paragraph), "Upload own", "Map/diagram" slot, pan/zoom start-end frame (drag box plus numeric fields), duration (locked to audio, shown read-only unless split/merge), alt/description text.
- **Automatic:** scene split, query generation, candidate ranking, pan/zoom direction, duration = audio span, caption burn-in from existing word timings, chapters proposed from headings/paragraph breaks (YouTube needs first at 00:00, at least 3 chapters, each at least 10 s; VERIFIED support.google.com/youtube/answer/9884579), rights sheet and description citations compiled from the per-scene licence data.
- **Manual:** approve/replace each image, any map or diagram, the order, final title/description.
- **Preview.** Low-res, scene-level scrub, loop one scene; `prefers-reduced-motion` turns pan/zoom off in preview with a banner. Final render is an explicit modal with the least-destructive button focused (cancel).
- **Package.** Title/description editor with auto-inserted citations, chapter list (editable, with validity check), rights sheet table (CSV export), warning list for any scene missing a licence record, "block render" toggle for unlicensed items.

## Objections to my conclusion (3)
1. **Workspace is heavier than a wizard for a first video.** Answer: the 4-step auto-build path gives a defaults route; open: unproven, needs the clickable test above.
2. **Pictory/CapCut-style auto-matching is known to pick poor stock; reported complaints exist but I did not verify any with data.** Answer: your assets come from open archives with licence metadata, so "needs you" queue is the quality gate; flag as OPEN: no evidence yet that ranking quality is acceptable for historical images.
3. **Many survey rows are marketing snippets, and key tools (Premiere TBE, CapCut media-match, Hyperframes Studio UI, VEED/Clipchamp export) are unconfirmed.** Answer: conclusions about A/B/C lean on Descript (official), Pictory (official), Resolve (official PDF) and W3C pages; the unconfirmed rows are not load-bearing but should be re-checked before citing them.

## Top 5 open questions for the user
1. Scene unit: default one image per paragraph, or per sentence? Any maximum seconds per image before forcing a cut or a pan?
2. Which image sources and which licences are acceptable (e.g. CC BY-SA allowed? Library of Congress "no known restrictions" OK?), and must every image be attributed in the video itself?
3. Do you want to pick every image yourself, or approve-by-exception (auto-accept high-confidence, review only the rest)?
4. Maps/diagrams: made by you outside the app and uploaded, or generated in-app from a simple template (route, border, timeline)?
5. Reduced-motion: should the final video also have a no-pan/zoom variant, or only the app UI respect it?

## Sources
All URLs are cited inline per claim (accessed 2026-12-01); W3C APG base: https://www.w3.org/WAI/ARIA/apg/patterns/
