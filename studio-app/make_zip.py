"""Builds voice-studio-core.zip next to this file: studio/ (with fonts), demo/ and make_*.py. No tests, no __pycache__, no settings.json.
Usage: python3 make_zip.py   (then upload the zip to My Drive/VoxCPM_Studio/, replacing the old one)"""
import glob
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "voice-studio-core.zip")


def files():
    for top in ("studio", "demo"):
        for root, dirs, names in os.walk(os.path.join(HERE, top)):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for n in sorted(names):
                if not n.endswith(".pyc") and n != "settings.json":
                    yield os.path.join(root, n)
    yield from sorted(glob.glob(os.path.join(HERE, "make_*.py")))
    yield os.path.join(HERE, "colab_smoke.py")                                    # exec'd by the notebook's optional smoke-test cell


if __name__ == "__main__":
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files():
            z.write(p, os.path.relpath(p, HERE))
    print(f"wrote {OUT} ({len(z.namelist())} files)")
