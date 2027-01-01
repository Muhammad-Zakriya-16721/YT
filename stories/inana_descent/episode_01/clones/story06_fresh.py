"""Run in a new L4 Colab cell. Supply only the original narrator_v2 WAV or its ZIP."""
from google.colab import files
from IPython.display import Audio, display
from pathlib import Path
import hashlib, io, os, subprocess, tempfile, zipfile

texts = {'opening': 'Before Inana goes down to the land of the dead, she tells a woman how to mourn her.\n\nThe woman’s name is Ninshubur.\n\nInana tells her what to wear and where to beat the drum. She even gives her the words to use when she begs the gods for help.\n\nNinshubur does everything she’s asked.\n\nAnd it works. Inana comes home.\n\nBut the demons come with her. And the first person they want in her place is Ninshubur.', 'return': 'And waiting at the door is Ninshubur.\n\nShe’s been sitting in the dust. Her clothes are filthy. At the sight of Inana, she falls at her feet.\n\nThe demons tell Inana she can go on home. They’ll take this woman back with them.\n\nNow it’s Inana’s turn to speak for Ninshubur.\n\nShe tells them about the drum. About the journey her minister made alone, from one god’s house to the next. This woman is the reason she’s alive. How could she give her up?\n\nThey move on.'}
setup = r"""#!/usr/bin/env bash
# Run only inside the approved isolated audition VM, from the uploaded folder.
set -euo pipefail

nvidia-smi --query-gpu=name,memory.total --format=csv
test "$(nvidia-smi --query-gpu=name --format=csv,noheader)" = "NVIDIA L4"
df -h .
if ! command -v uv >/dev/null; then python -m pip install -q uv; fi
if [ ! -x env/bin/python ]; then uv venv --python 3.10.15 env; fi
mkdir -p source
curl --retry 3 -fsSL https://codeload.github.com/inclusionAI/Ming-3.0-tts/tar.gz/c88c023ea6ccc08fd1e7a1d289cb6246c21deff1 | tar xz --strip-components=1 -C source
uv pip install --python env/bin/python --index-strategy unsafe-best-match -r source/requirements-tiny.txt
uv pip freeze --python env/bin/python > installed.txt
export HF_HUB_DISABLE_PROGRESS_BARS=1 HF_HUB_DOWNLOAD_TIMEOUT=120
env/bin/python -c 'from huggingface_hub import snapshot_download; snapshot_download("inclusionAI/Ming-3.0-tts-tiny",revision="4eda056fd56d6e368514b6f0aac6271f6e486f6c", local_dir="weights",ignore_patterns=["figures/*","*.pdf"],max_workers=5)'
PYTHONPATH=$PWD/source env/bin/python source/tools/preflight_tiny.py --model_path weights
"""
runner = """
from ming_tiny import MingTinyTTS
from pathlib import Path
import sys
out = Path(sys.argv[1])
model = MingTinyTTS.from_pretrained("weights", device="cuda:0", text_normalization=False)
for name in sys.argv[2:]:
    print("Rendering", name, flush=True)
    result = model.generate(task="basic", text=(out/(name+".txt")).read_text(),
        prompt_wav="ref.wav", speed="中速", pitch="中", volume="中", seed=1234,
        output_path=str(out/(name+".wav")))
    print(name, "normal stop", result.stopped, flush=True)
    del result
"""

def main():
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True).strip()
    if gpu != "NVIDIA L4":
        raise RuntimeError("Select L4 before running. Found " + gpu)
    root = Path("/content/narrator")
    root.mkdir(exist_ok=True)
    ref = root / "ref.wav"
    if not ref.exists():
        print("Choose narrator-v2.zip or the original ref.wav")
        data, = files.upload().values()
        if zipfile.is_zipfile(io.BytesIO(data)):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                data = z.read("ref.wav")
    else:
        data = ref.read_bytes()
    if hashlib.sha256(data).hexdigest() != "69062b51b0c241afa40fd8d7eb70ec842b0aca509c057082abea37c8382b9e7a":
        raise ValueError("Expected the original narrator_v2 reference")
    if not ref.exists():
        ref.write_bytes(data)
    subprocess.run(["bash", "-c", setup], cwd=root, check=True)
    out = Path(tempfile.mkdtemp(prefix="story06-", dir=root))
    for name, text in texts.items():
        (out/(name+".txt")).write_text(text)
    print("Saving files in", out, flush=True)
    subprocess.run([str(root/"env/bin/python"), "-u", "-c", runner, str(out), *texts],
                   cwd=root, env=dict(os.environ, PYTHONPATH=str(root/"source")), check=True)
    bundle = out / "story06-test.zip"
    with zipfile.ZipFile(bundle, "x") as z:
        for name in texts:
            wav = out/(name+".wav")
            print(name.title())
            display(Audio(filename=str(wav)))
            for path in (wav, wav.with_suffix(".txt")):
                z.write(path, path.name)
    files.download(str(bundle))

main()
