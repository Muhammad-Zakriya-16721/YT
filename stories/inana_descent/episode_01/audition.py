"""Run in the pinned Ming Tiny environment. This script never creates a runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import time

STYLES = {
    "01": "Mature male English storyteller, deep warm resonant voice with a little grain. Intimate, gentle and quietly mysterious. Natural conversational rhythm with subtle emotional turns.",
    "02": "Mature woman speaking English, warm low alto with a soft smoky edge. Confiding and expressive, a feeling of wonder giving way to quiet concern. Clear and unhurried.",
    "03": "Mature male British English documentary narrator. Smooth rounded baritone, measured and thoughtful, crisp diction. Tension builds through restraint and a gentle fall in pitch.",
    "04": "Mature female English narrator with a clear mellow mid-register voice. Poised and direct, natural phrasing, a hint of sadness beneath a steady sense of authority.",
}
OPENING = "385f7b62c643364978b99419c40ea609f71f9d17a4c2aa93fc083fc8c33640e1"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def requests(path):
    if digest(path) != OPENING:
        raise ValueError("Opening changed. Review text and refresh approved hash.")
    from ming_tiny.task_protocol import resolve_task_request
    result = {}
    for name, style in STYLES.items():
        req = dict(task="voice_design", text=path.read_text(encoding="utf8").strip(), style=style)
        resolve_task_request(**req)
        result[name] = req
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", type=Path, help="New directory for four WAVs")
    parser.add_argument("--model", type=Path)
    args = parser.parse_args()
    jobs = requests(Path(__file__).with_name("opening-a.txt"))
    print("Requests validated:", list(jobs), flush=True)
    if args.render is None:
        return
    if not args.model or not args.model.is_dir():
        parser.error("Provide the verified local Tiny checkpoint with --model")
    import torch
    import soundfile as sf
    from ming_tiny import MingTinyTTS
    device = torch.cuda.get_device_name(0)
    if "L4" not in device.split():
        raise RuntimeError(device)
    args.render.mkdir()
    model = MingTinyTTS.from_pretrained(str(args.model), device="cuda:0", text_normalization=False)
    for name, request in jobs.items():
        print("Starting", name, flush=True)
        wav = args.render / (name + ".wav")
        torch.cuda.reset_peak_memory_stats()
        start = time.monotonic()
        output = model.generate(**request, output_path=str(wav), seed=1234)
        data = sf.info(str(wav))
        if not data.frames or data.frames != output.waveform.shape[-1]:
            raise ValueError(f"Unexpected WAV length for {name}")
        report = dict(take=name, device=device, seed=1234, stopped=bool(output.stopped),
                      seconds=data.duration, rate=data.samplerate, sha256=digest(wav),
                      elapsed=time.monotonic()-start, peak_bytes=torch.cuda.max_memory_allocated())
        (args.render / (name + ".json")).write_text(json.dumps(report, indent=2))
        print(report, flush=True)


if __name__ == "__main__":
    main()
