# r2_verify_B: re-check of r2_H HIGH findings against current PNGs (only what is visible)

## A. HIGH findings
1. Card/Diagram/GIF bypass universal Inspector (0.1): PARTLY. All three now show tabs ending in History. Diagram has Reset/Diff/Undo/Redo footer (V3_12b, y 864, "Open full inspector" link clipped at the 900 edge). Card and GIF still have no strip (scope/valid/changes), no Reset/Diff/Apply footer; Card keeps "Update style/Save as new style", GIF keeps left preset list and "Make GIF" primary. Tab 1 is still Layer/Link/Options.
2. Docs/Form drift (0.2, 1.1, 2.8): NOT FIXED. Voice Docs (17b) still lists speed, cfg_value, steps, pause_after_s, seed; Form (17) has pronounce + normalize and no seed. Subtitles JSON has highlight.color, box.on, position; form still shows none. Diagram JSON "pressure": true still has no form control. Card now has an animation chip (small fix).
3. Width/mode (0.3): PARTLY. 1920 is now a docked ~720 pane, no scrim, page reflows (V3_17_1920): fixed, but the page nav behind is cut ("1 o"). Render at 1440 is still ~480 wide (starts x 960) vs 560 on Voice/Scene/Look (x 880): not fixed.
4. Subtitles has no live preview (2.1): NOT FIXED. Right pane below JSON is still empty (V3_18).
5. Subtitles strip broken (2.2): NOT FIXED. Still a floating block x 280-1160 with its own background, not full width.
6. Scene hidden preamble exposed (3.1): FIXED. Preview now reads "[hidden preamble: 2 lines, added when you copy]".
7. Scene selection by border only (3.2): NOT FIXED. Two cards clay border, two none; no checkbox/tick/"Included" word.
8. Render diff lists unchanged rows (4.1): FIXED. 3 rows for "3 changes", "2 unchanged settings hidden. Show all". (Changed values still distinguished mainly by clay colour.)
9. Running render vs Apply (4.2): NOT FIXED. Draft 64% still runs behind drawer; no "applies to next render" note.
10. Card: not universal + triple JSON route (5.1, 5.2): PARTLY. History tab added; JSON PREVIEW box + JSON tab + "Open full JSON editor" all remain; preview line still clipped ("size": 46 then cut).
11. Diagram selection mismatch (6.1): FIXED. List highlight and header both "valley -> city".
12. Diagram canvas defects (6.2): NOT FIXED. Pipe still runs through the "City" label and hides Source's right edge; Valley node still not drawn; dashed line unlabeled.
13. GIF preview broken (7.1): NOT FIXED. Still a flat brown band + four dim arches; trim strip empty.
14. GIF not universal (7.2): PARTLY. Same as item 1 (History tab added, no footer/strip).
15. 10b hint bar offline (8.1): FIXED. No hint bar in 10a or 10b.
16. 10b modal blocks page while saying "read everything here" (8.2): NOT FIXED. Still centred modal, no close, no "Keep reading".

## B. Spec promises: visible somewhere now?
- Form: yes (17, 18, 20-look). JSON error + Fix: yes (18; "Fix to 17" still plain red text, not a button). Docs: yes, Voice only (17b). Ask AI: yes, Scene only.
- Presets rename/delete/export, "used in N videos": yes (26). Duplicate: no. Preset import: partly hidden (button text clipped, see C1).
- History + diff: yes (20, 20_1100, 26 preset list). "Overrides default" chip: yes (26).
- Paste-answer diff (Now vs AI answer, Apply 2 changes/Discard): yes (26), but no paste input box shown anywhere, and not on the Scene Ask AI tab where the spec places it.
- Unsaved-changes prompt (Apply and close/Discard/Keep editing): yes (26).
- Redo: NO on any Inspector footer (Reset/Diff/Undo only); only the Diagram editor footer has Redo.
- Per-field Reset: NOT visible (no "changed - reset" control on any changed field in 17/18/Look).
- Docked pane at 1920: yes.
- No hidden preamble text shown: Scene yes. Look inspector (V3_21b) prints preamble bodies ("One still image, {aspect}...", "One 5 second clip...") in the form with a "hidden" chip, so the text is shown (defensible as the editor, but it contradicts the rule unless labelled Advanced).
- Hint bar absent offline: yes. Server status on public login: none (V3_11/11b/11c pass).
- Loading skeleton, offline Inspector state, token total, Ctrl-hints on buttons: still not shown.

## C. NEW defects
1. [H] V3_26 composites three states in one frame: the unsaved-changes modal sits on top of the drawer and page seam (x 510-930) and covers the start of "Import preset file" (reads "ort preset file"); modal is not anchored to the drawer. The "Pantheon test" row's star and the Fast-and-punchy star are partly overlapped/missing.
2. [M] V3_26 is the History tab but shows presets + paste-answer + "overrides default" chip with no version list or diff: History content is inconsistent with V3_20.
3. [M] "Overrides default" chip floats beside the Import button with no label of which setting; Scope strip says "This video" so it is unclear what is overridden.
4. [M] Scene (19): Apply is enabled at "0 changes vs saved" (still); the preamble cards (strict JSON, image AI) remain unselected while the preview says a preamble is added: contradiction persists.
5. [M] Render drawer: title still wraps into 2 lines with "RENDER · 3 CHANGES" in the owner slot (differs from "<STEP> · <owner>").
6. [M] GIF (15): right-column segmented controls reach x 1428 while buttons end 1418; edge clipped at 1440 (unchanged).
7. [L] Diagram editor footer and "Open full inspector" crowd the 900 px bottom; JSON preview box still a duplicate surface.
8. [L] Login: gear prop still present (top right) beside sun ring/aqueduct/waveform; lockout button still ~40% opacity; card top still shifts 218/202/181 between states.
9. [L] 10b top bar shows "Server stopped" as red dot + text only; footer "Missing 1 clip is remaking" still mislabeled.

## Verdict
Fixed: 4 (items 6, 8, 11, 15) plus 1920 docking. Partly: 4. Not fixed: 8. The panel-consistency, Docs/Form drift, Subtitles preview/strip, GIF preview, Diagram canvas and checkbox state remain open.
