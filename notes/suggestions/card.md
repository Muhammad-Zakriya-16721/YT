# Card editor suggestions (session 10)
Built (small, safe): contrast + safe-zone warnings, snap guides with a coordinate tip, align / distribute, zoom, History tab (restore any step), copy to next empty beat, apply look to all cards, JSON in code fences accepted, PNG + JSON download, recent colours, draft autosave.
Not built (numbered, cost, risk):
1. Inspector Advanced section `card` / `card_editor` (schema file, form, docs, history): M, low. Alt . does nothing in the editor yet.
2. Upload a picture inside the editor (reuse the Scenes upload path): M, low.
3. Marquee select + multi-select move/align: L, low.
4. Delete / rename saved card styles (the sync queue only copies; deleting needs a tombstone or a Drive delete op): M, medium (data loss). Styles page should own it.
5. Distances between layers while dragging (labels beyond the centre/edge guides): S.
6. A serif font (the mockup shows Serif): needs a bundled OFL font file = licence/size decision (see questions/card.md): S.
7. Animation: out-animation and per-layer timing (only a whole-card in: none / fade / rise + hold exist): M.
8. Package thumbnail: call card_api.op_png from Package (session 17): S.
9. Render: a card's image layers need their media credits in Package (use cards.media_ids(doc)): S.
10. Text box handles keep aspect with Shift: S.
11. Ctrl K palette inside the editor (swallowed now): S.
