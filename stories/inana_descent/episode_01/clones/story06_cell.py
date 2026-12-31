from pathlib import Path
from IPython.display import Audio, display
from google.colab import files
import hashlib, os, subprocess, tempfile

text = """Before Inana goes down to the land of the dead, she tells a woman how to mourn her.

The woman’s name is Ninshubur.

Inana tells her what to wear and where to beat the drum. She even gives her the words to use when she begs the gods for help.

Ninshubur does everything she’s asked.

And it works. Inana comes home.

But the demons come with her. And the first person they want in her place is Ninshubur."""

root = Path("/content/narrator")
ref = root / "ref.wav"
assert hashlib.sha256(ref.read_bytes()).hexdigest() == "69062b51b0c241afa40fd8d7eb70ec842b0aca509c057082abea37c8382b9e7a", "Check narrator_v2"
out = Path(tempfile.mkdtemp(prefix="story06-", dir=root))
(out / "opening.txt").write_text(text)
runner = """
from ming_tiny import MingTinyTTS
from pathlib import Path
import sys
folder = Path(sys.argv[1])
model = MingTinyTTS.from_pretrained("weights", device="cuda:0", text_normalization=False)
result = model.generate(task="basic", text=(folder/"opening.txt").read_text(),
    prompt_wav="ref.wav", speed="中速", pitch="中", volume="中", seed=1234,
    output_path=str(folder/"story06.wav"))
if not result.stopped:
    print("Check ending for truncation")
"""
subprocess.run([str(root/"env/bin/python"), "-u", "-c", runner, str(out)],
               cwd=root, env=dict(os.environ, PYTHONPATH=str(root/"source")), check=True)
display(Audio(filename=str(out/"story06.wav")))
files.download(str(out/"story06.wav"))
