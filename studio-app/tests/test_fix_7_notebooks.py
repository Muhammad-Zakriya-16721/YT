"""Colab notebooks, CURRENT design (rewritten v3-20, B8): colab_app.ipynb = share link + login (primary), cell 3 BLOCKS (safe close on Stop: flush + flush_and_unmount), log file, constraints mechanism
(no pins), GPU/Python check first, backup = own no-login instance on port 7861 (never a proxy link). Both copies (studio-app/ and deliver/) and the full-test notebook must parse.
This checks the TEXT of the cells; real Colab behaviour is UNVERIFIED (user test)."""
import ast, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
def nb(path): return json.load(open(path, encoding="utf-8"))["cells"]
def code_cells(path): return ["".join(c["source"]) for c in nb(path) if c["cell_type"] == "code"]
def md_cells(path): return ["".join(c["source"]) for c in nb(path) if c["cell_type"] == "markdown"]
def parses(src):
    ast.parse("\n".join(l for l in src.splitlines() if not l.startswith(("!", "%"))))

for path in (os.path.join(ROOT, "deliver", "colab_app.ipynb"), os.path.join(HERE, "..", "colab_app.ipynb")):
    name = os.path.relpath(path, ROOT); cs = code_cells(path); allsrc = "\n".join(cs); intro = "\n".join(md_cells(path))
    for c in cs: parses(c)
    assert len(cs) == 7, (name, len(cs))                                         # setup, models, launch, backup, close + the two optional cells (smoke test, diagnostics)
    setup, models, launch, backup, close, smoke, diagc = cs
    # v3-22: the launch cell tells the person to paste the notebook link once; the optional cells are run by hand and never replace the blocking launch
    assert "My notebook link" in launch and "paste the link of THIS notebook" in launch, name
    assert "colab_smoke.py" in smoke and smoke.lstrip().startswith("#") and "SMOKE" in smoke, name
    assert "diag_dump" in diagc and "diag.json" in diagc and "password" not in diagc.lower().replace("passwords", ""), name
    assert launch.index("demo.block_thread()") > 0 and "colab_smoke" not in launch and "diag_dump" not in launch, name
    # first step: GPU and Python checks come BEFORE the install, each with a plain sentence
    assert setup.index("nvidia-smi") < setup.index("pip") and "NO GPU on this runtime" in setup, name
    assert re.search(r"sys\.version_info < \(3, 10\)", setup) and "SystemExit" in setup.split("version_info")[1] and "(3, 13)" in setup and "Python 3.13" in setup and "raise SystemExit" not in setup.split("(3, 13)")[1].split("print('Python'")[0] and setup.index("version_info") < setup.index("pip"), name
    # install: constraints mechanism, no pins added (USER: mechanism only), plain fallback, candidate freeze never overwrites constraints.txt
    assert "constraints.txt" in setup and "'-c', CONS" in setup and "the plain install runs instead" in setup, name
    assert not re.search(r"voxcpm\s*==", allsrc) and "gradio==6.32.0" in setup and "fastapi<0.140" in setup, name
    assert "constraints.candidate.txt" in launch and not re.search(r"open\(f?'[^']*constraints\.txt'\s*,\s*'w", allsrc), name
    # launch: share link + login gate, password new each run and never stored, then BLOCKS; Stop = safe close
    assert "share=True" in launch and "login=('studio', PASSWORD)" in launch and "auth=(" not in allsrc, name
    assert "secrets.token_urlsafe" in launch and not re.search(r"open\([^)]*PASSWORD", launch) and "environ" not in launch, name
    assert re.search(r"try:\s*\n\s*demo\.block_thread\(\)", launch) and "finally:" in launch, name
    fin = launch[launch.index("finally:"):]
    assert "hub.flush(300)" in fin and "drive.flush_and_unmount()" in fin and fin.index("hub.flush(300)") < fin.index("flush_and_unmount"), name
    assert "RotatingFileHandler" in launch and "show_error=True" in launch and "studio.log" in launch, name          # C7
    assert "prevent_thread_lock=True" in launch, name
    # backup: OWN instance, no login, own port, share copy closed first, in-page box only, never a proxy link, honest about what is unknown
    assert "share=False" in backup and "login=None" in backup and "server_port=7861" in backup and "share=True" not in backup, name
    assert backup.index("demo.close()") < backup.index("app.launch("), name
    assert "serve_kernel_port_as_iframe(7861" in backup and "UNVERIFIED" in backup and "NO password" in (backup + intro), name
    assert "proxyPort" not in allsrc and "serve_kernel_port_as_window" not in allsrc and "_blank" not in allsrc, name
    # closing cell: flush + unmount + result line
    assert "hub.flush(300)" in close and "flush_and_unmount()" in close and "safe to close" in close, name
    # first markdown cell: paid plan line, stamp, how to close
    assert "paid Colab plan" in intro and "compute-unit" in intro and "Last full Colab test" in intro and "UNVERIFIED" in intro and "Stop" in intro, name
for path in (os.path.join(ROOT, "deliver", "colab_full_test.ipynb"), os.path.join(HERE, "..", "colab_full_test.ipynb")):
    for c in code_cells(path): parses(c)                                           # the full-test notebook (built by make_full.py, not changed here) still parses
print("test_fix_7 OK")
