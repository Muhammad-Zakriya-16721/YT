"""Image search (open-access museum APIs) and safe download. Only sources whose terms were checked 2026-11/12 (see verified_plan.md):
Cleveland Museum of Art (CC0 via its Open Access API) and Art Institute of Chicago (public-domain works, CC0).
Everything else (Rijksmuseum, Met, Wikimedia, ...) is added the same way once its access from Colab is verified.
Results are plain dicts shaped like spec.Asset plus preview fields, so the AI-written scene_plan and the app's own search agree.
"""
import hashlib
import io
import ipaddress
import json
import os
import re
import socket
import time
from urllib.parse import urljoin, urlparse

import requests

from . import net

UA = {"User-Agent": "VoiceStudio/1.0 (personal research tool)", "AIC-User-Agent": "VoiceStudio/1.0 (personal research tool)"}   # generic; never mutated (net.headers_for adds the Wikimedia contact per request)
JUNK = ("coin", "medal", "token", "stamp", "seal", "jewel", "ring")      # museum searches return these first for Roman topics (measured)


def is_junk(kind):
    k = (kind or "").lower()
    return any(j in k for j in JUNK)
MAX_BYTES = 60 * 1024 * 1024
MAX_REDIRECTS = 3
FORMATS = ("JPEG", "PNG", "WEBP")      # no TIFF/EPS/PDF/GIF decoders reached by untrusted bytes


def _get(url, params=None, timeout=25):
    r = requests.get(url, params=params, headers=UA, timeout=timeout)
    r.raise_for_status()
    return r.json()


def search_cleveland(q, n=12, get=_get):
    d = get("https://openaccess-api.clevelandart.org/api/artworks/",
            {"q": q, "cc0": 1, "has_image": 1, "limit": n,
             "fields": "id,accession_number,title,creators,creation_date,url,share_license_status,images,type"})
    out = []
    for a in d.get("data", []):
        im = a.get("images") or {}
        pick = next((im[k] for k in ("print", "web") if im.get(k) and str(im[k].get("url", "")).lower().endswith((".jpg", ".jpeg", ".png"))), None)
        if a.get("share_license_status") != "CC0" or not pick or is_junk(a.get("type")):      # anything not explicitly CC0 is dropped, never guessed
            continue
        out.append({"source": "cleveland", "id": str(a["accession_number"]), "url": pick["url"], "page_url": a.get("url"),
                    "title": a.get("title", ""), "creator": "; ".join(c.get("description", "") for c in a.get("creators", [])),
                    "date": a.get("creation_date", ""), "licence": "CC0", "credit": "",
                    "width": pick.get("width"), "height": pick.get("height"), "thumb": (im.get("web") or pick)["url"]})
    return out


def search_aic(q, n=12, get=_get):
    d = get("https://api.artic.edu/api/v1/artworks/search",
            {"q": q, "query[term][is_public_domain]": "true", "limit": n,
             "fields": "id,title,artist_display,date_display,image_id,is_public_domain,thumbnail,classification_title"})
    base = (d.get("config") or {}).get("iiif_url", "https://www.artic.edu/iiif/2")
    out = []
    for a in d.get("data", []):
        if not a.get("is_public_domain") or not a.get("image_id") or is_junk(a.get("classification_title")):
            continue
        t = a.get("thumbnail") or {}
        out.append({"source": "aic", "id": str(a["id"]), "url": f"{base}/{a['image_id']}/full/1686,/0/default.jpg",
                    "page_url": f"https://www.artic.edu/artworks/{a['id']}", "title": a.get("title", ""),
                    "creator": (a.get("artist_display") or "").replace("\n", ", "), "date": a.get("date_display", ""),
                    "licence": "CC0", "credit": "", "width": t.get("width"), "height": t.get("height"),
                    "thumb": f"{base}/{a['image_id']}/full/400,/0/default.jpg"})
    return out


_WELLCOME_LIC = {"pdm": "PD", "cc0": "CC0", "cc-by": "CC-BY"}


def search_wellcome(q, n=12, get=_get):
    """Wellcome Collection images. The API filters by licence; only these three are requested and mapped (anything else is dropped)."""
    d = get("https://api.wellcomecollection.org/catalogue/v2/images",
            {"query": q, "locations.license": "pdm,cc0,cc-by", "pageSize": n})
    out = []
    for r in d.get("results", []):
        loc = (r.get("locations") or [{}])[0]
        lic = _WELLCOME_LIC.get(((loc.get("license") or {}).get("id")))
        base = (loc.get("url") or "").replace("/info.json", "")
        src = r.get("source") or {}
        if not lic or not base:
            continue
        title = src.get("title", "")
        credit = f"{title}, Wellcome Collection, {(loc.get('license') or {}).get('label', 'CC BY')}" if lic == "CC-BY" else ""
        out.append({"source": "wellcome", "id": r["id"], "url": f"{base}/full/1600,/0/default.jpg", "page_url": f"https://wellcomecollection.org/works/{src.get('id', '')}",
                    "title": title, "creator": "", "date": "", "licence": lic, "credit": credit, "width": None, "height": None,
                    "thumb": f"{base}/full/400,/0/default.jpg"})
    return out


_TAG = re.compile(r"<[^>]+>")
_CC_BY = re.compile(r"^cc[- ]by[- ]\d\.\d( [a-z]{2,3})?$", re.I)


_PD_OK = re.compile(r"^(public domain|cc0( 1\.0( universal)?)?|pd-old(-[\w-]+)?|pd-art(-[\w-]+)?|pd-self)$", re.I)


def commons_licence(meta):
    """Map Commons extmetadata to our licence names, or None (= blocked). Only labels that are public domain worldwide or CC0/CC BY pass.
    Blocked on purpose: share-alike, non-commercial, no-derivatives, GFDL, fair use, US-only public domain (PD-US, 'Public domain in the US only'), logos
    (PD-textlogo) and anything unrecognised."""
    short = ((meta.get("LicenseShortName") or {}).get("value") or "").strip()
    if _PD_OK.match(short):
        return "CC0" if short.lower().startswith("cc0") else "PD"
    if _CC_BY.match(short):
        return "CC-BY"
    return None


def search_commons(q, n=12, get=_get):
    """Wikimedia Commons file search with the per-file licence gate. NOT verifiable from the build sandbox (HTTP 429); tested on canned data and on Colab."""
    import html
    d = get("https://commons.wikimedia.org/w/api.php",
            {"action": "query", "generator": "search", "gsrsearch": f"{q} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": n, "prop": "imageinfo",
             "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1600, "format": "json"})
    out = []
    for p in sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda x: x.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        lic = commons_licence(meta)
        url = ii.get("thumburl") or ii.get("url")
        if not lic or not url or ii.get("mime") not in ("image/jpeg", "image/png"):
            continue
        val = lambda k: html.unescape(_TAG.sub("", (meta.get(k) or {}).get("value") or "")).strip()
        title = p["title"].removeprefix("File:")
        artist = val("Artist")
        credit = f"{artist or 'Unknown author'}, {title}, {val('LicenseShortName')}, via Wikimedia Commons" if lic == "CC-BY" else ""
        out.append({"source": "wikimedia", "id": title, "url": url, "page_url": f"https://commons.wikimedia.org/wiki/{p['title'].replace(' ', '_')}",
                    "title": val("ObjectName") or title, "creator": artist, "date": val("DateTimeOriginal"), "licence": lic, "credit": credit,
                    "width": ii.get("width"), "height": ii.get("height"), "thumb": url})
    return out


SEARCHERS = {"cleveland": search_cleveland, "aic": search_aic, "wellcome": search_wellcome, "wikimedia": search_commons}


def search(q, sources, n=12, get=None):
    """Returns (results, status) where status[source] is a net.SourceStatus (a str; .state ok | rate_limited | failed, .retry_after). A failing source never hides the others. get = net.Client for polite requests."""
    res, status = [], {}
    for s in sources:
        fn = SEARCHERS.get(s)
        if not fn:
            status[s] = net.SourceStatus("search for this source is not built yet", "failed")
            continue
        try:
            r = fn(q, n, get=get) if get else fn(q, n)
            res += r
            status[s] = net.status_ok()
        except net.Cancelled:
            raise
        except Exception as e:
            status[s] = net.status_of(e)
    return res, status


def _fname(asset):
    h = hashlib.sha1(asset["url"].encode()).hexdigest()[:8]
    return re.sub(r"[^a-z0-9]+", "-", f"{asset['source']}-{asset['id']}".lower()).strip("-")[:60] + f"-{h}"


def check_url(url, allow_http=False, allow_private=False):
    """Refuse anything but a public https address. shortcut: the name is resolved here and again by requests, so DNS rebinding is not prevented;
    fine for museum hosts that spec.Asset already pins, upgrade to connect-by-IP if 'own' URLs ever come from strangers."""
    u = urlparse(url)
    if u.scheme != "https" and not (allow_http and u.scheme == "http"):
        raise ValueError("only https image URLs are downloaded")
    if not u.hostname:
        raise ValueError("the URL has no host")
    if not allow_private:
        try:
            infos = socket.getaddrinfo(u.hostname, u.port or (443 if u.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        except socket.gaierror:
            raise ValueError("host not found")
        if not all(ipaddress.ip_address(i[4][0]).is_global for i in infos):
            raise ValueError("blocked: that address is not on the public internet")
    return url


def fetch(asset, folder, allow_http=False, timeout=60, allow_private=False, contact=None):
    """Downloads one asset into folder (cached by URL). Public https only (redirects are re-checked), size and pixel caps, JPEG/PNG/WEBP only,
    and the stored file is upright 8-bit RGB. Errors never echo internal addresses. Returns the local path."""
    from PIL import Image
    from . import images
    url = check_url(asset["url"], allow_http, allow_private)
    os.makedirs(folder, exist_ok=True)
    base = os.path.join(folder, _fname(asset))
    for ext in (".jpg", ".png"):
        if os.path.exists(base + ext):
            return base + ext
    try:
        for _ in range(MAX_REDIRECTS + 1):
            r = requests.get(url, headers=net.headers_for(url, contact), timeout=timeout, stream=True, allow_redirects=False)
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("Location"):
                url = check_url(urljoin(url, r.headers["Location"]), allow_http, allow_private)
                r.close()
                continue
            break
        else:
            raise ValueError("too many redirects")
        if r.status_code >= 400:
            raise ValueError(f"download failed: HTTP {r.status_code}")
        if int(r.headers.get("Content-Length") or 0) > MAX_BYTES:
            raise ValueError("image larger than 60 MB, refused")
        buf, size = io.BytesIO(), 0
        for chunk in r.iter_content(1 << 16):
            size += len(chunk)
            if size > MAX_BYTES:
                raise ValueError("image larger than 60 MB, refused")
            buf.write(chunk)
    except requests.RequestException as e:
        raise ValueError(f"download failed ({type(e).__name__})")
    buf.seek(0)
    try:
        im = Image.open(buf, formats=FORMATS)
        if im.width * im.height > images.MAX_PIXELS:
            raise ValueError(f"picture has {im.width * im.height / 1e6:.0f} megapixels, over the {images.MAX_PIXELS // 1000000} MP limit")
        im.load()
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"not a readable JPEG/PNG/WEBP picture ({type(e).__name__})")
    clean = im.format in ("JPEG", "PNG") and im.mode in ("RGB", "L") and im.getexif().get(0x0112, 1) == 1
    path = base + (".png" if im.format == "PNG" else ".jpg") if clean else base + ".jpg"
    tmp = path + ".part"
    if clean:
        with open(tmp, "wb") as f:
            f.write(buf.getvalue())
    else:
        images.normalize(im).save(tmp, format="JPEG", quality=95)
    os.replace(tmp, path)
    return path


def image_size(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


def rights_entry(asset, path=None):
    """One row of the rights record saved with the video."""
    e = {k: asset.get(k, "") for k in ("source", "id", "title", "creator", "licence", "credit", "url", "page_url")}
    e["accessed"] = time.strftime("%Y-%m-%d")
    if path:
        e["file"] = os.path.basename(path)
        e["size_px"] = list(image_size(path))
    return e


# ---- text that comes from outside (museum / Commons records) is data, never instructions
_INSTR = re.compile(r"ignore\s+(all\s+)?(the\s+)?(previous|above|prior)|disregard\s+(all\s+)?(the\s+)?(previous|above|prior)|system\s+prompt|you\s+are\s+now|<\s*/?\s*(system|assistant|user)\b", re.I)


def clean_text(s, n):
    """One line, no control / bidi / zero-width characters, at most n characters."""
    import unicodedata
    s = "".join(" " if c in "\r\n\t" else c for c in str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Co", "Zl", "Zp"))
    return " ".join(s.split())[:n]


CAPS = {"title": 80, "creator": 60, "credit": 200}


def clean_candidates(cands):
    """Cleaned copies of search results; a result whose text reads like instructions to an AI is dropped (simple pattern check, not a guarantee)."""
    out = []
    for c in cands:
        d = {**c, **{k: clean_text(c.get(k), n) for k, n in CAPS.items() if k in c}}
        if not any(_INSTR.search(str(c.get(k) or "")) for k in CAPS):
            out.append(d)
    return out
