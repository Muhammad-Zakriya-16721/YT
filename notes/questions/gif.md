# Questions for GIF studio (v3-12)
## Asked with AskUserQuestion on 2026-12-09 (all four answered "GO with what Main session said" = the recommended option (a))
1. Size limits -> (a): hard 10 MB cap; the Best-that-fits target starts at 5 MB, editable 1-10 MB, remembered per video. USER-approved via MAIN delegation.
2. Licence of a GIF saved to the Library -> (a): inherits from the source (own render = Own, Library/AI source = its licence, several sources = strictest, CC BY credits combined). An upload has no licence on record, so the Library form is shown (this is the (b) behaviour for that one case: the app cannot guess). USER-approved + MAIN-decided for the upload case.
3. Preview -> (a): short real encode (about 2 s around the playhead), cached, debounced.
4. Storage of exports -> (a): `<video>/exports/*.gif` + `.mp4`, queued for the Drive copy through `_enq`, shown in the Files panel (dot cache folder is not listed or synced).
## MAIN-decided (not asked: brief section 5 recommended (a), the USER said go with MAIN), overrulable
5. Reduced motion: the preview does NOT autoplay; it shows the first frame and a Play button (tested).
6. Inspector section is called `gif` (schema file gif.json, doc id `gif-studio`); the spec's "id gif_studio" was read as the doc id.
7. Saved presets are shared by all videos (`<shared>/presets/gif/`) and keep width, fps, colours, dither, palette (not the play direction).
## Parked (needs the USER, not built)
8. WebP / APNG export as smaller alternatives: where would they be used? (brief 4.2 item 8: ask before building.)
9. A gifsicle optimise pass (new dependency, GPL-2.0): see research/gif_oss_2026.md.
