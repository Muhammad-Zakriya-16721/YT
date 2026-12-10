# Section: scene_plan
Which image shows when. Written by you, an AI, or the app's own suggestions.

RULES FOR THE AI
- Reply with ONE JSON object only, no commentary, no code-fence needed.
- Shape: {"section": "scene_plan", "name": "<short preset name>", "data": { ... }}
- Use only the fields listed below. Unknown fields are rejected. Omitted optional fields use the default.
- Respect every range and allowed value. Colours are #RRGGBB. Do not invent values you are unsure about; leave the field out.

FIELDS (path | type | limits | default | meaning)
- scenes | list of object | min items 1 | default (required) | In playback order.
- scenes[].paragraph | integer | min 1 | default (required) | 1-based paragraph this scene belongs to.
- scenes[].starts_at | string | - | default "" | Words in the narration where this scene starts. Matched against the word timings; empty = start of the paragraph (first scene) or evenly after the previous scene.
- scenes[].fit | boolean | - | default false | Show the whole picture over a dark blurred copy of itself instead of filling the frame. Useful for portraits and panoramas; in vertical videos landscape pictures are filled by default.
- scenes[].generated | object | - | default null | Instead of an image: a drawn schematic or text card. A scene has an asset OR generated, not both, and generated scenes take no crop or annotations.
- scenes[].generated.kind | one of "siphon" | "slope" | "text_card" | "diagram" | - | default (required) | diagram = a drawing you describe in JSON in 'spec' (any subject; see the diagram instructions); siphon / slope = ready-made diagrams (inverted siphon, channel falling gently); text_card = a title and small text on a dark card.
- scenes[].generated.spec | object | - | default null | diagram only: the diagram JSON (title, duration, elements, steps; 160x90 canvas). It is checked when you paste it and the errors tell you what to fix.
- scenes[].generated.title | string | max length 80 | default "" | Heading. text_card: the big text (required). Diagrams: replaces the default heading.
- scenes[].generated.text | string | max length 120 | default "" | text_card only: the small line under the title (a date, a place).
- scenes[].generated.card | object | - | default null | text_card only: the layered card (studio/cards.py). Drawn instead of title / text.
- scenes[].generated.card_media | object | - | default null | text_card only: {media id: file path} for the image layers of 'card' (filled in by the app).
- scenes[].crop | object | - | default null | Show only this part of the image (a detail). Fractions of the image, 0 to 1. Several scenes can use the same asset with different crops: that counts as a new visual.
- scenes[].crop.x | number | min 0, max 1 | default (required) | Left edge, fraction of image width.
- scenes[].crop.y | number | min 0, max 1 | default (required) | Top edge, fraction of image height.
- scenes[].crop.w | number | max 1 | default (required) | Width, fraction of image width. Keep w and h in the video's 16:9 shape or the app will crop to 16:9 around the centre.
- scenes[].crop.h | number | max 1 | default (required) | Height, fraction of image height.
- scenes[].annotations | list of object | - | default [] | Drawn cues on the image (box, arrow, spotlight, check...). A scene with annotations is never auto-split.
- scenes[].annotations[].kind | one of "box" | "ellipse" | "arrow" | "highlight" | "spotlight" | "check" | "cross" | "label" | "number" | - | default (required) | What to draw. box/ellipse/highlight/spotlight need x,y,w,h. arrow needs x,y (tail) and x2,y2 (head). check/cross/number/label need x,y (centre or anchor).
- scenes[].annotations[].x | number | min 0, max 1 | default (required) | Left edge (box/ellipse/highlight/spotlight), tail (arrow) or centre (check/cross/number/label), fraction of image width.
- scenes[].annotations[].y | number | min 0, max 1 | default (required) | Top edge, tail or centre, fraction of image height.
- scenes[].annotations[].w | number | max 1 | default null | Width, fraction of image width (box/ellipse/highlight/spotlight).
- scenes[].annotations[].h | number | max 1 | default null | Height, fraction of image height (box/ellipse/highlight/spotlight).
- scenes[].annotations[].x2 | number | min 0, max 1 | default null | Arrow head x.
- scenes[].annotations[].y2 | number | min 0, max 1 | default null | Arrow head y.
- scenes[].annotations[].text | string | max length 60 | default "" | Label text (kind 'label'): a few words, not a sentence.
- scenes[].annotations[].n | integer | min 1, max 99 | default 1 | Number shown (kind 'number').
- scenes[].annotations[].color | string | - | default "yellow" | One of yellow, orange, blue, green, red, pink, white (colour-blind safe set) or #RRGGBB.
- scenes[].annotations[].at | string | - | default "" | Words in the narration at which the cue appears (matched in the paragraph). Empty = use start_s.
- scenes[].annotations[].start_s | number | min 0, max 120 | default 0.0 | Seconds after the scene starts (used when 'at' is empty or not found).
- scenes[].annotations[].duration_s | number | min 1.5, max 30 | default 3.0 | How long it stays visible, including its fade-out. At least 1.5 s so it can be read (judgement, from the annotation research).
- scenes[].annotations[].anim | one of "draw" | "fade" | "pop" | - | default "draw" | Entry: 'draw' strokes it on (box, ellipse, arrow, check, cross, highlight wipe), 'fade' fades in, 'pop' scales up.
- scenes[].asset | object | - | default null | The image. Empty = a placeholder the app flags as 'needs image'.
- scenes[].asset.source | one of "cleveland" | "aic" | "wikimedia" | "wellcome" | "own" | - | default (required) | Where the image comes from. The url must be on that source's own image host. 'own' = a file you are entitled to use (you state its licence).
- scenes[].asset.id | string | min length 1 | default (required) | The source's own identifier for the item (object id / file title). Used to re-fetch and to log rights.
- scenes[].asset.url | string | - | default (required) | Direct image URL the app downloads.
- scenes[].asset.page_url | string | - | default null | Human page for the item (for the rights record).
- scenes[].asset.title | string | - | default "" | Item title.
- scenes[].asset.creator | string | - | default "" | Artist / author, if known.
- scenes[].asset.licence | one of "CC0" | "PD" | "CC-BY" | - | default (required) | Verified licence. Anything not in this list cannot be used. (Drawn diagrams and text cards are 'generated' scenes, not assets.)
- scenes[].asset.credit | string | - | default "" | Credit line. REQUIRED when licence is CC-BY.
- scenes[].motion | one of "push_pull" | "push" | "pull" | "pan" | "none" | - | default null | Overrides the channel default.
- scenes[].note | string | max length 300 | default "" | Why this image was chosen / what to look for. Shown in the UI, never rendered.
- scenes[].beat | integer | min 1 | default null | Set by the app when it compiles a visual_plan: the beat this scene came from. Leave empty when writing by hand.
- scenes[].media | object | - | default null | Instead of an archive image: the user's own picture, GIF or clip. A scene has an asset, generated OR media. Crop and annotations work on media pictures only (they are ignored, with a warning, on video and GIF).
- scenes[].media.id | string | - | default (required) | Media id from the registry (m1, m2, ...). The app issues it at upload; never invent one.
- scenes[].media.in_s | number | min 0, max 600 | default 0.0 | Start the clip this many seconds into the file (a trim from the front). Ignored for pictures.
- scenes[].media.mode | one of "hold" | "loop" | "slow" | - | default null | What to do when the clip is shorter than the shot: hold = freeze on the last frame (a clip only a little short, up to 20 %, is slowed instead), loop = play again, slow = slow down (to 0.5x at most). Empty = hold for video, loop for a GIF.
- scenes[].media.fit | one of "auto" | "fit" | "fill" | - | default "auto" | fill = cover the frame (crops the edges), fit = the whole picture over a dimmed blurred copy, auto = fit only when filling would throw away more than 38 % of the picture.
- scenes[].claim | one of "legend" | "disputed" | "speculation" | "documented" | - | default null | Set by the app from the visual_plan: how solid the claim behind this picture is. legend / disputed / speculation draw a small tag in the corner of the shot; documented and empty draw nothing.

DIAGRAMS: a scene may have generated {"kind": "diagram", "spec": <object>}. The object follows this reference:
You write a JSON diagram spec. Output ONLY one JSON object. Unknown keys are rejected.
Canvas: 160 x 90 units, origin top-left, y grows downward. Safe area: keep everything 3 units inside the edges; the top 9 units hold the title, the bottom 5 the caption.

TOP LEVEL
    title (default ''): Optional heading drawn in the top band (y 1-8). Max 60 characters.
    duration (required): Length of the shot in seconds. Every step must finish inside it.
    background (default 'paper'): Background colour (palette name or '#rrggbb').
    label (default 'Schematic, not to scale - not a historical record'): Honesty caption drawn small at the bottom of every frame. Cannot be empty. Keep the default unless a better wording applies.
    elements (required): Things to draw (max 60).
    steps (default []): Timeline (max 120); any order, sorted by start. Elements with visible=false that no step shows are never seen.

ELEMENTS (each has a 'type'; all share: id, color, fill, width, visible, layer)
    id (required): Unique name, lowercase letters/digits/underscore, starts with a letter, max 32 chars. Steps refer to it.
    color (default 'ink'): Line/text colour: one of ['brown', 'earth', 'gold', 'gray', 'green', 'ink', 'paper', 'red', 'sand', 'stone', 'water', 'white'] or '#rrggbb'.
    fill (default None): Fill colour (same choices as colour) for closed shapes; null = no fill.
    width (default 0.5): Line width in canvas units (0.5 is a thin line, 2 is thick).
    visible (default False): false (default): the element is hidden until a step shows it. true: shown from t=0.
    layer (default 0): Drawing order: higher layers are drawn on top. Same layer = list order.
  type 'rect':
    x (required): Left edge.
    y (required): Top edge.
    w (required): Width.
    h (required): Height.
  type 'polygon':
    points (required): Corner points, closed automatically.
  type 'polyline':
    points (required): Points joined by straight lines.
    dash (default False): true = dashed line.
  type 'arc':
    cx (required): Centre x.
    cy (required): Centre y.
    r (required): Radius.
    start (default 0): Start angle in degrees. 0 = right, 90 = down, 180 = left, 270 = up (y grows down).
    end (default 360): End angle in degrees, clockwise from start. A semicircle arch over a gap is start 180, end 360.
    dash (default False): true = dashed.
  type 'arrow':
    from (required): Tail [x, y].
    to (required): Head [x, y] (the arrow head is drawn here).
    dash (default False): true = dashed shaft.
  type 'point':
    x (required): Centre x.
    y (required): Centre y.
    r (default 1.5): Radius.
  type 'text':
    x (required): Anchor x.
    y (required): Anchor y (vertical centre of the text).
    text (required): A few words, not a sentence. Max 60 characters, one line.
    size (default 3.5): Text height in canvas units. 3.5 is body text (about 42 px on 1080p); never below 2.5.
    align (default 'center'): Which side of the text sits at x.
    bold (default False): Bold weight.
  type 'grid':
    x (required):
    y (required):
    w (required):
    h (required):
    step (default 10): Spacing between lines in canvas units (at most 40x40 lines).
  type 'water':
    x (required): Left edge of the tank/channel.
    y (required): Top edge.
    w (required):
    h (required):
    level (default 0.0): Initial fill height as a fraction of h (0 empty, 1 full). Water is drawn blue from the bottom up; the 'fill' step changes it.
  type 'counter':
    x (required):
    y (required):
    value (default 0): Initial number. The 'count' step moves it to a new number.
    prefix (default ''):
    suffix (default ''): Text before/after the number, e.g. suffix ' m'.
    decimals (default 0):
    size (default 8): Text height in canvas units.
    align (default 'center'):

STEPS (one object each)
    id (required): id of the element this step acts on.
    action (required): appear: shown instantly at start. fade_in/fade_out: opacity over duration. draw_on: line/polyline/arc/arrow is drawn progressively. grow: rect grows upward from its bottom edge. move: shift by dx,dy. fill: water level goes to 'to' (0-1). count: counter goes to 'to'.
    start (required): Seconds from the start of the shot.
    duration (default 0.6): Seconds the change takes (ignored by appear). Start+duration must be within the shot.
    to (default None): Target value: fill -> 0..1, count -> any number. Required for those two actions.
    dx (default 0): move: shift in x units.
    dy (default 0): move: shift in y units.

ACTION -> element types: appear: any; fade_in: any; fade_out: any; draw_on: polyline, arc, arrow; grow: rect; move: any; fill: water; count: counter

RULES the validator enforces: ids unique and referenced steps exist; all points inside the canvas (also after 'move'); no two texts that are on screen at the same time may overlap; max 60 elements and 120 steps; every step ends before 'duration'; text <= 60 characters and never smaller than 2.5 units.
STYLE: one idea per diagram, 3-12 elements, one new thing every 0.7-1.5 s, leave the last 1.5 s still so the viewer can read. Do not draw people, faces or realistic scenes; this is a schematic.
