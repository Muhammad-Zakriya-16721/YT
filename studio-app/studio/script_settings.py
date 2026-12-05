"""Script step settings (Inspector section `script`, app-wide). Only switches that really change what the Script step does; stored in <shared>/script_settings.json (atomic).
Pause lengths and pronunciations are NOT here: they belong to the `voice` section (they change the audio, not the text editor)."""
import json
import os

from . import schematools as st, store

FILE = "script_settings.json"
SECTION = "script"


def path(shared):
    return os.path.join(shared, FILE)


def read(shared):
    """Saved values merged over the schema defaults; an unreadable or invalid file means the defaults (the file is left alone)."""
    sch = st.load(SECTION)
    base = st.defaults(sch)
    try:
        with open(path(shared), encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return base
    if not isinstance(raw, dict):
        return base
    merged = {**base, **{k: v for k, v in raw.items() if k in base}}
    return merged if not st.check(sch, merged) else base


def apply(shared, value):
    errs = st.check(st.load(SECTION), value)
    if errs:
        raise ValueError(f"{errs[0]['path'] or 'value'}: {errs[0]['msg']}")
    os.makedirs(shared, exist_ok=True)
    store.atomic_write_json(path(shared), value)
