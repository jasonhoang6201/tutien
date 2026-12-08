"""
Sinh video đòn chém từ một ảnh nhân vật bằng Wan2.2 I2V-A14B (Apache 2.0), bản GGUF Q4_K_M, chạy trên Colab L4.

A14B gồm 2 transformer 14B: transformer chạy các bước nhiễu cao, transformer_2 chạy các bước nhiễu thấp.
Q4_K_M mỗi cái 9,7 GB; L4 có 22,5 GB nên không giữ cả hai trên GPU. enable_model_cpu_offload chỉ giữ model
đang chạy trên GPU, đổi model một lần ở mốc boundary_ratio.

Chạy từ máy (cần đã đăng nhập Colab CLI):
  colab new -s w14 --gpu L4
  colab install -s w14 diffusers transformers accelerate ftfy imageio imageio-ffmpeg gguf
  colab upload -s w14 art/build/video/input.png /content/input.png
  colab exec -s w14 -f tools/art/colab_wan14b_i2v.py --timeout 0 --env WAN_SEEDS=11,42
  colab download -s w14 /content/w14_11.mp4 art/build/video/w14_11.mp4
  colab stop -s w14

Tham số qua --env: WAN_PROMPT, WAN_FRAMES, WAN_STEPS, WAN_SIZE, WAN_SEEDS, WAN_QUANT (Q4_K_M | Q3_K_M | Q5_K_M).
"""
import gc, os, time

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

import torch
from diffusers import AutoencoderKLWan, GGUFQuantizationConfig, WanImageToVideoPipeline, WanTransformer3DModel
from diffusers.utils import export_to_video
from PIL import Image
from transformers import UMT5EncoderModel

MODEL = "Wan-AI/Wan2.2-I2V-A14B-Diffusers"
Q = os.environ.get("WAN_QUANT", "Q4_K_M")
GGUF = "https://huggingface.co/QuantStack/Wan2.2-I2V-A14B-GGUF/blob/main/{0}/Wan2.2-I2V-A14B-{0}-" + Q + ".gguf"
SIZE = int(os.environ.get("WAN_SIZE", 512))
FRAMES = int(os.environ.get("WAN_FRAMES", 49))          # 4k+1; A14B sinh 16 fps
STEPS = int(os.environ.get("WAN_STEPS", 30))
SEEDS = [int(x) for x in os.environ.get("WAN_SEEDS", "7").split(",")]
PROMPT = os.environ.get("WAN_PROMPT", (
    "A chibi pixel art swordswoman with a brown ponytail, black and red robe, holding a giant dark grey greatsword "
    "with glowing red cracks in one hand. She performs one sword slash: she steps back and raises the greatsword "
    "high behind her head with both hands, then swings it down hard diagonally in front of her body, the blade ends "
    "low near the ground, she holds the pose, then returns to her standing stance. Fast, snappy, heavy motion. "
    "Fixed camera, static plain white background, full body always visible, 2D game sprite animation."))
NEG = ("camera movement, zoom, pan, background change, scene cut, extra characters, extra limbs, extra swords, "
       "two swords, deformed hands, blurry, text, watermark, cropped body")

dt = torch.bfloat16
print("GPU:", torch.cuda.get_device_name(0), "| quant:", Q, flush=True)

# Bước 1: text encoder lên GPU, mã hóa prompt, giải phóng (VM không đủ RAM giữ nó cùng 2 transformer)
t0 = time.time()
te = UMT5EncoderModel.from_pretrained(MODEL, subfolder="text_encoder", torch_dtype=dt).to("cuda")
p1 = WanImageToVideoPipeline.from_pretrained(MODEL, text_encoder=te, transformer=None, transformer_2=None, vae=None,
                                             torch_dtype=dt)
with torch.no_grad():
    pe, ne = p1.encode_prompt(PROMPT, NEG, do_classifier_free_guidance=True, num_videos_per_prompt=1,
                              max_sequence_length=512, device="cuda")
del p1, te; gc.collect(); torch.cuda.empty_cache()
print(f"mã hóa prompt {time.time() - t0:.0f}s", flush=True)

# Bước 2: 2 transformer GGUF + VAE, offload từng model
t0 = time.time()
qc = GGUFQuantizationConfig(compute_dtype=dt)
tr = WanTransformer3DModel.from_single_file(GGUF.format("HighNoise"), quantization_config=qc, config=MODEL,
                                            subfolder="transformer", torch_dtype=dt)
tr2 = WanTransformer3DModel.from_single_file(GGUF.format("LowNoise"), quantization_config=qc, config=MODEL,
                                             subfolder="transformer_2", torch_dtype=dt)
vae = AutoencoderKLWan.from_pretrained(MODEL, subfolder="vae", torch_dtype=torch.float32)
pipe = WanImageToVideoPipeline.from_pretrained(MODEL, text_encoder=None, tokenizer=None, transformer=tr,
                                               transformer_2=tr2, vae=vae, torch_dtype=dt)
pipe.enable_model_cpu_offload()
print(f"tải model {time.time() - t0:.0f}s", flush=True)

img = Image.open("/content/input.png").convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
for SEED in SEEDS:
    t0 = time.time()
    out = pipe(image=img, prompt_embeds=pe, negative_prompt_embeds=ne, height=SIZE, width=SIZE, num_frames=FRAMES,
               num_inference_steps=STEPS, guidance_scale=3.5, guidance_scale_2=3.5,
               generator=torch.Generator("cuda").manual_seed(SEED)).frames[0]
    export_to_video(out, f"/content/w14_{SEED}.mp4", fps=16)
    print(f"seed {SEED}: {FRAMES} khung {time.time() - t0:.0f}s → /content/w14_{SEED}.mp4", flush=True)
