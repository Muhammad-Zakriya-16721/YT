"""B2 (v3-20): every page write carries the video it loaded (`_vid` = the video folder relative to the root). The server refuses a write when another video is open now
("This tab shows another video. Reload."): a second tab or a tab left open overnight can no longer change the wrong video. Reads are never refused; every dict answer is
stamped with `vid` so a page learns which video it is showing. A call without `_vid` (older page, script) is not checked."""
import os

READ_OPS = frozenset(("state", "get_state", "poll", "insp_get", "model_status", "set_connection", "diag_dump", "beat", "player", "packet", "export_md", "pk_state", "pk_instructions"))          # v3-15 Review adds its four read-only ops
GLOBAL_PREFIX = ("sty_",)                                           # v3-14: the Styles page works on shared styles, not on the open video (Use in videos names its videos itself)
STALE = "This tab shows another video. Reload."


def vid(S):
    d = getattr(S, "dir", None)
    return os.path.relpath(d, S.root).replace(os.sep, "/") if d else None


def run(S, a, fn):
    """fn(a) -> answer dict. Refuses a stale write; stamps the answer with the open video's id."""
    a = dict(a) if isinstance(a, dict) else {}
    sent = a.pop("_vid", None)
    now = vid(S)
    if sent is not None and sent != now:
        if a.get("op") not in READ_OPS and not str(a.get("op") or "").startswith(GLOBAL_PREFIX):
            return {"ok": False, "stale": True, "error": STALE}
        a.pop("sig", None)                                          # a read from a page that shows another video must send the full state, never "same"
    r = fn(a)
    if isinstance(r, dict) and now and "vid" not in r:
        r["vid"] = now
    return r
