"""Root cause of the repeated "Could not parse server response" toasts was the always-on gr.Timer(1.0). The app must not contain ANY gr.Timer, and the hidden trigger buttons that replace it must exist."""
import sys, os, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import app as A
from studio.session import Session
from studio.jobs import Engine
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, None, None, None))
demo = A.build(root, S)
kinds = {type(b).__name__ for b in demo.blocks.values()}
assert "Timer" not in kinds, kinds
ids = {getattr(b, "elem_id", None) for b in demo.blocks.values()}
assert {"btn-render-tick", "btn-vis-tick", "btn-reload", "rn-prog"} <= ids, ids
print("test_no_timer OK")
