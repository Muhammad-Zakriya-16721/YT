# Suggestions for Scenes (user asked 2026-12-07: do them when the main things work). MAIN proposals, none built unless marked BUILT. Sessions 8.1/8.2 append their own below.
Part 1 (8.1):
1. After an upload, jump to the next beat that needs media and focus its drop zone.
2. Remember the last focused beat and filter per video across reloads.
3. Undo toast for remove and replace; "Restore previous media".
4. IN BRIEF 8.1 (data safety): dropping onto a beat that already has media asks "Replace or keep both?"; never overwrites silently.
5. Source/licence auto-fill from filename + file metadata (EXIF author etc.). UNVERIFIED: needs a library check first.
6. Low-resolution warning at drop time (e.g. "1280 px, will look soft at 1920"), not only at Review.
7. Copy media from one beat to another ("same as beat N"); move media to a neighbour after the script is re-split. Needs new rules.
8. "9 / 14 have media" count tween, filling ticks, status colour per beat.
Part 2 (8.2):
9. Copy prompt, then after the drop the page flips to the next missing beat (same flow as 1).
10. Keep the last 3 copied prompt versions per beat with "which look was used". Needs storage rules.
11. Remember last used tool (Image AI / Video AI) per video.
12. Upload-many: accept a ZIP in the same preview table; edit a row's target beat in the preview before confirming.
13. Structured credit on each media entry (author, licence, URL): session 17 (Package) needs it for description credits.
14. Command palette: "Go to beat N"; Inspector opens on that beat.
Outside the page:
15. Before Review unlocks, an automatic licence check lists beats with empty Source/Licence. Needs a rule decision.
16. "Scenes sample pack": 14 small test images named 01_... for trying upload-many on Colab.
Added by 8.1:
17. Unused media (left by a replace/remove whose toast never ended) is never listed or cleaned: add "Unused media" with Restore/Delete (needs rules).
18. Multi-file drop currently refuses with a message; part 2 (upload many) should take it.
19. "Edit beat text" only links to the Script step; an inline edit would need re-split rules.
20. After an upload the page waits for Source/Picture type; remembering the last used origin per video as a one-click default (never silent).
BUILT from the list: 1 (toast action "Next beat that needs media" + Shift J), 2, 3 (undo for replace/remove), 8. NOT built: 5, 6, 7.
