"""GIF studio backend (v3-12, no Gradio): one act() for static/gif_page.js. The page keeps nothing the server must trust; this module resolves the source (a clip, a card / diagram animation, pictures, an upload,
the rendered draft), validates trim and settings (gif_core), runs the estimate / preview (latest request wins) and the Make job in the background, writes exports/*.gif + the MP4 copy atomically, remembers the last
settings per video (gif_settings.json, `_enq` for Drive), keeps a history of what was made, saves to the Library with the licence the sources carry, and puts the MP4 on a beat (the same replace rules as every maker)."""
import hashlib
import json
import os
import re
import shutil
import threading
import time

from . import gif_core as G, library as LIB, media as M, media_api as MA, scenes_api as SA, store

SETTINGS = "gif_settings.json"
HISTORY = "gif_history.json"
EXPORTS = "exports"
TARGET_MB = 5
RANK = {"Own": 0, "CC0": 0, "Public domain": 0, "AI-made": 1, "CC BY": 2, "Other": 3}


class Bad(ValueError):
    pass


def _need(S):
    if not S.dir:
        raise Bad("Open or create a video first.")


def _exp(S):
    return os.path.join(S.dir, EXPORTS)


def _cache(S):
    return G.Cache(os.path.join(_exp(S), ".cache"))


def _work(S):
    return os.path.join(_exp(S), ".cache", "work")


_RT = {}
_RT_LOCK = threading.Lock()


def rt(S):
    """Per-video runtime: one Make job, one estimate/preview job (latest wins)."""
    with _RT_LOCK:
        r = _RT.get(S.dir)
        if r is None:
            r = _RT[S.dir] = {"make": G.Jobs(), "aux": G.Jobs(), "aux_seq": 0}
        return r


def busy(S):
    """True while a GIF is being made for the open video (Session._check_idle refuses to open another video then)."""
    r = _RT.get(S.dir) if S.dir else None
    return bool(r and r["make"].running())


def ffmpeg_ok():
    return bool(shutil.which(G.FFMPEG)) and bool(shutil.which("ffprobe"))


# ------------------------------------------------------------------ remembered settings
def _defaults(S):
    return {"v": 1, "source": None, "trim": {"start": 0.0, "length": 3.0}, "settings": dict(G.DEFAULTS), "target_mb": TARGET_MB}


def read_cfg(S):
    d = store.read_json(os.path.join(S.dir, SETTINGS), _defaults(S))
    out = _defaults(S)
    out["source"] = d.get("source") if isinstance(d.get("source"), dict) else None
    try:
        out["settings"] = G.clean_settings(d.get("settings"))
    except G.GifError:
        out["settings"] = dict(G.DEFAULTS)
    t = d.get("trim") or {}
    try:
        out["trim"] = {"start": max(0.0, float(t.get("start", 0))), "length": min(max(0.1, float(t.get("length", 3))), G.MAX_SECONDS)}
    except (TypeError, ValueError):
        pass
    try:
        out["target_mb"] = min(max(float(d.get("target_mb", TARGET_MB)), 1.0), 10.0)
    except (TypeError, ValueError):
        pass
    return out


def write_cfg(S, cfg):
    _need(S)
    S._need()
    store.atomic_write_json(os.path.join(S.dir, SETTINGS), {"v": 1, "source": cfg["source"], "trim": cfg["trim"], "settings": cfg["settings"], "target_mb": cfg["target_mb"]})
    S._enq(SETTINGS)


def read_history(S):
    d = store.read_json(os.path.join(S.dir, HISTORY), {"items": []})
    items = [i for i in d.get("items", []) if isinstance(i, dict) and i.get("gif") and os.path.isfile(os.path.join(S.dir, i["gif"]))]
    return items


def _write_history(S, items):
    S._need()
    store.atomic_write_json(os.path.join(S.dir, HISTORY), {"v": 1, "items": items[-60:]})
    S._enq(HISTORY)


# ------------------------------------------------------------------ source lists
def _frame(S):
    from . import render
    try:
        return render.frame_size(S.get("render"))
    except Exception:
        return (1920, 1080)


def _beat_rows(S):
    from . import media_ctl as MC
    cs, err = MC.cards(S)
    out = []
    for c in cs or []:
        kind, why = c["kind"], ""
        m = c.get("media")
        clip = bool(m and m["kind"] in ("video", "gif"))
        anim = c["kind"] in ("card", "diagram")
        out.append({"beat": c["beat"], "text": c["text"][:90], "est_s": round(c["est_s"], 1), "start_s": c["start_s"], "kind": kind, "clip": clip, "anim": anim,
                    "dur": round(m["probe"]["duration"], 1) if clip else None, "media_kind": m["kind"] if m else None, "label": (m or {}).get("label") or ""})
    return out


def _picture_rows(S):
    out = []
    for e in S.media().items():
        if e["kind"] == "image":
            out.append({"id": e["id"], "label": e.get("label") or e.get("orig_name") or e["id"], "poster": os.path.join(S.dir, e["poster"]) if e.get("poster") else "", "w": e["probe"]["display_w"], "h": e["probe"]["display_h"]})
    return out


def _draft_rows(S):
    out = []
    for n in ("draft.mp4", "final.mp4", "draft_vertical.mp4", "final_vertical.mp4"):
        p = os.path.join(S.dir, n)
        if os.path.isfile(p):
            try:
                pr = M.probe(p)
                out.append({"file": n, "seconds": round(pr["duration"], 1), "w": pr["display_w"], "h": pr["display_h"]})
            except M.MediaError:
                pass
    return out


def _uploads_dir(S):
    return os.path.join(_exp(S), ".cache", "src")


# ------------------------------------------------------------------ resolve a source
def _media_paths(S, ids):
    reg = S._media_by_id()
    return {m: reg[m]["abs"] for m in ids if m in reg}


def resolve(S, source):
    """-> (src object, info). info: {label, kind, w, h, avail, natural, beat, media_ids, can_ping}. Raises Bad with the reason a person can act on."""
    if not isinstance(source, dict) or not source.get("type"):
        raise Bad("Choose a source on the left.")
    t = source["type"]
    if t in ("beat", "anim"):
        n = int(source.get("beat") or 0)
        row = next((r for r in _beat_rows(S) if r["beat"] == n), None)
        if row is None:
            raise Bad(f"The script has no beat {n}.")
        if t == "beat":
            if not row["clip"]:
                raise Bad(f"Beat {n} has no clip" + (" (it shows a " + (row["media_kind"] or row["kind"]) + "). Use Pictures in order, or the card and diagram animation." if row["kind"] != "none" else " yet. Add one in Scenes."))
            e = S.media().get(next(r.media_id for r in S.sections["visual_plan"].beats if r.beat == n))
            path = os.path.join(S.dir, e["file"])
            if not os.path.isfile(path):
                raise Bad(f"The file of beat {n} is missing from the project.")
            src = G.FileSource(path, {**e["probe"]}, f"Beat {n} clip")
            return src, {"label": f"Beat {n} clip", "kind": e["kind"], "w": src.w, "h": src.h, "avail": src.avail, "natural": src.natural, "beat": n, "media_ids": [e["id"]], "in_s": next((r.media_in_s or 0.0 for r in S.sections["visual_plan"].beats if r.beat == n), 0.0), "est_s": row["est_s"]}
        return _anim_source(S, n, row)
    if t == "pictures":
        ids = [str(i) for i in (source.get("ids") or [])]
        reg = {e["id"]: e for e in S.media().items() if e["kind"] == "image"}
        bad = [i for i in ids if i not in reg]
        if not ids:
            raise Bad("Choose at least one picture of this video.")
        if bad:
            raise Bad("These pictures are not in this video any more: " + ", ".join(bad) + ".")
        try:
            sec = float(source.get("seconds") or 1.5)
        except (TypeError, ValueError):
            raise Bad("Seconds per picture must be a number.")
        W, H = _frame(S)
        try:
            src = G.pictures_source([os.path.join(S.dir, reg[i]["file"]) for i in ids], sec, (W, H), "Pictures in order")
        except G.GifError as e:
            raise Bad(str(e))
        return src, {"label": f"{len(ids)} picture{'s' if len(ids) != 1 else ''}, {sec:g} s each", "kind": "pictures", "w": W, "h": H, "avail": src.avail, "natural": src.natural, "media_ids": ids}
    if t == "upload":
        tok = str(source.get("token") or "")
        if not re.fullmatch(r"[0-9a-f]{8,16}\.(mp4|mov|webm|mkv|gif|m4v|avi)", tok):
            raise Bad("Upload a file first.")
        path = os.path.join(_uploads_dir(S), tok)
        if not os.path.isfile(path):
            raise Bad("The uploaded file is gone from this runtime: upload it again.")
        src = G.FileSource(path, None, source.get("name") or "Upload")
        return src, {"label": source.get("name") or "Upload", "kind": src.p["kind"], "w": src.w, "h": src.h, "avail": src.avail, "natural": src.natural, "media_ids": [], "upload": True}
    if t == "library":
        try:
            it = LIB.get(S.shared, str(source.get("id") or ""))
            path = LIB.abs_path(S.shared, it["file"])
        except (LIB.LibraryError, ValueError) as e:
            raise Bad(str(e))
        if it["kind"] == "image" or not os.path.isfile(path):
            raise Bad("Choose a clip or a GIF from the Library." if it["kind"] == "image" else "The library file is missing from the folder.")
        src = G.FileSource(path, None, it["name"])
        return src, {"label": it["name"], "kind": src.p["kind"], "w": src.w, "h": src.h, "avail": src.avail, "natural": src.natural, "media_ids": [], "library": it["id"]}
    if t == "draft":
        name = str(source.get("file") or "")
        if name not in ("draft.mp4", "final.mp4", "draft_vertical.mp4", "final_vertical.mp4") or not os.path.isfile(os.path.join(S.dir, name)):
            raise Bad("No rendered draft yet. Render a draft first, then cut a range of it here.")
        src = G.FileSource(os.path.join(S.dir, name), None, name)
        return src, {"label": f"Draft ({name})", "kind": "video", "w": src.w, "h": src.h, "avail": src.avail, "natural": src.natural, "media_ids": _all_media_ids(S), "draft": True}
    raise Bad("Unknown source.")


def _all_media_ids(S):
    plan = S.sections.get("visual_plan")
    return sorted({r.media_id for r in (plan.beats if plan else []) if r.show == "media" and r.media_id})


def _anim_source(S, n, row):
    from . import media_ctl as MC, cards as C, diagram as D, generated
    cs, _ = MC.cards(S)
    c = next(x for x in cs if x["beat"] == n)
    W, H = _frame(S)
    if row["kind"] == "card" and c.get("card"):
        gen = {"kind": "text_card", "title": c["card"]["title"], "text": c["card"]["text"]}
        doc = c["card"].get("doc")
        ids = []
        if doc:
            ids = C.media_ids(doc)
            gen["card"], gen["card_media"] = doc, _media_paths(S, ids)
            a = doc["animation"]
            natural = (a["ms"] / 1000 if a["in"] != "none" else 0) + 1.0
            still = a["in"] == "none" or a["ms"] <= 0
        else:
            natural, still = 1.6, False
        if doc is None:
            fn = lambda t, w, h: generated.frame(gen, min(t / 0.6, 1.0) * 0.25, w, h)
        else:
            fn = lambda t, w, h: generated.frame(gen, 1.0, w, h, t)
        if still:
            natural = 1.0
        ident = ["card", json.dumps(gen, sort_keys=True, default=str), [[p, os.path.getmtime(p) if os.path.exists(p) else 0] for p in sorted((gen.get("card_media") or {}).values())], W, H]
        return G.FrameSource(fn, (W, H), natural, ident, f"Beat {n} card", still=still), {"label": f"Beat {n} card animation", "kind": "card", "w": W, "h": H, "avail": natural, "natural": natural, "beat": n, "media_ids": ids, "own": True}
    if row["kind"] == "diagram" and c.get("diagram"):
        d, errs, _ = D.validate(c["diagram"], 1.3 if H > W else 1.0)
        if errs:
            raise Bad("The diagram has a problem: " + "; ".join(errs[:2]))
        fn = lambda t, w, h: D.render_frame(d, t, w, h)
        ident = ["diagram", json.dumps(c["diagram"], sort_keys=True), W, H]
        return G.FrameSource(fn, (W, H), float(d.duration), ident, f"Beat {n} diagram"), {"label": f"Beat {n} diagram reveal", "kind": "diagram", "w": W, "h": H, "avail": float(d.duration), "natural": float(d.duration), "beat": n, "media_ids": [], "own": True}
    raise Bad(f"Beat {n} has no card or diagram" + (" (it shows " + row["kind"] + ")." if row["kind"] != "none" else " yet. Make one in Scenes."))


def plan(S, cfg):
    """Resolve source + clamp the trim: -> (src, info, (start, length), frames, size)."""
    src, info = resolve(S, cfg["source"])
    avail = info.get("avail")
    start, length = G.clean_trim(cfg["trim"]["start"], cfg["trim"]["length"], avail)
    s = cfg["settings"]
    frames = G.frame_count(length, s["fps"], s["mode"])
    return src, info, (start, length), frames, G.out_size(info["w"], info["h"], s["width"])


# ------------------------------------------------------------------ licence the GIF inherits (USER 2026-12-09: inherits the source, strictest wins)
def _entry_licence(e):
    """A media registry entry -> library-form fields."""
    cr = e.get("credit") or {}
    o = e.get("origin")
    if o == "own":
        return {"licence": "Own", "source": "Made by me", "author": "", "title": e.get("label") or "", "source_url": "", "licence_note": "", "ai_tool": ""}
    if o in ("ai_chatgpt", "ai_flow", "ai_local"):
        return {"licence": "AI-made", "source": "AI tool", "author": "", "title": e.get("label") or "", "source_url": "", "licence_note": "", "ai_tool": o}
    lic = (cr.get("licence") or "").replace(" (licence not verified)", "")
    if lic in ("CC0", "Public domain", "CC BY"):
        return {"licence": lic, "source": cr.get("source") or "Library", "author": cr.get("author") or "", "title": cr.get("title") or e.get("label") or "", "source_url": cr.get("url") or "", "licence_note": e.get("licence_note") or "", "ai_tool": ""}
    return {"licence": "Other", "source": cr.get("source") or "Other", "author": cr.get("author") or "", "title": cr.get("title") or e.get("label") or "", "source_url": cr.get("url") or "", "licence_note": e.get("licence_note") or "Used in this video", "ai_tool": ""}


def inherit(S, info):
    """-> {'known': bool, 'fields': library form fields, 'note': plain-text explanation, 'ai_class': ...}. Unknown (an upload): the person must fill the Library form."""
    if info.get("library"):
        it = LIB.get(S.shared, info["library"])
        f = {k: it.get(k, "") for k in ("licence", "source", "author", "title", "source_url", "licence_note", "ai_tool")}
        return {"known": True, "fields": f, "note": f"{it['licence']}: same as the Library file", "ai_class": "stylised" if it["licence"] == "AI-made" else "none"}
    if info.get("upload"):
        return {"known": False, "fields": {}, "note": "An uploaded file has no licence on record: choose it in the Library form."}
    reg = S._media_by_id()
    ents = [S.media().get(m) for m in info.get("media_ids", [])]
    ents = [e for e in ents if e]
    if not ents:
        return {"known": True, "fields": {"licence": "Own", "source": "Made in this video", "author": "", "title": "", "source_url": "", "licence_note": "", "ai_tool": ""}, "note": "Own: drawn in this app from your own text.", "ai_class": "none"}
    fs = [_entry_licence(e) for e in ents]
    top = max(fs, key=lambda f: RANK[f["licence"]])
    out = dict(top)
    if len({f["licence"] for f in fs}) > 1 or len(fs) > 1:
        cc = [f for f in fs if f["licence"] == "CC BY"]
        if top["licence"] == "CC BY" and len(cc) > 1:
            out["author"] = "; ".join(sorted({f["author"] for f in cc if f["author"]}))[:120]
            out["title"] = "; ".join(sorted({f["title"] for f in cc if f["title"]}))[:160]
    note = f"{out['licence']}" + (": the strictest of " + ", ".join(sorted({f['licence'] for f in fs})) if len({f['licence'] for f in fs}) > 1 else ": same as the source" + ("s" if len(fs) > 1 else ""))
    ai = next((e.get("ai_class") for e in ents if e.get("ai_class") and e.get("ai_class") != "none"), None)
    return {"known": True, "fields": out, "note": note, "ai_class": ai or "none"}


# ------------------------------------------------------------------ state
def _job_json(j):
    s = j.snapshot()
    out = {k: v for k, v in s.items() if k in ("state", "key", "progress", "result", "error", "elapsed", "meta", "stage")}
    if s.get("t1"):
        out["age"] = round(time.time() - s["t1"], 1)                 # seconds since it ended: the page shows a result it missed only while it is fresh
    return out


def _names(S):
    out = []
    for n in store.list_presets(S.shared, "gif"):
        try:
            out.append({"name": n, "settings": {k: v for k, v in G.clean_settings(store.load_preset(S.shared, "gif", n)).items() if k != "mode"}})
        except (G.GifError, OSError, ValueError, KeyError):
            pass
    return out


def _estimates(S, src, info, cfg, start, length):
    """The instant model guess for the chosen settings, the measured number when a sample of exactly these settings is cached, and the model sizes of the three presets for THIS clip
    (scaled by the measured content factor when there is one)."""
    s = cfg["settings"]
    cache = _cache(S)
    W, H = G.out_size(src.w, src.h, s["width"])
    n0 = G.frame_count(length, s["fps"], "loop")
    model = G.model_bytes(s, W, H, G.frame_count(length, s["fps"], s["mode"]))
    sm = None
    p = cache.path("s" + _k(src, start, length, {**s, "mode": "loop"}, "sample"), "json")
    if os.path.isfile(p):
        try:
            sm = json.load(open(p))
        except (OSError, ValueError):
            sm = None
    factor = (G.estimate_from_sample(sm, n0) / max(G.model_bytes(s, W, H, n0), 1)) if sm else 1.0
    measured = G.estimate_from_sample(sm, G.frame_count(length, s["fps"], s["mode"])) if sm else None
    ps = {}
    for k, pr in G.PRESETS.items():
        c = {**s, **pr}
        w2, h2 = G.out_size(src.w, src.h, c["width"])
        ps[k] = G.model_bytes(c, w2, h2, G.frame_count(length, c["fps"], s["mode"]), factor)
    return {"model_bytes": model, "measured_bytes": measured, "preset_bytes": ps, "preset_measured": bool(sm)}


def state(S, root, a=None):
    _need(S)
    cfg = read_cfg(S)
    r = rt(S)
    info, err = None, None
    if cfg["source"]:
        try:
            src, info, (start, length), frames, (w, h) = plan(S, cfg)
            info = {k: v for k, v in info.items() if k not in ("media_ids",)}
            info["pic_ids"] = cfg["source"].get("ids") if cfg["source"].get("type") == "pictures" else None
            info.update(start=start, length=length, frames=frames, out_w=w, out_h=h, lic=inherit(S, resolve(S, cfg["source"])[1])["note"])
            info.update(_estimates(S, src, info, cfg, start, length))
        except (Bad, G.GifError) as e:
            err = str(e)
    beats = _beat_rows(S)
    hist = read_history(S)
    sig = hashlib.sha1(json.dumps([cfg, info, err, [h["id"] for h in hist], _job_json(r["make"]).get("state")], sort_keys=True, default=str).encode()).hexdigest()[:12]
    if a and a.get("sig") == sig and not a.get("full"):
        return {"ok": True, "same": True, "sig": sig, "job": _job_json(r["make"]), "aux": _job_json(r["aux"])}
    return {"ok": True, "sig": sig, "ffmpeg": ffmpeg_ok(), "cfg": cfg, "info": info, "error": err, "limits": {"cap_mb": G.MAX_BYTES // 1048576, "max_s": G.MAX_SECONDS},
            "options": {"widths": list(G.WIDTHS), "fps": list(G.FPS), "colors": list(G.COLORS), "dithers": {k: v[0] for k, v in G.DITHERS.items()}, "palettes": {k: v[0] for k, v in G.PALETTES.items()}, "modes": list(G.MODES)},
            "sources": {"beats": beats, "pictures": _picture_rows(S), "drafts": _draft_rows(S)}, "presets": {"builtin": G.PRESETS, "saved": _names(S)},
            "history": hist, "job": _job_json(r["make"]), "aux": _job_json(r["aux"]), "aspect": S.get("render").aspect, "video": os.path.basename(S.dir), "root": os.path.relpath(S.dir, root).replace(os.sep, "/")}


# ------------------------------------------------------------------ ops
def op_set(S, a):
    _need(S)
    cfg = read_cfg(S)
    if "source" in a:
        s = a["source"]
        if s is not None and not isinstance(s, dict):
            raise Bad("The source must be an object.")
        cfg["source"] = s
    if "trim" in a:
        t = a["trim"] or {}
        try:
            cfg["trim"] = {"start": max(0.0, float(t.get("start", cfg["trim"]["start"]))), "length": float(t.get("length", cfg["trim"]["length"]))}
        except (TypeError, ValueError):
            raise Bad("Start and length must be numbers of seconds.")
        cfg["trim"]["length"] = min(max(cfg["trim"]["length"], 0.1), G.MAX_SECONDS)
    if "settings" in a:
        try:
            cfg["settings"] = G.clean_settings({**cfg["settings"], **(a["settings"] or {})})
        except G.GifError as e:
            raise Bad(str(e))
    if "target_mb" in a:
        try:
            cfg["target_mb"] = min(max(float(a["target_mb"]), 1.0), 10.0)
        except (TypeError, ValueError):
            raise Bad("The target must be a number of MB between 1 and 10.")
    write_cfg(S, cfg)
    return {"ok": True, **state(S, S.root, {"full": True})}


def op_pick(S, a):
    """Choose a source and give it a sensible default trim (the beat's narration window, a card's animation, a clip's first seconds)."""
    _need(S)
    src_spec = a.get("source")
    cfg = read_cfg(S)
    cfg["source"] = src_spec
    try:
        _src, info = resolve(S, src_spec)
    except Bad as e:
        raise
    start, length = 0.0, min(info.get("natural") or 3.0, 3.0)
    if info.get("beat") and src_spec.get("type") == "beat":
        start = float(info.get("in_s") or 0.0)
        length = min(max(info.get("est_s") or 3.0, 0.5), G.MAX_SECONDS)                     # suggestion 4: the beat's own narration window
    elif src_spec.get("type") in ("anim", "pictures", "draft"):
        length = min(info.get("natural") or 3.0, G.MAX_SECONDS)
    elif info.get("avail"):
        length = min(info["avail"], 3.0)
    try:
        start, length = G.clean_trim(start, length, info.get("avail"))
    except G.GifError:
        start, length = 0.0, max(0.1, min(info.get("avail") or 1.0, 3.0))
    cfg["trim"] = {"start": start, "length": length}
    write_cfg(S, cfg)
    return {"ok": True, **state(S, S.root, {"full": True})}


def op_upload(S, a):
    _need(S)
    S._need()
    real = MA.safe_upload(a.get("path"))
    if real is None:
        raise Bad("That upload was not found: choose the file again.")
    try:
        if os.path.getsize(real) == 0:
            raise Bad("That file is empty (0 bytes).")
        p = M.probe(real)
        if p["kind"] == "gif":
            p = {**p, "frames": M.probe(real, count_packets=True)["frames"]}
        M.check_limits(p, os.path.getsize(real))
    except M.MediaError as e:
        raise Bad(str(e))
    if p["kind"] == "image":
        raise Bad("That is a picture. Use Pictures in order for pictures; here choose a clip or a GIF.")
    h = hashlib.sha256()
    with open(real, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    tok = h.hexdigest()[:12] + p["ext"]
    os.makedirs(_uploads_dir(S), exist_ok=True)
    dst = os.path.join(_uploads_dir(S), tok)
    if not os.path.isfile(dst):
        part = dst + ".part"
        shutil.copyfile(real, part)
        os.replace(part, dst)
    name = re.sub(r"[^\w .()\-]", "_", os.path.basename(str(a.get("name") or "upload")))[:60] or "upload"
    return op_pick(S, {"source": {"type": "upload", "token": tok, "name": name}})


def _aux_job(S, kind, a):
    r = rt(S)
    cfg = read_cfg(S)
    if "settings" in a:
        cfg["settings"] = G.clean_settings({**cfg["settings"], **(a["settings"] or {})})
    if "trim" in a:
        cfg["trim"] = {"start": float(a["trim"]["start"]), "length": float(a["trim"]["length"])}
    if r["make"].running():
        return {"ok": False, "busy": True, "error": "A GIF is being made. The estimate and preview wait."}
    src, info, (start, length), frames, _sz = plan(S, cfg)
    s = cfg["settings"]
    cache = _cache(S)
    work = _work(S)
    play = min(max(float(a.get("playhead") or 0), 0.0), length)
    r["aux"].cancel()
    r["aux"].join(5)
    r["aux_seq"] += 1
    try:
        target = int(min(max(float(a.get("target_mb") or cfg["target_mb"]), 1.0), 10.0) * 1048576)
    except (TypeError, ValueError):
        target = int(cfg["target_mb"] * 1048576)
    key = f"{kind}-{_k(src, start, length, s)}-{round(play, 1) if kind == 'preview' else ''}-{target if kind == 'combo' else ''}"

    def run(prog, cancel):
        res = {}
        base_s = dict(s)
        W, H = G.out_size(src.w, src.h, base_s["width"])
        skey = _k(src, start, length, {**base_s, "mode": "loop"}, "sample")
        sm_path = cache.path("s" + skey, "json")

        def sample(settings):
            k2 = _k(src, start, length, {**settings, "mode": "loop"}, "sample")
            p2 = cache.path("s" + k2, "json")
            if os.path.isfile(p2):
                try:
                    return json.load(open(p2))
                except (OSError, ValueError):
                    pass
            sm = G.sample_estimate(src, start, length, settings, work, cancel)
            os.makedirs(cache.dir, exist_ok=True)
            store.atomic_write_json(p2, sm)
            return sm
        if kind in ("estimate", "preview"):
            sm = sample(base_s)
            est = G.estimate_from_sample(sm, frames)
            res["estimate"] = {"bytes": est, "frames": frames, "w": W, "h": H, "from": "sample"}
            prog(0.4)
            aux_state = r["aux"].state
            aux_state["result"] = dict(res)
        if kind == "preview":
            res["preview"] = _preview(S, src, start, length, base_s, play, cache, work, prog, cancel)
        if kind == "combo":
            res["combo"] = _combo(S, src, info, start, length, base_s, target, sample, prog, cancel, frames_for=lambda fps: G.frame_count(length, fps, base_s["mode"]))
        return res
    snap, _new = r["aux"].start(key, run, {"kind": kind})
    return {"ok": True, "aux": snap}


def _k(src, start, length, s, extra=""):
    return G._cache_key(src, start, length, s, extra)


def _preview(S, src, start, length, s, play, cache, work, prog, cancel):
    win = min(2.0, length)
    w0 = start + min(max(play - win / 2, 0.0), max(length - win, 0.0))
    key = "pv" + _k(src, w0, win, s)
    gif, mp4 = cache.has(key, "gif"), cache.has(key, "mp4")
    if not gif or not mp4:
        out = cache.path(key, "gif")
        os.makedirs(cache.dir, exist_ok=True)
        r = G.encode(src, w0, win, s, out, work, on_progress=lambda x: prog(0.4 + 0.5 * x), cancel=cancel)
        G.mp4_from_gif(out, cache.path(key, "mp4"), work)
        gif, mp4 = out, cache.path(key, "mp4")
        cache.trim()
    return {"mp4": mp4, "gif_bytes": os.path.getsize(gif), "start": round(w0 - start, 2), "length": round(win, 2), "frames": G.frame_count(win, s["fps"], s["mode"])}


def _combo(S, src, info, start, length, s, target, sample, prog, cancel, frames_for):
    """Best settings that fit `target` bytes: the quality order is width, then fps, then colours. Model x measured factor picks candidates; the real sample confirms (up to 5 tries)."""
    W, H = G.out_size(src.w, src.h, s["width"])
    sm = sample(s)
    n0 = G.frame_count(length, s["fps"], "loop")
    measured = G.estimate_from_sample(sm, n0)
    factor = measured / max(G.model_bytes(s, W, H, n0), 1)
    prog(0.2)
    cands = G.candidates(int(target * 0.97), s, src.w, src.h, frames_for, factor)
    tries = 0
    for c in cands:
        tries += 1
        if tries > 5:
            break
        smc = sample({**c})
        w, h = G.out_size(src.w, src.h, c["width"])
        est = G.estimate_from_sample(smc, G.frame_count(length, c["fps"], s["mode"]))
        prog(0.2 + 0.1 * tries)
        if est <= target * 0.97:
            return {"settings": c, "bytes": est, "target": target, "fits": True}
    smallest = {**s, "width": 320, "fps": 8, "colors": 64, "dither": "none"}
    smc = sample(smallest)
    est = G.estimate_from_sample(smc, G.frame_count(length, 8, s["mode"]))
    return {"settings": smallest, "bytes": est, "target": target, "fits": est <= target, "note": "Even the smallest settings are over the target. Shorten the trim."}


def op_aux(S, a):
    try:
        return _aux_job(S, a.get("kind") or "estimate", a)
    except (Bad, G.GifError) as e:
        return {"ok": False, "error": str(e)}


def op_aux_cancel(S, a):
    rt(S)["aux"].cancel()
    return {"ok": True}


def _name(S, info, ext="gif"):
    base = re.sub(r"[^A-Za-z0-9_]+", "_", f"{os.path.basename(S.dir)}_{info.get('kind', 'gif')}" + (f"_beat{info['beat']}" if info.get("beat") else "")).strip("_")[:60] or "gif"
    n, name = 1, base
    while os.path.exists(os.path.join(_exp(S), name + ".gif")) or os.path.exists(os.path.join(_exp(S), name + ".mp4")):
        n += 1
        name = f"{base}_{n}"
    return name


def _make_one(S, src, info, start, length, s, source_spec, lic, prog, cancel, est=None):
    """Encode (or reuse the cached GIF), enforce the cap, write exports/<name>.gif + .mp4 atomically, add to the history. Used by Make and by Batch."""
    cap, cache, work = G.MAX_BYTES, _cache(S), _work(S)
    W, H = G.out_size(src.w, src.h, s["width"])
    key = _k(src, start, length, s)
    os.makedirs(_exp(S), exist_ok=True)
    gif = cache.has(key, "gif")
    cached = bool(gif)
    t0 = time.time()
    if not gif:
        os.makedirs(cache.dir, exist_ok=True)
        G.encode(src, start, length, s, cache.path(key, "gif"), work, on_progress=lambda x: prog(x * 0.9), cancel=cancel)
        gif = cache.path(key, "gif")
    size = os.path.getsize(gif)
    if size > cap:
        try:
            os.remove(gif)
        except OSError:
            pass
        raise G.GifError(f"The GIF came out at {size / 1048576:.1f} MB, over the {cap // 1048576} MB limit, so it was not saved. Use a smaller setting (try Best that fits).")
    name = _name(S, info)
    final = os.path.join(_exp(S), name + ".gif")
    part = final + ".part"
    try:
        shutil.copyfile(gif, part)
        os.replace(part, final)
    except OSError as e:
        try:
            os.remove(part)
        except OSError:
            pass
        raise G.GifError(f"Could not write the GIF into exports ({e.strerror or e}). Check the free disk space.")
    G.mp4_from_gif(final, os.path.join(_exp(S), name + ".mp4"), work)
    prog(0.98)
    cache.trim()
    item = {"id": name, "name": name, "gif": f"{EXPORTS}/{name}.gif", "mp4": f"{EXPORTS}/{name}.mp4", "bytes": size, "frames": G.frame_count(length, s["fps"], s["mode"]), "w": W, "h": H, "settings": s,
            "source": source_spec, "label": info["label"], "trim": {"start": start, "length": length}, "t": time.time(), "beat": info.get("beat"), "cached": cached, "licence": lic["note"],
            "seconds": round(time.time() - t0, 1), "estimate": est}
    _write_history(S, read_history(S) + [item])
    for rel in (item["gif"], item["mp4"]):
        S._enq(rel)
    return item


def op_make(S, a):
    _need(S)
    S._need()
    if not ffmpeg_ok():
        raise Bad("ffmpeg is not installed on this machine, so no GIF can be made.")
    cfg = read_cfg(S)
    src, info, (start, length), frames, (w, h) = plan(S, cfg)
    s = cfg["settings"]
    r = rt(S)
    key = _k(src, start, length, s)
    r["aux"].cancel()
    r["aux"].join(5)
    lic = inherit(S, info)

    def run(prog, cancel):
        return {"item": _make_one(S, src, info, start, length, s, cfg["source"], lic, prog, cancel, a.get("estimate"))}
    try:
        snap, new = r["make"].start(key, run, {"label": info["label"]})
    except G.GifError as e:
        return {"ok": False, "error": str(e)}
    return {"ok": True, "job": snap, "started": new}


def op_batch(S, a):
    """One GIF per card and diagram of the video with the current settings (each at the length of its own animation). One background job; a beat that fails does not stop the others."""
    _need(S)
    S._need()
    if not ffmpeg_ok():
        raise Bad("ffmpeg is not installed on this machine, so no GIF can be made.")
    cfg = read_cfg(S)
    s = cfg["settings"]
    beats = [r["beat"] for r in _beat_rows(S) if r["anim"]]
    if not beats:
        raise Bad("No beat has a card or diagram yet.")
    r = rt(S)
    r["aux"].cancel()
    r["aux"].join(5)
    key = "batch-" + hashlib.sha1(json.dumps([beats, s, S.dir], sort_keys=True).encode()).hexdigest()[:12]

    def run(prog, cancel):
        items, failed = [], []
        for i, n in enumerate(beats):
            if cancel():
                raise G.Cancelled("Cancelled.")
            sp = {"type": "anim", "beat": n}
            try:
                src, info = resolve(S, sp)
                start, length = G.clean_trim(0, min(info["natural"], G.MAX_SECONDS), info["avail"])
                items.append(_make_one(S, src, info, start, length, s, sp, inherit(S, info), lambda x, i=i: prog((i + x) / len(beats)), cancel))
            except G.Cancelled:
                raise
            except (Bad, G.GifError, ValueError) as e:
                failed.append({"beat": n, "error": str(e)})
        if not items and failed:
            raise G.GifError("No GIF was made. " + failed[0]["error"])
        return {"batch": True, "items": [{"id": x["id"], "beat": x["beat"], "bytes": x["bytes"]} for x in items], "failed": failed, "item": items[-1] if items else None}
    try:
        snap, new = r["make"].start(key, run, {"label": f"{len(beats)} cards and diagrams"})
    except G.GifError as e:
        return {"ok": False, "error": str(e)}
    return {"ok": True, "job": snap, "started": new, "beats": beats}


def op_strip(S, a):
    """A strip of small pictures along the trim bar (one every 0.5 s, at most 40) so in and out points can be set by eye. Cached; the path is a PNG under exports/.cache."""
    _need(S)
    cfg = read_cfg(S)
    src, info = resolve(S, cfg["source"])
    total = max(info.get("avail") or 10.0, cfg["trim"]["start"] + cfg["trim"]["length"])
    n = int(min(40, max(2, round(total / 0.5))))
    key = "strip" + G._cache_key(src, 0, total, {"n": n}, "strip")
    cache = _cache(S)
    out = cache.path(key, "png")
    if not os.path.isfile(out):
        os.makedirs(cache.dir, exist_ok=True)
        G.make_strip(src, total, n, out, _work(S))
        cache.trim()
    return {"ok": True, "path": out, "n": n}


def op_cancel(S, a):
    rt(S)["make"].cancel()
    return {"ok": True}


def op_poll(S, a):
    r = rt(S)
    return {"ok": True, "job": _job_json(r["make"]), "aux": _job_json(r["aux"])}


def op_clear_job(S, a):
    r = rt(S)
    if not r["make"].running():
        r["make"].state = {"state": "idle"}
    return {"ok": True}


def _item(S, iid):
    it = next((i for i in read_history(S) if i["id"] == iid), None)
    if it is None:
        raise Bad("That GIF is not in this video's exports any more.")
    return it


def op_file(S, a):
    """Absolute path of one export (path-safe) for the page's download / preview link."""
    _need(S)
    it = _item(S, a.get("id"))
    kind = "mp4" if a.get("kind") == "mp4" else "gif"
    p = store.safe_join(S.dir, it[kind])
    if not os.path.isfile(p):
        raise Bad("That file is missing from exports.")
    return {"ok": True, "path": p, "name": os.path.basename(p), "bytes": os.path.getsize(p)}


def op_delete(S, a):
    _need(S)
    S._need()
    it = _item(S, a.get("id"))
    for k in ("gif", "mp4"):
        try:
            os.remove(store.safe_join(S.dir, it[k]))
        except OSError:
            pass
    _write_history(S, [i for i in read_history(S) if i["id"] != it["id"]])
    return {"ok": True, **state(S, S.root, {"full": True})}


# ------------------------------------------------------------------ presets
def op_preset(S, a):
    act, name = a.get("action"), str(a.get("name") or "").strip()[:60]
    if act == "save":
        if not name:
            raise Bad("Give the preset a name.")
        s = G.clean_settings(a.get("settings"))
        s.pop("mode", None)
        store.save_preset(S.shared, "gif", name, s)
    elif act == "delete":
        try:
            store.delete_preset(S.shared, "gif", name)
        except OSError:
            raise Bad("That preset is already gone.")
    else:
        raise Bad("Unknown preset action.")
    return {"ok": True, "saved": _names(S)}


# ------------------------------------------------------------------ Library and Use in this video
def op_library_check(S, a):
    _need(S)
    it = _item(S, a.get("id"))
    cfg_src = it["source"]
    _src, info = resolve(S, cfg_src) if cfg_src else (None, {"media_ids": []})
    lic = inherit(S, info)
    dup = None
    try:
        r = LIB.check_upload(S.shared, os.path.join(S.dir, it["gif"]))
        dup = r["duplicate"]
    except LIB.LibraryError as e:
        raise Bad(str(e))
    return {"ok": True, "licence": lic, "duplicate": dup and {"id": dup["id"], "name": dup["name"]}, "name": it["name"]}


def op_library_save(S, a):
    _need(S)
    it = _item(S, a.get("id"))
    src = it["source"]
    _s, info = resolve(S, src) if src else (None, {"media_ids": []})
    lic = inherit(S, info)
    fields = dict(lic["fields"]) if lic["known"] else {}
    for k, v in (a.get("fields") or {}).items():
        if not lic["known"] and k in ("licence", "source", "author", "title", "source_url", "licence_note", "ai_tool"):
            fields[k] = v
    fields["name"] = str(a.get("name") or it["name"])[:80]
    try:
        if not a.get("duplicate_ok"):
            chk = LIB.check_upload(S.shared, os.path.join(S.dir, it["gif"]))
            if chk["duplicate"]:
                return {"ok": True, "duplicate": {"id": chk["duplicate"]["id"], "name": chk["duplicate"]["name"]}}
        row = LIB.add(S.shared, os.path.join(S.dir, it["gif"]), it["name"] + ".gif", fields)
    except LIB.LibraryError as e:
        return {"ok": False, "error": str(e), "need_licence": not lic["known"]}
    return {"ok": True, "saved": {"id": row["id"], "name": row["name"], "licence": row["licence"]}}


def op_use(S, a):
    """The MP4 copy on a beat (as a looping clip). Same replace / keep-both rule as every other way of getting media in."""
    _need(S)
    S._need()
    it = _item(S, a.get("id"))
    beat = int(a.get("beat") or 0)
    if not any(b.id == beat for b in S.beats()):
        raise Bad(f"The script has no beat {beat}.")
    mp4 = store.safe_join(S.dir, it["mp4"])
    if not os.path.isfile(mp4):
        raise Bad("The MP4 copy is missing from exports. Make the GIF again.")
    src = it["source"]
    _s, info = resolve(S, src) if src else (None, {"media_ids": []})
    lic = inherit(S, info)
    if not lic["known"]:
        raise Bad("This GIF came from an upload, so its licence is not known. Save it to the Library first, with a licence, then use the Library file.")
    fields = LIB.origin_fields({**lic["fields"], "name": it["name"], "title": lic["fields"].get("title") or it["name"], "kind": "video"})
    if lic.get("ai_class") and lic["ai_class"] != "none" and fields.get("origin") != "own":
        fields["ai_class"] = lic["ai_class"]
    cs, _c = SA._row(S, beat)

    def how(target, replacing):
        e = S.attach_media(target, mp4, replace=False, orig_name=it["name"] + ".mp4", **fields)
        try:
            S.adjust_beat(target, media_mode="loop")
        except ValueError:
            pass
        return e
    try:
        return SA._attach(S, beat, how, a, cs)
    except (M.MediaError, ValueError) as e:
        return {"ok": False, "error": str(e)}


# ------------------------------------------------------------------ JSON tab, Ask AI, reset
def doc_of(cfg):
    return {"source": cfg["source"], "trim": cfg["trim"], "settings": cfg["settings"], "target_mb": cfg["target_mb"]}


def op_json_check(S, a):
    try:
        d = json.loads(a.get("text") or "")
    except ValueError as e:
        return {"ok": True, "valid": False, "errors": [{"path": "", "msg": f"Not valid JSON: {e}"}]}
    return {"ok": True, **check_doc(S, d)}


def check_doc(S, d):
    errs = []
    if not isinstance(d, dict):
        return {"valid": False, "errors": [{"path": "", "msg": "The document must be an object."}]}
    for k in d:
        if k not in ("source", "trim", "settings", "target_mb"):
            errs.append({"path": k, "msg": "Unknown field. Allowed: source, trim, settings, target_mb."})
    try:
        G.clean_settings(d.get("settings"))
    except G.GifError as e:
        errs.append({"path": "settings", "msg": str(e)})
    for k in (d.get("settings") or {}):
        if k not in G.DEFAULTS:
            errs.append({"path": f"settings.{k}", "msg": "Unknown setting."})
    t = d.get("trim")
    if t is not None:
        try:
            G.clean_trim((t or {}).get("start", 0), (t or {}).get("length", 1), None)
        except G.GifError as e:
            errs.append({"path": "trim", "msg": str(e)})
    if d.get("source") is not None and not (isinstance(d["source"], dict) and d["source"].get("type") in ("beat", "anim", "pictures", "upload", "draft", "library")):
        errs.append({"path": "source", "msg": "source.type must be beat, anim, pictures, upload, draft or library."})
    return {"valid": not errs, "errors": errs}


def op_json_apply(S, a):
    try:
        d = json.loads(a.get("text") or "")
    except ValueError as e:
        raise Bad(f"Not valid JSON: {e}")
    r = check_doc(S, d)
    if not r["valid"]:
        raise Bad(r["errors"][0]["msg"])
    out = {}
    for k in ("source", "trim", "settings", "target_mb"):
        if k in d:
            out[k] = d[k]
    return op_set(S, out)


def op_reset(S, a):
    cfg = read_cfg(S)
    cfg["settings"] = dict(G.DEFAULTS)
    cfg["target_mb"] = TARGET_MB
    write_cfg(S, cfg)
    return {"ok": True, **state(S, S.root, {"full": True})}


def ai_text(S):
    keys = ", ".join(f"{k} = {' | '.join(map(str, v))}" for k, v in (("width", G.WIDTHS), ("fps", G.FPS), ("colors", G.COLORS), ("dither", list(G.DITHERS)), ("palette", list(G.PALETTES)), ("mode", G.MODES)))
    return ("GIF STUDIO SETTINGS (format 1). Reply with ONE JSON object, nothing else.\n"
            '{"source": {"type": "beat", "beat": 8}, "trim": {"start": 1.4, "length": 3.0}, "settings": {"width": 480, "fps": 12, "colors": 256, "dither": "bayer", "palette": "clip", "loop": true, "mode": "loop"}, "target_mb": 5}\n'
            f"Allowed: {keys}. loop = true or false. source.type = beat (a clip of beat N), anim (the card or diagram of beat N), pictures ({{\"ids\": [\"m1\"], \"seconds\": 1.5}}), draft ({{\"file\": \"draft.mp4\"}}). "
            f"An upload cannot be written here (choose the file in the studio). trim.length is at most {G.MAX_SECONDS:g} s. A GIF over {G.MAX_BYTES // 1048576} MB is refused. "
            "Bigger width, fps and colours look better and make a bigger file; the estimate shows the size. Mode: loop, pingpong (forward then back) or reverse.")


def op_ai(S, a):
    return {"ok": True, "text": ai_text(S)}


def act(S, root, a):
    op = (a or {}).get("op") or "state"
    fn = globals().get("op_" + op) if op != "state" else (lambda S_, a_: state(S_, root, a_))
    if fn is None or op.startswith("_"):
        return {"ok": False, "error": f"Unknown action {op!r}."}
    try:
        return fn(S, a)
    except (Bad, G.GifError, store.DamagedFile) as e:
        return {"ok": False, "error": str(e)}
    except OSError as e:
        return {"ok": False, "error": f"Not saved: {e.strerror or e}"}
    except ValueError as e:
        return {"ok": False, "error": str(e)}
