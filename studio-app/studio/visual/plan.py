"""visual_plan: what an AI (or you) decides per beat. Small on purpose: the app turns it into a scene_plan (visual/compile.py).
Does not import studio.spec at load time (spec registers this section), so the base class is repeated here."""
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_BAD = re.compile(r"https?:|www\.|@|[<>]", re.I)


def screen_text(s):
    """Text that will be drawn on screen or sent to a search: one line, no links, no handles, no markup."""
    if any(ord(c) < 32 or ord(c) == 127 for c in s):
        raise ValueError("must be one line without control characters")
    if _BAD.search(s):
        raise ValueError("must not contain links, @handles or < >")
    return s


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from _strings(k)
            yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class NameBar(Base):
    """A lower third on a beat: the name / place / date bar that slides in at the lower left of its first scene (spec.LowerThird does the timing and colour)."""
    title: str = Field(..., min_length=1, max_length=48, description="The big line: a name, a place or a date. A few words.")
    subtitle: str = Field("", max_length=70, description="Optional small line under it (a role, a year, a region).")
    _s = field_validator("title", "subtitle")(screen_text)


class Card(Base):
    title: str = Field(..., min_length=1, max_length=60, description="Big text on the card.")
    text: str = Field("", max_length=120, description="Small line under the title (a date, a place).")
    doc: Optional[dict] = Field(None, description="The layered card (studio/cards.py format 1). title / text then only mirror its first two text layers.")
    _s = field_validator("title", "text")(screen_text)

    @model_validator(mode="after")
    def _doc_ok(self):
        if self.doc is not None:
            from .. import cards
            clean, errs, _ = cards.validate(self.doc)
            if clean is None:
                raise ValueError("card: " + "; ".join(f"{e['path']}: {e['msg']}" for e in errs[:4]))
            self.__dict__["doc"] = clean
        return self


class Rec(Base):
    beat: int = Field(..., ge=1, description="Beat number from the beats list.")
    sha: str = Field(..., pattern=r"^[0-9a-f]{8}$", description="The beat's sha, copied exactly. If the script text changed, the sha no longer matches and the record is rejected as stale.")
    show: Literal["picture", "diagram", "card", "media"] = Field(..., description="picture = a real image picked from the search results; diagram = a drawn schematic in 'diagram'; card = a title card in 'card'; media = the user's own uploaded picture, GIF or clip (media_id).")
    queries: list[str] = Field(default_factory=list, max_length=3, description="picture only, 1-3 search phrases naming CONCRETE things (a place, an object, a person), each 80 characters at most.")
    picks: list[str] = Field(default_factory=list, max_length=4, description="picture only, filled in after the search: ids like '12.3' = image 3 on the sheet for beat 12. Up to 4; several picks give several scenes spread over the beat.")
    diagram: Optional[dict] = Field(None, description="show 'diagram' only: the diagram JSON (see the diagram instructions).")
    diagram_doc: Optional[dict] = Field(None, description="show 'diagram' only: the nodes/links document the Diagram editor made; 'diagram' is compiled from it (studio/diagram_doc.py). Edit it in the Diagram editor.")
    card: Optional[Card] = Field(None, description="show 'card' only.")
    note: str = Field("", max_length=300, description="Why this visual / what to look for. Shown in the UI, never rendered.")
    media_id: Optional[str] = Field(None, pattern=r"^m\d+$", description="show 'media' only: the id the app gave the uploaded file (m1, m2, ...). The app, not the AI, makes these.")
    media_in_s: float = Field(0.0, ge=0, le=600, description="show 'media' only: start the clip this many seconds in.")
    media_mode: Optional[Literal["hold", "loop", "slow"]] = Field(None, description="show 'media' only: what to do when the clip is shorter than the beat (empty = hold for video, loop for a GIF).")
    media_fit: Literal["auto", "fit", "fill"] = Field("auto", description="show 'media' only: fill the frame, or fit the whole picture over blurred bars (auto decides).")
    claim: Optional[Literal["legend", "disputed", "speculation", "documented"]] = Field(None, description="How solid the claim behind this visual is. legend / disputed / speculation put a small tag on screen; documented or empty does not. The narration must say aloud when it is a legend or disputed.")
    lower_third: Optional[NameBar] = Field(None, description="Optional name / place / date bar at the lower left when this beat starts (any kind of visual). Use it when a person or place is first named.")

    @field_validator("queries")
    @classmethod
    def _queries(cls, v):
        for q in v:
            if not q.strip() or len(q) > 80:
                raise ValueError("each query must be 1-80 characters")
            screen_text(q)
        return v

    @field_validator("picks")
    @classmethod
    def _picks(cls, v):
        for p in v:
            if not re.fullmatch(r"\d+\.\d+", p):
                raise ValueError(f"pick '{p}' must look like 12.3 (beat.image)")
        return v

    @model_validator(mode="after")
    def _match(self):
        if self.show == "media":
            if not self.media_id:
                raise ValueError("show 'media' needs media_id")
            if self.queries or self.picks or self.diagram is not None or self.card is not None:
                raise ValueError("show 'media' takes no queries, picks, diagram or card")
            return self
        if self.media_id is not None:
            raise ValueError(f"show '{self.show}' takes no media_id")
        if self.show == "picture":
            if not self.queries:
                raise ValueError("show 'picture' needs at least one query")
            if self.diagram is not None or self.card is not None:
                raise ValueError("show 'picture' takes no diagram or card")
        else:
            if self.queries or self.picks:
                raise ValueError(f"show '{self.show}' takes no queries or picks")
            if (self.diagram is None) == (self.show == "diagram") or (self.card is None) == (self.show == "card"):
                raise ValueError(f"show '{self.show}' needs '{self.show}' and nothing else of diagram/card")
        if self.diagram_doc is not None and self.show != "diagram":
            raise ValueError(f"show '{self.show}' takes no diagram_doc")
        if self.diagram is not None:
            from .. import diagram
            _, errs, _ = diagram.validate(self.diagram)
            if errs:
                raise ValueError("diagram: " + "; ".join(errs[:6]) + (f" (+{len(errs) - 6} more)" if len(errs) > 6 else ""))
            for s in _strings(self.diagram):
                screen_text(s)
        return self


class VisualPlan(Base):
    """One record per beat: which kind of visual, and for pictures the search phrases and the chosen results. The app compiles it into the scene plan."""
    beats: list[Rec] = Field(default_factory=list, max_length=2000, description="One record per beat, any order.")

    @model_validator(mode="after")
    def _unique(self):
        ids = [r.beat for r in self.beats]
        if len(ids) != len(set(ids)):
            raise ValueError("a beat appears twice")
        return self
