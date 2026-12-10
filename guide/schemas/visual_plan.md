# Section: visual_plan
One record per beat: which kind of visual, and for pictures the search phrases and the chosen results. The app compiles it into the scene plan.

RULES FOR THE AI
- Reply with ONE JSON object only, no commentary, no code-fence needed.
- Shape: {"section": "visual_plan", "name": "<short preset name>", "data": { ... }}
- Use only the fields listed below. Unknown fields are rejected. Omitted optional fields use the default.
- Respect every range and allowed value. Colours are #RRGGBB. Do not invent values you are unsure about; leave the field out.

FIELDS (path | type | limits | default | meaning)
- beats | list of object | - | default [] | One record per beat, any order.
- beats[].beat | integer | min 1 | default (required) | Beat number from the beats list.
- beats[].sha | string | - | default (required) | The beat's sha, copied exactly. If the script text changed, the sha no longer matches and the record is rejected as stale.
- beats[].show | one of "picture" | "diagram" | "card" | "media" | - | default (required) | picture = a real image picked from the search results; diagram = a drawn schematic in 'diagram'; card = a title card in 'card'; media = the user's own uploaded picture, GIF or clip (media_id).
- beats[].queries | list of string | - | default [] | picture only, 1-3 search phrases naming CONCRETE things (a place, an object, a person), each 80 characters at most.
- beats[].picks | list of string | - | default [] | picture only, filled in after the search: ids like '12.3' = image 3 on the sheet for beat 12. Up to 4; several picks give several scenes spread over the beat.
- beats[].diagram | object | - | default null | show 'diagram' only: the diagram JSON (see the diagram instructions).
- beats[].diagram_doc | object | - | default null | show 'diagram' only: the nodes/links document the Diagram editor made; 'diagram' is compiled from it (studio/diagram_doc.py). Edit it in the Diagram editor.
- beats[].card | object | - | default null | show 'card' only.
- beats[].card.title | string | min length 1, max length 60 | default (required) | Big text on the card.
- beats[].card.text | string | max length 120 | default "" | Small line under the title (a date, a place).
- beats[].card.doc | object | - | default null | The layered card (studio/cards.py format 1). title / text then only mirror its first two text layers.
- beats[].note | string | max length 300 | default "" | Why this visual / what to look for. Shown in the UI, never rendered.
- beats[].media_id | string | - | default null | show 'media' only: the id the app gave the uploaded file (m1, m2, ...). The app, not the AI, makes these.
- beats[].media_in_s | number | min 0, max 600 | default 0.0 | show 'media' only: start the clip this many seconds in.
- beats[].media_mode | one of "hold" | "loop" | "slow" | - | default null | show 'media' only: what to do when the clip is shorter than the beat (empty = hold for video, loop for a GIF).
- beats[].media_fit | one of "auto" | "fit" | "fill" | - | default "auto" | show 'media' only: fill the frame, or fit the whole picture over blurred bars (auto decides).
- beats[].claim | one of "legend" | "disputed" | "speculation" | "documented" | - | default null | How solid the claim behind this visual is. legend / disputed / speculation put a small tag on screen; documented or empty does not. The narration must say aloud when it is a legend or disputed.

EXAMPLE (all defaults)
{
  "section": "visual_plan",
  "name": "example",
  "data": {
    "beats": []
  }
}

WORKFLOW: round 1 = one record per beat (copy beat and sha from the BEATS table), show 'picture' with 1-3 queries naming concrete things, or 'diagram' / 'card'. The app searches and shows numbered results per beat. Round 2 = add picks ('12.3' = result 3 of beat 12). The app compiles the plan into the scene plan; any stale, missing or out-of-range record blocks it.
DIAGRAMS: a record with show 'diagram' has a 'diagram' object. It follows this reference:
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
