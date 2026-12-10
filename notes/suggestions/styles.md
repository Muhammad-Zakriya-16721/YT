# Suggestions: Styles page (v3-14)
Format: what | why | cost S/M/L | risk | where | status. Cost and risk are my estimates (UNVERIFIED). Status = BUILT (in branch v3-14-styles) or NOT BUILT (reason).

## A. The brief's list (section 4.2)
| # | Idea | Status |
|---|---|---|
| 1 | Delete with used-in count + Undo, 30-day Recently deleted, synced record, Drive copy never removed | BUILT. `style_trash.py` + `styles_lib.delete/restore`; storage `pull_shared` skips deleted bytes. Videos keep their own copy. |
| 2 | Set as channel default per kind | BUILT for subtitles (channel default style) and looks ("Starting look" of the Script form = `defaults/last_look`). NOT BUILT for cards and diagrams: nothing reads a default for them, a button would be a placeholder (R21). |
| 3 | Search, sort (newest / most used / name), filter "Used in a video / Not used yet" | BUILT (local, instant; one read of the folders per load). |
| 4 | Used-in drill-down: videos, click opens that video at its step | BUILT (detail panel links, tooltip on the count in the row). Diagram designs are copied into a beat and not tracked: said in the panel. |
| 5 | Export all / one as JSON bundle, import with per-item Update / Save as new / Skip | BUILT (5 MB cap, 400 items, strict validation, wrong-kind sniffing, nothing written before the dry-run list is confirmed). |
| 6 | Broken files as error rows with Repair / Remove | BUILT (Repair = JSON text dialog, the broken text is kept beside the file; Remove = same record as Delete, restorable as text). |
| 7 | Thumbnails by each kind's own renderer, cached by content hash | BUILT: cards = `cards.render`, diagrams = `diagram.render_frame`, subtitles = the real libass filter on a dark frame (ffmpeg), looks = palette strip. Cache `<root>/styles_cache/thumbs`, 600 files max. |
| 8 | Compare two styles | BUILT (all kinds): both previews + every field that differs (card layers / diagram nodes by id); a look's hidden prompt text is never shown (note only). |
| 9 | Ctrl K "Edit style <name>", "New <kind>", Import, Export | BUILT. |

## B. Ideas of mine, built now (small, safe)
- Editors open in **style mode** from the page: card and diagram editors take `open({beat, style|design})`, show the pure style, write no draft, Done becomes "Update style / design", the beat is never touched. | S | low | card_page.js, diagram_page.js, card_api.py, diagram_api.py | BUILT
- Inspector sections `style_subtitle / style_look / style_card / style_diagram` as **aliases of the existing schemas** (one source of truth, no drift) with a history per style, scope switch hidden. Alt . opens it for the selected style. | S | low | schematools.ALIASES, inspector_api | BUILT
- "Use in videos…" picker (looks + subtitle styles): the answer to the spec's "share between videos"; each video gets its own copy, a damaged look.json is never overwritten, the open video goes through the session. | M | medium | styles_lib.apply_to | BUILT
- The row's used-in count has a tooltip with the video titles. | S | low | BUILT
- The tab, sort and filter survive F5 (sessionStorage, guarded). | S | low | BUILT
- Double-click and double-Enter guards on every dialog button (one delete = one record). | S | low | BUILT
- Backup zip now contains saved styles and the deleted records (it did NOT before: `backup.SHARED_DIRS` had no `styles`; found while building delete). | S | low | backup.py | BUILT, test in test_styles_lib
- The page repaints only when the connection state changes (no loop while the manager probes offline). | S | low | BUILT
- Strict validation for imports (a card with `layers: "x"` is refused; the lenient reader that repairs old files is not used for new data). | S | low | BUILT
- "Same name across kinds" is allowed, within a kind a rename or import never silently overwrites. | S | low | BUILT

## B2. Added after MAIN's answers (2026-12-09, all built)
- Previews render lazily (IntersectionObserver, two at a time), a neutral pulsing skeleton while waiting, a clean tile with the style's name if a render fails (never a broken image). | S | low | BUILT
- Rename: whitespace squeezed, empty / duplicate refused inline, Enter saves, Esc cancels, **Undo toast** puts the old name back. | S | low | BUILT
- Delete: a style no video uses is deleted at once with an Undo toast (30 days); one that is in use asks first and says how many videos. A repeated toast key would have merged two deletes into ONE toast with the FIRST Undo: each delete has its own key (found by a test, fixed). | S | medium | BUILT
- Use in videos: search, per-video "Now: …", "Already uses it", **"has its own edits" never replaced without a ticked confirm**, a result per video (Applied / Skipped + why / Failed + why), **one-step Undo** (snapshot of each video's files, restored together; open video through the session). | M | medium | BUILT
- Edit says what it opens ("Edit in editor" / "Edit in settings") and why; the editors in style mode say **"Editing style: <name>"** with a chip "no beat of your video changes"; after "Update style" a toast on the page says how many videos use it and (looks, subtitles) offers "Apply to other videos…". Test: the video folder is byte-identical after a style-only edit. | S | low | BUILT
- `D` duplicates the selected row (single key, only when no text field has focus); F2 renames; Delete deletes; Enter edits. | S | low | BUILT
- Tombstone folder is `styles/_deleted/` (not `.deleted/`): the sync queue skips dot-prefixed paths (`compare_with_remote` ignores files starting with "."), so a dot folder would never be re-queued after a restart. | note

## C. Not built (with the reason)
1. **Delete for good / empty the trash**: removes data, never done without the user (parked in notes/questions/styles.md Q1). Items older than 30 days just stop being listed; the record and the Drive file stay.
2. **Bulk actions** (select many, delete all unused, tag styles): L, needs a selection model + a confirm design; ask first.
3. **Tags / folders / favourites** for 50+ styles: M; search + kind tabs + sort cover today's counts (cap 200 per kind).
4. **Per-video "style drift" badge** ("this video's copy differs from the saved style"): M, needs reading every video's copy; the Look step already shows it for its own video. Idea for Home.
5. **Default for cards and diagrams** ("start every card from this one"): needs a consumer in the card editor first (session 10 file).
6. **Thumbnails on Drive-hosted looks** (a rendered sample picture): needs an image AI; the palette strip is honest.
7. **Live caption preview with the video's own words and picture** in the compare dialog: the Subtitles studio already has A/B on a real frame; the page uses a neutral sample on purpose (works with no video open).
8. **Rename that also rewrites references** (Q2 option b): rejected by the USER decision (display name only).
9. **Undo for rename / import**: the old text is not kept. Cheap idea: write `<id>.json.prev` on every update (S, low risk, doubles file count): NOT BUILT, ask.
10. **Apply a card style / diagram design to other videos' beats**: per-beat decision, belongs in the editors; the Styles page links to them.
11. **Style-only mode for the Subtitles studio and the Look page** (FUTURE UPGRADE; MAIN said NOT (c) now, structure of those pages untouched). What: Edit on a subtitle style / look opens the studio on a real frame with the pure saved style loaded, no change to the video, Done = "Update style". Cost: L (two sessions' pages). Files: `subtitle_page.js` (+ `subtitle_api.py` open op taking `style`), `look_page.js` (+ `look_api.py`), `subtitle_styles.py` / `looks.py` untouched. Pattern to copy: `card_page.js` `styleMode()/doneStyle()` + `card_api.op_open(style=)` (about 25 lines each).
12. **Sync of "Starting look" / channel default to Drive**: `defaults/*.json` are not in the SyncQueue (same gap as the Inspector's channel default); noted for the storage owner.
13. **Per-style export as .zip with preview PNG**: S-M, nothing needs it yet.
14. **Searching used-in video titles**: S; skipped, the Library has the same limit.
15. **Locale-aware sort**: uses `localeCompare` (browser locale); fine for English names.
16. **Keyboard: Home/End, PageUp/PageDown in the list**: S; the list already pages with Show more.

## D. Findings outside this page (for MAIN)
- `backup.py` did not include `styles/` (fixed here, see B).
- `looks.py` writes straight into the shared folder (not the SyncQueue): rename / duplicate / delete of looks therefore write on Drive directly. Delete first writes the full text into a record and a local backup, then moves the file (the one place where a Drive file disappears; see Q2).
- `subtitle_styles.migrate` would have re-created a deleted style from the old preset folder: guarded now (deleted records are checked).
- `look_api` MAX_LOOKS and the page's cap are both 200 (same number, two constants).
- The editors' own "Save as style" lists are read from the folders, so a deleted style disappears from them at once and a restored one returns.
- style_trash.blocked(): dead code (never called; real tombstone check is storage.py deleted_shas). Remove or use it. (MAIN, 2026-12-10)
