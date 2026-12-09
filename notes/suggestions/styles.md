# Suggestions: Styles page (v3-14). Format: what | why | cost S/M/L | risk | where | status (BUILT now / NOT BUILT, reason). Cost/risk are estimates (UNVERIFIED).
Written before building; statuses updated at the end.

## From the brief (4.2)
1. Delete with used-in count + Undo (30-day Recently deleted, synced marker, Drive copy never removed) | M | high (data) | style_trash.py, styles_lib.py | BUILT
2. Set as channel default per kind | S-M | low | only subtitles (defaults/subtitle_style.json) and looks (defaults/last_look = "Starting look" of the Script form) have a consumer; cards/diagrams have none, so no button there (R21) | BUILT for 2 of 4
3. Search, sort (recent / most used / name), filter "Unused" | S | low | styles_page.js | BUILT
4. Used-in drill-down (videos, click opens that video's step) | S | low | BUILT (diagram designs: not tracked, a design is copied into a beat)
5. Export all / one as JSON bundle, import with per-item collision dialog (Update / Save as new / Skip) | M | medium | BUILT
6. Broken files as error rows with Repair (JSON dialog) / Remove | S | low | BUILT
7. Real thumbnails by each kind's own renderer, cached by content hash | M | low | BUILT (look = palette strip drawn from data)
8. Compare two subtitle styles | M | low | see below
9. Ctrl K actions "Edit style <name>", "New <kind> style" | S | low | BUILT

## My own ideas (added while building)
(see the list below, appended as I go)
