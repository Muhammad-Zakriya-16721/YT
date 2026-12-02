"""Candidate images per narration beat, laid out as a numbered contact sheet so a person (or Claude, who can view images) picks quickly.

A beat = one idea in the narration (a sentence or two) with 1-3 search phrases that name CONCRETE things ("Pont du Gard", "Roman surveying groma"),
not the topic of the sentence. Results from all sources are interleaved so one source cannot fill the sheet, deduplicated and junk-filtered
(assets.py drops coins/medals). Nothing here chooses an image: relevance from keyword search is weak (measured), so the choice stays with a viewer.
"""
import io
import json
import os
import textwrap
from concurrent.futures import ThreadPoolExecutor

import requests

from . import assets, net
from .visual import rank


def find(beats, sources=("wellcome", "cleveland", "aic"), per_query=8, keep=12, get=None):
    """beats: [{"id": 1, "text": "...", "queries": ["..", ".."]}]. Returns {beat_id: [candidate dict, ...]} plus a status dict."""
    out, status = {}, {}
    for b in beats:
        seen, lists = set(), []
        for q in b["queries"]:
            res, st = assets.search(q, list(sources), per_query, **({"get": get} if get else {}))
            for k, v in st.items():
                status[k] = v if status.get(k) in (None, "ok") else status[k]            # the first non-ok outcome of a source is kept (a SourceStatus, or a plain str from a fake)
            lists.append([r for r in res])
        # round-robin over (query, source) groups so no single source dominates the sheet
        groups = []
        for res in lists:
            by = {}
            for r in res:
                by.setdefault(r["source"], []).append(r)
            groups += list(by.values())
        merged, i = [], 0
        while any(groups) and len(merged) < keep * 3:
            g = groups[i % len(groups)]
            if g:
                r = g.pop(0)
                key = (r["source"], r["id"])
                if key not in seen:
                    seen.add(key)
                    merged.append(r)
            i += 1
        # cleaned, then ranked by the beat's own query words, THEN cut to `keep` and numbered: a good result deep in the interleave rises, and the sheet numbers equal the saved list
        out[b["id"]] = rank.rank_candidates(assets.clean_candidates(merged), b["queries"])[:keep]
    return out, status


def _thumb(url, size=(300, 200), get=None, contact=None):
    from PIL import Image
    try:
        r = (get or requests.get)(url, headers=net.headers_for(url, contact), timeout=30)
        r.raise_for_status()
        im = Image.open(io.BytesIO(r.content)).convert("RGB")
        im.thumbnail(size)
        return im
    except net.Cancelled:
        raise
    except Exception:
        return None


def contact_sheet(beat, cands, path, cols=4, cell=(300, 200), get=None, contact=None):
    """One PNG: the beat text on top, then numbered thumbnails with title, source and licence under each."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(os.path.join(os.path.dirname(__file__), "fonts", "Inter-Regular.otf"), 13)
    big = ImageFont.truetype(os.path.join(os.path.dirname(__file__), "fonts", "Inter-Bold.otf"), 16)
    with ThreadPoolExecutor(4) as ex:
        thumbs = list(ex.map(lambda c: _thumb(c["thumb"], cell, get, contact), cands))
    cw, ch, cap = cell[0] + 12, cell[1] + 62, 0
    head = 70
    rows = max(1, -(-len(cands) // cols))
    sheet = Image.new("RGB", (cols * cw, head + rows * ch), (23, 22, 20))
    d = ImageDraw.Draw(sheet)
    d.text((10, 8), f"BEAT {beat['id']}", fill=(208, 138, 92), font=big)
    for k, line in enumerate(textwrap.wrap(beat["text"], 150)[:2]):
        d.text((10, 30 + 18 * k), line, fill=(235, 230, 221), font=font)
    for i, (c, im) in enumerate(zip(cands, thumbs)):
        x, y = (i % cols) * cw + 6, head + (i // cols) * ch
        if im:
            sheet.paste(im, (x, y + (cell[1] - im.size[1]) // 2))
        d.rectangle((x, y + cell[1] + 2, x + 34, y + cell[1] + 22), fill=(208, 138, 92))
        d.text((x + 6, y + cell[1] + 4), str(i + 1), fill=(23, 22, 20), font=big)
        d.text((x + 40, y + cell[1] + 5), f"{c['source']} · {c['licence']}", fill=(163, 157, 146), font=font)
        for k, line in enumerate(textwrap.wrap(c["title"] or "(untitled)", 38)[:2]):
            d.text((x, y + cell[1] + 26 + 15 * k), line, fill=(235, 230, 221), font=font)
    sheet.save(path)
    return path


def run(beats, outdir, sources=("wellcome", "cleveland", "aic"), contact=None, client=None, **kw):
    """Search every beat, write contact_<id>.png and candidates.json into outdir. Returns (candidates, status).
    contact = Wikimedia contact (sent only to Wikimedia hosts); one net.Client (rate limits, retries, circuit breaker) serves searches and thumbnails."""
    os.makedirs(outdir, exist_ok=True)
    client = client or net.Client(contact)
    cands, status = find(beats, sources, get=client, **kw)
    for b in beats:
        contact_sheet(b, cands[b["id"]], os.path.join(outdir, f"contact_{b['id']}.png"), get=client.get_raw)
    with open(os.path.join(outdir, "candidates.json"), "w", encoding="utf-8") as f:
        json.dump({str(k): v for k, v in cands.items()}, f, indent=1, ensure_ascii=False)
    return cands, status
