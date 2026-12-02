"""Words-first document view prototype (fake data). Run: python3 app.py [port]"""
import gradio as gr, json, os, sys, time, random, copy

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
STATE_F = os.path.join(HERE, "state.json")
POOL = json.load(open(os.path.join(ASSETS, "index.json")))  # 14 real PD thumbs (<=300 px)
BYFILE = {m["file"]: m for m in POOL}

# [placeholder] paragraphs 7-10 are invented, not researched text.
PARAS = [
    "Roman aqueducts moved water by gravity alone.",
    "Most of the channel ran underground, with a gentle, constant slope.",
    "Where a valley blocked the way, engineers built arches to carry the water across.",
    "Some aqueducts crossed valleys another way: lead pipes ran down one side and up the other.",
    "Water pressure pushed the water back up, in what is called an inverted siphon.",
    "Many of these structures still stand today.",
    "Rome's major aqueducts fed fountains, baths and private houses. The oldest ran almost entirely underground.",
    "Surveyors checked the fall of the channel with a levelling tool called a chorobates.",
    "Maintenance crews cleared mineral deposits from the channel and repaired leaks.",
    "Today, travellers can still walk beside the arches of the Pont du Gard.",
]
PLACEHOLDER = {6, 7, 8, 9}  # 0-based paragraph indexes

def B(para, phrase, kind, pick=None, status="ok", flags=(), dur=4.0, cands=None, **kw):
    return dict(para=para, phrase=phrase, kind=kind, pick=pick, status=status, flags=[dict(by=b, text=t) for b, t in flags],
                dur=dur, cands=cands or [], note="", **kw)

BEATS = [
    B(0, None, "picture", 0, dur=3.6, cands=["w0.jpg", "w1.jpg", "w8.jpg", "c1.jpg", "w6.jpg", "c0.jpg"]),
    B(1, None, "picture", 1, "stale", [("app", "Paragraph text was edited after this pick; check it still fits.")], 4.4,
      ["w4.jpg", "w5.jpg", "w6.jpg", "c3.jpg", "w8.jpg", "a2.jpg"]),
    B(1, "gentle, constant slope", "diagram", dur=8.0, diagram="slope"),
    B(2, None, "picture", 0, dur=4.8, cands=["w3.jpg", "w2.jpg", "c2.jpg", "w1.jpg", "w8.jpg", "c1.jpg"]),
    B(2, "engineers built arches", "picture", None, "needs_pick", [("app", "No pick yet: 6 candidates found.")], 4.2,
      ["w8.jpg", "w2.jpg", "w1.jpg", "c2.jpg", "c0.jpg", "w3.jpg"]),
    B(3, None, "diagram", dur=9.0, diagram="siphon"),
    B(4, None, "card", dur=3.0, card=dict(title="Inverted siphon", sub="Pressure pushes water back up")),
    B(5, None, "picture", 0, dur=3.2, cands=["w2.jpg", "w1.jpg", "w3.jpg", "w8.jpg", "c1.jpg", "w6.jpg"]),
    B(5, "still stand today", "picture", 0, "flagged",
      [("AI", "Source is an 1880-1910 photograph; narration says 'today'. A modern photo would match better."),
       ("AI", "Same Segovia arches already used in beat 1.")], 3.0,
      ["w1.jpg", "w0.jpg", "w2.jpg", "w8.jpg", "c0.jpg", "w3.jpg"]),
    B(6, None, "picture", 0, dur=4.6, cands=["c1.jpg", "w7.jpg", "w8.jpg", "c0.jpg", "w4.jpg", "c3.jpg"]),
    B(6, "The oldest ran", "picture", None, "needs_pick", [("app", "No pick yet: 4 candidates found.")], 3.9,
      ["w6.jpg", "c3.jpg", "w5.jpg", "w4.jpg", "c0.jpg", "a2.jpg"]),
    B(7, None, "card", dur=3.4, card=dict(title="Chorobates", sub="Roman levelling table")),
    B(8, None, "picture", 0, "ok", [("AI", "Low resolution source (under 1000 px wide); fine for a 3 s beat.")], 3.7,
      ["c2.jpg", "c3.jpg", "w6.jpg", "w4.jpg", "w8.jpg", "c0.jpg"]),
    B(9, None, "picture", 0, dur=4.1, cands=["w3.jpg", "w8.jpg", "c1.jpg", "w2.jpg", "w0.jpg", "c2.jpg"]),
]

def fresh():
    beats = copy.deepcopy(BEATS)
    for i, b in enumerate(beats):
        b["id"] = i + 1
        ws = PARAS[b["para"]].split(" ")
        b["start"] = 0
        if b["phrase"]:
            ph = b["phrase"].split(" ")
            b["start"] = next(k for k in range(len(ws)) if [w.strip(".,:") for w in ws[k:k + len(ph)]] == [w.strip(".,:") for w in ph])
    return dict(beats=beats, undo=[], ui=dict(sel=None, review=False))

S = json.load(open(STATE_F)) if os.path.exists(STATE_F) else fresh()
def save(): json.dump(S, open(STATE_F, "w"))

def view(b):
    d = dict(b)
    d["cands"] = [dict(f=f, **{k: BYFILE[f][k] for k in ("title", "source", "licence")}) for f in b["cands"]]
    return d

def summary():
    bs = S["beats"]
    return dict(reviewed=sum(b["status"] == "reviewed" for b in bs), total=len(bs), undo=len(S["undo"]))

def get_state(_=None):
    return dict(paras=PARAS, placeholder=sorted(PLACEHOLDER), beats=[view(b) for b in S["beats"]], ui=S["ui"],
                assets_dir=ASSETS, **summary())

def act(a):
    """One dispatcher: op in pick|kind|approve|flag|undo|note|search|ui|reset. Always returns the changed beat + counters."""
    global S
    op = a["op"]
    if op == "reset":
        S = fresh(); save(); return get_state()
    if op == "ui":
        S["ui"].update(a["ui"]); save(); return dict(**summary())
    if op == "undo":
        if not S["undo"]: return dict(msg="Nothing to undo", **summary())
        snap = S["undo"].pop(); i = snap["id"] - 1; S["beats"][i] = snap; save()
        return dict(beat=view(snap), msg=f"Undid last change on beat {snap['id']}", **summary())
    b = S["beats"][a["id"] - 1]
    if op == "note":  # not undoable, cheap
        b["note"] = a["note"][:500]; save(); return dict(**summary())
    S["undo"].append(copy.deepcopy(b)); S["undo"] = S["undo"][-50:]
    msg = ""
    if op == "pick":
        b["pick"] = a["cand"]; b["kind"] = "picture"
        b["status"] = "ok"; b["flags"] = [f for f in b["flags"] if f["by"] == "AI"]
        msg = f"Beat {b['id']}: picked candidate {a['cand'] + 1}"
    elif op == "kind":
        b["kind"] = a["kind"]; b.setdefault("diagram", "slope"); b.setdefault("card", dict(title="Title", sub=""))
        b["status"] = "needs_pick" if b["kind"] == "picture" and b["pick"] is None else "ok"
        msg = f"Beat {b['id']}: now a {a['kind']}"
    elif op == "approve":
        if b["kind"] == "picture" and b["pick"] is None: S["undo"].pop(); return dict(msg=f"Beat {b['id']} has no pick; cannot approve", **summary())
        b["status"] = "reviewed"; msg = f"Beat {b['id']} approved"
    elif op == "flag":
        b["status"] = "flagged"
        if not any(f["by"] == "you" for f in b["flags"]): b["flags"].append(dict(by="you", text="Flagged by you in review."))
        msg = f"Beat {b['id']} flagged"
    elif op == "search":
        time.sleep(0.5)  # fake latency
        cur = b["cands"][b["pick"]] if b["pick"] is not None else None
        rest = [m["file"] for m in POOL if m["file"] != cur]; random.shuffle(rest)
        b["cands"] = ([cur] if cur else []) + rest[:6 - bool(cur)]
        if cur: b["pick"] = 0
        msg = f"Beat {b['id']}: new candidates"
    save()
    return dict(beat=view(b), msg=msg, **summary())

if __name__ == "__main__":
    css = open(os.path.join(HERE, "page.css")).read()
    js = "const CSS=%s;\n" % json.dumps(css) + open(os.path.join(HERE, "page.js")).read()
    with gr.Blocks(title="Voice Studio - words-first proto", fill_width=True) as demo:
        gr.HTML('<div id="wf-root"></div>', js_on_load=js, server_functions=[get_state, act], apply_default_css=False)
    demo.launch(server_port=int(sys.argv[1]) if len(sys.argv) > 1 else 7860, allowed_paths=[ASSETS], show_error=True,
                css="footer{display:none!important}body,.gradio-container{background:#171614!important;margin:0!important;padding:0!important;max-width:none!important}.gradio-container>.main,.gradio-container .wrap{padding:0!important;gap:0!important}")
