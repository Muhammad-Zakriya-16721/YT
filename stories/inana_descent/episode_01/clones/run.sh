#!/usr/bin/env bash
# Run only inside the approved isolated audition VM, from the uploaded folder.
set -euo pipefail
cd /content/narrator
nvidia-smi --query-gpu=name,memory.total --format=csv
test "$(nvidia-smi --query-gpu=name --format=csv,noheader)" = "NVIDIA L4"
df -h .
if ! command -v uv >/dev/null; then python -m pip install -q uv; fi
uv venv --python 3.10.15 env
mkdir source
curl --retry 3 -fsSL https://codeload.github.com/inclusionAI/Ming-3.0-tts/tar.gz/c88c023ea6ccc08fd1e7a1d289cb6246c21deff1 | tar xz --strip-components=1 -C source
uv pip install --python env/bin/python --index-strategy unsafe-best-match -r source/requirements-tiny.txt
uv pip freeze --python env/bin/python > installed.txt
export HF_HUB_DISABLE_PROGRESS_BARS=1 HF_HUB_DOWNLOAD_TIMEOUT=120
env/bin/python -c 'from huggingface_hub import snapshot_download; snapshot_download("inclusionAI/Ming-3.0-tts-tiny",revision="4eda056fd56d6e368514b6f0aac6271f6e486f6c", local_dir="weights",ignore_patterns=["figures/*","*.pdf"],max_workers=5)'
PYTHONPATH=$PWD/source env/bin/python source/tools/preflight_tiny.py --model_path weights
(
  set -e
  uv venv --python 3.11 voxenv
  uv pip install --python voxenv/bin/python -r vox.txt
  uv pip freeze --python voxenv/bin/python >vox-installed.txt
  voxenv/bin/python -c 'from huggingface_hub import snapshot_download; snapshot_download("openbmb/VoxCPM2",revision="7936080b41163874f38610f46f438e2c0757f9fd", local_dir="voxweights",max_workers=4)'
) > vox-setup.log 2>&1 &
setup=$!
ming=0
PYTHONPATH=$PWD/source env/bin/python -u compare.py ming || ming=$?
wait "$setup" || { tail -40 vox-setup.log; exit 1; }
voxenv/bin/python -u compare.py vox
exit "$ming"
