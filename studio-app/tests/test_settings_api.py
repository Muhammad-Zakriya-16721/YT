"""Settings server side: app_prefs / library Inspector sections need no open video, apply to ui_prefs.json / library/settings.json, keep the reserved Storage keys (stored, not changeable),
history lives in the shared folder, prefs_set keeps unknown keys, leave_warn exists, the Connection panel data (server since, Drive copy), and the Wikimedia contact is never in any answer."""
import sys, os, json, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import shell_api as H, schematools as st, settings_api as SA
from studio.session import Session
from studio.jobs import Engine

root = tempfile.mkdtemp(); S = Session(root, lambda proj, d: Engine(proj, d, None, None, None)); act = lambda **a: H.act(S, root, a)
SECRET = "contact-secret@example.invalid"; open(os.path.join(root, "settings.json"), "w").write(json.dumps({"wikimedia_contact": SECRET}))
g = act(op="insp_get", section="app_prefs"); assert g["ok"] and g["video"] == "" and g["value"]["motion"] == "system" and g["value"]["leave_warn"] is True and g["history"] == [] and g["presets"] == [], g
assert g["value"]["storage"] == {"auto_archive": "ask", "video_idle_minutes": 20, "models": {k: {"idle_minutes": 10, "policy": "ask"} for k in ("voice", "checker", "aligner")}, "unload_after_work": False, "backup_reminder": False}   # UPDATED v3-19: keys are live, defaults ask/20/10
v = dict(g["value"], motion="reduce", density="compact", leave_warn=False, quiet=True, listen_speed=1.5)
a = act(op="insp_apply", section="app_prefs", scope="video", value=v, label="Calm"); assert a["ok"], a
assert H.prefs_get(S)["motion"] == "reduce" and H.prefs_get(S)["leave_warn"] is False and H.prefs_get(S)["listen_speed"] == 1.5
raw = json.load(open(os.path.join(root, "ui_prefs.json"))); assert raw["storage"]["video_idle_minutes"] == 20 and raw["quiet"] is True
assert len(a["history"]) == 1 and os.path.exists(os.path.join(root, "inspector", "history", "app_prefs.json"))
# storage keys are live since v3-19: valid changes are stored, invalid ones refused
ok5 = act(op="insp_apply", section="app_prefs", scope="video", value=dict(v, storage=dict(v["storage"], video_idle_minutes=5))); assert ok5["ok"], ok5
assert act(op="insp_get", section="app_prefs")["value"]["storage"]["video_idle_minutes"] == 5
bad = act(op="insp_apply", section="app_prefs", scope="video", value=dict(v, storage=dict(v["storage"], video_idle_minutes=0))); assert bad["ok"] is False and "video_idle_minutes" in bad["error"], bad
act(op="insp_apply", section="app_prefs", scope="video", value=dict(v, storage=dict(v["storage"], video_idle_minutes=20)))
bad = act(op="insp_apply", section="app_prefs", scope="video", value=dict(v, motion="wild")); assert bad["ok"] is False and "motion" in bad["error"]
bad = act(op="insp_apply", section="app_prefs", scope="video", value=dict(v, wikimedia_contact="x")); assert bad["ok"] is False and "unknown field" in bad["error"]
# the quick-settings path (prefs_set) keeps the storage block and returns only the flat prefs
r = act(op="prefs_set", key="density", value="comfortable"); assert r["ok"] and "storage" not in r["prefs"] and json.load(open(os.path.join(root, "ui_prefs.json")))["storage"]["auto_archive"] == "ask"
assert act(op="prefs_set", key="leave_warn", value=True)["prefs"]["leave_warn"] is True and act(op="prefs_set", key="leave_warn", value="x")["ok"] is False
# library section: licences list, applied to library/settings.json, defaults when none
lg = act(op="insp_get", section="library"); assert lg["ok"] and lg["value"]["allowed_licences"] == ["CC0", "Public domain", "CC BY", "Own", "AI-made", "Other"] and lg["value"]["warn_duplicates"] is True
la = act(op="insp_apply", section="library", scope="video", value=dict(lg["value"], allowed_licences=["CC0", "Own"], default_licence="CC0")); assert la["ok"]
assert json.load(open(os.path.join(root, "library", "prefs.json")))["allowed_licences"] == ["CC0", "Own"]
bad = act(op="insp_apply", section="library", scope="video", value=dict(lg["value"], allowed_licences=["CC BY-SA"])); assert bad["ok"] is False and "CC BY-SA" in bad["error"]
# connection panel: no video -> no Drive data; with a video -> Drive copy + pending
c = act(op="set_connection"); assert c["ok"] and c["has_video"] is False and c["drive"] is None and c["gpu"] is None and len(c["server_since"]) == 5
S.new_video("H", 1, "Aqueducts", ["Roman aqueducts moved water."], None)
c = act(op="set_connection"); assert c["has_video"] and c["drive"] == "ok" and c["drive_pending"] == 0, c
S.engine.sync = type("Q", (), {"state": "retrying", "pending": ["a", "b", "c"]})()
c = act(op="set_connection"); assert c["drive"] == "retrying" and c["drive_pending"] == 3, c
# the contact never appears in any answer of these ops
for a_ in (dict(op="insp_get", section="app_prefs"), dict(op="set_connection"), dict(op="prefs_get"), dict(op="backup_estimate"), dict(op="lib_list"), dict(op="info"), dict(op="state")):
    assert SECRET not in json.dumps(act(**a_), default=str), a_
# survives a server restart: a NEW Session on the same folder reads the same prefs, storage block and library settings
S2 = Session(root, lambda proj, d: Engine(proj, d, None, None, None)); r2 = H.act(S2, root, {"op": "insp_get", "section": "app_prefs"})
assert r2["value"]["motion"] == "reduce" and r2["value"]["quiet"] is True and r2["value"]["listen_speed"] == 1.5 and r2["value"]["density"] == "comfortable" and r2["value"]["leave_warn"] is True and r2["value"]["storage"]["auto_archive"] == "ask", r2["value"]
assert H.act(S2, root, {"op": "insp_get", "section": "library"})["value"]["allowed_licences"] == ["CC0", "Own"]
print("test_settings_api OK")
