import sys, os, io, json, tempfile, threading, http.server, functools; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image
from studio import assets
from studio.spec import validate

# --- canned API replies: only CC0 / public domain with a usable image get through
cle = {"data": [
    {"id": 1, "accession_number": "1985.35", "title": "T1", "creators": [{"description": "A. Painter"}], "creation_date": "1807", "url": "https://clevelandart.org/art/1985.35",
     "share_license_status": "CC0", "images": {"web": {"url": "https://openaccess-cdn.clevelandart.org/x_web.jpg", "width": 1000, "height": 700}, "print": {"url": "https://openaccess-cdn.clevelandart.org/x_print.jpg", "width": 3000, "height": 2000}}},
    {"id": 2, "accession_number": "2.1", "title": "not cc0", "creators": [], "share_license_status": "Copyrighted", "images": {"web": {"url": "https://c/y.jpg"}}},
    {"id": 3, "accession_number": "3.1", "title": "tif only", "creators": [], "share_license_status": "CC0", "images": {"full": {"url": "https://c/z.tif"}}},
    {"id": 4, "accession_number": "4.1", "title": "no images", "creators": [], "share_license_status": "CC0", "images": {}}]}
r = assets.search_cleveland("aqueduct", get=lambda *a, **k: cle)
assert len(r) == 1 and r[0]["url"].endswith("x_print.jpg") and r[0]["licence"] == "CC0" and r[0]["creator"] == "A. Painter"
aic = {"config": {"iiif_url": "https://www.artic.edu/iiif/2"}, "data": [
    {"id": 7, "title": "A", "artist_display": "X\nY", "date_display": "1874", "image_id": "abc", "is_public_domain": True, "thumbnail": {"width": 10, "height": 5}},
    {"id": 8, "title": "B", "image_id": "def", "is_public_domain": False},
    {"id": 9, "title": "C", "image_id": None, "is_public_domain": True}]}
r2 = assets.search_aic("x", get=lambda *a, **k: aic)
assert len(r2) == 1 and r2[0]["url"] == "https://www.artic.edu/iiif/2/abc/full/1686,/0/default.jpg" and r2[0]["creator"] == "X, Y"
# a parsed result is accepted by the schema as an asset
validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": {k: r[0][k] for k in ("source", "id", "url", "page_url", "title", "creator", "licence", "credit")}}]})
# one failing source never hides the others
orig = dict(assets.SEARCHERS)
assets.SEARCHERS["cleveland"] = lambda q, n: (_ for _ in ()).throw(RuntimeError("boom"))
assets.SEARCHERS["aic"] = lambda q, n: r2
res, st = assets.search("x", ["cleveland", "aic", "met"])
assets.SEARCHERS.update(orig)
assert len(res) == 1 and "boom" in st["cleveland"] and st["aic"] == "ok" and "switched off" in st["met"]

# --- fetch against a local server
root = tempfile.mkdtemp(); srv_dir = os.path.join(root, "srv"); os.makedirs(srv_dir)
Image.new("RGB", (300, 200), (200, 120, 40)).save(os.path.join(srv_dir, "ok.jpg"))
Image.new("RGB", (50, 50)).save(os.path.join(srv_dir, "t.png"))
open(os.path.join(srv_dir, "bad.jpg"), "w").write("<html>not an image</html>")
Image.new("RGB", (40, 40)).save(os.path.join(srv_dir, "w.webp"))
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=srv_dir)
H.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"
cache = os.path.join(root, "cache")
a = {"source": "own", "id": "ok", "url": base + "/ok.jpg", "licence": "CC0"}
try: assets.fetch(a, cache)
except ValueError as e: assert "https" in str(e)
else: raise AssertionError("http accepted")
p = assets.fetch(a, cache, allow_http=True, allow_private=True); assert p.endswith(".jpg") and assets.image_size(p) == (300, 200)
real = assets.requests.get
assets.requests.get = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('network used'))
assert assets.fetch(a, cache, allow_http=True, allow_private=True) == p            # second call comes from the cache
assets.requests.get = real
assert assets.fetch({"source": "own", "id": "t", "url": base + "/t.png"}, cache, allow_http=True, allow_private=True).endswith(".png")
assert assets.fetch({"source": "own", "id": "w", "url": base + "/w.webp"}, cache, allow_http=True, allow_private=True).endswith(".jpg")
try: assets.fetch({"source": "own", "id": "b", "url": base + "/bad.jpg"}, cache, allow_http=True, allow_private=True)
except ValueError as e: assert "not a readable" in str(e)
else: raise AssertionError
assert not [f for f in os.listdir(cache) if f.endswith(".part")]
e = assets.rights_entry({**a, "title": "T"}, p); assert e["size_px"] == [300, 200] and e["licence"] == "CC0" and e["file"] == os.path.basename(p)
print("assets ok")

# --- Wellcome: licence mapped, CC-BY gets a credit line, unknown licence dropped
wel = {"results": [
    {"id": "abc", "source": {"id": "r7zu", "title": "The Roman aqueduct at Segovia. Engraving."}, "locations": [{"url": "https://iiif.wellcomecollection.org/image/V1/info.json", "license": {"id": "pdm", "label": "Public Domain Mark"}}]},
    {"id": "def", "source": {"id": "x", "title": "Photo"}, "locations": [{"url": "https://iiif.wellcomecollection.org/image/V2/info.json", "license": {"id": "cc-by", "label": "Attribution 4.0 International (CC BY 4.0)"}}]},
    {"id": "ghi", "source": {"id": "y", "title": "NC"}, "locations": [{"url": "https://iiif.wellcomecollection.org/image/V3/info.json", "license": {"id": "cc-by-nc", "label": "NC"}}]}]}
w = assets.search_wellcome("x", get=lambda *a, **k: wel)
assert [x["licence"] for x in w] == ["PD", "CC-BY"] and w[0]["url"] == "https://iiif.wellcomecollection.org/image/V1/full/1600,/0/default.jpg" and "CC BY 4.0" in w[1]["credit"] and w[0]["credit"] == ""
validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": {k: w[1][k] for k in ("source", "id", "url", "page_url", "title", "creator", "licence", "credit")}}]})
# --- Commons gate (the whole point: never let share-alike / NC / unknown through)
for short, want in (("CC0", "CC0"), ("Public domain", "PD"), ("PD-old-100", "PD"), ("CC BY 4.0", "CC-BY"), ("CC BY 2.0 de", "CC-BY"), ("CC BY-SA 3.0", None), ("CC BY-NC 4.0", None),
                    ("CC BY-ND 2.0", None), ("GFDL", None), ("Fair use", None), ("", None), ("Attribution required", None)):
    assert assets.commons_licence({"LicenseShortName": {"value": short}}) == want, (short, want)
assert assets.commons_licence({}) is None
def page(i, short, mime="image/jpeg", artist="<a href='x'>A &amp; B</a>"):
    return {"title": f"File:Pic {i}.jpg", "index": i, "imageinfo": [{"thumburl": f"https://upload.wikimedia.org/t{i}.jpg", "url": f"https://upload.wikimedia.org/o{i}.jpg", "mime": mime, "width": 4000, "height": 3000,
            "extmetadata": {"LicenseShortName": {"value": short}, "Artist": {"value": artist}, "ObjectName": {"value": f"Pic {i}"}}}]}
com = {"query": {"pages": {"1": page(1, "CC BY-SA 4.0"), "2": page(2, "CC BY 4.0"), "3": page(3, "Public domain"), "4": page(4, "CC0", mime="image/tiff"), "5": page(5, "CC BY 3.0", mime="image/png")}}}
c = assets.search_commons("x", get=lambda *a, **k: com)
assert [x["id"] for x in c] == ["Pic 2.jpg", "Pic 3.jpg", "Pic 5.jpg"], [x["id"] for x in c]
assert c[0]["credit"].startswith("A & B, Pic 2.jpg, CC BY 4.0") and c[1]["credit"] == "" and c[0]["url"].endswith("t2.jpg")
# --- junk types (coins, medals) are removed from museum results
cle2 = {"data": [{"id": 1, "accession_number": "1", "title": "Aureus", "type": "Coins", "creators": [], "share_license_status": "CC0", "images": {"web": {"url": "https://c/a.jpg"}}},
                 {"id": 2, "accession_number": "2", "title": "Aqueduct", "type": "Drawing", "creators": [], "share_license_status": "CC0", "images": {"web": {"url": "https://c/b.jpg"}}}]}
assert [x["title"] for x in assets.search_cleveland("x", get=lambda *a, **k: cle2)] == ["Aqueduct"]
aic2 = {"data": [{"id": 1, "title": "Medal", "image_id": "a", "is_public_domain": True, "classification_title": "medal"}, {"id": 2, "title": "Print", "image_id": "b", "is_public_domain": True, "classification_title": "print"}]}
assert [x["title"] for x in assets.search_aic("x", get=lambda *a, **k: aic2)] == ["Print"]
print("assets2 ok")

# ================= security (audit 2026-12-02): public https only, redirects re-checked, caps, formats, upright 8-bit output
import socket, numpy as np
orig_gai = socket.getaddrinfo
FAKE_DNS = {"museum.test": "93.184.216.34", "internal.test": "10.0.0.5", "meta.test": "169.254.169.254", "loop.test": "127.0.0.1", "v6loop.test": "::1"}
def gai(host, port, *a, **k):
    if host in FAKE_DNS: return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (FAKE_DNS[host], port))]
    return orig_gai(host, port, *a, **k)
socket.getaddrinfo = gai
def blocked(url, **kw):
    try: assets.check_url(url, **kw)
    except ValueError as e: return str(e)
    return None
assert blocked("https://museum.test/a.jpg") is None
for u in ("https://internal.test/a", "https://meta.test/latest/meta-data", "https://loop.test/a", "https://v6loop.test/a", "https://127.0.0.1/a", "https://10.1.2.3/a", "https://192.168.0.1/a", "https://[::1]/a"):
    assert blocked(u) and "public internet" in blocked(u), u
assert "only https" in blocked("file:///etc/passwd") and "only https" in blocked("ftp://museum.test/a") and "only https" in blocked("http://museum.test/a")
assert "no host" in blocked("https:///path") and "host not found" in (blocked("https://definitely-not-a-host.invalid/a") or "")
# a public host that redirects to an internal one is stopped at the second hop, and the message does not echo the address
class Resp:
    def __init__(s, status=200, headers=None, chunks=(), ct=None): s.status_code, s.headers, s._chunks = status, headers or {}, chunks
    def iter_content(s, n): return iter(s._chunks)
    def close(s): pass
real_get = assets.requests.get
assets.requests.get = lambda url, **k: Resp(302, {"Location": "https://internal.test/secret"})
try: assets.fetch({"source": "own", "id": "r1", "url": "https://museum.test/a.jpg"}, tempfile.mkdtemp())
except ValueError as e: assert "public internet" in str(e) and "10.0.0.5" not in str(e) and "internal.test" not in str(e), str(e)
else: raise AssertionError("redirect to an internal host was followed")
n = [0]
def loop(url, **k): n[0] += 1; return Resp(302, {"Location": "https://museum.test/again"})
assets.requests.get = loop
try: assets.fetch({"source": "own", "id": "r2", "url": "https://museum.test/a.jpg"}, tempfile.mkdtemp())
except ValueError as e: assert "too many redirects" in str(e) and n[0] == assets.MAX_REDIRECTS + 1, (str(e), n[0])
else: raise AssertionError
# size caps: declared and streamed
assets.requests.get = lambda url, **k: Resp(200, {"Content-Length": str(70 * 2**20)}, [b"x"])
try: assets.fetch({"source": "own", "id": "c1", "url": "https://museum.test/a.jpg"}, tempfile.mkdtemp())
except ValueError as e: assert "larger than 60 MB" in str(e)
else: raise AssertionError
assets.requests.get = lambda url, **k: Resp(200, {}, [b"x" * 2**20] * 61)
try: assets.fetch({"source": "own", "id": "c2", "url": "https://museum.test/a.jpg"}, tempfile.mkdtemp())
except ValueError as e: assert "larger than 60 MB" in str(e)
else: raise AssertionError
assets.requests.get = lambda url, **k: Resp(404, {}, [])
try: assets.fetch({"source": "own", "id": "c3", "url": "https://museum.test/a.jpg"}, tempfile.mkdtemp())
except ValueError as e: assert str(e) == "download failed: HTTP 404", str(e)
else: raise AssertionError
def boom(url, **k): raise assets.requests.ConnectionError("HTTPSConnectionPool(host='10.0.0.5', port=443): refused")
assets.requests.get = boom
try: assets.fetch({"source": "own", "id": "c4", "url": "https://museum.test/a.jpg"}, tempfile.mkdtemp())
except ValueError as e: assert str(e) == "download failed (ConnectionError)" and "10.0.0.5" not in str(e), str(e)
else: raise AssertionError
# pixel cap (a 0.9 MB PNG that would expand to 900 MP), format allowlist (TIFF), 16-bit PNG becomes mid-grey, EXIF-rotated JPEG comes out upright
def served(data):
    assets.requests.get = lambda url, **k: Resp(200, {}, [data])
    return lambda aid: assets.fetch({"source": "own", "id": aid, "url": "https://museum.test/a"}, tempfile.mkdtemp())
def png_bytes(im, **k): b = io.BytesIO(); im.save(b, "PNG", **k); return b.getvalue()
bomb = Image.new("L", (12000, 12000), 0)
try: served(png_bytes(bomb, optimize=True))("bomb")
except ValueError as e: assert "megapixels" in str(e), str(e)
else: raise AssertionError("pixel bomb accepted")
b = io.BytesIO(); Image.new("RGB", (40, 40)).save(b, "TIFF")
try: served(b.getvalue())("tif")
except ValueError as e: assert "not a readable" in str(e), str(e)
else: raise AssertionError("TIFF accepted")
p16 = served(png_bytes(Image.fromarray(np.full((50, 80), 32768, np.uint16))))("g16"); assert p16.endswith(".jpg") and abs(np.asarray(Image.open(p16))[25, 40].astype(int) - 128).max() < 8
im = Image.new("RGB", (200, 100), (200, 30, 30)); ex = im.getexif(); ex[0x0112] = 6; jb = io.BytesIO(); im.save(jb, "JPEG", exif=ex)
pj = served(jb.getvalue())("rot"); assert Image.open(pj).size == (100, 200), Image.open(pj).size
okb = io.BytesIO(); Image.new("RGB", (60, 40), (1, 2, 3)).save(okb, "JPEG"); po = served(okb.getvalue())("plain"); assert open(po, "rb").read() == okb.getvalue()    # clean JPEGs are stored byte for byte
assets.requests.get = real_get; socket.getaddrinfo = orig_gai
# spec.Asset ties the url host to the declared source and drops the 'generated' escape hatch
from studio.spec import SpecError
for bad in (dict(source="cleveland", id="1", url="https://www.getty.edu/x.jpg", licence="CC0"), dict(source="generated", id="1", url="https://evil.example/x.jpg", licence="CC0"),
            dict(source="own", id="1", url="https://x.org/a.jpg", licence="GENERATED")):
    try: validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": bad}]})
    except SpecError: pass
    else: raise AssertionError(bad)
validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": dict(source="own", id="1", url="https://anywhere.example/a.jpg", licence="CC0")}]})
print("assets security ok")

# --- Commons labels that only look free (audit): US-only public domain, logos, 'or later' variants stay blocked
for short, want in (("Public domain in the US only", None), ("PD-US", None), ("PD-US-expired", None), ("PD-textlogo", None), ("PD-ineligible", None), ("Public domain (US)", None),
                    ("CC BY-SA 4.0 or later", None), ("CC BY 4.0 or later", None), ("Copyrighted free use", None), ("CC0 1.0 Universal", "CC0"), ("CC0", "CC0"),
                    ("PD-art-100", "PD"), ("PD-old-70-expired", "PD"), ("PD-self", "PD"), ("public domain", "PD"), ("CC BY 3.0", "CC-BY")):
    assert assets.commons_licence({"LicenseShortName": {"value": short}}) == want, (short, assets.commons_licence({"LicenseShortName": {"value": short}}), want)
print("commons labels ok")

# --- a truncated download is reported as unreadable, not stored (mutation testing: this check was unguarded)
class _R2:
    def __init__(s, chunks): s.status_code, s.headers, s._c = 200, {}, chunks
    def iter_content(s, n): return iter(s._c)
    def close(s): pass
_b = io.BytesIO(); Image.effect_noise((200, 200), 60).convert("RGB").save(_b, "JPEG"); _full = _b.getvalue()
_og, _gai = assets.requests.get, socket.getaddrinfo
socket.getaddrinfo = lambda h, p, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", p))]
assets.requests.get = lambda url, **k: _R2([_full[:len(_full) // 2]])
_d = tempfile.mkdtemp()
try: assets.fetch({"source": "own", "id": "trunc", "url": "https://museum.test/a.jpg"}, _d)
except ValueError as e: assert "not a readable" in str(e), str(e)
else: raise AssertionError("truncated JPEG stored")
assert not [f for f in os.listdir(_d)], os.listdir(_d)
assets.requests.get, socket.getaddrinfo = _og, _gai
print("truncated image ok")
