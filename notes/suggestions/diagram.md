# Suggestions: Diagram editor (v3-11). BUILT / NOT BUILT per brief section 4.2 and extras
Cost S/M/L and risk are estimates (UNVERIFIED).
| # | Idea | Status | Notes |
|---|---|---|---|
| 1 | Starting points | BUILT (7: siphon, flow, slope, 4 `research/diagram_lab` recipes imported as they are; copies in `studio/diagrams/recipe_*.json`) | recoloured to the Look when the Look has a light colour (lum >= 0.35) and an ink that reads (contrast >= 4.5, else the diagram keeps its own dark ink) |
| 2 | Look palette + contrast warnings | BUILT | Look colours appear as swatches beside the renderer's PALETTE names; node colour vs background contrast < 3 gives a chip (reuses `cards.ratio`). Mapping Look colours onto PALETTE names: not needed, '#rrggbb' is accepted by the renderer |
| 3 | Safe-zone overlay (AI label, claim tag) | NOT BUILT (S) | Render's corner zones for a diagram frame were not verified; the card editor's `SAFE_ZONES` are percent of the card frame |
| 4 | Reveal timing fitted to the beat | BUILT (Fit to beat, from the beat's estimated seconds) | per-word timings (spec idea) NOT BUILT |
| 5 | Pin a reveal step to a spoken word | NOT BUILT (M, medium: needs word timings) | pairs with Subtitles (13) |
| 6 | Copy to next empty beat | BUILT ("To next beat") | "apply design to all diagrams of the video": NOT BUILT (S) |
| 7 | Draft autosave, PNG + JSON download | BUILT | draft = `visual/diagram_drafts/beatN.json`, queued for Drive like card drafts |
| 8 | Lint chips | PARTLY BUILT | the renderer's own errors (text overlap, outside canvas, element/step limits), near-limit notice at 85 %, contrast, node outside canvas. NOT BUILT: "text too small at 9:16" (S) |
| 9 | 9:16 preview toggle | NOT BUILT (M) | `render_frame` does lay out portrait frames (text scale 1.3); editor shows 16:9 only |
| 10 | Ask AI = schema + beat text + Look palette + worked example | BUILT | |
| 11 | Elements filter with `/` | BUILT | type "link" or "node" to filter by kind |
| 12 | Flow speed tied to `pressure` | BUILT | a pressure link draws its water twice as fast; reduced motion in the editor steps through states instead of animating |
| 13 | Library kind "diagram" | NOT BUILT (M, medium) | Q4 answered (a): designs live in `styles/diagrams` |
| 14 | Dimension labels its own length | BUILT | "40 units" when its text is empty |
| 15 | Link label placement avoids node boxes | BUILT | tries 5 spots along the link, above then below; a very short link can still touch a box (visible in the screenshot of a link between touching nodes) |
| 16 | Diagram strip of other beats (like the card strip) | NOT BUILT (S) | |
| 17 | Inspector section `diagram_editor` / Alt . | NOT BUILT (M) | same gap as the card editor; needs `schemas/diagram.json` + a server apply branch |
| 18 | Multi-select, crossing-reduction in auto-layout, curved elbow routing | NOT BUILT (M-L) | see `notes/research/diagram_oss_2026.md` |
| 19 | Make GIF | disabled with a reason (session 12) | |
| 20 | History tab keeps this editing session only | as card editor | |
| 21 | Import path for old element diagrams | BUILT (MAIN condition 1) | pixel-identical, ids/steps kept; the imported part is read-only in the editor (Remove button) |
| 22 | Beat text beside the canvas | BUILT | |
| 23 | Pre-Done check | BUILT | errors block (dangling link, renderer errors), warnings ask (AI-label / claim-tag corner, text < 16 px at 480p: my threshold, overrulable) |
| 24 | Paste-from-AI box | BUILT (Ask AI tab) | |
| 25 | Default reveal order from the beat text | BUILT | applied when a starting point is loaded and by the "Order by the text" button; matching = words of 3+ letters of a node's text found in the narration (no stemming: UNVERIFIED for inflected words) |
| 26 | Inspector sections `diagram` and `card` + Alt . + button in both editors | BUILT | the inspector shows the diagram/card SAVED on the beat, not the editor's unsaved draft (a toast says so); the command palette entry "Open Diagram settings" opens beat 1 (no beat context there) |
| 27 | Tombstone/delete of designs | NOT BUILT (session 14) | |
| 28 | Editing imported elements (convert a rect/text to a node) | NOT BUILT (M-L) | would need element -> node heuristics |
