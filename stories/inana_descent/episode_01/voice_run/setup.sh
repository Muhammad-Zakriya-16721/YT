#!/usr/bin/env bash
# Run only inside the approved isolated audition VM, from the uploaded folder.
set -euo pipefail

nvidia-smi --query-gpu=name,memory.total --format=csv
nvidia-smi --query-gpu=name --format=csv,noheader | grep -Eq '^NVIDIA (L4$|A100)'
df -h .
if ! command -v uv >/dev/null; then python -m pip install --target "$PWD/tool" -q uv; export PATH="$PWD/tool/bin:$PATH"; fi
if [ ! -x env/bin/python ]; then uv venv --python 3.10.15 env; fi
mkdir -p source
curl --retry 3 -fsSL https://codeload.github.com/inclusionAI/Ming-3.0-tts/tar.gz/c88c023ea6ccc08fd1e7a1d289cb6246c21deff1 | tar xz --strip-components=1 -C source
uv pip install --python env/bin/python --index-strategy unsafe-best-match -r source/requirements-tiny.txt
uv pip freeze --python env/bin/python > installed.txt
export HF_HUB_DISABLE_PROGRESS_BARS=1 HF_HUB_DOWNLOAD_TIMEOUT=120
env/bin/python -c 'from huggingface_hub import snapshot_download; snapshot_download("inclusionAI/Ming-3.0-tts-tiny",revision="4eda056fd56d6e368514b6f0aac6271f6e486f6c", local_dir="weights",ignore_patterns=["figures/*","*.pdf"],max_workers=5)'
PYTHONPATH=$PWD/source env/bin/python source/tools/preflight_tiny.py --model_path weights
