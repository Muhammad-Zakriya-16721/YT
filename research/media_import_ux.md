# Attaching Flow media to narration beats (2026-12-02)

Labels: OPENED = read in source/docs; TESTED = run here (Gradio 6.32.0, ffmpeg 6.1.1); UNVERIFIED. Scratch and the tested command builder: /tmp/media_ux/norm.py.

## 1. Gradio

- **Multi-upload.** TESTED: `gr.File(file_count="multiple", file_types=[...])` and `gr.UploadButton(file_count="multiple")` give a list of paths; `file_types` is enforced server-side (a .bin was rejected). Gallery uploads but has no per-item status: skip.
- **Size limits.** OPENED: no default cap (`max_file_size=None` is infinity), 1000 files per request. TESTED: 300 MB over localhost in 1.1 s; `launch(max_file_size="100mb")` rejects it (413). Set your own cap (suggest 500 MB). Share link: the sharing guide says only that links expire after 1 week; no upload limit documented, search found nothing. **UNVERIFIED: whether the frp tunnel/Colab proxy limits big or slow uploads.** Needs one real 200 MB test through the share link.
- **Landing path.** TESTED: `/tmp/gradio/<sha256-of-content>/<original name>`. Same bytes share a folder; same name with different bytes does not collide. Not cleaned unless `delete_cache` is set; Colab restart wipes it. Copy inside the upload handler.
- **Safe copy + Drive.** OPENED: `Session._enq(rel)` queues a project-relative file for Drive (`fetch_images` does this). Do `<video>/media/<scene>_<sha8>.<ext>` via temp name + `os.replace`, then `_enq(rel)`. Generate the name; never reuse the client filename.
- **Slot drop vs batch drop.** Per-card `gr.File` rendered with `gr.render` (exists in 6.32) makes the drop zone the slot. Add one multi-file drop that assigns by filename (`7.mp4`, `beat7_...`) with an "unassigned" tray plus a beat dropdown as fallback. UNVERIFIED: real OS drag into the Colab iframe (earlier research only tested a synthetic drop).
- **Preview/trim.** OPENED: `gr.Video` has no trim parameter; its "Trim video" button runs ffmpeg.wasm in the browser (31.7 MB wasm download, re-encode on the phone). Not hands-on tested; avoid it. Preview with `gr.Video(interactive=False)` or `<video>` on the file route (Range works, earlier TESTED), trim server-side from numeric in/out fields.
- **Mobile.** UNVERIFIED (no phone). Test once: HEIC photos (needs `pillow-heif`), HEVC .mov, MIME-group `file_types` (`image`, `video`) rather than extensions, screen sleep during long uploads.

## 2. UX: one card per beat

From `research/ux_patterns.md` (not re-opened): Pictory storyboard card, Descript scene editor, Resolve in/out, Adobe Express scene strip. **CapCut and Canva not opened, UNVERIFIED**; from memory both use replace-in-slot with Fit/Fill and a trim handle. Shared pattern: the slot owns the duration, media adapts, trim is secondary.

Recommended card (stacks fine at phone width):
1. Header: `Beat 7 · 0:42-0:49 (7.0 s)` + status chip (empty, uploading, checking, ready, short, error).
2. Narration text (2-3 lines, expandable).
3. Generation prompt in a read-only box with **Copy** (clipboard works in the Colab iframe from a click, earlier TESTED).
4. Empty: dashed drop zone ("Drop or tap: image, video, GIF"). Filled: poster thumbnail in the project's aspect, duration badge, tap to play, Replace/Remove.
5. "Adjust" (collapsed): Fit/Fill, In point (s), If shorter = Hold / Loop / Slow, Mute (default on, no UI needed).
6. After a drop, focus the next empty beat. Top: "7 of 12 beats have media" + "only empty" toggle. Beats without media keep today's stills.

## 3. Renderer

OPENED render.py: `_render` runs PIL `images.normalized_copy` and `_size()` on every asset (crashes on video) and `clip_key` hashes a fixed field list. Add a `media` branch beside `sg.generated` in `render_shot`, skip the PIL steps for video, add media hash/in/mode/fit and the new module to `clip_key` and `_code_sig`.

**Validate at upload (ffprobe JSON):** reject no video stream, > 120 s, > 500 MB, > 4096 px, > 60 fps. Flag HDR. Store the probe, make a 480p poster.

**Chain that worked** (TESTED; every output exactly N frames, W x H, 30/1, yuv420p, bt709 tv, via `-an -map_metadata -1 -frames:v N -r 30` plus the app's `CLIP_ARGS`; flags `-stream_loop -1` for loop, `-ss in`, `-ignore_loop 0` for GIF):
- Fill: `scale=W:H:force_original_aspect_ratio=increase:flags=lanczos,crop=W:H,setsar=1,fps=30,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,tpad=stop_mode=clone:stop_duration=60`
- Fit (filter_complex): `[0:v]split[a][b];[a]<scale increase,crop>,scale=iw/8:ih/8,boxblur=6:2,scale=W:H,eq=brightness=-0.15[bg];[b]scale=W:H:force_original_aspect_ratio=decrease:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30,<same tail>`
- Slow by r: prefix `setpts=r*PTS`. Keep the `tpad`: 90 frames at 1.25x gave 111, not 112, without it.

**Cases:**
- VFR (frame gaps 0.017-0.333 s): `fps=30` gave exactly 150 frames. `r_frame_rate` said 60/1 while the average was ~37; use `avg_frame_rate` for display only.
- 24 fps into 30: 96 frames became 120 plus 30 held. Hold confirmed by PSNR 60.7 dB (moving frames: 18.4 dB). Pitfall: framemd5 of held frames still differs after the lossy encode, so never test holds by hash. 24 to 30 duplicates frames (mild judder).
- Portrait into 16:9 Fit: centred on a dimmed blurred copy; checked visually.
- Rotation metadata (display matrix 90): ffmpeg autorotates before the first filter, output correct. Pitfall: ffprobe still reports the stored size plus `rotation=90`; swap w/h yourself for the card. Never use `-noautorotate`.
- GIF (25/50/60 fps): decodes, loops to 210 frames with `-stream_loop`. Preview from the normalised mp4: browsers play 1-cs-delay GIFs at 10 fps (REPORTED, not tested).
- Colour: full-range yuvj420p white (Y 255) became 235; BT.601-tagged red matched the 601 reference (251,0,0 vs 253,0,0). ffmpeg honours tags; our explicit bt709/tv fixes the output. UNVERIFIED: untagged SD.
- HDR (HEVC 10-bit PQ): `zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p` ran. The naive chain also "succeeds" but gives washed colours. Detect `color_transfer` smpte2084/arib-std-b67. Result not viewed.
- Alpha (VP9 webm): the native decoder drops alpha (alpha 255 on a transparent pixel); `-c:v libvpx-vp9` before `-i` keeps it (alpha 0). Flatten on the app's dark card: `color=c=0x1e1c1a:s=WxH:r=30[b];[0:v]scale=...decrease,format=yuva420p[s];[b][s]overlay=(W-w)/2:(H-h)/2:shortest=1:format=auto,...`.
- Cost: 10 s 1080p took 5.6 s (fill) / 7.0 s (fit), ~0.6x real time; use the existing worker pool. Cache key: content hash (size + first/last MB), in, mode, fit, W, H, fps, chain version.

**Duration policy:** source >= shot: trim from `in`, no speed change. Within 20% short: slow to 0.8x. Else hold last frame (video) or loop (GIF). Speed-up (max 1.25x) only on request. No crossfades in v1 (the app cuts everywhere). Warn on the card: "clip 3.0 s, beat 7.0 s: last frame holds 4.0 s".

**Fit vs fill:** reuse `needs_fit` (fill unless the aspect loses > 38%); 9:16 project fills landscape clips like stills; card toggle overrides.

Not checked: real phone, Colab share link, OS drag, CapCut/Canva UI, gr.Video trim in a browser, HDR/alpha outputs visually.
