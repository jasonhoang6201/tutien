"""
Vẽ tay sprite 2D Tiêu Viêm bậc 0 (nhìn chính diện, đứng) theo phong cách Sea of Stars, ở độ phân giải gốc.

Chạy: python3 tools/art/sprite2d_tieu_viem.py [thư mục ra]
Ra: tieu-viem-2d.png (1x), tieu-viem-2d-x6.png (phóng 6 lần, có nền để xem).

Cách vẽ:
  1. Vẽ các vùng (tóc, mặt, áo, vạt đỏ, giáp vai...) theo thứ tự từ sau ra trước vào một bản đồ vùng.
  2. Mỗi vùng có dải 5 tông (0 tối nhất → 4 sáng nhất), vùng tối ngả tím lạnh, vùng sáng ngả vàng ấm.
     Tô tự động: tông 2 là nền; mép trên-trái của vùng lên tông 3 (ánh sáng từ trên-trái);
     dải 2 px ở mép dưới-phải xuống tông 1; mép vùng nằm sau một vùng vẽ sau nó xuống tông 0 (đường viền trong).
  3. Viền ngoài 1 px màu mực quanh toàn bộ hình.
  4. Chi tiết đặt tay từng pixel: mắt, chấm sáng, khóa bạc, vân thước, sợi tóc.
"""
import os, sys

import numpy as np
from PIL import Image

W, H = 72, 76
OUT = sys.argv[1] if len(sys.argv) > 1 else "docs/demo-nhan-vat"


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# dải tông: tối → sáng, mỗi dải ngả tím khi tối và ngả vàng khi sáng
RAMPS = {
    "cloth": ["#141221", "#1f1d33", "#2d2c4a", "#414468", "#5e6690"],
    "hair": ["#120e1c", "#1d1630", "#2c2248", "#41356a", "#5f5294"],
    "red": ["#4a0e22", "#86172e", "#c3253a", "#ec4b48", "#ff8a6c"],
    "skin": ["#6e2f36", "#b05c58", "#e0956f", "#f6c493", "#fff0cf"],
    "steel": ["#2f3352", "#5d6890", "#9fb0d0", "#d8e4f4", "#ffffff"],
    "wood": ["#26140f", "#4f2a1d", "#7c4a2c", "#ac7444", "#d9a868"],
    "belt": ["#2e0f14", "#5e1a1e", "#8e2e26", "#b8503a", "#de8058"],
    "white": ["#9aa0c0", "#c8cce0", "#ffffff", "#ffffff", "#ffffff"],
}
INK = hx("#0d0a15")

reg = np.zeros((H, W), np.int16)       # 0 = trống, k = vùng thứ k
REGIONS = [None]                         # k → (tên dải, tông nền, có tô bóng không)
ORDER = np.zeros((H, W), np.int16)       # thứ tự vẽ (để biết vùng nào nằm trước)


def region(ramp, base=2, shade=True):
    REGIONS.append((ramp, base, shade))
    return len(REGIONS) - 1


def put(k, mask):
    reg[mask] = k
    ORDER[mask] = k


yy, xx = np.mgrid[0:H, 0:W]


def ellipse(k, cx, cy, rx, ry):
    put(k, ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0)


def poly(k, pts):
    """Đa giác lồi hoặc lõm, tô theo quy tắc even-odd tại tâm pixel."""
    px, py = xx + 0.5, yy + 0.5
    inside = np.zeros((H, W), bool)
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        cond = (y1 > py) != (y2 > py)
        xint = (x2 - x1) * (py - y1) / ((y2 - y1) if y2 != y1 else 1e-9) + x1
        inside ^= cond & (px < xint)
    put(k, inside)


def rect(k, x0, y0, x1, y1):
    put(k, (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1))


def line(k, x0, y0, x1, y1, w=1.0):
    """Nét dày w nối 2 điểm."""
    d = np.hypot(x1 - x0, y1 - y0) or 1
    t = np.clip(((xx + 0.5 - x0) * (x1 - x0) + (yy + 0.5 - y0) * (y1 - y0)) / d ** 2, 0, 1)
    dist = np.hypot(xx + 0.5 - (x0 + t * (x1 - x0)), yy + 0.5 - (y0 + t * (y1 - y0)))
    put(k, dist <= w / 2)


# ---------------- vẽ từ sau ra trước ----------------
CX = 36  # trục giữa thân

# Huyền Trọng Xích đeo chéo sau lưng: chuôi nhô trên vai phải màn hình, đầu thước lòi dưới hông trái màn hình
xich = region("wood")
poly(xich, [(13, 62), (19, 67), (61, 15), (55, 10)])
grip = region("belt")
poly(grip, [(55, 10), (61, 15), (65, 11), (59, 6)])
guard = region("steel")
poly(guard, [(52, 11), (60, 18), (62, 16), (54, 9)])

# đuôi tóc rủ sau gáy, lệch sang phải màn hình
tail = region("hair")
poly(tail, [(40, 7), (47, 9), (50, 16), (49, 26), (46, 33), (44, 28), (45, 19), (42, 12)])

# chân: quần tối, ủng có giáp ống bạc
for s in (-1, 1):
    x = CX + 4 * s
    leg = region("cloth", base=1)
    rect(leg, x - 3, 56, x + 2, 62)
    boot = region("cloth")
    poly(boot, [(x - 3, 61), (x + 3, 61), (x + 3, 69), (x + 4 * (s > 0) + 1, 70), (x - 4 + 4 * (s > 0) * 0, 70), (x - 3, 69)])
    greave = region("steel")
    poly(greave, [(x - 2, 61), (x + 2, 61), (x + 2, 66), (x, 67), (x - 2, 66)])

# vạt áo đen hai bên (xòe ra), vạt đỏ dài phía trước
flap = region("cloth")
poly(flap, [(28, 46), (44, 46), (48, 60), (45, 61), (40, 59), (32, 59), (27, 61), (24, 60)])
trimL = region("steel", base=1)
poly(trimL, [(24, 59), (27, 60), (32, 58), (32, 59), (27, 61), (24, 60)])
trimR = region("steel", base=1)
poly(trimR, [(40, 58), (45, 60), (48, 59), (48, 60), (45, 61), (40, 59)])
redflap = region("red")
poly(redflap, [(32, 46), (40, 46), (39, 62), (36, 64), (33, 62)])

# thân áo đen
torso = region("cloth")
poly(torso, [(27, 33), (45, 33), (46, 40), (44, 47), (28, 47), (26, 40)])
# vạt đỏ trước ngực (áo trong), cổ chữ V
vest = region("red")
poly(vest, [(31, 33), (41, 33), (40, 46), (32, 46)])
lapelL = region("cloth", base=3)
poly(lapelL, [(30, 33), (33, 33), (36, 40), (34, 42), (30, 36)])
lapelR = region("cloth", base=1)
poly(lapelR, [(39, 33), (42, 33), (42, 36), (38, 42), (36, 40)])
# dây đeo thước chéo ngực
strap = region("belt", base=1)
line(strap, 29, 45, 43, 34, 2.2)
# đai
belt = region("belt")
rect(belt, 28, 45, 44, 47)

# tay: ống tay đen, hộ cổ tay viền bạc, bàn tay
for s in (-1, 1):
    x0 = CX + 10 * s
    arm = region("cloth", base=2 if s < 0 else 1)
    poly(arm, [(x0 - 3, 35), (x0 + 3, 35), (x0 + 3 + s, 47), (x0 - 2 + s, 47)])
    bracer = region("cloth", base=1)
    rect(bracer, min(x0 - 2 + s, x0 + 3 + s), 46, max(x0 - 2 + s, x0 + 3 + s), 50)
    cuff = region("steel")
    rect(cuff, min(x0 - 2 + s, x0 + 3 + s), 46, max(x0 - 2 + s, x0 + 3 + s), 46)
    hand = region("skin")
    ellipse(hand, x0 + 0.5 + s, 52, 2.6, 2.4)

# giáp vai bạc 2 lớp
for s in (-1, 1):
    p1 = region("steel")
    ellipse(p1, CX + 10.5 * s, 34.5, 5.5, 4.2)
    p2 = region("steel", base=1)
    ellipse(p2, CX + 11.5 * s, 38, 4.2, 2.6)

# khăn quấn cổ
scarf = region("cloth", base=2)
ellipse(scarf, CX, 31, 8.5, 3.6)
scarf2 = region("cloth", base=1)
poly(scarf2, [(38, 32), (42, 32), (41, 38), (39, 37)])

# đầu: mặt, tai, tóc
face = region("skin")
poly(face, [(28, 17), (44, 17), (44, 24), (41, 29), (36, 31), (31, 29), (28, 24)])
for s in (-1, 1):
    ear = region("skin", base=1)
    ellipse(ear, CX + 8.5 * s, 22, 1.6, 2.4)
# khối tóc sau + đỉnh đầu
hairback = region("hair")
ellipse(hairback, CX, 16, 10.5, 8.5)
# búi tóc + dây buộc đỏ
bun = region("hair", base=3)
ellipse(bun, CX + 1, 7, 3.6, 3.2)
tie = region("red", base=3)
rect(tie, CX - 2, 10, CX + 3, 11)
# mặt nằm trước khối tóc sau (vẽ lại phần mặt)
face2 = region("skin")
poly(face2, [(29, 18), (43, 18), (43, 24), (41, 28), (36, 30), (31, 28), (29, 24)])
# tóc mái: các mũi nhọn rủ xuống trán + tóc mai dài hai bên
bangs = region("hair", base=2)
poly(bangs, [(26, 13), (46, 13), (46, 20), (44, 25), (43, 19), (41, 22), (39, 18), (36, 21), (34, 18), (31, 22), (30, 19), (28, 25), (26, 20)])
for s in (-1, 1):
    side = region("hair", base=1 if s > 0 else 2)
    x = CX + 8.5 * s
    poly(side, [(x - 1.5, 18), (x + 1.5, 18), (x + 1 * s, 29), (x - 0.5 * s, 27)])

# ---------------- tô bóng ----------------
img = np.zeros((H, W, 3), np.uint8)
alpha = reg > 0
tone = np.zeros((H, W), np.int8)


def at(a, dy, dx, fill=0):
    """a dịch (dy, dx): giá trị tại (y-dy, x-dx); ngoài khung = fill."""
    out = np.full_like(a, fill)
    ys = slice(max(dy, 0), H + min(dy, 0)); yd = slice(max(-dy, 0), H + min(-dy, 0))
    xs = slice(max(dx, 0), W + min(dx, 0)); xd = slice(max(-dx, 0), W + min(-dx, 0))
    out[ys, xs] = a[yd, xd]
    return out


for k in range(1, len(REGIONS)):
    ramp, base, shade = REGIONS[k]
    m = reg == k
    if not m.any():
        continue
    t = np.full((H, W), base, np.int8)
    if shade:
        up, left = at(reg, 1, 0) != k, at(reg, 0, 1) != k            # pixel phía trên / trái không thuộc vùng
        down1, right1 = at(reg, -1, 0) != k, at(reg, 0, -1) != k
        down2, right2 = at(reg, -2, 0) != k, at(reg, 0, -2) != k
        t = np.where((down1 | right1 | down2 | right2), np.maximum(base - 1, 0), t)
        t = np.where((up | left) & ~(down1 | right1), np.minimum(base + 1, 4), t)
        # viền trong: mép vùng giáp một vùng vẽ sau (nằm trước) thì tối nhất
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nb = at(reg, dy, dx)
            front = (nb > 0) & (nb != k) & (at(ORDER, dy, dx) > k) & (dy >= 0 or True)
            t = np.where(front & (nb != k) & np.isin(nb, [j for j in range(k + 1, len(REGIONS))]), np.minimum(t, 0 if REGIONS[k][0] != REGIONS[nb.max() if False else k][0] else 1), t)
    tone[m] = t[m]
    cols = np.array([hx(c) for c in RAMPS[ramp]], np.uint8)
    img[m] = cols[np.clip(t[m], 0, 4)]

# ---------------- chi tiết đặt tay ----------------
def px(x, y, ramp, t):
    img[y, x] = hx(RAMPS[ramp][t]); alpha[y, x] = True


# mắt: tròng 2x3 tối, chấm sáng trắng, lông mày xếch
for ex in (31, 39):
    for dx in (0, 1):
        for dy in (0, 1, 2):
            px(ex + dx, 22 + dy, "hair", 0)
    px(ex, 22, "white", 2)
    px(ex + 1, 24, "red", 1)  # ánh đỏ đáy mắt
for x, y in ((30, 20), (31, 20), (32, 21), (40, 21), (41, 20), (42, 20)):
    px(x, y, "hair", 0)
# mũi + miệng
px(36, 25, "skin", 1)
px(35, 27, "skin", 0); px(36, 27, "skin", 0); px(37, 27, "skin", 1)
# má hồng
px(30, 25, "red", 3); px(42, 25, "red", 3)
# khóa bạc trên dây đeo + khóa đai
for x, y, t in ((36, 39, 4), (37, 39, 3), (36, 40, 2), (37, 40, 1)):
    px(x, y, "steel", t)
for x in range(35, 38):
    px(x, 46, "steel", 3)
px(36, 45, "steel", 4)
# vân chạm trên thước: các vạch tối + gân sáng dọc thân
for k in range(6):
    t = 0.12 + k * 0.15
    x, y = 16 + (58 - 16) * t, 64 - (64 - 12) * t
    for d in range(-2, 3):
        X, Y = int(round(x + d * 0.7)), int(round(y + d * 0.6))
        if reg[Y, X] == xich:
            px(X, Y, "wood", 0 if d else 1)
for k in range(40):
    t = k / 40
    X, Y = int(round(15 + 44 * t)), int(round(63.5 - 52 * t))
    if 0 <= Y < H and reg[Y, X] == xich:
        px(X, Y, "wood", 4)
# sợi tóc sáng trên đỉnh đầu
for x, y in ((33, 10), (34, 10), (35, 9), (39, 10), (40, 11), (37, 5), (38, 5)):
    px(x, y, "hair", 4)

# ---------------- viền ngoài ----------------
outl = ~alpha & (at(alpha, 1, 0, False) | at(alpha, -1, 0, False) | at(alpha, 0, 1, False) | at(alpha, 0, -1, False))
img[outl] = INK
a = (alpha | outl).astype(np.uint8) * 255

os.makedirs(OUT, exist_ok=True)
rgba = np.dstack([img, a])
Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, "tieu-viem-2d.png"))
big = Image.fromarray(rgba, "RGBA").resize((W * 6, H * 6), Image.NEAREST)
bg = Image.new("RGBA", big.size, (46, 70, 58, 255))
bg.alpha_composite(big)
bg.save(os.path.join(OUT, "tieu-viem-2d-x6.png"))
print("ok", os.path.join(OUT, "tieu-viem-2d-x6.png"))
