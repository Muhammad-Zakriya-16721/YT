"""JSON diagram spec (pydantic v2). Pure data: no field is ever evaluated, imported or executed.
Coordinates are 'units' on a 160 x 90 canvas (16:9). x grows right, y grows DOWN; (0,0) is top-left.
instructions() builds the text to paste into an AI chat from these very models, so it cannot drift from what is enforced."""
import re
from typing import Annotated, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

CW, CH = 160.0, 90.0
MAX_ELEMENTS, MAX_STEPS, MAX_SECONDS = 60, 120, 30.0
PALETTE = {"ink": "#28241e", "paper": "#f4efe4", "stone": "#9a9486", "earth": "#b9a07a", "brown": "#6b5a3a", "water": "#2e86c8",
           "red": "#c0392b", "green": "#4a7c3a", "gold": "#d4a017", "gray": "#6b6b6b", "white": "#ffffff", "sand": "#d8c9a3"}
ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
Num = float
Pt = Annotated[list[float], Field(min_length=2, max_length=2, description="[x, y] in canvas units (0-160, 0-90).")]


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _El(_Base):
    id: str = Field(..., description="Unique name, lowercase letters/digits/underscore, starts with a letter, max 32 chars. Steps refer to it.")
    color: str = Field("ink", description=f"Line/text colour: one of {sorted(PALETTE)} or '#rrggbb'.")
    fill: Optional[str] = Field(None, description="Fill colour (same choices as colour) for closed shapes; null = no fill.")
    width: float = Field(0.5, gt=0, le=10, description="Line width in canvas units (0.5 is a thin line, 2 is thick).")
    visible: bool = Field(False, description="false (default): the element is hidden until a step shows it. true: shown from t=0.")
    layer: int = Field(0, ge=0, le=9, description="Drawing order: higher layers are drawn on top. Same layer = list order.")

    @field_validator("id")
    @classmethod
    def _id(cls, v):
        if not ID_RE.match(v):
            raise ValueError(f"id '{v}' must match ^[a-z][a-z0-9_]{{0,31}}$ (lowercase, digits, underscore)")
        return v

    @field_validator("color", "fill")
    @classmethod
    def _col(cls, v):
        if v is not None and v not in PALETTE and not re.fullmatch(r"#[0-9a-fA-F]{6}", v):
            raise ValueError(f"colour '{v}' is neither a palette name {sorted(PALETTE)} nor '#rrggbb'")
        return v


class Rect(_El):
    type: Literal["rect"]
    x: float = Field(..., description="Left edge."); y: float = Field(..., description="Top edge.")
    w: float = Field(..., gt=0, description="Width."); h: float = Field(..., gt=0, description="Height.")


class Polygon(_El):
    type: Literal["polygon"]
    points: list[Pt] = Field(..., min_length=3, max_length=40, description="Corner points, closed automatically.")


class Polyline(_El):
    type: Literal["polyline"]
    points: list[Pt] = Field(..., min_length=2, max_length=60, description="Points joined by straight lines.")
    dash: bool = Field(False, description="true = dashed line.")


class Arc(_El):
    type: Literal["arc"]
    cx: float = Field(..., description="Centre x."); cy: float = Field(..., description="Centre y.")
    r: float = Field(..., gt=0, description="Radius.")
    start: float = Field(0, description="Start angle in degrees. 0 = right, 90 = down, 180 = left, 270 = up (y grows down).")
    end: float = Field(360, description="End angle in degrees, clockwise from start. A semicircle arch over a gap is start 180, end 360.")
    dash: bool = Field(False, description="true = dashed.")


class Arrow(_El):
    type: Literal["arrow"]
    from_: Pt = Field(..., alias="from", description="Tail [x, y].")
    to: Pt = Field(..., description="Head [x, y] (the arrow head is drawn here).")
    dash: bool = Field(False, description="true = dashed shaft.")
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Point(_El):
    type: Literal["point"]
    x: float = Field(..., description="Centre x."); y: float = Field(..., description="Centre y.")
    r: float = Field(1.5, gt=0, le=20, description="Radius.")


class Text(_El):
    type: Literal["text"]
    x: float = Field(..., description="Anchor x."); y: float = Field(..., description="Anchor y (vertical centre of the text).")
    text: str = Field(..., min_length=1, max_length=60, description="A few words, not a sentence. Max 60 characters, one line.")
    size: float = Field(3.5, ge=2.5, le=12, description="Text height in canvas units. 3.5 is body text (about 42 px on 1080p); never below 2.5.")
    align: Literal["left", "center", "right"] = Field("center", description="Which side of the text sits at x.")
    bold: bool = Field(False, description="Bold weight.")


class Grid(_El):
    type: Literal["grid"]
    x: float; y: float
    w: float = Field(..., gt=0); h: float = Field(..., gt=0)
    step: float = Field(10, gt=0.5, description="Spacing between lines in canvas units (at most 40x40 lines).")


class Water(_El):
    type: Literal["water"]
    x: float = Field(..., description="Left edge of the tank/channel."); y: float = Field(..., description="Top edge.")
    w: float = Field(..., gt=0); h: float = Field(..., gt=0)
    level: float = Field(0.0, ge=0, le=1, description="Initial fill height as a fraction of h (0 empty, 1 full). Water is drawn blue from the bottom up; the 'fill' step changes it.")


class Counter(_El):
    type: Literal["counter"]
    x: float; y: float
    value: float = Field(0, description="Initial number. The 'count' step moves it to a new number.")
    prefix: str = Field("", max_length=20); suffix: str = Field("", max_length=20, description="Text before/after the number, e.g. suffix ' m'.")
    decimals: int = Field(0, ge=0, le=3)
    size: float = Field(8, ge=2.5, le=20, description="Text height in canvas units.")
    align: Literal["left", "center", "right"] = "center"


Element = Annotated[Union[Rect, Polygon, Polyline, Arc, Arrow, Point, Text, Grid, Water, Counter], Field(discriminator="type")]

ACTIONS = {  # which element types each action works on
    "appear": "any", "fade_in": "any", "fade_out": "any",
    "draw_on": ("polyline", "arc", "arrow"), "grow": ("rect",), "move": "any", "fill": ("water",), "count": ("counter",)}


class Step(_Base):
    id: str = Field(..., description="id of the element this step acts on.")
    action: Literal["appear", "fade_in", "fade_out", "draw_on", "grow", "move", "fill", "count"] = Field(
        ..., description="appear: shown instantly at start. fade_in/fade_out: opacity over duration. draw_on: line/polyline/arc/arrow is drawn progressively. "
        "grow: rect grows upward from its bottom edge. move: shift by dx,dy. fill: water level goes to 'to' (0-1). count: counter goes to 'to'.")
    start: float = Field(..., ge=0, description="Seconds from the start of the shot.")
    duration: float = Field(0.6, ge=0, le=MAX_SECONDS, description="Seconds the change takes (ignored by appear). Start+duration must be within the shot.")
    to: Optional[float] = Field(None, description="Target value: fill -> 0..1, count -> any number. Required for those two actions.")
    dx: float = Field(0, description="move: shift in x units."); dy: float = Field(0, description="move: shift in y units.")

    @model_validator(mode="after")
    def _need(self):
        if self.action in ("fill", "count") and self.to is None:
            raise ValueError(f"action '{self.action}' needs 'to'")
        if self.action == "fill" and not 0 <= self.to <= 1:
            raise ValueError("fill 'to' must be between 0 and 1")
        if self.action == "move" and self.dx == 0 and self.dy == 0:
            raise ValueError("move needs dx and/or dy")
        return self


class Diagram(_Base):
    title: str = Field("", max_length=60, description="Optional heading drawn in the top band (y 1-8). Max 60 characters.")
    duration: float = Field(..., gt=0, le=MAX_SECONDS, description="Length of the shot in seconds. Every step must finish inside it.")
    background: str = Field("paper", description="Background colour (palette name or '#rrggbb').")
    label: str = Field("Schematic, not to scale - not a historical record", min_length=1, max_length=60,
                       description="Honesty caption drawn small at the bottom of every frame. Cannot be empty. Keep the default unless a better wording applies.")
    elements: list[Element] = Field(..., min_length=1, description=f"Things to draw (max {MAX_ELEMENTS}).")
    steps: list[Step] = Field(default_factory=list, description=f"Timeline (max {MAX_STEPS}); any order, sorted by start. Elements with visible=false that no step shows are never seen.")

    @field_validator("background")
    @classmethod
    def _bg(cls, v):
        if v not in PALETTE and not re.fullmatch(r"#[0-9a-fA-F]{6}", v):
            raise ValueError("background must be a palette name or '#rrggbb'")
        return v


def parse(spec) -> tuple[Optional[Diagram], list[str]]:
    """Return (Diagram, []) or (None, [readable errors])."""
    try:
        return Diagram.model_validate(spec), []
    except ValidationError as e:
        out = []
        for er in e.errors():
            loc = ".".join(str(p) for p in er["loc"] if p not in ("function-after[_need(), Step]",))
            # discriminated-union paths look like elements.3.rect.x; keep them, they point at the right element
            out.append(f"{loc}: {er['msg']}")
        return None, out


def instructions() -> str:
    """Plain text for an AI, generated from the live models."""
    def fields(m):
        lines = []
        for n, f in m.model_fields.items():
            if n in ("type",) and f.annotation is not None and getattr(f.annotation, "__args__", None):
                continue
            nm = f.alias or n
            req = "required" if f.is_required() else "default []" if f.default_factory else f"default {f.default!r}"
            lines.append(f"    {nm} ({req}): {f.description or ''}".rstrip())
        return "\n".join(lines)
    out = ["You write a JSON diagram spec. Output ONLY one JSON object. Unknown keys are rejected.",
           f"Canvas: {CW:g} x {CH:g} units, origin top-left, y grows downward. Safe area: keep everything 3 units inside the edges; the top 9 units hold the title, the bottom 5 the caption.",
           "", "TOP LEVEL", fields(Diagram), "", "ELEMENTS (each has a 'type'; all share: id, color, fill, width, visible, layer)", fields(_El)]
    for m in (Rect, Polygon, Polyline, Arc, Arrow, Point, Text, Grid, Water, Counter):
        t = m.model_fields["type"].annotation.__args__[0]
        own = {k: v for k, v in m.model_fields.items() if k not in _El.model_fields}
        out += [f"  type '{t}':"] + [f"    {(f.alias or n)} ({'required' if f.is_required() else 'default ' + repr(f.default)}): {f.description or ''}".rstrip() for n, f in own.items() if n != "type"]
    out += ["", "STEPS (one object each)", fields(Step), "",
            "ACTION -> element types: " + "; ".join(f"{a}: {'any' if t == 'any' else ', '.join(t)}" for a, t in ACTIONS.items()),
            "", "RULES the validator enforces: ids unique and referenced steps exist; all points inside the canvas (also after 'move'); no two texts that are on screen at the same time may overlap; "
            f"max {MAX_ELEMENTS} elements and {MAX_STEPS} steps; every step ends before 'duration'; text <= 60 characters and never smaller than 2.5 units.",
            "STYLE: one idea per diagram, 3-12 elements, one new thing every 0.7-1.5 s, leave the last 1.5 s still so the viewer can read. Do not draw people, faces or realistic scenes; this is a schematic."]
    return "\n".join(out)
