"""BUG-7: spec.docs prints 'default []' for list fields that have a default_factory, and '(required)' only for fields that really are required."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import spec
from studio.visual import plan as P

def row(section, path):
    for l in spec.docs(section).splitlines():
        if l.startswith(f"- {path} |"): return l
    raise AssertionError(f"{path} missing in docs({section})")
for path in ("beats[].queries", "beats[].picks", "beats"):
    l = row("visual_plan", path); assert "| default [] |" in l and "(required)" not in l, l
for path in ("beats[].beat", "beats[].sha", "beats[].show", "beats[].card.title"):
    assert "(required)" in row("visual_plan", path), row("visual_plan", path)
assert "| default null |" in row("visual_plan", "beats[].diagram")                                # plain defaults unchanged
assert "| default [] |" in row("scene_plan", "scenes[].annotations") and "(required)" in row("scene_plan", "scenes")
# every field marked required is required by the model, and nothing else is
import json
for section, model in spec.SECTIONS.items():
    schema = model.model_json_schema(); req_top = set(schema.get("required", []))
    for l in spec.docs(section).splitlines():
        if l.startswith("- ") and "|" in l and "." not in l.split("|")[0] and "[" not in l.split("|")[0]:
            name = l[2:].split("|")[0].strip(); is_req = "(required)" in l
            if name in schema.get("properties", {}): assert is_req == (name in req_top), (section, l)
print("test_fix_5 OK")
