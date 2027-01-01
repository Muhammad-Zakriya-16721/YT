#!/bin/bash
set -euo pipefail
python3 -B edit.py
python3 -B continuity.py
python3 -B assemble.py
python3 -B mix.py
python3 -B optional.py
python3 -B verify.py
sha256sum -c SHA256SUMS
(cd ../v2.1 && sha256sum -c SHA256SUMS)
