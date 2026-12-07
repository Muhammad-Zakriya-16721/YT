"""B2 (v3-20) must also cover the Diagram editor (v3-11): its server function goes through vidguard and its page through Studio.guard."""
import os
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio")
ui = open(os.path.join(H, "diagram_ui.py"), encoding="utf-8").read()
js = open(os.path.join(H, "static", "diagram_page.js"), encoding="utf-8").read()
assert "vidguard.run(S, a," in ui, "diagram_ui.act is not wrapped by vidguard"
assert "Studio.guard('diagram'" in js, "diagram_page.js call() does not use Studio.guard"
print("hardening vidguard diagram OK")
