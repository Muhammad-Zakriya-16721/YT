#!/bin/bash
set -euo pipefail
python3 -B audit.py
python3 -B base.py
python3 -B mix.py
bash export.sh
