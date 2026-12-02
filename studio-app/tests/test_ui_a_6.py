"""A6: Beats and Plan handlers with a real Session (no browser): beats rows and filter, plan packet, apply (diff summary), per-beat error mapping, wrong-section rejection,
undo depth 1, plan text, rail chips, busy/no-video messages."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import spec, ui_text as U, visuals_ctl as V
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
S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))

# ---- no video open: messages, not exceptions
rows, err = V.beats_rows(S); assert rows == [] and err.text == "Open or create a video first."
assert V.apply_plan(S, "{}")[0].text == "Open or create a video first." and V.undo_plan(S).level == "error" and V.plan_text(S) == "" and V.plan_packet(S)[1].level == "error"
assert [c[2] for c in V.chips(S)] == ["open a video"] * len(V.CHIPS)

S.new_video("History", 1, "V1", DEMO, "narrator", settings=SET)
bs = S.beats(); N = len(bs)
# ---- step 1: table, estimate marker, states, filter
rows, err = V.beats_rows(S); assert err is None and len(rows) == N and rows[0][2] == "~0:00" and rows[1][2].startswith("~0:") and rows[0][4] == bs[0].text, rows[:2]
assert all("blocked: no plan yet" in r[3] for r in rows)                                  # no plan: every beat needs it
assert len(V.beats_rows(S, problems_only=True)[0]) == N
pk, err = V.plan_packet(S); assert err is None and pk.startswith("=== PLAN PACKET") and pk.count("id | paragraph | sha | est_s | text") == 1 and f"{N} beats" in pk
assert "WIKIMEDIA CONTACT:" in pk and "@" not in pk
# ---- step 2: apply
def rec(b, **kw): return {"beat": b.id, "sha": b.sha, "show": "card", "card": {"title": "T", "text": "x"}, **kw}
plan = {"beats": [rec(b) for b in bs]}
assert V.plan_text(S) == "" and not S.can_undo_plan()
msg, trows, ai = V.apply_plan(S, json.dumps({"section": "visual_plan", "data": plan}))
assert msg.level == "ok" and msg.text == f"{N} records applied (there was no plan before)." and trows == [] and ai == "", msg
assert json.loads(V.plan_text(S))["data"]["beats"][0]["beat"] == 1 and not S.can_undo_plan()          # first apply: nothing earlier to undo
assert V.beats_rows(S, problems_only=True)[0] == [] and all(r[3].startswith("✔ ok") for r in V.beats_rows(S)[0])
# bare data is accepted in the Plan box, change is summarised
plan2 = {"beats": [rec(b) if b.id != 2 else {**rec(b), "card": {"title": "Changed", "text": "y"}} for b in bs[:-1]]}
msg, *_ = V.apply_plan(S, json.dumps(plan2)); assert msg.text == f"{N - 1} records applied: beats 2 changed; beats {N} removed.", msg.text
assert S.can_undo_plan() and len(S.sections["visual_plan"].beats) == N - 1
# ---- undo depth 1
assert V.undo_plan(S).level == "ok" and len(S.sections["visual_plan"].beats) == N and S.sections["visual_plan"].beats[1].card.title == "T"
assert not S.can_undo_plan() and V.undo_plan(S).level == "error" and "nothing to undo" in V.undo_plan(S).text
# ---- errors: nothing applied, mapped to beat numbers, list for the AI
before = S.sections["visual_plan"].model_dump()
bad = {"beats": [rec(bs[0]), {**rec(bs[1]), "show": "weird"}, {"beat": 9, "sha": "nothex", "show": "picture", "queries": [""]}]}
msg, trows, ai = V.apply_plan(S, json.dumps(bad))
assert msg.level == "error" and "Nothing was applied" in msg.details and S.sections["visual_plan"].model_dump() == before and not S.can_undo_plan()
assert [r[0] for r in trows] == ["Beat 2", "Beat 9", "Beat 9"] and trows[0][1] == "show", trows
assert ai.startswith("visual_plan errors, fix and send the complete corrected JSON:") and "- beat 9 sha:" in ai
# wrong section, empty, not JSON, too big
msg, *_ = V.apply_plan(S, json.dumps({"section": "scene_plan", "data": {"scenes": []}})); assert msg.text == "This box takes visual_plan; that looks like scene_plan." and S.sections["visual_plan"].model_dump() == before
assert V.apply_plan(S, "  ")[0].text == "Paste the AI's JSON first." and V.apply_plan(S, "{nope")[0].text.startswith("Not valid JSON") and "limit" in V.apply_plan(S, "x" * (spec.MAX_PASTE + 1))[0].text
# a multi-section paste does not sneak into the Plan box
msg, *_ = V.apply_plan(S, json.dumps([{"section": "visual_plan", "data": plan}, {"section": "render", "data": {"fps": 24}}])); assert msg.level == "error" and S.get("render").fps != 24
# stale and missing records show per beat
S2 = {"beats": [{**rec(bs[0]), "sha": "0" * 8}] + [rec(b) for b in bs[2:]]}; V.apply_plan(S, json.dumps(S2))
st = S.beat_states(); assert st[1].state == ST.STALE and st[2].state == ST.BLOCKED and "no record" in st[2].detail and st[3].state == ST.OK
assert [r[0] for r in V.beats_rows(S, True)[0]] == [1, 2]
assert dict((s, (g, w)) for s, g, w in V.chips(S))["plan"] == ("▲", "2 to fix") and dict((s, (g, w)) for s, g, w in V.chips(S))["beats"] == ("✔", f"{N} beats")
labels = [l for l, v in V.rail_choices(S)]; assert labels[0].startswith("1  Beats") and "▲ 2 to fix" in labels[1]
print("test_ui_a_6 OK")
