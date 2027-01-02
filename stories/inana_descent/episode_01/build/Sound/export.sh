#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
exec bash ../Animation/release_intro.sh "$@"
