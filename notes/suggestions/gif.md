# Suggestions: GIF studio (v3-12). Format: what | why | cost S/M/L | risk | where. Status = BUILT / NOT BUILT (why).
## Brief 4.2 candidates
1. Two-stage estimate (model, then a real 2-sample encode, labelled by source) | acceptance 1 on real content | S-M | low | gif_core.sample_estimate, gif_api._aux_job. **BUILT** (within -8..+7 % on 3 clips; test asserts <= 20 %).
2. Cache by hash (source + trim + settings): same GIF never encoded twice, preview and estimate samples cached too | speed on 2-CPU Colab | S | low | gif_core._cache_key, Cache. **BUILT** (second Make = "reused", tested; second batch fully cached).
3. "Use in this video" as a looping clip on a beat, with the media replace rules | the MP4 is what YouTube-bound video needs | S | low | gif_api.op_use + scenes_api._attach. **BUILT** (media_mode loop; fills the beat through the existing loop policy; asks before replacing).
4. Auto-trim to the beat's narration window | sensible default | S | low | gif_api.op_pick. **BUILT** (start = the clip's in-point, length = beat length, max 10 s).
5. Speed 0.5x-2x and crop to 1:1 / 9:16 | social posts | M | low | **NOT BUILT**: speed changes what "trim length" means and the frame maths in the estimate, crop changes the output size rules; both need a design decision (is the trim in source seconds or GIF seconds? crop centre or focus point?). Proposed: settings `speed` and `crop` in gif.json, trim stays in SOURCE seconds, length shown as "plays for X s".
6. Frame strip under the trim bar | precise in/out | M | low | gif_core.make_strip, gif_api.op_strip, page `#gf-strip`. **BUILT** (one picture every 0.5 s, at most 40; cached).
7. Batch: one GIF per card and diagram with the same settings | lower thirds, reuse | M | low | gif_api.op_batch, History tab button. **BUILT** (one job, failures listed and skipped, progress over all).
8. WebP / APNG export | smaller files | M | medium | **NOT BUILT**: asked-first item; where would they be used? (parked in notes/questions/gif.md #8).
9. Copy GIF to the clipboard | paste into chat | S | medium | **NOT BUILT**: browsers write PNG only; "web image/gif" is readable only by web apps (research/gif_2026.md). Download and the Library cover it.
10. Text overlay on the GIF with a card style | captions on GIFs | M | medium | **NOT BUILT**: overlaps the Card editor. Proposed: make a card with the text, then use "A card or diagram animation" as the source.
## New ideas (not built, nothing extra built unasked)
S1. gifsicle `-O3 --lossy` pass as a "Smaller" button (10-30 % smaller is the usual claim, UNVERIFIED here) | smaller files under the 10 MB limit | S | needs a USER yes: new GPL-2.0 dependency, see research/gif_oss_2026.md | apt package on Colab.
S2. Dither/palette A/B: show two previews side by side | pick the best look for a clip | M | low | page.
S3. Persist the uploaded source across a Drive restore (today the upload lives in the cache folder, which is not synced; a restored video asks for the file again) | no lost source | S | low | move uploads to exports/src (synced, listed in Files).
S4. Keep saved presets in the SyncQueue like card styles (today they live in `<shared>/presets/gif/` like Inspector presets, which are not queued) | presets survive a fresh runtime | S | low | store.save_preset callers.
S5. A "GIF" kind chip for exports in the Files panel and a per-video "Export all GIFs as zip" | find and share | S | low | storage_api.
S6. Real GIF-quality preview of the WHOLE range as an optional slow mode ("Preview all") | see loops end to end | S | low | gif_api._preview with win = length.
S7. Estimate the MP4 copy size and show it next to the GIF size | the MP4 is what goes in the video | S | low.
S8. The preview window follows the playhead: scrubbing the trim bar already moves it; add keys J/L for playhead steps | keyboard users | S | low.
