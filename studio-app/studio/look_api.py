"""Look step backend (v3-07, no Gradio): one act() for the Look page (static/look_page.js). Every action answers at once and never calls a paid or external tool: prompts are only BUILT (looks.build) and shown/copied.
State lives on the server (saved looks in <shared>/styles/looks/, the video's look.json); the page keeps only its drawing state. Writes are atomic (looks.txn) and queued for Drive by the session."""
import hashlib
import os

from . import looks as L, steps

MAX_LOOKS = 200


class Bad(ValueError):
    pass


def _need(S):
    if not S.dir:
        raise Bad("Open or create a video first.")


def _aspect(S):
    try:
        return S.get("render").aspect
    except Exception:
        return "16:9"


def _beats(S):
    try:
        return S.beats()
    except Exception:
        return []


def _sig(S):
    """Cheap change signature (look.json + the saved-looks folder): a poll that sends it back gets no body."""
    parts = []
    for p in (os.path.join(S.dir, L.FILE), L.looks_dir(S.shared)):
        try:
            parts.append(f"{os.path.getmtime(p)}:{os.path.getsize(p) if os.path.isfile(p) else len(os.listdir(p))}")
        except OSError:
            parts.append("-")
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:10]


def _thumb(lk):
    return {"palette": lk["palette"], "medium": lk["medium"], "lighting": lk["lighting"], "grain": lk["grain"]}


def state(S, root):
    _need(S)
    r = L.read_video(S.dir)
    data = r["data"]
    ch = None if r["damaged"] else data.get("chosen")
    saved, bad = L.list_saved(S.shared)
    used = L.used_counts(S.root)
    have = {x["id"] for x in saved}
    todo = [x for x in L.starter_looks() if x["id"] not in have]          # v3-24 L4: starters stay in the list until they are saved (by choosing them); the saved ones come first
    starters = bool(todo)
    rows = []
    for x, st in [(x, False) for x in saved] + [(x, True) for x in todo]:
        rows.append({"id": x["id"], "name": x["name"], "medium": x["medium"], "starter": st, **_thumb(x), "used": used.get(x["id"], 0),
                     "chosen": bool(ch and ch.get("id") == x["id"]), "avoid_n": len(x.get("avoid") or [])})
    beats = _beats(S)
    p = S.project or {}
    paras = [q["text"] for q in (p.get("paragraphs") or [])]
    cur = ch["look"] if ch else None
    pre = {}
    if cur:
        for k, v in L.resolve(cur, S.shared).items():
            pre[k] = {"from": v["from"], "lines": len([x for x in v["text"].splitlines() if x.strip()])}          # the preamble TEXT never goes to this page (R13)
    stale = L.stale_copies(S) if cur else []
    fd = steps.derive(steps.facts_open(S))
    look_step = next(s for s in fd["steps"] if s["key"] == "look")
    return {"ok": True, "open": True, "title": p.get("title", ""), "topic": (p.get("title", "") + (" · " + " ".join(paras[:1])[:140] if paras else "")), "era": r["era"], "damaged": r["damaged"],
            "banner": (not r["era"]) and not (ch and ch.get("id")) and not data.get("banner_done"),
            "chosen": None if not ch else {"id": ch.get("id"), "name": ch.get("name"), "look": ch["look"], "at": ch.get("at"), "has_base": bool(ch.get("base"))},
            "done": bool(ch and ch.get("id")), "step": {"state": look_step["state"], "unlocked": look_step["unlocked"], "reason": look_step["reason"]},
            "saved": rows, "starters": starters, "bad_files": bad, "changed": L.saved_changed(S) if ch else {"state": "none", "diff": []}, "wdiff": L.working_diff(S),
            "rules_changed": L.rules_changed(S), "block": L.look_block(cur) if cur else "", "pre": pre, "stale": {"copies": len(data.get("copies") or {}), "stale": len(stale), "keys": stale[:50]},
            "proposals": data.get("proposals") or [], "beats": len(beats), "aspect": _aspect(S), "sig": _sig(S), "limits": {"palette": [3, 6], "avoid": 12, "name": 60, "description": 240},
            "mediums": L.MEDIUMS, "tools": L.TOOLS, "tool_label": L.TOOL_LABEL}


def _fields(look):
    return {k: look[k] for k in L.FIELDS if k in look}


def _prompts(S, look, tool, which, beat_pick, templates=None):
    beats = _beats(S)
    if not beats:
        raise Bad("This video has no beats yet, so there is no text to test with.")
    asp = _aspect(S)
    n = len(beats)
    if which == "three":
        idx = sorted({0, n // 2, n - 1})
        labels = {0: "first beat", n - 1: "last beat"}
    else:
        want = int(beat_pick or 3)
        idx = [min(max(want, 1), n) - 1]
        labels = {}
    out = []
    for i in idx:
        b = beats[i]
        pr = L.build(look, tool, b.text, asp, S.shared, b.id, templates)
        pr["segments"] = [{**g, "text": ""} if g["kind"] == "hidden" else g for g in pr["segments"]]          # the page gets the structure only; the hidden words are in `clipboard` (copied, never drawn: R13)
        out.append({**pr, "beat": b.id, "label": labels.get(i, "middle beat" if which == "three" else f"beat {b.id}"), "len": len(pr["clipboard"])})
    return out


def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if op == "state":
            _need(S)
            if a.get("sig") and a["sig"] == _sig(S) and not a.get("force"):
                return {"ok": True, "same": True}
            return state(S, root)
        _need(S)
        if op == "choose":
            lid = a.get("id")
            st = [x for x in L.starter_looks() if x["id"] == lid]
            if st and lid not in {x["id"] for x in L.list_saved(S.shared)[0]}:          # a starter is saved as a real look the first time it is chosen
                lid = L.save_saved(S.shared, {k: st[0][k] for k in L.FIELDS if k in st[0]}, st[0]["id"])
            L.choose(S, lid)
            return {"ok": True, **state(S, root)}
        if op == "new":
            L.choose(S, None, L.blank_look())
            return {"ok": True, **state(S, root)}
        if op == "apply":
            L.set_working(S, a.get("look"))
            return {"ok": True, **state(S, root)}
        if op == "reset":
            L.reset_working(S)
            return {"ok": True, **state(S, root)}
        if op == "save_new":
            if len(L.list_saved(S.shared)[0]) >= MAX_LOOKS:
                raise Bad(f"There are {MAX_LOOKS} saved looks already. Delete one in Styles first.")
            lid = L.save_working_as_new(S, (a.get("name") or "").strip() or None)
            return {"ok": True, "id": lid, **state(S, root)}
        if op == "update_saved":
            L.update_from_saved(S)
            return {"ok": True, **state(S, root)}
        if op == "accept_rules":
            L.accept_rules(S)
            return {"ok": True, **state(S, root)}
        if op == "start_over":
            L.keep_damaged(S)
            L.init_video(S)
            return {"ok": True, **state(S, root)}
        if op == "banner_done":
            L.txn(S, lambda d: d.__setitem__("banner_done", True))
            return {"ok": True, **state(S, root)}
        if op == "check":
            r = L.parse_text(a.get("text"))
            return {"ok": True, **r}
        if op == "paste":
            r = L.parse_text(a.get("text"))
            if r["errors"] or not r["looks"]:
                return {"ok": True, "applied": False, **r}
            if len(r["looks"]) > 1:
                L.txn(S, lambda d: d.__setitem__("proposals", (r["looks"] + (d.get("proposals") or []))[:9]))
                return {"ok": True, "applied": True, "proposed": len(r["looks"]), **r, "state": state(S, root)}
            if L.snapshot(S) is None:
                L.choose(S, None, r["looks"][0])
            else:
                L.set_working(S, r["looks"][0])
            return {"ok": True, "applied": True, **r, "state": state(S, root)}
        if op == "propose_use":
            i = int(a.get("i", -1))
            props = L.read_video(S.dir)["data"].get("proposals") or []
            if not 0 <= i < len(props):
                raise Bad("That proposal is gone.")
            lid = L.save_saved(S.shared, props[i])
            L.choose(S, lid)
            L.txn(S, lambda d: d.__setitem__("proposals", [p for j, p in enumerate(d.get("proposals") or []) if j != i]))
            return {"ok": True, **state(S, root)}
        if op == "propose_dismiss":
            i = int(a.get("i", -1))
            L.txn(S, lambda d: d.__setitem__("proposals", [p for j, p in enumerate(d.get("proposals") or []) if j != i]))
            return {"ok": True, **state(S, root)}
        if op == "instructions":
            n = 3 if int(a.get("count") or 1) == 3 else 1
            t = L.ai_instructions(S, n)
            return {"ok": True, "text": t, "lines": len(t.splitlines()), "hidden_lines": len(L.pre_mod.texts(S.shared)["strict_json"].splitlines())}
        if op == "test":
            ch = L.snapshot(S)
            if not ch:
                raise Bad("Choose or create a look first.")
            tool = a.get("tool") or "image"
            if tool not in L.TOOLS:
                raise Bad("Unknown tool.")
            return {"ok": True, "prompts": [{k: v for k, v in p.items() if k not in ("hidden",)} for p in _prompts(S, ch["look"], tool, a.get("which") or "one", a.get("beat"))], "tool": tool}
        if op == "copied":
            tool = a.get("tool") or "image"
            if tool not in L.TOOLS:
                raise Bad("Unknown tool.")
            L.note_copied(S, tool, "look-test:" + tool)
            return {"ok": True, "stale": len(L.stale_copies(S))}
        if op == "compare":
            ch = L.snapshot(S)
            tool = a.get("tool") or "image"
            out = []
            for key in ("a", "b"):
                lid = a.get(key)
                look = ch["look"] if (lid == "__video__" and ch) else (_fields(L.get_saved(S.shared, lid)) if lid else None)
                if look is None:
                    raise Bad("Pick two looks to compare.")
                p = _prompts(S, look, tool, "one", a.get("beat"))[0]
                out.append({"id": lid, "name": look["name"], "visible": p["visible"], "segments": p["segments"], "hidden_lines": p["hidden_lines"], "block": L.look_block(look), "palette": look["palette"], "medium": look["medium"], "lighting": look["lighting"], "grain": look["grain"]})
            return {"ok": True, "sides": out}
        if op == "delete":
            lid = a.get("id")
            n = L.used_counts(S.root).get(lid, 0)
            if n and not a.get("confirm"):
                return {"ok": False, "need_confirm": True, "used": n, "error": f"{n} video{'s' if n != 1 else ''} use this look. They keep their own copy. Delete anyway?"}
            L.delete_saved(S.shared, lid)
            return {"ok": True, **state(S, root)}
        raise Bad(f"unknown action {op!r}")
    except Bad as e:
        return {"ok": False, "error": str(e)}
    except (ValueError, OSError) as e:
        return {"ok": False, "error": human(e)}


def human(e):
    r = str(e).lower()
    if any(k in r for k in ("no space left", "errno 28", "read-only file system", "errno 30", "permission denied")):
        return "Not saved: the disk is full or not writable. Free some space, then retry. Nothing was changed."
    return str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}"
