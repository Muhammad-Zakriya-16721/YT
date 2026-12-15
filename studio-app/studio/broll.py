"""AI B-roll made on the Colab GPU: Wan2.1 text-to-video 1.3B (Apache-2.0) through Hugging Face Diffusers, saved into the video's media registry
like an uploaded clip (origin 'ai_local', AI class 'photoreal' so it carries the 'AI-generated video' tag and the description's AI note).

Why Diffusers and not the official Wan repo: the official code calls flash-attention 2 directly (wan/modules/model.py), which may not run on a T4;
Diffusers uses PyTorch attention. Model card example: VAE in float32, model in bfloat16, 480x832, guidance 5.0, 15 fps. A T4 has no bfloat16
hardware, so the default here is float16: UNVERIFIED that it gives clean frames (colab test: repo-review/colab/wan21_broll_test.ipynb).
Idea from the B-roll steps of harry0703/MoneyPrinterTurbo and OpenMontage (stock/AI footage per beat); no code copied.

GPU parts are injected (pipe), so the rest is tested here with a fake pipeline.
"""
import os
import tempfile

MODEL_ID = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
FPS = 15
MAX_FRAMES = 81                       # the model card example length (about 5.4 s at 15 fps)
SIZES = {"16:9": (832, 480), "9:16": (480, 832)}      # width, height: the 480p size the 1.3B model is trained for
NEGATIVE = ("text, subtitles, watermark, logo, bright tones, overexposed, static, blurred details, worst quality, low quality, JPEG artifacts, "
            "ugly, deformed, disfigured, extra fingers, poorly drawn hands, poorly drawn faces, fused fingers, messy background, walking backwards")


def frames_for(seconds, fps=FPS):
    """Wan needs 4k+1 frames. The shortest count that covers `seconds`, capped at MAX_FRAMES (longer shots loop or hold in the render)."""
    n = max(5, int(round(seconds * fps)))
    n = 4 * ((n - 1 + 3) // 4) + 1
    return min(n, MAX_FRAMES)


def build_prompt(text, look="", aspect="16:9"):
    """A B-roll prompt from a beat's narration. Wan follows plain descriptive English; no camera jargon is required."""
    from . import packets
    nar = packets.safe_line(text, 600, pipes=False)
    parts = ["Cinematic documentary B-roll footage that shows what this narration describes:", f'"{nar}".',
             "Slow, steady camera movement, natural light, period-accurate details, one clear subject, realistic.",
             f"Visual style: {packets.safe_line(look, 300, pipes=False)}." if look and look.strip() else "",
             "No text, no captions, no logos."]
    return " ".join(p for p in parts if p)


def load_pipeline(dtype="float16", offload=True):
    """Colab only (downloads several GB). Returns a WanPipeline ready to call."""
    import torch
    from diffusers import AutoencoderKLWan, WanPipeline
    vae = AutoencoderKLWan.from_pretrained(MODEL_ID, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanPipeline.from_pretrained(MODEL_ID, vae=vae, torch_dtype=getattr(torch, dtype))
    if offload:
        pipe.enable_model_cpu_offload()
    else:
        pipe.to("cuda")
    return pipe


def generate(pipe, prompt, seconds, aspect, out, seed=0, guidance=5.0, steps=None):
    """Writes an mp4 to `out`. Raises RuntimeError when the frames come back black (a known float16 failure mode), so nothing broken is registered."""
    import numpy as np
    W, H = SIZES[aspect]
    kw = {"num_inference_steps": steps} if steps else {}
    gen = None
    try:
        import torch
        gen = torch.Generator("cpu").manual_seed(int(seed))
    except ImportError:
        pass
    frames = pipe(prompt=prompt, negative_prompt=NEGATIVE, height=H, width=W, num_frames=frames_for(seconds), guidance_scale=guidance,
                  generator=gen, **kw).frames[0]
    arr = np.asarray(frames, dtype=np.float32)
    if arr.max() > 1.5:
        arr = arr / 255.0
    if not np.isfinite(arr).all() or arr.mean() < 0.02:
        raise RuntimeError("the model returned black or broken frames (try dtype='bfloat16' on a newer GPU, or another seed)")
    write_mp4(arr, out, FPS)
    return out


def write_mp4(frames, out, fps=FPS):
    """frames: (n, h, w, 3) floats 0..1. Encoded with ffmpeg (H.264, yuv420p) so the media registry accepts it like any upload."""
    import subprocess
    import numpy as np
    a = (np.clip(np.asarray(frames), 0, 1) * 255).astype("uint8")
    n, h, w, _ = a.shape
    p = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], input=a.tobytes(), capture_output=True)
    if p.returncode:
        raise RuntimeError("ffmpeg could not write the clip: " + p.stderr.decode(errors="replace")[-400:])
    return out


def add_to_registry(registry, pipe, text, seconds, aspect="16:9", look="", seed=0, label=None):
    """Generates one clip for a beat's narration and imports it. Returns the registry entry (its id goes in a scene's media ref)."""
    prompt = build_prompt(text, look, aspect)
    d = tempfile.mkdtemp(prefix="broll_")
    try:
        clip = generate(pipe, prompt, seconds, aspect, os.path.join(d, "broll.mp4"), seed=seed)
        return registry.import_file(clip, orig_name=f"wan_broll_seed{seed}.mp4", origin="ai_local", ai_class="photoreal",
                                    tool_note=f"Wan2.1 T2V 1.3B ({MODEL_ID}, Apache-2.0), seed {seed}", prompt_text=prompt, label=label)
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)
