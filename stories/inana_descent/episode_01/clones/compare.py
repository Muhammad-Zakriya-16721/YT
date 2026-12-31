"""Run each model in a separate process. Private inputs are supplied at runtime."""
from pathlib import Path
import hashlib
import json
import random
import sys
import time

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jobs():
    text = Path("opening-a.txt")
    if digest(text) != "385f7b62c643364978b99419c40ea609f71f9d17a4c2aa93fc083fc8c33640e1":
        raise ValueError("Review opening before changing it")
    line = text.read_text().strip()
    spoken = Path("transcript.txt").read_text().strip()
    if not spoken:
        raise ValueError("Reference transcript missing")
    ref = str(Path("ref.wav").resolve(strict=True))
    return {
        "ming": {
            "01": dict(task="seed", text=line, prompt_wav=ref, prompt_text=spoken,
                       target_language="English"),
            "04": dict(task="basic", text=line, prompt_wav=ref, speed="慢速",
                       pitch="中", volume="中"),
        },
        "vox": {
            "02": dict(reference_wav_path=ref,
                       text="(warm, quietly conversational, unhurried, growing uneasy)" + line),
            "03": dict(text=line, reference_wav_path=ref, prompt_wav_path=ref, prompt_text=spoken),
        }
    }


def main(name):
    requests = jobs()
    if name in ("validate", "ming"):
        from ming_tiny.task_protocol import resolve_task_request
        for kw in requests["ming"].values():
            resolve_task_request(**kw)
    if name == "validate":
        print("Ming requests validated")
        return
    import numpy as np
    import torch
    import soundfile as sf
    device = torch.cuda.get_device_name(0)
    if device != "NVIDIA L4":
        raise ValueError(device)
    out = Path("takes")
    out.mkdir(exist_ok=True)
    if name == "ming":
        from ming_tiny import MingTinyTTS
        model = MingTinyTTS.from_pretrained("weights", device="cuda:0", text_normalization=False)
    elif name == "vox":
        from voxcpm import VoxCPM
        model = VoxCPM.from_pretrained("voxweights", load_denoiser=False, optimize=False)
    else:
        raise ValueError(name)
    for number, kw in requests[name].items():
        wav = out / (number + ".wav")
        report = wav.with_suffix(".json")
        if report.exists() or wav.exists():
            raise FileExistsError(wav)
        print("Starting", number, flush=True)
        random.seed(1234)
        np.random.seed(1234)
        torch.manual_seed(1234)
        torch.cuda.reset_peak_memory_stats()
        start = time.monotonic()
        stopped = None
        if name == "ming":
            result = model.generate(**kw, output_path=str(wav), seed=1234)
            stopped = bool(result.stopped)
        else:
            data = model.generate(**kw, normalize=False, cfg_value=2.0, inference_timesteps=10)
            sf.write(wav, data, model.tts_model.sample_rate)
        info = sf.info(wav)
        if info.frames <= 0 or info.channels != 1:
            raise ValueError("Invalid render")
        stats = dict(take=number, model=name, device=device, stopped=stopped,
                     seconds=info.duration, rate=info.samplerate, sha256=digest(wav),
                     elapsed=time.monotonic()-start, peak_bytes=torch.cuda.max_memory_allocated())
        report.write_text(json.dumps(stats, indent=2))
        print(stats, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
