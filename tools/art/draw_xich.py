"""
Vẽ lại Huyền Trọng Xích trên sprite Tiêu Viêm: thước hình chữ nhật đầu bằng (không nhọn như đao),
thân đen xám, gân đỏ chạy dọc, ấn vàng gần chuôi, chuôi quấn vải trắng. Theo ảnh tham khảo images/11.png.

Chạy: python3 tools/art/draw_xich.py <sprite vào> <sprite ra> [--preview ảnh.png]

Các bước:
  1. Nới khung thêm PAD_R cột bên phải, PAD_B hàng bên dưới (góc trên trái giữ nguyên nên toạ độ chân không đổi).
  2. Xoá thước cũ: mọi pixel có x >= 27 và y >= 37; pixel màu gỗ (đỏ nâu) ở x 25..26, y 37..47.
  3. Vẽ thước theo trục từ GRIP (bàn tay) theo góc ANGLE: mỗi pixel tính t (dọc trục) và s (ngang trục);
     chuôi t ∈ [-3, 2], |s| ≤ 1; lưỡi t ∈ [2, LEN], |s| ≤ HALF_W. Màu theo s (cạnh trên sáng, cạnh dưới tối),
     gân đỏ theo đường sin quanh trục và các nhánh chéo, ấn vàng là vòng tròn ở t = RUNE_T.
  4. Viền 1 px màu mực quanh thước, không đè lên pixel nhân vật.
  5. Bàn tay (pixel màu da quanh GRIP) vẽ lại lên trên chuôi.
"""
import argparse, math

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("dst")
ap.add_argument("--preview", default="")
a = ap.parse_args()

PAD_R, PAD_B = 3, 3
GRIP = (24.5, 38.5)
ANGLE = math.radians(36)
LEN, HALF_W = 29.5, 4.3
RUNE_T = 8.0

C = {k: np.array([int(v[i:i + 2], 16) for i in (1, 3, 5)] + [255], np.uint8) for k, v in {
    "ink": "#0d080a", "hi": "#5b5866", "base": "#34323b", "mid": "#26242c", "lo": "#18161c",
    "vein": "#8e1e22", "veinL": "#c8402c", "gold": "#e8b422", "goldL": "#fff07a", "goldD": "#9a6a10",
    "wrap": "#e8e4dc", "wrapD": "#a8a29a",
}.items()}

src = np.asarray(Image.open(a.src).convert("RGBA"))
H, W, _ = src.shape
img = np.zeros((H + PAD_B, W + PAD_R, 4), np.uint8)
img[:H, :W] = src
H2, W2 = img.shape[:2]

# 2. xoá thước cũ
rgb = img[..., :3].astype(int)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
wood = (r > g + 18) & (r > b + 10) & (r < 235)
ys, xs = np.mgrid[0:H2, 0:W2]
img[(xs >= 27) & (ys >= 37)] = 0
img[(xs >= 25) & (xs <= 26) & (ys >= 37) & (ys <= 47) & wood] = 0
skin = (r > 190) & (g > 130) & (r > b + 40)
hand = skin & (abs(xs - GRIP[0]) <= 2.5) & (abs(ys - GRIP[1]) <= 2.5)
hand_px = img[hand].copy()

# 3. vẽ thước
d = np.array([math.cos(ANGLE), math.sin(ANGLE)])
n = np.array([-d[1], d[0]])  # s âm = cạnh trên (hướng lên màn hình)
px, py = xs + 0.5 - GRIP[0], ys + 0.5 - GRIP[1]
t = px * d[0] + py * d[1]
s = px * n[0] + py * n[1]
handle = (t >= -3) & (t < 2) & (np.abs(s) <= 1.0)
blade = (t >= 2) & (t <= LEN) & (np.abs(s) <= HALF_W)
xich = np.zeros((H2, W2), bool)

ruler = np.zeros_like(img)
ruler[blade] = C["mid"]
ruler[blade & (s < -HALF_W + 1.4)] = C["hi"]
ruler[blade & (s >= -HALF_W + 1.4) & (s < -0.6)] = C["base"]
ruler[blade & (s > HALF_W - 1.2)] = C["lo"]
# gân đỏ: một gân chính lượn quanh trục và các nhánh chéo mỗi 5 px
main = np.abs(s - 1.4 * np.sin(t * 0.5)) < 0.5
branch = (np.abs(((t + np.abs(s) * 1.1) % 6.0) - 3.0) < 0.45) & (np.abs(s) < HALF_W - 1.0) & (np.abs(s) > 0.8)
vein = blade & (t > RUNE_T + 3) & (main | branch)
ruler[vein] = C["vein"]
ruler[vein & main & (s < 0)] = C["veinL"]
# ấn vàng gần chuôi
rr = np.hypot(t - RUNE_T, s)
ruler[blade & (rr < 3.1)] = C["goldD"]
ruler[blade & (rr < 2.3) & (rr > 1.2)] = C["gold"]
ruler[blade & (rr < 1.2)] = C["goldL"]
# chuôi quấn vải
ruler[handle] = C["wrap"]
ruler[handle & (s > 0.2)] = C["wrapD"]
xich = blade | handle

# 4. ghép + viền
body = img[..., 3] > 0
place = xich & ~(body & ~((xs >= 25) & (ys >= 36)))  # không đè lên thân, trừ vùng quanh tay
img[place] = ruler[place]
m = place
pad = np.pad(m, 1)
edge = ~m & (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & (img[..., 3] == 0)
img[edge] = C["ink"]

# bỏ pixel viền đứng lẻ (không chạm thước theo 4 hướng sau khi ghép)
img[edge & ~(np.pad(place, 1)[:-2, 1:-1] | np.pad(place, 1)[2:, 1:-1] | np.pad(place, 1)[1:-1, :-2] | np.pad(place, 1)[1:-1, 2:])] = 0

# 5. tay đè lên chuôi
img[hand] = hand_px

Image.fromarray(img, "RGBA").save(a.dst)
print(f"{a.dst}: {W2}x{H2}")
if a.preview:
    k = 8
    bg = Image.new("RGBA", (W2, H2), (58, 74, 62, 255)); bg.alpha_composite(Image.fromarray(img, "RGBA"))
    old = Image.new("RGBA", (W2, H2), (58, 74, 62, 255)); old.alpha_composite(Image.fromarray(np.pad(src, ((0, PAD_B), (0, PAD_R), (0, 0))), "RGBA"))
    c = Image.new("RGBA", (W2 * k * 2 + 16, H2 * k), (30, 30, 30, 255))
    c.paste(old.resize((W2 * k, H2 * k), Image.NEAREST), (0, 0))
    c.paste(bg.resize((W2 * k, H2 * k), Image.NEAREST), (W2 * k + 16, 0))
    c.convert("RGB").save(a.preview)
