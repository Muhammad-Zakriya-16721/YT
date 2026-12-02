"""Run the visual step from any shell, without Colab or a Session (run from studio-app/):

  python3 -m studio.visual.cli beats   script.json                                  # prints the beats table (id | paragraph | sha | est_s | text)
  python3 -m studio.visual.cli search  script.json visual_plan.json OUTDIR [--sources wellcome,aic]
                                                                                    # OUTDIR/candidates.json + OUTDIR/sheets/contact_<beat>.png; records with picks are not searched again
  python3 -m studio.visual.cli compile script.json visual_plan.json OUTDIR/candidates.json   # writes scene_plan.json next to candidates.json, prints problems

script.json = the app's `script` section, plan = a `visual_plan` section (envelope {"section","data"} or bare data).
Limits: no project pronunciations (beats may differ from the app if you set some), and compile uses the default channel_look.
The Wikimedia contact is read from studio-app/settings.json ("wikimedia_contact") and only sent to Wikimedia hosts."""
import json
import os
import sys

from .. import spec
from . import beats as B, compile as C, search as S

SETTINGS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "settings.json")


def _load(path, section):
    with open(path, encoding="utf-8") as f:
        obj = json.load(f)
    if isinstance(obj, dict) and obj.get("section") == section and "data" in obj:
        obj = obj["data"]
    return spec.validate(section, obj)


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    sources = None
    if "--sources" in a:
        i = a.index("--sources"); sources = a[i + 1].split(","); del a[i:i + 2]
    try:
        cmd, args = a[0], a[1:]
        script = _load(args[0], "script")
        beats = B.split_beats(script.paragraphs)
        if cmd == "beats" and len(args) == 1:
            print(B.table(beats)); return 0
        plan = _load(args[1], "visual_plan")
        if cmd == "search" and len(args) == 3:
            out = args[2]; cp = os.path.join(out, "candidates.json")
            found, searched, status, warnings = S.search_plan(beats, plan, sources or spec.ChannelLook().sources, os.path.join(out, "sheets"), S.read_contact(SETTINGS))
            old = json.load(open(cp, encoding="utf-8")) if os.path.exists(cp) else {}
            os.makedirs(out, exist_ok=True)
            json.dump({**old, **found}, open(cp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            print(f"searched beats {searched}; results per beat: { {k: len(v) for k, v in found.items()} }; status: {status}")
            for w in warnings:
                print("warn:", w)
            return 0
        if cmd == "compile" and len(args) == 3:
            words = {i: B.words_of(t) for i, t in enumerate(script.paragraphs, 1)}
            cands = json.load(open(args[2], encoding="utf-8"))
            sp, problems = C.compile_plan(plan, beats, words, cands, spec.ChannelLook())
            for lv, t, _ in problems:
                print(("BLOCK: " if lv == "block" else "warn: ") + t)
            if sp is None:
                print("nothing written"); return 1
            dest = os.path.join(os.path.dirname(os.path.abspath(args[2])), "scene_plan.json")
            json.dump({"section": "scene_plan", "name": "", "data": sp}, open(dest, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            print(f"wrote {dest} ({len(sp['scenes'])} scenes): paste it into the app"); return 0
    except (IndexError, OSError, ValueError) as e:                       # spec.SpecError is a ValueError
        print(f"error: {e}", file=sys.stderr); return 2
    print(__doc__, file=sys.stderr); return 2


if __name__ == "__main__":
    sys.exit(main())
