# Parallax · Shorts · AI video — one test clip on a free Kaggle T4.
# Model: Wan 2.2 TI2V-5B (Apache 2.0), via diffusers. Output: /kaggle/working/clip.mp4
# 704x1280 (9:16), 121 frames at 24 fps = ~5 s. T4 has no fast bf16, so the
# transformer runs in fp16 (a short preflight checks for NaNs and falls back to bf16).
import subprocess, sys, time, json, os
t0 = time.time()
def log(*a):
    print(f"[{time.time()-t0:7.0f}s]", *a, flush=True)

import urllib.request
for u in ("https://pypi.org/simple/diffusers/", "https://huggingface.co/api/models/Wan-AI/Wan2.2-TI2V-5B-Diffusers"):
    try:
        log("net", u, urllib.request.urlopen(u, timeout=20).status)
    except Exception as e:
        log("net FAIL", u, repr(e)); raise SystemExit("no internet in this Kaggle session")
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers>=0.35",
                "transformers>=4.49", "accelerate", "ftfy", "imageio", "imageio-ffmpeg"], check=True)
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch, numpy as np
from diffusers import WanPipeline, AutoencoderKLWan, WanTransformer3DModel
from diffusers.utils import export_to_video
from transformers import UMT5EncoderModel

MID = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
# Test shot (Dec 14): Moon south pole, low sun, rover at a permanently shadowed crater.
PROMPT = ("Photorealistic cinematic vertical shot on the Moon's south pole at very low sun. "
  "A small six-wheeled NASA lunar rover, white body, solar panels and a camera mast, stands on the sunlit rim "
  "of a deep crater whose floor is in total black shadow. The sun is just above the horizon to the side, "
  "so the rover casts an extremely long, hard-edged shadow across grey powdery regolith with small boulders. "
  "Pure black sky, no atmosphere, no haze. A small blue and white Earth hangs low just above the horizon, "
  "tiny in the sky. The camera slowly and steadily pushes in toward the rover. High contrast, sharp shadows, "
  "IMAX documentary photography, 35mm film grain.")
NEG = ("blue sky, haze, fog, mist, atmosphere, clouds, glow, bloom, lens flare, big Earth, large planet, "
  "two moons, stars, star trails, text, watermark, logo, cartoon, CGI render, painting, blurry, low quality, "
  "deformed wheels, people, astronaut, water, plants, static frame, jitter")
SEED, STEPS = 7, 40
log("GPU:", torch.cuda.get_device_name(0), torch.cuda.device_count())

def build(tdtype):
    vae = AutoencoderKLWan.from_pretrained(MID, subfolder="vae", torch_dtype=torch.float32)
    te = UMT5EncoderModel.from_pretrained(MID, subfolder="text_encoder", torch_dtype=torch.bfloat16)
    tr = WanTransformer3DModel.from_pretrained(MID, subfolder="transformer", torch_dtype=tdtype)
    pipe = WanPipeline.from_pretrained(MID, vae=vae, text_encoder=te, transformer=tr, torch_dtype=tdtype)
    # Weights stay in CPU RAM and stream to the GPU layer by layer, so the 720p
    # activations (~27k tokens) fit in the T4's 15 GB.
    pipe.enable_sequential_cpu_offload()
    try:
        pipe.vae.enable_tiling()
    except Exception as e:
        log("no vae tiling:", e)
    return pipe

def run(pipe, h, w, n, steps, seed):
    g = torch.Generator("cpu").manual_seed(seed)
    return pipe(prompt=PROMPT, negative_prompt=NEG, height=h, width=w, num_frames=n,
                num_inference_steps=steps, guidance_scale=5.0, generator=g,
                output_type="np").frames[0]

def ok(frames):
    f = np.asarray(frames)
    return np.isfinite(f).all() and f.std() > 0.02

pipe = build(torch.float16)
log("loaded fp16; preflight 352x640x17, 6 steps")
pre = run(pipe, 640, 352, 17, 6, SEED)
if not ok(pre):
    log("fp16 preflight failed (NaN/flat) -> bf16")
    del pipe; torch.cuda.empty_cache()
    pipe = build(torch.bfloat16)
else:
    log("fp16 preflight ok, std", float(np.asarray(pre).std()))

frames = None
for (h, w) in ((1280, 704), (832, 480)):
    log(f"main render {w}x{h}x121, steps", STEPS)
    try:
        frames = run(pipe, h, w, 121, STEPS, SEED); break
    except torch.OutOfMemoryError as e:
        log("OOM at", w, h, "->", str(e)[:120]); torch.cuda.empty_cache()
if frames is None:
    raise SystemExit("out of memory at both sizes")
log("render done, ok:", ok(frames))
os.makedirs("/kaggle/working", exist_ok=True)
export_to_video(frames, "/kaggle/working/clip.mp4", fps=24)
import imageio
for i in (0, 60, 120):
    imageio.imwrite(f"/kaggle/working/frame_{i:03d}.png", (np.clip(frames[i], 0, 1) * 255).astype("uint8"))
json.dump({"seconds": round(time.time()-t0), "steps": STEPS, "seed": SEED, "model": MID,
           "gpu": torch.cuda.get_device_name(0)}, open("/kaggle/working/meta.json", "w"))
log("saved")
