#!/bin/sh
# Run from repo root: sh guide/tools/make_zip.sh  -> guide_for_ai.zip (guide/ + skills/)
python3 guide/tools/build_schemas.py && zip -r guide_for_ai.zip guide skills -x '*/__pycache__/*' && echo guide_for_ai.zip
