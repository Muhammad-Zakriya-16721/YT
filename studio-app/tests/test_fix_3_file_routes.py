"""BUG-1: files under the project folder (contact sheets, final.mp4) must be servable by the real Gradio app when that folder is OUTSIDE the cwd and the system temp dir
(Colab: /content/studio_local). Needs gradio: skipped under a Python without it (run with /home/user/gvenv/bin/python)."""
import json, os, shutil, sys, tempfile, urllib.error, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
try:
    import gradio as gr
    from gradio import processing_utils as PU
except ImportError:
    print("test_fix_3 skipped (no gradio here)"); sys.exit(0)
import numpy as np
from PIL import Image
from studio import app as A
from studio.jobs import Engine
from studio.align import WordTime

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda p, w: [WordTime(x, 0.2 + 0.3 * i, 0.5 + 0.3 * i, 0.9) for i, x in enumerate(w)]
HERE = os.path.dirname(os.path.abspath(__file__))
home = os.path.expanduser("~"); tmp = os.path.realpath(tempfile.gettempdir()); cwd = os.path.realpath(os.getcwd())
root = tempfile.mkdtemp(prefix="studio_local_", dir=home)                                   # outside cwd and outside the temp dir, like /content/studio_local on Colab
assert not os.path.realpath(root).startswith((tmp + os.sep, cwd + os.sep)), (root, tmp, cwd)
try:
    S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=7896, quiet=True)
    DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
    S.new_video("History", 1, "Out", DEMO, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
    png = os.path.join(S.dir, "visual", "sheets", "contact_1.png"); os.makedirs(os.path.dirname(png), exist_ok=True); Image.new("RGB", (600, 300), (200, 80, 40)).save(png)
    mp4 = os.path.join(S.dir, "final.mp4"); open(mp4, "wb").write(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64)
    for path in (png, mp4):
        # 1. what the Image / Video components do with a path a handler returns
        block = next(b for b in demo.blocks.values() if isinstance(b, (gr.Image if path == png else gr.Video)))
        PU.move_files_to_cache({"path": path, "meta": {"_type": "gradio.FileData"}}, block, postprocess=True)             # InvalidPathError before the fix
        # 2. the real server's file route
        r = urllib.request.urlopen("http://127.0.0.1:7896/gradio_api/file=" + path); assert r.status == 200 and len(r.read()) > 10, path
    # a file elsewhere on disk is still refused
    outside = os.path.join(home, "not_served.txt"); open(outside, "w").write("x")
    try: urllib.request.urlopen("http://127.0.0.1:7896/gradio_api/file=" + outside); raise AssertionError("served a file outside the project folder")
    except urllib.error.HTTPError as e: assert e.code in (403, 404), e.code
    os.remove(outside)
    # extra allowed_paths from the caller are kept
    assert os.path.realpath(root) in [os.path.realpath(p) for p in demo.allowed_paths], demo.allowed_paths
    demo.close()
finally:
    shutil.rmtree(root, ignore_errors=True)
print("test_fix_3 OK")
