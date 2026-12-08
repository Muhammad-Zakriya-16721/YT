"""Smoke test for the REAL Colab runtime (v3-22). A cell runs this file: exec(open('/content/core/colab_smoke.py').read()). It prints ONE line `SMOKE {...json...}` and writes
`<Drive>/VoxCPM_Studio/smoke_<date>.json`. It checks what cannot be checked in the CPU sandbox: the GPU, loading the 3 models (real seconds), one 2-paragraph video through the real
engine, a Drive write/read/checksum, and that the Drive mount could be flushed (a dry check: nothing is unmounted). Needs `models` and `ROOT` from the notebook's earlier cells; a missing
piece shows as its own failed step, never as a crash. The result is only as good as the run: nothing here was run on a real Colab when this file was written (UNVERIFIED until the first run)."""
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time

PARAS = ["Roman engineers carried water across valleys on tall stone arches.", "The slope of the channel fell only a few centimetres in every hundred metres."]


def _timed(res, name, fn):
    t0 = time.time()
    try:
        info = fn() or {}
        res["steps"][name] = {"ok": info.pop("ok", True), "s": round(time.time() - t0, 1), **info}
    except Exception as e:                                   # a failed step is a result, not a crash
        res["steps"][name] = {"ok": False, "s": round(time.time() - t0, 1), "error": f"{type(e).__name__}: {str(e)[:240]}"}


def step_imports(env):
    import importlib
    mods = ["studio.app", "studio.models", "studio.session", "studio.voices", "studio.storage", "gradio", "torch"]
    bad = {}
    for m in mods:
        try:
            importlib.import_module(m)
        except Exception as e:
            bad[m] = f"{type(e).__name__}: {str(e)[:120]}"
    return {"ok": not bad, "failed": bad}


def step_gpu(env):
    out = {}
    r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10)
    out["nvidia_smi"] = r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else f"failed (code {r.returncode})"
    import torch
    free, tot = torch.cuda.mem_get_info()
    out.update({"torch_name": torch.cuda.get_device_name(0), "mem_free_mb": round(free / 1048576), "mem_total_mb": round(tot / 1048576)})
    out["ok"] = r.returncode == 0
    return out


def step_models(env):
    m = env["models"]
    info = {}
    for k in ("voice", "checker", "aligner"):
        was = m.loaded(k)
        m.get(k)
        info[k] = {"was_loaded": was, "load_s": m.load_s.get(k), "gpu_mb": m.mb.get(k)}
    return {"models": info}


def step_video(env):
    from studio import session as SS, voices
    root, m = env["ROOT"], env["models"]
    vl = [v["id"] for v in voices.list_voices(root) if not v.get("needs_transcript")]
    if not vl:
        return {"ok": True, "skipped": "no voice with a confirmed transcript in VoxCPM_Studio/voices"}
    tmp = tempfile.mkdtemp(prefix="smoke_")
    try:
        S = SS.Session(tmp, m.engine_factory(root), shared=root)
        S.new_video("Smoke", 99, "Smoke test", PARAS, vl[0], settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}, voice_sig=voices.signature(voices.load_voice(root, vl[0])))
        t0 = time.time()
        S.engine.start()
        S.engine.join(600)
        snap = S.engine.snapshot()
        paras = snap.get("paragraphs") or []
        return {"ok": snap.get("state") == "done", "state": snap.get("state"), "error": snap.get("error"), "voice": vl[0], "generation_s": round(time.time() - t0, 1),
                "clip_seconds": [round(p.get("duration") or 0, 1) for p in paras]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def step_drive(env):
    root = env["ROOT"]
    d = os.path.join(root, ".smoke_tmp")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "x.bin")
    blob = os.urandom(1 << 20)
    with open(p, "wb") as f:
        f.write(blob)
        f.flush()
        os.fsync(f.fileno())
    with open(p, "rb") as f:
        back = f.read()
    same = hashlib.sha256(back).hexdigest() == hashlib.sha256(blob).hexdigest()
    shutil.rmtree(d, ignore_errors=True)
    mount = env.get("mount", "/content/drive")
    return {"ok": same, "sha256_same": same, "is_mount": os.path.ismount(mount), "free_gb": round(shutil.disk_usage(root).free / 1e9, 1),
            "flush_check": "dry: mount present and writable; nothing was unmounted"}


STEPS = (("imports", step_imports), ("gpu", step_gpu), ("models", step_models), ("video", step_video), ("drive", step_drive))


def run(env, steps=STEPS, write=True):
    res = {"v": 1, "date": datetime.date.today().isoformat(), "at": time.strftime("%H:%M:%S"), "steps": {}}
    for name, fn in steps:
        _timed(res, name, lambda fn=fn: fn(env))
    res["ok"] = all(s["ok"] for s in res["steps"].values())
    res["skipped"] = [k for k, s in res["steps"].items() if s.get("skipped")]
    line = "SMOKE " + json.dumps(res, sort_keys=True, default=str)
    print(line)
    if write:
        try:
            out = os.path.join(env["ROOT"], f"smoke_{res['date']}.json")
            with open(out, "w", encoding="utf-8") as f:
                json.dump(res, f, indent=1, sort_keys=True, default=str)
            print("written:", out)
        except OSError as e:
            print("could not write the result file:", repr(e)[:150])
    return res


if "models" in globals() and "ROOT" in globals() and __name__ != "colab_smoke":          # exec'd by the notebook cell: run now
    SMOKE = run({"models": globals()["models"], "ROOT": globals()["ROOT"]})
