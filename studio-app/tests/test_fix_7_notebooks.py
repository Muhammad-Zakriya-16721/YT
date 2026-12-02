"""BUG-9: the Colab notebooks print a full-tab link (proxyPort) with a 404 note, use a taller iframe, and offer an OPTIONAL SHARE cell (share=True + random password, never stored). Default stays share=False."""
import ast, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
def cells(path):
    nb = json.load(open(path, encoding="utf-8")); return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
for path in (os.path.join(ROOT, "deliver", "colab_app.ipynb"), os.path.join(HERE, "..", "colab_app.ipynb"), os.path.join(ROOT, "deliver", "colab_full_test.ipynb"), os.path.join(HERE, "..", "colab_full_test.ipynb")):
    src = cells(path); allsrc = "\n".join(src); name = os.path.relpath(path, ROOT)
    for c in src: ast.parse("\n".join(l for l in c.splitlines() if not l.startswith("!")))              # every code cell still parses
    launch = [c for c in src if "serve_kernel_port_as_iframe" in c]; assert launch, name
    h = [int(m) for c in launch for m in re.findall(r"serve_kernel_port_as_iframe\(7860, height='(\d+)'\)", c)]; assert h and min(h) >= 1400, (name, h)       # taller iframe
    assert "kernel.proxyPort(7860" in allsrc and "target=\"_blank\"" in allsrc, name                                                                    # a clickable full-tab link
    assert "404 Not Found" in allsrc and "Claude" in allsrc, name                                                                                       # says what to do if it 404s
    assert re.search(r"share=False", "\n".join(launch)) and "share=True" not in "\n".join(launch), name                                               # default: no public link
    share = [c for c in src if "share=True" in c]; assert len(share) == 1, (name, len(share))
    sc = share[0]; assert re.search(r"^SHARE = False", sc, re.M) and re.search(r"^if SHARE:", sc, re.M), name                                           # optional, off by default
    assert "secrets.token_urlsafe" in sc and "auth=(" in sc and "PASSWORD" in sc, name
    assert not re.search(r"open\([^)]*['\"]w", sc) and "environ" not in sc and ".write(" not in sc and "json.dump" not in sc, name                       # the password is printed, never stored
    assert sc.rindex("share=True") > sc.index("if SHARE:"), name                                                                                         # share only inside the guard
print("test_fix_7 OK")
