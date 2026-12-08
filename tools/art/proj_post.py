"""
Hậu kỳ cho blender_proj.py: so tư thế đứng với khung tĩnh, ghép bảng khung và GIF.

Chạy: python3 tools/art/proj_post.py
  → art/build/proj/sheet.png (các khung, phóng 4×), docs/demo-nhan-vat/blender-chem-south-east.gif
"""
import glob, os

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
D = os.path.join(ROOT, "art/build/proj")
SRC = os.path.join(ROOT, "art/tieu-viem/0/khong-thuoc/south-east.png")
GIF = os.path.join(ROOT, "docs/demo-nhan-vat/blender-chem-south-east.gif")
OX, OY, S = 20, 26, 4
BG = (58, 74, 62, 255)
# thời lượng từng khung (ms): 12 fps; khung va chạm (t=0 nằm giữa khung 6 và 7) giữ thêm 140 ms như hit-stop
HIT = 7


def main():
    spr = Image.open(SRC).convert("RGBA")
    rest = Image.open(os.path.join(D, "rest.png")).convert("RGBA")
    ref = Image.new("RGBA", rest.size, (0, 0, 0, 0)); ref.paste(spr, (OX, OY))
    a, b = np.array(ref), np.array(rest)
    diff = (np.abs(a.astype(int) - b.astype(int)).max(-1) > 2) & ((a[..., 3] > 127) | (b[..., 3] > 127))
    print(f"tư thế đứng lệch {diff.sum()} px / {(a[..., 3] > 127).sum()} px khung tĩnh")

    frames = [Image.open(p).convert("RGBA") for p in sorted(glob.glob(os.path.join(D, "f_*.png")))]
    w, h = frames[0].size
    sheet = Image.new("RGBA", (w * len(frames), h), BG)
    gif = []
    for i, f in enumerate(frames):
        bg = Image.new("RGBA", (w, h), BG); bg.alpha_composite(f)
        sheet.paste(bg, (i * w, 0))
        gif.append(bg.resize((w * S, h * S), Image.NEAREST).convert("P", palette=Image.ADAPTIVE, colors=255))
    sheet.resize((sheet.width * S, h * S), Image.NEAREST).save(os.path.join(D, "sheet.png"))
    dur = [83] * len(gif); dur[HIT] += 140; dur[-1] += 400
    gif[0].save(GIF, save_all=True, append_images=gif[1:], duration=dur, loop=0, disposal=2)
    print("ghi", GIF)


main()
