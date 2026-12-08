"""takes.py (v3-23): pin, limit of unpinned takes, sync never deletes, overflow/trim, Drive enqueue on pin."""
import sys, os, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import takes, audio, store
d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "audio"))
enq = []; n = 0
def clip(seed):
    p = os.path.join(d, "audio", "p01.wav"); audio.write_wav(p, (0.1 * np.sin(np.linspace(0, 100 + seed, 2400 + seed))).astype(np.float32), 24000); return {"audio_file": "audio/p01.wav", "duration": 0.1}
for k in range(8): assert takes.sync(d, 0, clip(k), "fp", k, enq.append)
assert len(takes.listing(d, 0)) == 8, "sync never deletes"
cur = takes.current_id(d, 0, {"audio_file": "audio/p01.wav"}); assert cur == 8
assert takes.overflow(d, 0, cur) == [1, 2, 3, 4], takes.overflow(d, 0, cur)
takes.pin(d, 0, 1, True, enq.append); assert "audio/takes/p01_t1.wav" in enq and takes.FILE in enq
assert takes.overflow(d, 0, cur) == [2, 3, 4]
try: takes.trim(d, 0, [1]); raise SystemExit("trim must refuse a kept take")
except ValueError: pass
assert takes.trim(d, 0, [2, 3, 4]) == [2, 3, 4] and [t["id"] for t in takes.listing(d, 0)] == [1, 5, 6, 7, 8]
assert takes.overflow(d, 0, cur) == [] and not os.path.exists(os.path.join(d, "audio/takes/p01_t2.wav"))
try: takes.pin(d, 0, 99, True); raise SystemExit("unknown take")
except ValueError: pass
print("test_takes OK")
