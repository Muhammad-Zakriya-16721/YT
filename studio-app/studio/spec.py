"""JSON sections: one validated, documented schema per part of the app.

Anything a person can set in the UI can also be pasted as JSON (by hand or written by an AI).
Envelope:  {"section": "subtitle_style", "name": "bold-yellow", "data": {...}}
Several at once: a JSON list of envelopes. Unknown fields are rejected, so a typo is an error, never silently ignored.
docs(section) is generated from the same models, so the text you hand an AI can never drift from what is enforced.
"""
import json
import os
import re
from urllib.parse import urlparse
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
SAFE_LICENCES = ("CC0", "PD", "CC-BY", "GENERATED")   # GENERATED = made in-app (maps, diagrams); BY needs a credit line


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


def _hex(v):
    if not HEX.match(v):
        raise ValueError("must look like #RRGGBB, e.g. #FFFFFF")
    return v.upper()


# ---------------------------------------------------------------- subtitle_style
class SubtitleBox(Base):
    enabled: bool = Field(False, description="Draw a filled box behind the text (instead of an outline only).")
    color: str = Field("#000000", description="Box colour, #RRGGBB.")
    opacity: float = Field(0.55, ge=0, le=1, description="0 = invisible, 1 = solid.")
    padding: int = Field(10, ge=0, le=60, description="Space between text and box edge, in pixels at 1080p.")
    _c = field_validator("color")(_hex)


class SubtitleStyle(Base):
    """How burned-in captions look and how they are cut into cues."""
    font: str = Field("Inter", pattern=r"^[A-Za-z0-9 ._-]{1,60}$", description="Font family name (letters, digits, space, dot, dash). Must be installed on the render machine; the app lists what is available and falls back to DejaVu Sans.")
    size: int = Field(64, ge=24, le=140, description="Font size in pixels at 1080p (scaled for other resolutions).")
    bold: bool = Field(True, description="Bold text.")
    italic: bool = Field(False, description="Italic text.")
    uppercase: bool = Field(False, description="Show text in capitals. Subtitle files (SRT/VTT) are never affected.")
    text_color: str = Field("#FFFFFF", description="Colour of words not currently spoken, #RRGGBB.")
    highlight_mode: Literal["word", "karaoke", "none"] = Field("word", description="'word' = each word changes to highlight_color the moment it is said and stays that colour until the line ends. 'karaoke' = the same, but the colour fills each word from left to right while it is said. 'none' = static text.")
    highlight_color: str = Field("#F2C14E", description="Colour of the word being spoken, #RRGGBB. Ignored when highlight_mode is 'none'.")
    outline_color: str = Field("#000000", description="Outline colour, #RRGGBB.")
    outline_width: float = Field(3.0, ge=0, le=10, description="Outline thickness in pixels at 1080p. 0 = none.")
    shadow: float = Field(1.0, ge=0, le=8, description="Drop shadow distance in pixels. 0 = none.")
    box: SubtitleBox = Field(default_factory=SubtitleBox, description="Optional background box.")
    position: Literal["bottom", "middle", "top"] = Field("bottom", description="Vertical anchor of the caption block.")
    margin_v: int = Field(70, ge=0, le=500, description="Distance from the top/bottom edge in pixels at 1080p. Ignored for 'middle'.")
    margin_h: int = Field(120, ge=0, le=500, description="Left/right safe margin in pixels at 1080p.")
    fade_ms: int = Field(80, ge=0, le=600, description="Fade in/out time per cue in milliseconds. 0 = hard cut.")
    max_chars: int = Field(42, ge=16, le=70, description="Maximum characters per line. 42 is the Netflix English guideline.")
    max_lines: int = Field(2, ge=1, le=3, description="Maximum lines per cue.")
    max_cps: float = Field(20.0, ge=8, le=30, description="Reading-speed ceiling in characters per second; cues are lengthened into silence to respect it.")
    min_dur: float = Field(0.8, ge=0.3, le=3, description="Minimum cue length in seconds.")
    max_dur: float = Field(7.0, ge=2, le=12, description="Maximum cue length in seconds.")
    break_gap: float = Field(0.5, ge=0.1, le=2, description="A pause this long (seconds) always starts a new cue.")
    shift: float = Field(0.0, ge=0, le=0.3, description="Show captions this many seconds late (0 to 0.3). 0 is fine for most voices.")
    _c1, _c2, _c3 = (field_validator("text_color")(_hex), field_validator("highlight_color")(_hex),
                     field_validator("outline_color")(_hex))


# ---------------------------------------------------------------- channel_look
class ChannelLook(Base):
    """Per-channel defaults every new video starts from."""
    name: str = Field("Archival documentary", description="Display name of this look.")
    sources: list[Literal["cleveland", "aic", "wikimedia", "wellcome", "own"]] = Field(
        ["cleveland", "aic", "wellcome", "wikimedia"], description="Where the image finder may search. 'own' = files you add yourself.")
    licences: list[Literal["CC0", "PD", "CC-BY"]] = Field(
        ["CC0", "PD", "CC-BY"], description="Licences allowed in this channel's videos. Unknown or missing licence is always blocked; CC-BY needs a credit line. Share-alike (CC BY-SA) is not supported: it would force the same licence on your video.")
    shot_target_s: float = Field(4.0, ge=1.5, le=15, description="Aim for a new visual about this often (seconds). Longer scenes are split into shots automatically. 4 = roughly 2-3 visuals per 10 s. This is a taste setting, not a researched value.")
    shot_max_s: float = Field(8.0, ge=2, le=20, description="No single shot stays longer than this; longer scenes are auto-split into re-framed shots of the same image.")
    shot_warn_s: float = Field(12.0, ge=4, le=40, description="Warn when any shot stays longer than this (can only happen when auto-split is off).")
    auto_split: bool = Field(True, description="Split scenes longer than shot_max_s into several shots with different crops of the same image. The generic crops are a fallback; explicit crops in the scene plan are better.")
    motion: Literal["push_pull", "push", "pull", "pan", "none"] = Field("push_pull", description="Default slow movement on stills. 'push_pull' alternates so neighbours never move the same way.")
    subtitle_preset: str = Field("default", description="Name of a saved subtitle_style preset.")
    music: Literal["none"] = Field("none", description="Background music. Narration only in this version (music brings Content ID and licence risk; add it later with a mandatory licence field).")


# ---------------------------------------------------------------- script
class Script(Base):
    """The narration text. Pause markers are written in the text itself, e.g. [pause 1.5]."""
    title: str = Field(..., min_length=1, max_length=120, description="Video title.")
    sources: list[str] = Field(default_factory=list, max_length=60, description="Where the facts come from (URLs or short citations). Added to the video description as 'Sources'. Strongly recommended: wrong dates and names are the main brand risk.")
    paragraphs: list[str] = Field(..., min_length=1, description="One string per paragraph. Written exactly as it should be spoken. Optional [pause N] (seconds, 0 to 60) markers.")

    @field_validator("paragraphs")
    @classmethod
    def _nonempty(cls, v):
        for i, p in enumerate(v, 1):
            if not p.strip():
                raise ValueError(f"paragraph {i} is empty")
        return v


# ---------------------------------------------------------------- scene_plan
SOURCE_HOSTS = {                                                       # a declared source must serve its image from its own host (a self-declared licence on a random URL is how a non-free picture would slip in)
    "cleveland": ("openaccess-cdn.clevelandart.org",),
    "aic": ("www.artic.edu",),
    "wellcome": ("iiif.wellcomecollection.org",),
    "wikimedia": ("upload.wikimedia.org", "thumb.wikimedia.org"),      # thumb.* serves the 1600 px renditions the Commons API returns for iiurlwidth
}


class Asset(Base):
    source: Literal["cleveland", "aic", "wikimedia", "wellcome", "own"] = Field(..., description="Where the image comes from. The url must be on that source's own image host. 'own' = a file you are entitled to use (you state its licence).")
    id: str = Field(..., min_length=1, description="The source's own identifier for the item (object id / file title). Used to re-fetch and to log rights.")
    url: str = Field(..., pattern=r"^https?://", description="Direct image URL the app downloads.")
    page_url: Optional[str] = Field(None, description="Human page for the item (for the rights record).")
    title: str = Field("", description="Item title.")
    creator: str = Field("", description="Artist / author, if known.")
    licence: Literal["CC0", "PD", "CC-BY"] = Field(..., description="Verified licence. Anything not in this list cannot be used. (Drawn diagrams and text cards are 'generated' scenes, not assets.)")
    credit: str = Field("", description="Credit line. REQUIRED when licence is CC-BY.")

    @model_validator(mode="after")
    def _need_credit(self):
        if self.licence == "CC-BY" and not self.credit.strip():
            raise ValueError("credit line is required for CC-BY")
        if "\n" in self.credit or "\r" in self.credit:
            raise ValueError("credit must be one line")
        host = (urlparse(self.url).hostname or "").lower()
        allowed = SOURCE_HOSTS.get(self.source)
        if allowed and host not in allowed:
            raise ValueError(f"url host '{host}' does not belong to source '{self.source}' (expected {', '.join(allowed)})")
        return self


class Crop(Base):
    x: float = Field(..., ge=0, le=1, description="Left edge, fraction of image width.")
    y: float = Field(..., ge=0, le=1, description="Top edge, fraction of image height.")
    w: float = Field(..., gt=0, le=1, description="Width, fraction of image width. Keep w and h in the video's 16:9 shape or the app will crop to 16:9 around the centre.")
    h: float = Field(..., gt=0, le=1, description="Height, fraction of image height.")

    @model_validator(mode="after")
    def _inside(self):
        if self.x + self.w > 1.0001 or self.y + self.h > 1.0001:
            raise ValueError("crop must stay inside the image (x+w and y+h at most 1)")
        return self


MAX_PASTE = 2_000_000
PALETTE = {"yellow": "#F0E442", "orange": "#E69F00", "blue": "#56B4E9", "green": "#009E73", "red": "#D55E00", "pink": "#CC79A7", "white": "#FFFFFF"}   # Okabe-Ito set (colour-blind safe) + white


class Annotation(Base):
    """A drawn cue on the image that follows the camera zoom/pan: box, circle, arrow, highlight, spotlight, check, cross, label, number.
    Coordinates are fractions of the WHOLE image (0..1), so they stay on the right spot however the shot is cropped or moves."""
    kind: Literal["box", "ellipse", "arrow", "highlight", "spotlight", "check", "cross", "label", "number"] = Field(..., description="What to draw. box/ellipse/highlight/spotlight need x,y,w,h. arrow needs x,y (tail) and x2,y2 (head). check/cross/number/label need x,y (centre or anchor).")
    x: float = Field(..., ge=0, le=1, description="Left edge (box/ellipse/highlight/spotlight), tail (arrow) or centre (check/cross/number/label), fraction of image width.")
    y: float = Field(..., ge=0, le=1, description="Top edge, tail or centre, fraction of image height.")
    w: Optional[float] = Field(None, gt=0, le=1, description="Width, fraction of image width (box/ellipse/highlight/spotlight).")
    h: Optional[float] = Field(None, gt=0, le=1, description="Height, fraction of image height (box/ellipse/highlight/spotlight).")
    x2: Optional[float] = Field(None, ge=0, le=1, description="Arrow head x.")
    y2: Optional[float] = Field(None, ge=0, le=1, description="Arrow head y.")
    text: str = Field("", max_length=60, description="Label text (kind 'label'): a few words, not a sentence.")
    n: int = Field(1, ge=1, le=99, description="Number shown (kind 'number').")
    color: str = Field("yellow", description="One of yellow, orange, blue, green, red, pink, white (colour-blind safe set) or #RRGGBB.")
    at: str = Field("", description="Words in the narration at which the cue appears (matched in the paragraph). Empty = use start_s.")
    start_s: float = Field(0.0, ge=0, le=120, description="Seconds after the scene starts (used when 'at' is empty or not found).")
    duration_s: float = Field(3.0, ge=1.5, le=30, description="How long it stays visible, including its fade-out. At least 1.5 s so it can be read (judgement, from the annotation research).")
    anim: Literal["draw", "fade", "pop"] = Field("draw", description="Entry: 'draw' strokes it on (box, ellipse, arrow, check, cross, highlight wipe), 'fade' fades in, 'pop' scales up.")

    @model_validator(mode="after")
    def _shape(self):
        need = {"box": ("w", "h"), "ellipse": ("w", "h"), "highlight": ("w", "h"), "spotlight": ("w", "h"), "arrow": ("x2", "y2"), "label": (), "check": (), "cross": (), "number": ()}[self.kind]
        for f in need:
            if getattr(self, f) is None:
                raise ValueError(f"kind '{self.kind}' needs {' and '.join(need)}")
        if self.kind == "label" and not self.text.strip():
            raise ValueError("kind 'label' needs text")
        if self.w is not None and self.x + self.w > 1.0001 or self.h is not None and self.y + self.h > 1.0001:
            raise ValueError("shape must stay inside the image (x+w and y+h at most 1)")
        if self.color not in PALETTE and not HEX.match(self.color):
            raise ValueError("colour must be one of " + ", ".join(PALETTE) + " or #RRGGBB")
        return self


class Generated(Base):
    """A visual drawn by the app when no real picture exists. Always a labelled schematic or a text card, never a fake photo."""
    kind: Literal["siphon", "slope", "text_card", "diagram"] = Field(..., description="diagram = a drawing you describe in JSON in 'spec' (any subject; see the diagram instructions); siphon / slope = ready-made diagrams (inverted siphon, channel falling gently); text_card = a title and small text on a dark card.")
    spec: Optional[dict] = Field(None, description="diagram only: the diagram JSON (title, duration, elements, steps; 160x90 canvas). It is checked when you paste it and the errors tell you what to fix.")
    title: str = Field("", max_length=80, description="Heading. text_card: the big text (required). Diagrams: replaces the default heading.")
    text: str = Field("", max_length=120, description="text_card only: the small line under the title (a date, a place).")
    card: Optional[dict] = Field(None, description="text_card only: the layered card (studio/cards.py). Drawn instead of title / text.")
    card_media: Optional[dict] = Field(None, description="text_card only: {media id: file path} for the image layers of 'card' (filled in by the app).")

    @model_validator(mode="after")
    def _card_needs_title(self):
        if self.kind == "text_card" and not self.title.strip():
            raise ValueError("text_card needs a title")
        if (self.kind == "diagram") != (self.spec is not None):
            raise ValueError("'spec' goes with kind 'diagram' and only with it")
        if self.spec is not None:
            from . import diagram
            _, errs, _ = diagram.validate(self.spec)
            if errs:
                raise ValueError("diagram spec: " + "; ".join(errs[:6]) + (f" (+{len(errs) - 6} more)" if len(errs) > 6 else ""))
        return self


class LowerThird(Base):
    """A name / place / date bar that slides in at the lower left of a shot (documentary style), above the captions."""
    title: str = Field(..., min_length=1, max_length=48, description="The big line: a name, a place or a date. A few words.")
    subtitle: str = Field("", max_length=70, description="Optional small line under it (a role, a year, a region).")
    start_s: float = Field(0.6, ge=0, le=120, description="Seconds after the scene starts.")
    duration_s: float = Field(4.5, ge=2, le=15, description="How long it stays, including its slide in and fade out.")
    accent: str = Field("#F2C14E", description="Colour of the thin accent bar, #RRGGBB.")
    _c = field_validator("accent")(_hex)


class MediaRef(Base):
    """A scene that shows the user's own media (a picture, GIF or clip uploaded in the Visuals tab and registered in media.json)."""
    id: str = Field(..., pattern=r"^m\d+$", description="Media id from the registry (m1, m2, ...). The app issues it at upload; never invent one.")
    in_s: float = Field(0.0, ge=0, le=600, description="Start the clip this many seconds into the file (a trim from the front). Ignored for pictures.")
    mode: Optional[Literal["hold", "loop", "slow"]] = Field(None, description="What to do when the clip is shorter than the shot: hold = freeze on the last frame (a clip only a little short, up to 20 %, is slowed instead), loop = play again, slow = slow down (to 0.5x at most). Empty = hold for video, loop for a GIF.")
    fit: Literal["auto", "fit", "fill"] = Field("auto", description="fill = cover the frame (crops the edges), fit = the whole picture over a dimmed blurred copy, auto = fit only when filling would throw away more than 38 % of the picture.")


class Scene(Base):
    paragraph: int = Field(..., ge=1, description="1-based paragraph this scene belongs to.")
    starts_at: str = Field("", description="Words in the narration where this scene starts. Matched against the word timings; empty = start of the paragraph (first scene) or evenly after the previous scene.")
    fit: bool = Field(False, description="Show the whole picture over a dark blurred copy of itself instead of filling the frame. Useful for portraits and panoramas; in vertical videos landscape pictures are filled by default.")
    generated: Optional["Generated"] = Field(None, description="Instead of an image: a drawn schematic or text card. A scene has an asset OR generated, not both, and generated scenes take no crop or annotations.")
    crop: Optional["Crop"] = Field(None, description="Show only this part of the image (a detail). Fractions of the image, 0 to 1. Several scenes can use the same asset with different crops: that counts as a new visual.")
    annotations: list[Annotation] = Field(default_factory=list, description="Drawn cues on the image (box, arrow, spotlight, check...). A scene with annotations is never auto-split.")
    asset: Optional[Asset] = Field(None, description="The image. Empty = a placeholder the app flags as 'needs image'.")
    motion: Optional[Literal["push_pull", "push", "pull", "pan", "none"]] = Field(None, description="Overrides the channel default.")
    note: str = Field("", max_length=300, description="Why this image was chosen / what to look for. Shown in the UI, never rendered.")
    beat: Optional[int] = Field(None, ge=1, description="Set by the app when it compiles a visual_plan: the beat this scene came from. Leave empty when writing by hand.")
    media: Optional[MediaRef] = Field(None, description="Instead of an archive image: the user's own picture, GIF or clip. A scene has an asset, generated OR media. Crop and annotations work on media pictures only (they are ignored, with a warning, on video and GIF).")
    lower_third: Optional[LowerThird] = Field(None, description="Optional name / place / date bar at the lower left (slides in, fades out). Works on every kind of scene.")
    claim: Optional[Literal["legend", "disputed", "speculation", "documented"]] = Field(None, description="Set by the app from the visual_plan: how solid the claim behind this picture is. legend / disputed / speculation draw a small tag in the corner of the shot; documented and empty draw nothing.")

    @model_validator(mode="after")
    def _exclusive(self):
        if self.generated is not None and (self.asset is not None or self.crop is not None or self.annotations):
            raise ValueError("a generated scene cannot also have asset, crop or annotations")
        if self.media is not None and (self.asset is not None or self.generated is not None):
            raise ValueError("a scene shows an asset, generated or media, not several")
        return self


Scene.model_rebuild()


class ScenePlan(Base):
    """Which image shows when. Written by you, an AI, or the app's own suggestions."""
    scenes: list[Scene] = Field(..., min_length=1, description="In playback order.")


# ---------------------------------------------------------------- soundtrack
class Soundtrack(Base):
    """Music bed and sound effects under the narration. Everything is off by default: music is a taste and rights decision."""
    music: Literal["none", "generated", "file"] = Field("none", description="'none' = narration only. 'generated' = a soft ambient pad the app synthesises itself (no third-party rights, so no Content ID risk). 'file' = your own music file (music_file) with its licence stated.")
    mood: Literal["solemn", "tense", "wonder", "warm"] = Field("solemn", description="generated only: the pad's chords and feel. solemn = slow minor, tense = dark with a soft pulse, wonder = open and bright, warm = gentle major.")
    seed: int = Field(1, ge=0, le=9999, description="generated only: change it for a slightly different take of the same mood.")
    music_file: str = Field("", max_length=300, description="file only: file name inside the video folder, or a full path. Looped to the video length.")
    music_licence: Literal["", "CC0", "PD", "CC-BY", "OWN"] = Field("", description="file only, REQUIRED: CC0 / PD / CC-BY (needs music_credit) / OWN (you made it or hold a licence that covers YouTube monetisation). Unknown licence is not allowed.")
    music_credit: str = Field("", max_length=200, description="Credit line for the description (required for CC-BY): title, author, where from.")
    music_db: float = Field(-20.0, ge=-40, le=-6, description="Music level before ducking, in dB. -20 sits well under speech; -14 is loud.")
    duck: bool = Field(True, description="Lower the music automatically while the narrator speaks and let it rise in pauses.")
    duck_threshold: float = Field(0.03, ge=0.005, le=0.5, description="How loud the voice must be before the music dips (sidechain threshold, 0..1).")
    duck_ratio: float = Field(8.0, ge=1, le=20, description="How strongly the music dips while the voice is above the threshold.")
    duck_release_ms: int = Field(400, ge=50, le=3000, description="How fast the music comes back after the voice stops, in milliseconds.")
    fade_in_s: float = Field(2.0, ge=0, le=20, description="Music fade-in at the start.")
    fade_out_s: float = Field(4.0, ge=0, le=30, description="Music fade-out at the end of the video.")
    sfx_cuts: bool = Field(False, description="A soft whoosh where the picture changes to a new scene (not on the app's own re-crops of the same picture).")
    sfx_cards: bool = Field(False, description="A low cinematic hit when a text card appears.")
    sfx_db: float = Field(-18.0, ge=-40, le=0, description="Sound effect level in dB.")
    sfx_min_gap_s: float = Field(3.0, ge=0.5, le=30, description="Never two effects closer than this, so they stay special.")

    @model_validator(mode="after")
    def _rights(self):
        if self.music == "file":
            if not self.music_file.strip():
                raise ValueError("music 'file' needs music_file")
            if not self.music_licence:
                raise ValueError("music 'file' needs music_licence (CC0, PD, CC-BY or OWN): unknown licence is not allowed")
            if self.music_licence == "CC-BY" and not self.music_credit.strip():
                raise ValueError("CC-BY music needs music_credit")
        if "\n" in self.music_credit or "\r" in self.music_credit:
            raise ValueError("music_credit must be one line")
        return self

    @property
    def active(self):
        return self.music != "none" or self.sfx_cuts or self.sfx_cards


# ---------------------------------------------------------------- render
class Render(Base):
    """Final video encode settings."""
    aspect: Literal["16:9", "9:16"] = Field("16:9", description="16:9 = normal landscape video. 9:16 = vertical, for Shorts: the frame is turned around (1080p becomes 1080x1920) and landscape pictures fill it with a slow drift.")
    resolution: Literal["480p", "720p", "1080p", "1440p"] = Field("1080p", description="Output height. 480p is the quick draft preview; 1440p is 2560x1440.")
    fps: Literal[24, 25, 30] = Field(30, description="Frames per second.")
    x264_preset: Literal["veryfast", "fast", "medium"] = Field("medium", description="Slower = smaller file for the same quality.")
    crf: int = Field(20, ge=14, le=28, description="Quality. Lower = better and larger. 18-22 is typical.")
    audio_kbps: Literal[128, 192, 256] = Field(192, description="AAC audio bitrate.")
    loudness_lufs: Optional[float] = Field(-14.0, ge=-30, le=-8, description="Normalise the narration to this integrated loudness (LUFS) in the final mix. -14 is the commonly quoted streaming reference; YouTube's exact figure was not confirmed from an official page. null = leave the level as generated.")
    outro_s: float = Field(0.0, ge=0, le=30, description="Seconds of end card after the last word (the last image stays, no captions, silence). YouTube end screens need the last 5-20 s of the video to be free, so 10-20 is typical if you use them.")
    burn_captions: bool = Field(True, description="Draw captions into the video. The SRT file is always written separately.")
    transition: Literal["cut", "dip_paragraph", "dip_scene"] = Field("cut", description="How one scene turns into the next. cut = a straight cut (as before). dip_paragraph = a short fade through black where a new paragraph starts, like a chapter break. dip_scene = the same at every new scene (the app's own re-crops of one picture stay cuts). The timing of the narration never changes.")
    dip_s: float = Field(0.5, ge=0.2, le=1.5, description="Length of a dip through black in seconds: half fades out the old shot, half fades in the new one.")
    film_look: Literal["none", "soft", "film"] = Field("none", description="A light film finish over the whole video, under the captions: none = the pictures as they are; soft = a gentle vignette and fine moving grain; film = a stronger vignette, more grain, slightly more contrast and a little less colour. A taste setting: grain makes the file somewhat larger at the same quality.")
    soundtrack: Soundtrack = Field(default_factory=Soundtrack, description="Music bed and sound effects under the narration (all off by default).")


# ---------------------------------------------------------------- package
def _one_line(v):
    if any(c in v for c in "\r\n\x00") or any(ord(c) < 32 for c in v):
        raise ValueError("must be a single line without control characters")
    return v


class Chapter(Base):
    at_s: float = Field(..., ge=0, description="Start time in seconds.")
    title: str = Field(..., min_length=1, max_length=100)

    @field_validator("title")
    @classmethod
    def _chapter_title(cls, v):
        v = _one_line(v).strip()
        if not v:
            raise ValueError("chapter title is blank")
        return v


class Package(Base):
    """YouTube upload text."""
    title: str = Field(..., min_length=1, max_length=100, description="YouTube title, 100 characters at most.")
    description: str = Field("", max_length=5000, description="Description. The credits block is added automatically.")
    tags: list[str] = Field(default_factory=list, description="Tags, optional.")
    chapters: list[Chapter] = Field(default_factory=list, description="First chapter must be at 0 s; YouTube needs at least 3, each 10 s or longer.")

    @field_validator("title")
    @classmethod
    def _title(cls, v):
        v = _one_line(v).strip()
        if not v:
            raise ValueError("title is blank")
        return v

    @field_validator("tags")
    @classmethod
    def _tags(cls, v):
        out = [_one_line(t).strip() for t in v]
        if any(not t for t in out):
            raise ValueError("tags must not be blank")
        return out


SECTIONS = {
    "subtitle_style": SubtitleStyle,
    "channel_look": ChannelLook,
    "script": Script,
    "scene_plan": ScenePlan,
    "render": Render,
    "package": Package,
}
from .visual.plan import VisualPlan                      # noqa: E402  (plan.py does not import spec, so no cycle)
SECTIONS["visual_plan"] = VisualPlan
# Sections that are saved as reusable named presets (script/scene_plan/package belong to one video only).
PRESETABLE = ("subtitle_style", "channel_look", "render")


class SpecError(ValueError):
    def __init__(self, errors):
        self.errors = errors
        super().__init__("; ".join(f"{p or '(root)'}: {m}" for p, m in errors))


def _errs(e: ValidationError):
    return [(".".join(str(x) for x in err["loc"]), err["msg"]) for err in e.errors()]


def validate(section, data):
    """Return the validated model. Raises SpecError with (path, message) pairs a person can act on."""
    if section not in SECTIONS:
        raise SpecError([("section", f"unknown section '{section}'. Known: {', '.join(SECTIONS)}")])
    try:
        return SECTIONS[section].model_validate(data)
    except ValidationError as e:
        raise SpecError(_errs(e))


def parse_paste(text, default_section=None, strict_section=False):
    """Parse pasted text into [(section, name, model)]. Accepts one envelope, a list, or bare data when default_section is given.
    strict_section (with default_section): an envelope for another section is rejected, for a box that takes exactly one section."""
    if len(text) > MAX_PASTE:
        raise SpecError([("json", f"paste is {len(text):,} characters, the limit is {MAX_PASTE:,}")])
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as e:
        raise SpecError([("json", f"not valid JSON: {e.msg} at line {e.lineno} column {e.colno}")])
    items = obj if isinstance(obj, list) else [obj]
    out = []
    for k, it in enumerate(items):
        where = f"[{k}]" if isinstance(obj, list) else ""
        if not isinstance(it, dict):
            raise SpecError([(where or "root", "expected a JSON object")])
        if "section" in it and set(it) <= {"section", "name", "data"} and "data" in it:
            sec, name, data = it["section"], it.get("name", ""), it["data"]
            if strict_section and default_section and sec != default_section:
                raise SpecError([(where or "root", f"this box takes {default_section}; that looks like {sec}")])
        elif default_section:
            sec, name, data = default_section, "", it
        else:
            raise SpecError([(where or "root", 'missing "section" and "data". Use {"section": "...", "name": "...", "data": {...}}')])
        try:
            out.append((sec, name, validate(sec, data)))
        except SpecError as e:
            raise SpecError([(f"{where}{sec}.{p}".strip("."), m) for p, m in e.errors])
    return out


def _walk(schema, defs, path=""):
    rows = []
    required = set(schema.get("required", []))
    for key, p in schema.get("properties", {}).items():
        if "$ref" in p:
            p = {**defs[p["$ref"].split("/")[-1]], **{k: v for k, v in p.items() if k != "$ref"}}
        if "allOf" in p:
            p = {**defs[p["allOf"][0]["$ref"].split("/")[-1]], **{k: v for k, v in p.items() if k != "allOf"}}
        if "anyOf" in p:
            non_null = [x for x in p["anyOf"] if x.get("type") != "null"]
            if non_null:
                x = non_null[0]
                if "$ref" in x:
                    x = defs[x["$ref"].split("/")[-1]]
                p = {**x, **{k: v for k, v in p.items() if k != "anyOf"}}
        full = f"{path}{key}"
        t = p.get("type", "")
        if "enum" in p:
            t = "one of " + " | ".join(json.dumps(x) for x in p["enum"])
        elif t == "array":
            it = p.get("items", {})
            if "$ref" in it:
                it = defs[it["$ref"].split("/")[-1]]
            t = "list of " + (it.get("type") or "objects")
            if "enum" in it:
                t = "list of (" + " | ".join(json.dumps(x) for x in it["enum"]) + ")"
        lim = [f"{n} {p[k]}" for k, n in (("minimum", "min"), ("maximum", "max"), ("minLength", "min length"), ("maxLength", "max length"),
                                          ("minItems", "min items")) if k in p]
        if key in required:
            default = "(required)"
        elif "default" in p:
            default = p["default"]
        else:                                                           # a default_factory: pydantic leaves 'default' out of the schema
            default = [] if p.get("type") == "array" else {} if p.get("type") == "object" else None
        rows.append((full, t, ", ".join(lim), default, p.get("description", "")))
        if p.get("type") == "object" and "properties" in p:
            rows += _walk(p, defs, full + ".")
        elif p.get("type") == "array" and "$ref" in p.get("items", {}):
            sub = defs[p["items"]["$ref"].split("/")[-1]]
            rows += _walk(sub, defs, full + "[].")
    return rows


def docs(section, example=None):
    """Plain-text reference for an AI, generated from the live schema. Paste it into any chat before asking for JSON."""
    model = SECTIONS[section]
    schema = model.model_json_schema()
    rows = _walk(schema, schema.get("$defs", {}))
    lines = [f"# Section: {section}", (model.__doc__ or "").strip(), "",
             "RULES FOR THE AI",
             "- Reply with ONE JSON object only, no commentary, no code-fence needed.",
             f'- Shape: {{"section": "{section}", "name": "<short preset name>", "data": {{ ... }}}}',
             "- Use only the fields listed below. Unknown fields are rejected. Omitted optional fields use the default.",
             "- Respect every range and allowed value. Colours are #RRGGBB. Do not invent values you are unsure about; leave the field out.",
             "", "FIELDS (path | type | limits | default | meaning)"]
    for path, t, lim, d, desc in rows:
        lines.append(f"- {path} | {t} | {lim or '-'} | default {json.dumps(d) if d != '(required)' else '(required)'} | {desc}")
    if example is None:
        try:
            example = model().model_dump()
        except ValidationError:
            example = None
    if example is not None:
        lines += ["", "EXAMPLE (all defaults)", json.dumps({"section": section, "name": "example", "data": example}, indent=2)]
    if section == "scene_plan":
        from . import diagram_schema
        lines += ["", "DIAGRAMS: a scene may have generated {\"kind\": \"diagram\", \"spec\": <object>}. The object follows this reference:", diagram_schema.instructions()]
    if section == "visual_plan":
        from . import diagram_schema
        lines += ["", "WORKFLOW: round 1 = one record per beat (copy beat and sha from the BEATS table), show 'picture' with 1-3 queries naming concrete things, or 'diagram' / 'card'. "
                  "The app searches and shows numbered results per beat. Round 2 = add picks ('12.3' = result 3 of beat 12). The app compiles the plan into the scene plan; any stale, missing or out-of-range record blocks it.",
                  "DIAGRAMS: a record with show 'diagram' has a 'diagram' object. It follows this reference:", diagram_schema.instructions()]
    return "\n".join(lines)


def all_docs():
    return "\n\n---\n\n".join(docs(s) for s in SECTIONS)
