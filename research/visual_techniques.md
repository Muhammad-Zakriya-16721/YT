# Visual variety from a limited licence-safe asset pool - tested research (2026-12-01)
Sandbox: 4 CPUs, no GPU (Colab with 12 CPUs should be faster for CPU-bound parts; UNVERIFIED). Code: /home/user/research/visual_code/ (README there lists exact tests).

## 0. Bottom line
1. Detail crops from one hi-res image with different moves ARE the standard documentary answer and work. Each crop must be a genuinely different framing (different subject region, scale and direction) and cut every 3-4 s; one 12 s zoom is what makes a slideshow.
2. Do not use ffmpeg `zoompan` directly. Measured jitter 0.67 px/frame (naive) vs 0.145 (upscaled 8000 px first) vs 0.081 (float-box resample, detail_crops.py).
3. Parallax is feasible with the Apache-2.0 Depth-Anything-V2-Small model, but gain is small on paintings; use sparingly.
4. Maps and diagrams are cheap (about 3 s render per 10 s) and honest.
5. YouTube risk is manageable if each video has original script/commentary; see section 5 for exact wording.

## 1. Detail crops / rostrum technique
Sources opened:
- https://en.wikipedia.org/wiki/Rostrum_camera : rostrum camera = "a specially designed camera used in television production and filmmaking to animate a still picture or object"; camera on a column over a moving platform, operator pans/zooms across artwork. (Fetched through a summariser tool; the quote is as returned.)
- https://en.wikipedia.org/wiki/Ken_Burns_effect : panning/zooming on stills; named after Ken Burns; early example City of Gold (NFB, 1957); the camera pans from one subject to another, image often cropped to a detail then panned; zoom mainly in on subjects of interest, zoom-out to reveal another subject as a transition; movement slow, no rate given; fades often used between frames; Apple/Adobe offer keyframes. No numeric speed convention found: UNVERIFIED, so treat speeds below as my choices.
Editing convention I used (my judgement, not sourced): motion has a purpose (go to the detail the narration names), ease in/out, vary direction between consecutive shots, 2.5-4 s per shot, last shot of a group pulls back or cuts.

Implementation: detail_crops.py. Regions are normalized (x0,y0,x1,y1), auto-fitted to 16:9, each shot interpolates region A to B with smoothstep and geometric (log-space) zoom, resampled from the full-res source with a float crop box (Pillow `resize(box=...)`), piped to libx264. Dissolve = alpha blend of the first N frames over the previous shot's frozen last frame.
Tested: 10 s, 4 shots, 1080p30 -> 18.8 s wall (4 CPUs, ~1.9x real time). Frame contact sheet checked: push/pan/hold/pull-back all render, dissolve visible as ghosting for 12 frames.
Caveat: my test source was a 1280 px scan upscaled to 3400 px, so detail was soft; with a true 3400 px scan crops down to 25% width (850 px) are upscaled 2.3x to 1920: expect softness; keep deepest crops to roughly >= 1000 px source width (my rule of thumb).

Jitter test (jitter_test.py; metric = std of frame-to-frame sub-pixel phase-correlation shift residual after 5th-order polynomial fit; slow pan 0.97 px/frame):
| method | jitter px | render s/10 s |
|---|---|---|
| zoompan naive | 0.670 | 6.5 |
| zoompan after scale=8000 lanczos | 0.145 | 9.9 |
| Pillow float-box | 0.081 | 20.9 |
So the standard fix (upscale before zoompan) cuts jitter 4.6x; float-box cuts 8x. If render time matters, use upscale+zoompan (ffmpeg-only, 2x faster); the Pillow path can run per-shot in parallel across CPUs (not tested). Pan only; slow zoom not measured.
Sources for the known zoompan problem: search results listing ffmpeg trac ticket #4298 "zoompan filter creates shaky image" (https://trac.ffmpeg.org/ticket/4298; the page itself was blocked by an anti-bot page, so I only have the search-result summary: upscale before zoompan helps but not fully; ticket open; a 2020 ffmpeg-devel patch "fix shaking when zooming" exists, merge status UNVERIFIED).

## 2. Parallax / 2.5D
- Depth-Anything-V2 licences (opened https://github.com/DepthAnything/Depth-Anything-V2): Small 24.8M params Apache-2.0; Base 97.5M, Large 335.3M, Giant 1.3B CC-BY-NC-4.0. NonCommercial = unsafe for monetised videos. Use Small only (my reading; not legal advice). The README names licences but says nothing explicit about commercial use of outputs.
- Ready tool: DepthFlow (https://github.com/BrokenSource/DepthFlow): AGPL-3.0, "Commercial use is encouraged", 8K50 claim on an RTX 3060-class GPU. AGPL matters only if you distribute/host the software; use of outputs is not addressed on the page (UNVERIFIED). I did not run DepthFlow.
- My test (parallax_depth.py): transformers pipeline `depth-anything/Depth-Anything-V2-Small-hf` ran on CPU in 1.9 s including load (weights downloaded fine), then a numpy/cv2 backward-warp parallax: 10 s 1080p in 7.5 s. No GPU needed for Small.
- Quality on a painting (Bruegel Tower of Babel, 1 image, looked at 3 frames + depth map): depth map is plausible coarse layering (sky far, tower mid, foreground near) but smooth, not true geometry; at 28 px amplitude motion is subtle with no visible tearing; larger shifts would stretch edges (not tested). Engravings/line art not tested: UNVERIFIED. Ethical note: it is a camera-move simulation of a flat painting, not invented content; but do not describe it as a depiction of depth the artist drew.
- 3D Ken Burns paper (2019) exists as research method (seen in search only).

## 3. Honest generated visuals (tested)
- map_route.py: Natural Earth 50m land (https://www.naturalearthdata.com/about/terms-of-use/ : "All versions of Natural Earth raster + vector map data found on this website are in the public domain."; attribution unnecessary). Matplotlib blit + pyshp (pip), no cartopy. 10 s 1080p30 in 2.5-3.4 s. Route is a made-up test (4 cities); real routes need sourced coordinates.
- Pleiades for ancient places: search results say CC-BY (3.0 per Pleiades blog) with download at pleiades.stoa.org/downloads; I did not open the licence page (the terms URL I tried 404'd) so version/attribution wording UNVERIFIED. Not used in the test.
- siphon_diagram.py: animated cross-section, 3.6 s per 10 s. Rough look (schematic, plain). Also feasible by same pattern: date cards, quote cards, counters (not built; trivially Pillow/ASS).

## 4. Transitions and overlays (short)
- Cut and short dissolve: search summaries (https://nyfa.edu/student-resources/use-dissolves and others, only seen as search results, not opened) say dissolves signal passage of time/place, subtle transition for modest change, restraint advised, flashy effects hurt credibility (Fiveable guide, search result only). The NFSA PDF 404'd. Evidence is educational-site level, not working-editor testimony. My rule: hard cuts within a sequence, 0.3-0.5 s dissolve between topics/time jumps. Implemented dissolve at 0.4 s in detail_crops.py (works).
- Grain/vignette: ffmpeg `noise=alls=6:allf=t,vignette=PI/6` ran on the 10 s demo in 7.2 s (4 CPUs) without error; I did not judge it visually and found no source on what looks professional: use subtle values, UNVERIFIED as a look. `xfade` filter exists in this ffmpeg build (checked with -h filter).

## 5. YouTube policy (opened https://support.google.com/youtube/answer/1311392 via curl, "YouTube channel monetization policies")
Exact wording:
- Changelog: "July 15, 2025: We're making a minor update to our "repetitious content" policy to better clarify this includes content that is repetitive or mass-produced. We are also renaming this policy from "repetitious content" to "inauthentic content." ... There is no change to our reused content policy which reviews content like commentary, clips, compilations, and reaction videos."
- "your content should be original and "authentic." This means that we expect your content to: Be your original creation. If you borrow content from someone else, you need to change it significantly to make it your own. Not be mass-produced, generic, repetitive, or manipulative."
- Not allowed: "Image slideshows, templated storylines, or scrolling text with minimal or no narrative, commentary, or educational value"; "your channel shouldn't have content that appears to be produced using a template or where each video doesn't deliver creative, educational, or other value to the viewer."
- Allowed: "Same intro and outro for your videos, but the bulk of your content is different"; "the substance of each video should be materially varied and deliver creative, educational, or other value."
- Reused content: "channels that repurpose content that's already on YouTube or another online source without adding significant original commentary, substantive modifications, or educational or entertainment value." Applies to whole channel: "monetization may be removed from your entire channel."
Reading for this channel (my interpretation): original scripts + narration + maps/diagrams = commentary and educational value, so the slideshow clause is about "minimal or no narrative, commentary, or educational value"; the risk is template sameness across videos (identical pans, cards, layout) and visually thin videos. Mitigation: vary structure per video, keep substantive script, disclose sources. The page does not mention open-licence images or AI-synthetic visuals specifically. News coverage (Search Engine Journal, TechCrunch; search results only) says YouTube called it a clarification, not new policy. Page dated per its own "Last updated" script; actual date not shown in fetched text.

## Not done / UNVERIFIED
Zoom-jitter measurement; DepthFlow run; engraving parallax; Colab timings; visual taste of grain/vignette; Pleiades licence page; any claim about a numeric Ken Burns speed convention.
