"""
Sinh video đòn chém từ một ảnh nhân vật bằng Wan2.2 TI2V-5B (mã nguồn mở, Apache 2.0), chạy trên Colab.

Chạy từ máy (cần đã đăng nhập Colab CLI):
  colab new -s wan --gpu T4
  colab install -s wan diffusers transformers accelerate ftfy imageio imageio-ffmpeg
  colab upload -s wan art/build/video/input.png /content/input.png
  colab exec -s wan -f tools/art/colab_wan_i2v.py
  colab download -s wan /content/out_7.mp4 art/build/video/out_7.mp4
  colab stop -s wan

Tham số đổi qua biến môi trường trên VM: WAN_PROMPT, WAN_FRAMES, WAN_STEPS, WAN_SIZE, WAN_SEEDS (vd "7,8,9").
GPU không có bf16 (T4) thì chạy fp16; VAE luôn chạy fp32. Lỗi giữa chừng: xem dòng in ra, không lọc output.
"""
import gc, os, time

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

import torch
from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanTransformer3DModel
from diffusers.utils import export_to_video
from PIL import Image

MODEL = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
SIZE = int(os.environ.get("WAN_SIZE", 512))
FRAMES = int(os.environ.get("WAN_FRAMES", 49))          # 4k+1
STEPS = int(os.environ.get("WAN_STEPS", 30))
SEEDS = [int(x) for x in os.environ.get("WAN_SEEDS", "7").split(",")]
PROMPT = os.environ.get("WAN_PROMPT", (
    "From the very first frame she moves. A chibi pixel art swordswoman with a brown ponytail, black and red robe, holding a giant dark grey greatsword with glowing red cracks "
    "in one hand. She immediately performs one sword slash: in the first second she steps back and raises the greatsword high "
    "behind her head with both hands, pauses, then swings it down hard diagonally in front of her body, the blade "
    "ends low near the ground, she holds the pose, then returns to her standing stance. Fast, snappy, heavy motion. "
    "Fixed camera, static plain white background, full body always visible, 2D game sprite animation."))
NEG = ("camera movement, zoom, pan, background change, scene cut, extra characters, extra limbs, extra swords, "
       "deformed hands, blurry, text, watermark, cropped body")

bf16 = torch.cuda.is_available() and torch.cuda.is_bf16_supported()
dt = torch.bfloat16 if bf16 else torch.float16
print("GPU:", torch.cuda.get_device_name(0), "| dtype:", dt)

# VM T4 chỉ có 12 GB RAM: không giữ text encoder (~11 GB) và transformer (~10 GB) cùng lúc.
# Bước 1: text encoder lên GPU, mã hóa prompt, giải phóng. Bước 2: transformer + VAE lên GPU.
t0 = time.time()
from transformers import UMT5EncoderModel
te = UMT5EncoderModel.from_pretrained(MODEL, subfolder="text_encoder", torch_dtype=dt).to("cuda")
p1 = WanImageToVideoPipeline.from_pretrained(MODEL, text_encoder=te, transformer=None, vae=None, torch_dtype=dt)
with torch.no_grad():
    pe, ne = p1.encode_prompt(PROMPT, NEG, do_classifier_free_guidance=True, num_videos_per_prompt=1,
                              max_sequence_length=512, device="cuda")
del p1, te; gc.collect(); torch.cuda.empty_cache()
print(f"mã hóa prompt {time.time() - t0:.0f}s", flush=True)

t0 = time.time()
tr = WanTransformer3DModel.from_pretrained(MODEL, subfolder="transformer", torch_dtype=dt).to("cuda")
# VAE fp16 trên GPU khi khử nhiễu (pipeline dùng nó mã hóa ảnh đầu vào); chuyển fp32 để giải mã sau khi giải phóng transformer
vae = AutoencoderKLWan.from_pretrained(MODEL, subfolder="vae", torch_dtype=torch.float32)
pipe = WanImageToVideoPipeline.from_pretrained(MODEL, text_encoder=None, tokenizer=None, transformer=tr, vae=vae,
                                               torch_dtype=dt)
pipe.to("cuda"); vae.to(torch.float16)
print(f"tải model {time.time() - t0:.0f}s", flush=True)

img = Image.open("/content/input.png").convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
for SEED in SEEDS:
    t0 = time.time()
    pipe.to("cuda"); vae.to(torch.float16)
    lat = pipe(image=img, prompt_embeds=pe, negative_prompt_embeds=ne, height=SIZE, width=SIZE, num_frames=FRAMES,
               num_inference_steps=STEPS, guidance_scale=5.0, output_type="latent",
               generator=torch.Generator("cuda").manual_seed(SEED)).frames
    pipe.transformer.to("cpu"); gc.collect(); torch.cuda.empty_cache()
    vae.to(torch.float32); vae.enable_tiling()
    mean = torch.tensor(vae.config.latents_mean).view(1, -1, 1, 1, 1).to("cuda", torch.float32)
    std = 1.0 / torch.tensor(vae.config.latents_std).view(1, -1, 1, 1, 1).to("cuda", torch.float32)
    with torch.no_grad():
        video = vae.decode(lat.to("cuda", torch.float32) / std + mean, return_dict=False)[0]
    out = pipe.video_processor.postprocess_video(video, output_type="pil")[0]
    export_to_video(out, f"/content/out_{SEED}.mp4", fps=24)
    print(f"seed {SEED}: {FRAMES} khung {time.time() - t0:.0f}s → /content/out_{SEED}.mp4", flush=True)
