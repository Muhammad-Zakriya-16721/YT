# Drawn visuals via JSON: survey, prototype, honesty (2026-12-02)

Sandbox: Python 3.13, Pillow 13.0.0, ffmpeg 6.1.1, 4 cores. Every timing below was measured here, not estimated. "Opened" = I fetched the URL this session. Anything else is marked UNVERIFIED.

## Recommendation
Build option (a): a small JSON vocabulary drawn with Pillow. It runs no code, it can be validated before rendering, it needs no new dependency (pydantic is already installed here), and it reuses the app's `pipe_frames` and Inter fonts. Use Skia/resvg only if you later need curves or gradients that Pillow does poorly. Use Manim only as an offline, human-supervised tool, never for AI-authored input.

## 1. Survey

| | (a) JSON + Pillow (built) | (b) SVG + renderer | (c) Manim CE / Motion Canvas / Remotion | (d) Mermaid / Graphviz |
|---|---|---|---|---|
| Licence | Pillow MIT-CMU (pip metadata), pydantic MIT (pip metadata) | resvg: "Apache-2.0 or MIT" (opened github.com/linebender/resvg). CairoSVG: LGPL-3.0 (opened github.com/Kozea/CairoSVG; pip metadata "LGPL-3.0-or-later"). skia-python: BSD-3-Clause (opened github.com/kyamagu/skia-python). resvg-py wrapper's own licence: UNVERIFIED | Manim CE: MIT, "double-licensed under the MIT license" with 3b1b copyright (opened github.com/ManimCommunity/manim). Motion Canvas: MIT (opened github.com/motion-canvas/motion-canvas). Remotion: free for "individuals and companies of up to 3 people", otherwise a paid company licence (opened remotion.dev/docs/license/pricing.md) | Mermaid: MIT (opened github.com/mermaid-js/mermaid). Graphviz: Eclipse Public License 2.0 (opened graphviz.org/license/) |
| Install here | nothing new | `pip install cairosvg resvg-py skia-python` worked. skia-python needed `libegl1` (apt) before `import skia` worked (its README says libEGL is required on Linux, opened). Colab: UNVERIFIED | `pip install manim` failed first (no pangocairo); after `apt install libcairo2-dev libpango1.0-dev pkg-config` it took 34 s. The Manim docs give this exact Colab recipe: apt install libcairo2-dev, texlive packages, libpango1.0-dev, pip install manim, then restart runtime (opened docs.manim.community/en/stable/installation/jupyter.html). Motion Canvas/Remotion are Node/TypeScript with a browser: not tested | Graphviz: `apt install graphviz`. Mermaid CLI: `npm install @mermaid-js/mermaid-cli` took 23 s and ran headless here. Colab for either: UNVERIFIED |
| Text / antialiasing | Inter via Pillow, 2x supersample then `reduce(2)`. Good. See `out/*_t9.png` | resvg: no native text rendering (README: "No native text rendering", opened), it needs font files passed in; it rendered the Inter text fine here. CairoSVG rendered text fine. **skia-python's SVGDOM drew NO text** in my test (`out/svg_compare_skia_cairosvg_resvg.png`, top row has labels missing) | Manim: Pango text, high quality (not viewed) | Both draw their own layout and fonts. Output looks "like a Mermaid chart", not our style: not styled by me, UNVERIFIED |
| Speed, 1080p, per video-second at 30 fps | **0.57-0.82 s** (5 demos, ss=2); 0.37 s at ss=1; 3.5 s at 4K. Static holds are free (frame cache) | 20-element test SVG, one full SVG string per frame: CairoSVG **1.96 s**, resvg-py **2.63 s**, skia SVGDOM **0.18 s** (but no text). Per-frame string re-generation and parse dominates, so these are upper bounds for resvg/Cairo | Manim: a 4 s scene at 1920x1080/30 fps (Arc + Text + Rectangle) took 2.77 s wall including Python start, about 0.7 s per video-second. Motion Canvas/Remotion: not measured | Graphviz `dot -Tpng` on a 5-node graph: 0.03 s per still. Mermaid timeline PNG via headless Chromium: 1.16 s per still. "Animated reveal" means rendering the still once and masking it, which I did not build |
| LLM authoring, known failure modes | Easy. Likely failures: coordinates off canvas, long labels, overlapping text, y-axis direction, wrong angle convention. The validator catches all of these (see section 2). Failure modes are my expectation, not measured against a real LLM | SVG is well known to LLMs, but path `d` strings and arcs are error-prone, and attribute animation needs a custom interpolator. No safe validator beyond XML well-formedness. UNVERIFIED for LLM error rates | Code, so any Python/TS bug or hallucinated API call is a crash or a wrong picture; you can only find out by running it | Syntax is easy for an LLM; Mermaid gave a clear parse error on bad syntax in my test ("Parse error on line 2"). `dot` returned exit code 1 with "syntax error in line 1". Layout is automatic, so you cannot control position or timing |
| Validate before render | Yes, full semantic validation (built) | Only schema-less XML checks, unless you invent a restricted subset. UNVERIFIED | Not meaningfully. You can lint, not prove safe | Syntax only |
| Security | Data only: pydantic with `extra="forbid"`, nothing is evaluated. A test feeds `"evil": "__import__('os')"` and it is rejected as an unknown key | Data, but SVG can carry scripts, external refs and huge filters. resvg's README says it supports only the static subset: "no `a`, `script`, `view` or `cursor` elements, no events and no animations" (opened). So you must interpolate attributes yourself | **Unacceptable for AI-authored input**: Manim/Remotion/Motion Canvas projects are Python/TypeScript that execute. Sandboxing is a separate project | Mermaid says it makes "an effort to sanitize the incoming code" (opened README), which is weaker than no execution. Graphviz is data, but HTML-like labels and file attributes exist: not reviewed |

Is a code-generating AI the better interface than JSON? For one-off, human-checked showpieces: yes, Manim gives more expressive power and its output was fast. For "AI or owner asks for an animation via JSON for MANY diagrams, no new Python": no. Code means unreviewed execution, and unvalidatable input is a bigger cost than the limited vocabulary.

## 2. Prototype
Path: `/home/user/research/drawn_visuals/prototype/`
- `schema.py` (199 lines): pydantic v2 models, every field described. `instructions()` generates the AI prompt: `INSTRUCTIONS_FOR_AI.txt` (5.2 KB). Elements: rect, polygon, polyline, arc, arrow, point, text, grid, water, counter. Common fields: id, color, fill, width, visible, layer. Dashed lines are a flag (`dash`) on polyline/arc/arrow. Actions: appear, fade_in, fade_out, draw_on (polyline/arc/arrow), grow (rect), move, fill (water), count (counter). Canvas is 160x90 units, y down. Palette names or `#rrggbb`. Caption (`label`) is drawn on every frame and cannot be empty.
- `diagram.py` (319 lines): `validate(spec, text_scale)` returns (diagram, errors, warnings); `render_frame` draws any size; `render_video` pipes to the app's existing `studio.render.pipe_frames`. Output was checked with ffprobe: h264, yuv420p, bt709/bt709/bt709, 1920x1080, 345 frames for 11.5 s. 9:16 is the 16:9 diagram letterboxed with text scaled x1.3.
- `specs/1..5_*.json` are the demos, `specs/bad_*.json` the rejection demos. `make_specs.py` only generates them (it computes arrow coordinates for the arch); the JSON is the real input. `test_prototype.py` prints `ok`.

### Validator output on `bad_example.json`
```
element 'w' is hidden and no step shows it: it will never appear   (warning)
elements[3]: duplicate id 'a' (also elements[0])
steps[0] (fade_in 'aa' at 1s): unknown element id 'aa'; known ids: ['a', 'b', 'r', 'w']
steps[1] (fill 'r' at 1s): action 'fill' does not work on type 'rect' (works on: water)
steps[2] (fade_in 'b' at 4.5s): ends at 5.5s, after the shot ends at 5s
element 'r' (rect): point (170, 80) is outside the 160x90 canvas
text 'a' overlaps text 'b' (boxes (68,43)-(92,47) and (69,44)-(99,48)) while both are on screen
```
`bad_schema.json` gives field-level errors (bad id, size below 2.5, unknown element type, `fill` without `to`). "Too many elements" (60) and "too many steps" (120) are implemented but not exercised by a test.

### Render times (1920x1080, 30 fps, ss=2, this sandbox, final code)
| diagram | length | render | per video-second |
|---|---|---|---|
| 1 arch | 11.5 s | 9.16 s | 0.80 s |
| 2 road layers | 9.5 s | 7.81 s | 0.82 s |
| 3 timeline | 9.0 s | 6.02 s | 0.67 s |
| 4 route | 9.5 s | 6.96 s | 0.73 s |
| 5 before/after | 8.0 s | 4.54 s | 0.57 s |
| 9:16 (1080x1920): arch / before-after / timeline | | 6.21 / 3.45 / 4.63 s | 0.54 / 0.43 / 0.51 s |
Other arch measurements (earlier code, before a small line-join fix): ss=1 0.37 s per video-second, ss=3 1.72 s, 1280x720 ss=2 0.37 s, 3840x2160 ss=2 3.51 s.

### Files to open
Videos: `out/1_roman_arch.mp4`, `out/2_roman_road_layers.mp4`, `out/3_timeline.mp4`, `out/4_route.mp4`, `out/5_before_after.mp4`, plus 9:16 versions `out/1_roman_arch_9x16.mp4`, `out/5_before_after_9x16.mp4`, `out/3_timeline_9x16.mp4`.
Stills: `out/contact_sheet.png` (one end-of-shot frame of each diagram; made with the code before the line-join fix, the fix only affects thick arcs), `out/*_t3.png` / `_t6.png` / `_t9.png`, and `out/svg_compare_skia_cairosvg_resvg.png` (SVG renderer comparison).
All are under `/home/user/research/drawn_visuals/`.

## 3. Honesty
YouTube inauthentic-content page, opened `support.google.com/youtube/answer/1311392`. The tool returned quotes in fragments; these are its exact words:
- "We are also renaming this policy from "repetitious content" to "inauthentic content.""
- "to better clarify this includes content that is repetitive or mass-produced."
- "Generic or repetitive content includes content that looks like it's made with a template,"
- Not allowed: "Image slideshows, templated storylines, or scrolling text with minimal or no narrative, commentary, or educational value"
- Not allowed: "AI-generated content made with generic or unoriginal templates giving the impression of mass production"
- Not allowed: "Channels that heavily rely on generic templates or emotionally manipulative themes"
- "Monetizing through the YouTube Partner Program requires that your channel be in compliance with all YouTube policies."
- Reviewer checklist: "Not be mass-produced, generic, repetitive, or manipulative."
The fetch said the section has more sentences than it listed, so this is not the whole page.

Applied to us: a diagram vocabulary that always produces the same look is "template-like" on its face. The risk is not that diagrams are banned but that many videos with the same animated schematic and little commentary read as a templated storyline. The disclosure page (opened `support.google.com/youtube/answer/14328491`) says creators "don't need to disclose non-realistic content that's made with AI", so plain schematics need no altered-content label, but that is a separate issue from the inauthentic-content policy.

Five mitigations:
1. Carry a caption on every frame that states what it is (built in: the `label` field cannot be empty; default "Schematic, not to scale - not a historical record"). Keep demo or placeholder values in the caption, as the demos do.
2. Never draw people, faces, realistic scenes, or fake "archive" textures; the prompt text tells the AI so, and the vocabulary has no such element. Schematic style (flat colours, labels) cannot be mistaken for a photo or drawing of the period.
3. Make each diagram explain one specific claim from that video's narration, with its own labels and numbers. Do not reuse a diagram across videos or let it stand in for commentary. This is the point of the "minimal or no narrative, commentary, or educational value" wording.
4. Vary composition per topic (layout, colour use, step order) and keep the ratio of diagram time to real archive imagery and narration low. Do not make the diagram the main content of the video. Vary the palette per series only by deliberate choice, not randomly.
5. Name sources for facts shown in a diagram (dates, layer names) in the description or on a closing card, and mark simplified geometry as "not to scale". The demo road layers match the order given in Wikipedia's Roman road article (statumen, rudus, nucleus, summa crusta; opened); I added "subgrade" myself. Wikipedia is not a primary source.

## 4. Not verified / not tested / known limits
Not verified or not tested:
- Colab installs of cairosvg, resvg-py, skia-python, graphviz and mermaid-cli (only the Manim recipe was read, not run there). Pillow, pydantic and the prototype need nothing new.
- Motion Canvas and Remotion: licence read, nothing installed or timed. Remotion's free tier covers companies "up to 3 people"; check the full terms before relying on it.
- resvg-py's own licence (the upstream resvg is Apache-2.0/MIT).
- Real LLM authoring quality: I did not run a model against `INSTRUCTIONS_FOR_AI.txt`, so failure modes listed are expectations. Do a trial with 20 requests before trusting it.
- Skia SVGDOM text: I only showed that it drew no text in my SVG; I did not look for the fontMgr setting that may fix it. skia-python also returned `None` from `SVGDOM.MakeFromStream` until I held a reference to the data in a variable (flaky otherwise); not investigated.
- Mermaid/Graphviz animated reveal: not built. Mermaid/Graphviz look not styled.
- Dates in demo 3 (312 BC, 144 BC, 52 AD) and layer names are demo content, not checked against a primary source; the caption says so.
- No test of ffmpeg Colab version, nor playback in YouTube.

Prototype limits:
- Fonts: Inter only (Regular/Bold, from the app). No other languages or scripts checked; text is one line, max 60 characters. Text boxes are estimated (width from the font, height as 1.2 x size), so descenders, rotated text, and wrapping are not handled.
- Collisions: only text-vs-text, text-vs-title and text-vs-caption are checked, and only while both are on screen (by step timing). Text over shapes or arrows is not checked (the arch's red arrows overlap the arch by design). No check that moved elements collide.
- Long labels: rejected, not shrunk. In 9:16 at text scale 1.3 the road-layer labels are rejected ("needs x 116.0..170.6"), so that diagram needs a separate portrait spec. The 9:16 render is the small 16:9 picture centred in a tall frame (large empty bands); no reflow.
- Drawing: Pillow has no true round-join polylines; I draw round caps at every vertex. Dashes are computed by hand and look dotted at thin widths. Gradients, curves other than circular arcs, rotation, clipping and images are not supported. `rect` has no corner radius. `draw_on` on a filled shape (rect/polygon) is not supported; use `grow` or `fade_in`.
- Move and fade are eased smoothstep only; there is no per-step easing choice, no loops, no parallel groups beyond identical start times.
- Speed: 0.4-0.8 s per video-second at 1080p, so a 10 s shot costs about 5-8 s of render; 4K is 3.5 s per video-second. Frame de-duplication helps only static holds. It is single-threaded.
- `states()` looks up every step per element per frame (O(elements x steps)); fine at the limits (60 x 120), not tuned.
