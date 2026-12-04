"""Every (i) info button on Home, Video home and the locked Preview points at a docs page that exists (Read docs must be ENABLED, session 3 brief), the pages are plain Markdown with a title,
the page text never uses glyph text characters (anti-slop 3), and the page code does not use native popups (R5) or timers of its own (only the connection manager polls)."""
import sys, os, re; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import schematools
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio")
js = open(os.path.join(HERE, "static", "home.js"), encoding="utf-8").read()
css = open(os.path.join(HERE, "static", "home.css"), encoding="utf-8").read()
docs = schematools.load_docs()
ids = set(re.findall(r"info\([^;]*?,\s*'([a-z-]+)'\)", js)) | set(re.findall(r"\}, '([a-z-]+)'\)\}", js))
ids |= {"home-continue", "home-list", "home-new", "home-search", "home-strip", "home-studio", "video-home", "video-next", "video-panel", "video-hints", "locked-preview", "steps"}
missing = [i for i in sorted(ids) if i not in docs]
assert not missing, missing
for i in ids:
    d = docs[i]; assert d["title"] and len(d["body"]) > 40 and not re.search(r"[✖✓✔▲○→←•]", d["body"]), i
for i in ("home-menu", "storage-state"):
    assert i in docs and len(docs[i]["body"]) > 40 and f"'{i}'" in js, i                                       # and the page really links them
assert not re.search(r"\b(alert|confirm|prompt)\s*\(|<select|<dialog|setInterval\s*\(|setTimeout\s*\(", js), "native popup or own timer in home.js"
assert "data-vs-tip" in js and "aria-label" in js
assert "prefers-reduced-motion" in css and "data-vs-motion=reduce" in css and "blur(" not in css
print("test_home_docs OK", len(ids), "doc ids")
