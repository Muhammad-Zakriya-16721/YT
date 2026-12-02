"""A7: Search and Picks handlers with a real Session and a fake slow finder (no browser): progress, cancel, busy messages, only-missing search, re-search with confirm,
viewer with auto-rebuilt sheet, choose/clear/extra picks, states, chips, pick warnings, next-needing-pick, picks packet."""
import json, os, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import assets, finder, net, ui_text as U, visuals_ctl as V
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.visual import state as ST

HERE = os.path.dirname(os.path.abspath(__file__))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def aligner(path, ws): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
SET = {"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
def wait(cond, t=10):
    end = time.time() + t
    while time.time() < end:
        if cond(): return True
        time.sleep(0.01)
    raise AssertionError("timeout")
def cand(b, k, **kw): return {"source": "wikimedia", "id": f"File:c{b}_{k}.jpg", "url": f"https://upload.wikimedia.org/c{b}_{k}.jpg", "page_url": f"https://commons.wikimedia.org/wiki/File:c{b}_{k}.jpg",
                              "title": f"Aqueduct {b}.{k}", "creator": "Ann", "date": "1890", "licence": "PD", "credit": "", "thumb": "https://x/t.jpg", "width": 2000, "height": 1300, **kw}
gate, searched = threading.Event(), []
def fake_find(todo, sources, get=None, **k):
    b = todo[0]; searched.append(b["id"])
    if gate_on[0] and len(searched) > 1: assert gate.wait(10)                      # the first beat of a run passes, later ones wait for the gate
    return {b["id"]: [cand(b["id"], 1), cand(b["id"], 2, width=500, height=300)]}, {"wikimedia": net.status_ok()}
gate_on = [False]; sheets = []
finder.find = fake_find
def fake_sheet(b, c, path, get=None, **k): sheets.append(b["id"]); os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "wb").write(b"png")
finder.contact_sheet = fake_sheet
assets.SEARCHERS = {"wikimedia": lambda q, n=12, get=None: []}

S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S.new_video("History", 1, "V1", DEMO, "narrator", settings=SET)
bs = S.beats(); I = [b.id for b in bs]; N = len(I)
def rec(b, **kw): return {"beat": b.id, "sha": b.sha, "show": "picture", "queries": [f"q{b.id}"], **kw}
plan = {"beats": [rec(bs[0]), rec(bs[1]), {"beat": bs[2].id, "sha": bs[2].sha, "show": "card", "card": {"title": "T", "text": "x"}}] + [rec(b) for b in bs[3:]]}
V.apply_plan(S, json.dumps(plan))
def chip(step): return {s: (g, w) for s, g, w in V.chips(S)}[step]
assert chip("search") == ("▲", f"{N - 1} to search") and chip("picks") == ("○", f"0 of {N - 1} picked"), (chip("search"), chip("picks"))
assert V.picks_rows(S)[0][0][1].startswith("○ needs search")

# ---- search: only beats without results; progress; the busy messages; cancel
gate_on[0] = True
msg = V.search_start(S); assert msg.level == "info" and f"Searching {N - 1} beats" in msg.text, msg
wait(lambda: S.search_state()["done"] == 1)
prog, rows, notes, running = V.search_view(S); assert running and "(2 of " in prog and "1 done" in prog, prog
assert chip("search")[1].startswith("searching")
try: S.compile_visuals()
except ValueError as e: assert U.from_exception(e).level == "warn" and U.from_exception(e).text.startswith("busy"), e
assert V.search_start(S).text.startswith("busy"), "second start is refused with a message"
assert V.choose(S, I[0], 1).text.startswith("busy") and V.unpick(S, I[0]).text.startswith("busy")             # picks wait for the search
assert V.search_cancel(S).level == "info" and S.search_state()["cancelling"]
gate.set(); wait(lambda: not S.search_state()["state"] == "running")
s = S.search_state(); assert s["state"] == "cancelled" and 0 < s["done"] < N - 1, s
assert "cancelled" in V.search_view(S)[0] and V.search_cancel(S).text == "No search is running."
# search again: only the missing beats; nothing left to search -> info
gate_on[0] = False; gate.clear(); done_before = set(map(str, S.search_state()["searched"])); searched.clear()
assert V.search_start(S).level == "info"; wait(lambda: S.search_state()["state"] == "done")
assert not (set(searched) & {int(x) for x in done_before}) and sorted(set(searched) | {int(x) for x in done_before}) == [i for i in I if i != I[2]], searched
assert V.search_start(S).text == "All picture beats already have picks, or the plan has none."
assert chip("search") == ("✔", "done") and chip("picks")[0] == "▲" and chip("picks")[1] == f"{N - 1} need a pick"

# ---- viewer: sheet exists; a missing sheet is rebuilt automatically (decision 12); candidate rows
sheets.clear(); p = os.path.join(S.dir, "visual", "sheets", f"contact_{I[0]}.png"); (os.path.exists(p) and os.remove(p))
sheet, rows, head, err = V.viewer(S, I[0]); assert err is None and sheet == p and os.path.exists(p) and sheets == [I[0]], sheets
assert rows[0] == [f"{I[0]}.1", f"Aqueduct {I[0]}.1", "Ann", "1890", "PD", "2000x1300", "", f"[open](https://commons.wikimedia.org/wiki/File:c{I[0]}_1.jpg)"] and len(rows) == 2
assert "needs pick" in head and bs[0].text in head
assert V.viewer(S, I[2])[0] is None and V.viewer(S, 999)[3].level == "error"                                    # a card beat has no sheet; unknown beat -> message
# ---- choose / extra / clear / limits, pick warnings, states
assert V.choose(S, I[0], 1).text == f"Beat {I[0]}: picked {I[0]}.1." and S.sections["visual_plan"].beats[0].picks == [f"{I[0]}.1"] and not S.can_undo_plan()
assert V.choose(S, I[0], 2, add=True).level == "ok" and S.sections["visual_plan"].beats[0].picks == [f"{I[0]}.1", f"{I[0]}.2"]
assert V.choose(S, I[0], 7).level == "error" and "not one of beat" in V.choose(S, I[0], 7).text
assert V.choose(S, I[2], 1).level == "error" and "card" in V.choose(S, I[2], 1).text
w = V.pick_warnings(S); assert f"beat {I[0]}: pick {I[0]}.2 is 500x300" in w and w.startswith("- ▲")
assert S.beat_states()[I[0]].state == ST.OK and V.picks_rows(S)[0][0][1] == "✔ ok" and V.picks_rows(S)[0][0][2] == f"{I[0]}.1, {I[0]}.2"
assert V.unpick(S, I[0]).level == "info" and S.sections["visual_plan"].beats[0].picks == [] and S.beat_states()[I[0]].state == ST.NEEDS_PICK
for k in range(1, 5): V.choose(S, I[0], 1 if k == 1 else 2, add=True)
assert len(S.sections["visual_plan"].beats[0].picks) == 2                                                        # duplicates collapse; max 4 is enforced by the plan
V.unpick(S, I[0])
# next beat needing a pick wraps around; None when none
assert V.next_needing_pick(S, 0) == I[0] and V.next_needing_pick(S, I[0]) == I[1] and V.next_needing_pick(S, I[-1]) == I[0]
V.unpick(S, I[0])
for b in [x for x in I if x != I[2]]: V.choose(S, b, 1)
assert V.next_needing_pick(S, 0) is None and chip("picks") == ("✔", "all picked")
# ---- picks packet: beats needing picks only (none now) / after clearing
assert "beats needing picks: none (0 of" in V.picks_packet(S)[0]
V.unpick(S, I[1]); pk = V.picks_packet(S)[0]; assert f"beats needing picks: {I[1]} (1 of {N})" in pk and pk.count("UNTRUSTED") == 2 and f"{I[1]}.1 | Aqueduct {I[1]}.1" in pk

# ---- re-search with confirm: a picked beat is NOT searched until confirmed, and its pick is cleared
V.choose(S, I[1], 1); searched.clear()
msg, confirm = V.research_beat(S, I[1], False); assert confirm and msg.level == "warn" and f"{I[1]}.1" in msg.text and searched == [] and S.sections["visual_plan"].beats[1].picks == [f"{I[1]}.1"]
msg, confirm = V.research_beat(S, I[1], True); assert not confirm and msg.level == "info"; wait(lambda: S.search_state()["state"] == "done")
assert searched == [I[1]] and S.sections["visual_plan"].beats[1].picks == [] and S.search_state()["searched"] == [I[1]]
msg, confirm = V.research_beat(S, I[1], False); assert not confirm and msg.text == f"Searching beat {I[1]}..."; wait(lambda: S.search_state()["state"] == "done")   # no pick now: no confirm needed
assert V.research_beat(S, 999, True)[0].level == "error"

# ---- stale search: script text changes after the search -> note + state
S.apply_paste(json.dumps({"section": "script", "data": {"title": "V1", "paragraphs": [DEMO[0] + " Extra words here."] + DEMO[1:]}}))
prog, rows, notes, running = V.search_view(S); assert any("Search is stale for beat" in n.text for n in notes), [n.text for n in notes]
# ---- reload: a new browser session sees a running job (same Session object); search_view is pure reads
gate_on[0] = True; gate.clear()
V.apply_plan(S, json.dumps({"beats": [rec(b) for b in S.beats()]}))
searched.clear(); V.search_start(S); wait(lambda: len(searched) > 1 and S.search_state()["state"] == "running")
assert V.search_view(S)[3] is True and chip("search")[1].startswith("searching")
gate.set(); wait(lambda: S.search_state()["state"] != "running")
print("test_ui_a_7 OK")
