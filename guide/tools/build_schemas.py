"""Regenerate guide/schemas/*.md from the app code (single source of truth). Run from repo root: python3 guide/tools/build_schemas.py"""
import os, sys
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(root, "studio-app"))
from studio import spec
out = os.path.join(root, "guide", "schemas")
os.makedirs(out, exist_ok=True)
for name in spec.SECTIONS:
    open(os.path.join(out, name + ".md"), "w").write(spec.docs(name) + "\n")
    print("wrote", name)
