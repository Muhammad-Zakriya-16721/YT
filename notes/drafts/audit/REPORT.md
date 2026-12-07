# Audit: spec vs built, sessions 5 Voice, 6 Voices, 7 Look, 8 Scenes, 9 Prompt builder
Checked: origin/main `a0fe532` (2026-12-07 18:28 UTC). Unmerged branches (v3-10-card etc.) not counted.
Method: read `design/ia_v3/spec/{voice,voices,look,scenes}.md`, `BUILD_V3_09_PROMPTS.md` + mockup `html/V3_16_prompt_builder.html` (no spec file for session 9), session reports in `notes/reports/`, the end of `notes/ORCHESTRATION_V3.md`; then grepped the code. Test suites NOT run (project rule 9); one quick test run (`test_fix_7_notebooks`).
Labels: VERIFIED = I saw it in the file cited. UNVERIFIED = only a session report claims it, or only real Colab can show it. Paths relative to `studio-app/` unless they start with `design/` or `notes/`.
Respected rulings (not findings): search on hold (Search again / candidates / bulk search disabled), WAV-only import, sample 5-30 s, voices delete to `_trash`, Look never auto-assigned for older videos, copy/paste AI only (no API).

## TOP 10
| # | Sev | Finding | Proof | Fix | Cost |
|---|---|---|---|---|---|
| 1 | high | Every page 5-9 is untested on real Colab; clipboard write/read, mic, Ctrl V paste, big uploads, Drive copy are the core of Voice/Look/Scenes/Prompt builder | reports `v3-05` s7, `v3-07` "Colab check list", `v3-08b` + `v3-09` "UNVERIFIED on real Colab" | user runs the Colab sheet (track colabsheet) before sessions 12-17 build on these pages | M |
| 2 | high | `test_fix_7_notebooks` fails on main: `colab_app.ipynb` lacks the `kernel.proxyPort(7860` full-tab link + `target="_blank"` the test requires | ran it: AssertionError `studio-app/colab_app.ipynb` (tests/test_fix_7_notebooks.py:11); `grep proxyPort colab_app.ipynb` = no hit | decide: regenerate notebook or update the test; matters for clipboard/mic (full-tab link avoids iframe limits) | S |
| 3 | medium | Export all prompts writes the HIDDEN preamble into a .md file; RULES R13 says hidden text is readable only in Inspector Advanced and Styles detail. Builder decision, not user-approved | prompts_api.py:386-387 ("WITH its hidden preamble"), :403 `["clipboard"]`; design/ia_v3/RULES.md:18; report v3-09 "Decisions ... Mine (overrule)" | user question Q1 below | S |
| 4 | medium | Voices are written straight to Drive, not through SyncQueue: no queued retry, no pending count, no export | report v3-06 checklist A1/A6/B; ORCHESTRATION 2026-12-07 06:00 "GAPS" | route voice writes through SyncQueue like look.json; add per-voice zip | M |
| 5 | medium | Scenes Advanced section `beat` misses 5 spec fields: crop/zoom focus, annotations, duration override, AI label, caption | spec scenes.md "Advanced panel"; studio/schemas/beat.json fields = beat, sha, show, queries, picks, diagram, card, note, media_id, media_in_s, media_mode, media_fit, claim | add fields (AI label already lives in media, can be mirrored); duration override must agree with render | M |
| 6 | medium | Voice Advanced: speed, per-paragraph speed/pause, year/number normalisation NOT BUILT (MAIN-decided Q3/Q5, engine has no speed) | spec voice.md "Advanced panel" + QoL; schemas/voice.json fields have no speed/normalise; report v3-05 s8 | user confirms the MAIN ruling (Q2) or a later session adds them | M |
| 7 | medium | Several decisions are MAIN-decided or builder-decided, never user-approved: tag = one select/two fields, Keep both, counter wording (8.1); Variants disabled, override storage, batch Source/Type (8.2); export with preamble, footer count, Undo skips changed beats (9) | ORCHESTRATION lines "MAIN-decided (user away, NOT user-approved)"; report v3-09 "Decisions" | one AskUserQuestion round to confirm or overrule (Q3) | S |
| 8 | medium | Flaky browser checks with UNVERIFIED cause: voice listen-through "could not be played", scenes2 key U after palette (possible real key-after-palette race), script_step 50 ms timing | ORCHESTRATION 2026-12-06 14:00 and 2026-12-07 (8.2 delta); report v3-09 s3 | find root cause of the palette/key race in the app (not only test waits) | M |
| 9 | medium | Page-key guard fix in look_page.js / voice_page.js (keys died after the palette opened) has no dedicated test | ORCHESTRATION 2026-12-07 "bug itself on those pages UNVERIFIED (no dedicated test)"; report v3-08b s3 | add one check per page: open palette, close, press T (Look) / G (Voice) | S |
| 10 | low | Look "Manage" button goes to the Styles placeholder page ("will be managed here"); rename/duplicate and Styles-side preamble view do not exist yet (session 14) | static/look_page.js:327 `Studio.go('styles')`; static/shell.js:105 PAGE_NOTE styles | label the button "Manage (coming)" or disable with tooltip until session 14 | S |

## Full ranked list (after TOP 10)
| id | Sev | Finding | Proof | Failure scenario / evidence | Fix | Cost |
|---|---|---|---|---|---|---|
| 11 | low | Inspector Look form shows raw Medium value ("photo") while the page shows "Archival photograph"; schema has no enum labels and inspector.js has no label support | studio/schemas/look.json `medium.enum`; `grep x-labels\|x-enum` in schemas + static/inspector.js = no hit; static/look_page.js:16 MEDIUMS | user sees two names for one value | add `x-enum-labels` to schema + inspector render | S |
| 12 | low | Voices "Voice defaults" lack pronunciation set and default speed (spec) | spec voices.md "Voice defaults"; report v3-06 "Known gaps" (default scope drops pronunciations); studio/inspector_api.py:57,168 pronunciations only per video | pronunciations re-typed per video | allow `pronunciations` in default scope | S |
| 13 | low | Screenshots incomplete vs brief "every state at 1100/1440/1920": v3-07 has 15 files, all states only at 1440 except layout; v3-09 has 6 | `ls studio-app/design_shots/v3-07` (13 states at 1440 only), `v3-09` (6 files); BUILD_V3_09_PROMPTS.md s6 | 1100 clipping of states (proposals, compare, paste errors) never looked at | UX track or next verifier shoots 1100/1920 for those states | S |
| 14 | low | Contrast and screen-reader pass never run on any page 5-9 | every report checklist row "D contrast / screen reader: UNVERIFIED" | possible WCAG fails | one axe-core / Lighthouse a11y run per page (UX track) | S |
| 15 | low | "used in" counts only videos on this machine (Voices, Looks) | report v3-06 "Known gaps"; UNVERIFIED for looks | delete warning says "used in 0" while a Drive-only video uses it | count from Drive manifests too | M |
| 16 | low | Deleted takes are never removed from Drive; takes double storage (parked) | report v3-05 s8, verifier item 5; notes/suggestions/voice.md #13 | Drive fills with dead takes | user decision on Drive cleanup (parked) | M |
| 17 | low | Voice clips / takes: no download on the Voice page; Files panel download of takes not re-run | report v3-05 checklist B2/B4 | user cannot grab one clip quickly | per-clip download button | S |
| 18 | low | Scenes "Variants" button disabled: spec names it nowhere in a definable way | static/scenes_page.js:226 area; report v3-08b "Remains" | dead control on the page (R18 tooltip "Not specified yet") | user defines or remove (Q4) | S |
| 19 | low | Scenes "Make a GIF" and bulk "Make cards & diagrams" disabled (later sessions 10-12) | report v3-08b s2 | expected; owned by sessions 10/11/12 | none now | - |
| 20 | low | Card/diagram drawers in Scenes are stop-gaps (`make_card`, `make_diagram`) until editors 10/11 merge | report v3-08b "Remains" | double UI once v3-10 merges | session 10/11 replace them | - |
| 21 | low | Legacy code kept alive for old suites: voice mode of script_page.js, legacy Visuals tab, `tests/shell_compat.py` legacy_voice / legacy_scenes switches | report v3-05 s8 ("dead code now"), v3-08a s2; tests/shell_compat.py:16,22 | old suites test dead UI; double maintenance | list for colabsheet/bugs track; delete after user OK | M |
| 22 | low | Prompt builder suite stability: 3 identical full runs not done by builder (MAIN later ran 89/89 x3) | report v3-09 s3; ORCHESTRATION "playwright_prompts 89/89 x3" | resolved by MAIN; note only | none | - |
| 23 | low | Per-beat prompt history not built (suggestion 5) | report v3-09 "Remains" | overwritten prompt is lost after Undo window | suggestion only | M |

## Spec vs built, per control (BUILT / PARTLY / MISSING)
### Session 5 Voice (spec/voice.md)
| Control / test | Status | Evidence |
|---|---|---|
| Paragraph rail + filters All/No audio/Stale/To hear, glyph+word chips | BUILT | static/voice_page.js:17-18, :122 |
| Make clip (G), < 1 s, non-JSON = retry | BUILT (fake engine) / UNVERIFIED first real load | voice_page.js:78, :36 retry, :496; tests/playwright_voice.py:123 |
| Make all that are left, Remake stale, Stop queue | BUILT | voice_page.js:79-82 |
| Listen through (auto-advance, stop at flag, speed 0.75-2x) | BUILT | voice_page.js:19, :81; playwright_voice.py:191 (acceptance 4) |
| Heard back (Sounds right / Redo / Not heard yet) | BUILT | voice_page.js:86-88 |
| Takes (3, Use this, seed shown) | BUILT | voice_page.js:90, :256-257 |
| Voice select + New voice + Open library | BUILT | voice_page.js:95-97 |
| Edit text (E) + stale | BUILT | voice_page.js:65, :288 |
| Queue panel, "unknown" offline | BUILT | voice_page.js:102, :328 |
| Keys G H R N Space Left/Right L E | BUILT | voice_page.js:496-499 |
| `/` search | MISSING (no list search; report says N/A) | report v3-05 s8 |
| QoL: warm-up, tab title, finish hint, COMBO make rest + listen | BUILT | voice_page.js:205, :338, :374, :380-381 |
| QoL: per-paragraph speed and pause in inspector | MISSING (MAIN Q3) | schemas/voice.json (no speed) |
| Advanced: speed | MISSING | schemas/voice.json |
| Advanced: similarity(cfg), steps, pause, pronunciations, seed lock | BUILT | schemas/voice.json keys |
| Advanced: year/number normalisation | MISSING (MAIN Q5) | report v3-05 s8 |
| Acceptance 1 counts in 4 places | BUILT | playwright_voice.py:77 |
| Acceptance 2 | PARTLY (fake engine only) | playwright_voice.py:123 |
| Acceptance 3 offline banner 15 s, stop | BUILT | playwright_voice.py:315-332 |
| Acceptance 4 listen-through | BUILT | playwright_voice.py:191 |
| Acceptance 5 R2 colours | BUILT | playwright_voice.py:97-105 |

### Session 6 Voices (spec/voices.md)
| Control / test | Status | Evidence |
|---|---|---|
| New voice chooser (record/import) -> drawer | BUILT | static/voices_page.js:47, :67 |
| Row: select, play, Use for new videos, menu | BUILT (play = original sample, USER) | voices_page.js:63, :234 |
| Detail: test sentence, sample, rights, notes | BUILT | voices_page.js:99-107 |
| Voice defaults inspector: steps | BUILT; default speed MISSING; pronunciation set MISSING | voices_page.js:108; finding 12 |
| Keys Up/Down, Space | BUILT | voices_page.js:243 |
| Empty: inline chooser | BUILT | voices_page.js:67 |
| QoL A/B compare | BUILT | voices_page.js:104 |
| QoL warn short samples | BUILT as 5-30 s rule (USER) | report v3-06 |
| Acceptance 1 rights required | BUILT (server requires consent note) | studio/voice_api.py:488-493; tests/playwright_voices.py:159 |

### Session 7 Look (spec/look.md)
| Control / test | Status | Evidence |
|---|---|---|
| Saved looks list, drawn thumbnails, Chosen, used-in | BUILT | static/look_page.js:39-50, :71, :125 |
| Manage -> Styles > Looks | PARTLY (placeholder page) | look_page.js:327; shell.js:105 |
| AI proposes 3 (copy/paste path) | BUILT | look_page.js:78, :128 |
| New look / Paste JSON | BUILT | look_page.js:76-77 |
| Quick fields (name, medium, palette, lighting, grain, detail, avoid) | BUILT | look_page.js:143-167 |
| What every prompt contains (hatched hidden) | BUILT | look_page.js:91 |
| Test on beat 3 / 3 beats + Copy | BUILT | look_page.js:194, :233 |
| Paste in, Copy AI instructions | BUILT | look_page.js:102-105 |
| Save as new look / Reset | BUILT | look_page.js:110, :197 |
| Keys 1-9, T, Ctrl Enter | BUILT | look_page.js:341 |
| 4 starter looks | BUILT | studio/looks.py:65-71 |
| QoL stale warning, per-video override, compare | BUILT | report v3-07 s1; look_page.js:294 |
| Advanced: preambles image/video/search with variables | BUILT | schemas/look.json `preambles` |
| Advanced: history, diff, presets | UNVERIFIED (generic inspector, session 2) | not opened |
| Medium label in inspector | PARTLY | finding 11 |
| Acceptance 1-5 | BUILT | tests/playwright_look.py:70, :84, :105, :156-158, :170 |

### Session 8 Scenes (spec/scenes.md)
| Control / test | Status | Evidence |
|---|---|---|
| Beat list + filters All/Need media/Blocked/Cards, tick strip | BUILT | static/scenes_page.js:82, :91 |
| Next beat that needs media (J / Shift J) | BUILT | scenes_page.js:60, :570 |
| Drop zone, paste, choose file, progress ring | BUILT | scenes_page.js:129, :172, :313; scenes_page.css:52 |
| Search again, candidates, bulk search | MISSING by USER ruling (disabled, "Search comes later") | scenes_page.js:2, :167, :174 |
| Prompt builder button (B) | BUILT | scenes_page.js:174, :574 |
| Make a card / diagram | PARTLY (drawers, editors 10/11 pending) | scenes_page.js:175 |
| Make a GIF | MISSING (session 12) | report v3-08b |
| On-screen tag custom select with (i) | BUILT | scenes_page.js:179 |
| Picture type Real / AI realistic / AI stylised + label rule | BUILT | scenes_page.js:180-181; studio/scenes_api.py:14; studio/media_ctl.py:46-47 |
| Prompt box + Copy (C), hidden only in clipboard | BUILT | scenes_page.js:226, :248, :575; tests/playwright_scenes2.py:143 |
| Paste a prompt (override) | BUILT | scenes_page.js:217 |
| Bulk: copy prompts for missing (numbered), Upload many | BUILT | scenes_page.js:154, :168 |
| Bulk: Make cards & diagrams | MISSING (disabled) | report v3-08b s2 |
| Variants | MISSING (disabled, no definition) | finding 18 |
| "What is next" hint bar | BUILT (shell) | static/shell.js:128 |
| Keys J/K, Shift J, C, U, S, T, Ctrl V | BUILT (S = "Search comes later" toast) | scenes_page.js:570-577 |
| QoL tween, duplicate warning, Library reuse, look name link | BUILT | scenes_page.js:161, :318, :334, :365 |
| QoL licence auto-fill | PARTLY (Library media only; search on hold) | scenes_page.js:220 |
| Advanced `beat` section | PARTLY (5 fields missing) | finding 5 |
| Advanced `prompt_templates` | PARTLY (folded into `look.preambles`; no own section) | studio/looks.py `resolve`, schemas/look.json |
| Acceptance 1-5 | BUILT | tests/playwright_scenes.py:99, :106, :108, :120, :206; playwright_scenes2.py:143; studio/steps.py:58 |

### Session 9 Prompt builder (mockup V3_16 + brief; no spec file)
| Element | Status | Evidence |
|---|---|---|
| Header, Look card, Change in Look step, no-look state | BUILT | static/prompts_page.js:48, :64-65, :147 |
| Per-tool templates (Image / Video), Search row | BUILT; Search row disabled (USER ruling) | prompts_page.js:52; studio/prompts_api.py:38-49 |
| Copy all N missing, numbered (shared with Scenes) | BUILT | prompts_api.py:423; prompts_page.js:296 |
| Copy AI task brief | BUILT | prompts_page.js:78; prompts_api.py:161-198 |
| Paste prompts: strict check, errors per beat, Apply valid ones, Undo | BUILT | prompts_api.py:220-363; prompts_page.js:221 |
| Preview "What is copied for beat N" (hidden hatched, line count) | BUILT | prompts_page.js:2, :132 |
| Edit templates and preambles (inspector) | BUILT | prompts_page.js:137 |
| Back to Scenes (same beat) | BUILT | prompts_page.js:274, :290 |
| Export all prompts | BUILT, R13 question | finding 3 |
| Per-beat prompt history | MISSING (suggestion) | finding 23 |

## Questions for the user (not findings; rule 6)
- Q1 Export file with hidden preamble (finding 3): keep (file = clipboard archive) or strip hidden text from the file? Recommend: keep, but name it in the docs page.
- Q2 Voice speed / per-paragraph pause / number normalisation: confirm MAIN's "not built" until the Colab test, or plan a session?
- Q3 Confirm or overrule the MAIN/builder decisions listed in finding 7.
- Q4 Variants: define (e.g. 3 prompt variants per beat) or remove the button?
- Q5 Notebook link (finding 2): is the full-tab `proxyPort` link still wanted? If yes the notebook is behind; if no the test is stale.

## Ideas (proposals only; nothing built without approval)
| # | Idea | Cost | Risk |
|---|---|---|---|
| 1 | One "spec coverage" test per page that greps the page for every spec control label, so a missing control fails CI | S | low (string drift) |
| 2 | Generate the spec tables above automatically from spec/*.md + a per-page map file | M | low |
| 3 | Voice: "Use for all videos made after today" toggle on voice select (merges Voices default with Voice page) | S | low |
| 4 | Scenes: "Copy prompt + open Prompt builder" COMBO when a look changed (stale chips) | S | low |
| 5 | Prompt builder: paste-check also accepts a Markdown table from a chat AI (common answer shape) | M | medium (parser surprises) |
| 6 | Look: lock icon on fields a per-video override changed, one click "push to saved look" | S | low |
