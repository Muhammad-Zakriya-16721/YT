"""Make any picture safe for the renderer: upright (EXIF orientation applied), 8-bit RGB, no alpha, bounded size.
Why: ffmpeg autorotates JPEGs but Pillow (used for sizes, crops, annotated shots) does not, so a rotated phone photo crashed or showed sideways;
16-bit PNG/TIFF turned pure white when converted naively; transparent PNGs went black. (Found by the render audit, 2026-12-02.)
"""
import hashlib
import os

import numpy as np
from PIL import Image, ImageOps

MAX_PIXELS = 80_000_000          # one museum scan is rarely over 50 MP; anything bigger is refused (decompression-bomb guard), see assets.fetch
BACKDROP = (23, 22, 20)          # what transparent areas show: the app's dark card colour
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


def normalize(im):
    """PIL image -> upright 8-bit RGB. Returns the same object when it already is."""
    im = ImageOps.exif_transpose(im)
    if im.mode in ("I;16", "I;16L", "I;16B", "I", "F"):
        a = np.asarray(im).astype(np.float64)
        top = 65535.0 if im.mode.startswith("I;16") else max(float(a.max()), 1.0)
        im = Image.fromarray(np.clip(a / top * 255.0, 0, 255).astype(np.uint8), "L")
    if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
        rgba = im.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, BACKDROP + (255,))
        im = Image.alpha_composite(bg, rgba)
    return im if im.mode == "RGB" else im.convert("RGB")


def _clean(path):
    """True when the file needs no conversion: a JPEG/PNG with 8-bit RGB or L, orientation 1 or absent."""
    with Image.open(path) as im:
        if im.format not in ("JPEG", "PNG") or im.mode not in ("RGB", "L"):
            return False
        return im.getexif().get(0x0112, 1) == 1


def normalized_copy(path, cache_dir):
    """`path` itself when already clean, else a cached normalised JPEG next to the clip cache (named by the file's identity)."""
    if _clean(path):
        return path
    st = os.stat(path)
    out = os.path.join(cache_dir, "n_" + hashlib.sha1(f"{os.path.abspath(path)}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:20] + ".jpg")
    if not os.path.exists(out):
        os.makedirs(cache_dir, exist_ok=True)
        with Image.open(path) as im:
            im.load()
            normalize(im).save(out + ".part", format="JPEG", quality=95)
        os.replace(out + ".part", out)
    return out
