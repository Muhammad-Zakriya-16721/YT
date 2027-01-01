#!/bin/bash
set -euo pipefail
python3 captions.py
python3 dialogue.py
python3 assemble.py
python3 mix.py
python3 optional.py
python3 verify.py
sha256sum -c SHA256SUMS
(cd ../v2 && sha256sum -c SHA256SUMS)
