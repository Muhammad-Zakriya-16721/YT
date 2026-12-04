"""Hidden AI preambles (user decision 2026-12-03): short fixed instructions copied FIRST with every AI instruction text or prompt. They are never shown in normal views;
they are readable only in the Inspector (Ask AI tab, 'Preamble variants') and later in the Styles detail (RULES R13). Defaults below are conservative generic wording written in
build session 2 and NOT tested with real image/video tools (UNVERIFIED); session 9 tunes them. Editing arrives with session 9; shared/preambles.json (if present) overrides a default by id."""
import json
import os

DEFAULTS = {
    "strict_json": {"name": "Strict JSON", "use": "Stops the AI adding commentary around the JSON.",
                    "text": "Reply with exactly one JSON value and nothing else: no explanation, no markdown fence, no comments. Use only the fields and values the schema lists. Do not invent fields. If you are unsure about a field, leave it out."},
    "image_ai": {"name": "Image AI", "use": "Added to picture prompts: aspect, no text, look block.",
                 "text": "Make one still image. Match the aspect ratio given. No text, captions, logos or watermarks in the image. Keep to the look described below. One clear subject; nothing important near the edges."},
    "video_ai": {"name": "Video AI", "use": "Added to clip prompts: one shot, slow move, no cuts.",
                 "text": "Make one short clip in a single continuous shot with a slow camera move. No scene cuts, no text, no logos. Keep to the look described below. Match the aspect ratio given."},
    "review": {"name": "Review", "use": "Added when an AI checks a result against the script.",
               "text": "Check the material against the narration it belongs to. List only concrete problems (wrong period, modern objects, unreadable text, mismatch with the narration). Reply as a JSON list of {\"item\", \"problem\"}; reply [] when you find none."},
}


def load(shared=None):
    out = {k: dict(v) for k, v in DEFAULTS.items()}
    p = os.path.join(shared, "preambles.json") if shared else None
    if p and os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                for k, v in json.load(f).items():
                    if k in out and isinstance(v, str) and v.strip():
                        out[k]["text"] = v.strip()
        except (OSError, ValueError):
            pass                                                    # an unreadable override falls back to the default
    return out


def texts(shared=None):
    return {k: v["text"] for k, v in load(shared).items()}
