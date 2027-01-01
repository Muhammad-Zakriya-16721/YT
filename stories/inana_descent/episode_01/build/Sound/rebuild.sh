#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -B audit.py
python3 -B base.py
python3 -B mix.py
sha256sum -c stems.sha256
bash export.sh
