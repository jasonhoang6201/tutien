"""
Chuyển ảnh tranh hạt cườm (mỗi hạt = 1 pixel nghệ thuật) thành sprite pixel.

Chạy: python3 tools/art/bead2sprite.py <ảnh> <ra.png> [--pitch 16.3] [--colors 40] [--bg 215] [--debug ra_debug.png]

Các bước:
  1. Pitch: nếu không truyền --pitch thì lấy đỉnh tự tương quan (10..24 px) của ảnh đã lọc thông cao.
  2. Lưới toàn cục: thử mọi offset (bước 1 px), chọn offset cho phương sai màu trong vành hạt nhỏ nhất.
  3. Chỉnh từng ô: dời tâm ô trong ±3 px để phương sai vành hạt nhỏ nhất, rồi lọc trung vị 5x5
     trên trường độ dời để một ô lỗi không kéo lệch (ảnh sinh bằng AI có lưới trôi vài px qua cả ảnh).
  4. Màu ô = trung bình các pixel có độ sáng từ phân vị 15 đến 55 trong vành tròn bán kính 0.18..0.40 pitch quanh tâm
     (bỏ lỗ giữa hạt, khe trắng giữa các hạt và vệt bóng sáng trên mặt hạt).
  5. Ô có màu gần nền trắng (min kênh > --bg) và nối ra mép ảnh qua các ô trắng khác thành trong suốt; cắt sát; ép --colors màu bằng k-means trong không gian Lab, không dither.
"""
import argparse

import numpy as np
from PIL import Image, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("dst")
ap.add_argument("--pitch", type=float, default=0)
ap.add_argument("--colors", type=int, default=40)
ap.add_argument("--bg", type=int, default=215)
ap.add_argument("--debug", default="")
a = ap.parse_args()

im = np.asarray(Image.open(a.src).convert("RGB")).astype(np.float32)
H, W, _ = im.shape
fg = im.min(2) < a.bg

ys, xs = np.nonzero(fg)
y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()


if a.pitch:
    P = a.pitch
else:
    # tự tương quan theo hàng và theo cột trên ảnh đã lọc thông cao (ảnh trừ BoxBlur 6),
    # đỉnh cao nhất trong 10..24 px, nội suy parabol; đỉnh ở 2P (nếu có) chia đôi để tăng độ chính xác.
    src = Image.fromarray(im.astype(np.uint8)).convert("L")
    hp = np.asarray(src, np.float32) - np.asarray(src.filter(ImageFilter.BoxBlur(6)), np.float32)
    reg = hp[y0:y1, x0:x1]
    est = []
    for L in (reg, reg.T):
        ac = np.array([(L * L).mean()] + [(L[:, :-k] * L[:, k:]).mean() for k in range(1, 56)])
        ac /= ac[0]

        def peak(lo, hi):
            i = lo + int(np.argmax(ac[lo:hi]))
            d = ac[i - 1] - 2 * ac[i] + ac[i + 1]
            return i + (0.5 * (ac[i - 1] - ac[i + 1]) / d if d else 0)

        p1 = peak(10, 25)
        p2 = peak(int(2 * p1) - 3, int(2 * p1) + 4) / 2
        est += [p1, p2]
    P = float(np.median(est))

r0, r1 = 0.18 * P, 0.40 * P
R = int(np.ceil(r1))
yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
dist = np.hypot(yy, xx)
ring = (dist >= r0) & (dist <= r1)
ry, rx = yy[ring], xx[ring]


def samples(cy, cx):
    y = np.clip(np.round(cy + ry).astype(int), 0, H - 1)
    x = np.clip(np.round(cx + rx).astype(int), 0, W - 1)
    return im[y, x]


def cost(cy, cx):
    return samples(cy, cx).var(0).sum()


# 2. offset toàn cục
best = None
for oy in range(int(P)):
    for ox in range(int(P)):
        c = 0
        for cy in np.arange(y0 + oy + P / 2, y1, P * 3):
            for cx in np.arange(x0 + ox + P / 2, x1, P * 3):
                if fg[int(cy), int(cx)]:
                    c += cost(cy, cx)
        if best is None or c < best[0]:
            best = (c, oy, ox)
_, oy, ox = best
cys = np.arange(y0 + oy + P / 2 - P, y1 + P, P)
cxs = np.arange(x0 + ox + P / 2 - P, x1 + P, P)
ny, nx = len(cys), len(cxs)

# 3. dời từng ô
D = 3
dy = np.zeros((ny, nx)); dx = np.zeros((ny, nx)); valid = np.zeros((ny, nx), bool)
for j, cy in enumerate(cys):
    for i, cx in enumerate(cxs):
        if not (0 <= cy < H and 0 <= cx < W) or not fg[int(cy), int(cx)]:
            continue
        valid[j, i] = True
        bc = None
        for ddy in range(-D, D + 1):
            for ddx in range(-D, D + 1):
                c = cost(cy + ddy, cx + ddx)
                if bc is None or c < bc[0]:
                    bc = (c, ddy, ddx)
        dy[j, i], dx[j, i] = bc[1], bc[2]


def medfilt(f):
    out = np.zeros_like(f)
    for j in range(ny):
        for i in range(nx):
            m = valid[max(0, j - 2):j + 3, max(0, i - 2):i + 3]
            v = f[max(0, j - 2):j + 3, max(0, i - 2):i + 3][m]
            out[j, i] = np.median(v) if len(v) else 0
    return out


dy, dx = medfilt(dy), medfilt(dx)

# 4. màu ô
out = np.zeros((ny, nx, 4), np.uint8)
light = np.zeros((ny, nx), bool)
for j, cy in enumerate(cys):
    for i, cx in enumerate(cxs):
        sm = samples(cy + dy[j, i], cx + dx[j, i])
        lum = sm @ np.array([0.299, 0.587, 0.114], np.float32)
        lo, hi = np.percentile(lum, [15, 55])
        sel = sm[(lum >= lo) & (lum <= hi)]
        med = sel.mean(0) if len(sel) else np.median(sm, 0)
        if np.median(sm, 0).min() > a.bg:
            light[j, i] = True
        out[j, i, :3] = med; out[j, i, 3] = 255

# ô sáng chỉ thành nền khi nối được ra mép lưới qua các ô sáng khác (loang 4 hướng);
# ô sáng nằm kín bên trong hình được xét tiếp theo kích thước cụm.
stack = [(j, i) for j in range(ny) for i in range(nx) if light[j, i] and (j in (0, ny - 1) or i in (0, nx - 1))]
bgc = np.zeros((ny, nx), bool)
for j, i in stack:
    bgc[j, i] = True
while stack:
    j, i = stack.pop()
    for jj, ii in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
        if 0 <= jj < ny and 0 <= ii < nx and light[jj, ii] and not bgc[jj, ii]:
            bgc[jj, ii] = True; stack.append((jj, ii))
# vùng sáng kín bên trong: chỉ giữ nếu ≤ 4 ô (lòng trắng mắt, điểm sáng); lớn hơn là khe nền bị kẹt giữa tay và thân
seen = bgc.copy()
for j0 in range(ny):
    for i0 in range(nx):
        if light[j0, i0] and not seen[j0, i0]:
            comp, st = [], [(j0, i0)]; seen[j0, i0] = True
            while st:
                j, i = st.pop(); comp.append((j, i))
                for jj, ii in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
                    if 0 <= jj < ny and 0 <= ii < nx and light[jj, ii] and not seen[jj, ii]:
                        seen[jj, ii] = True; st.append((jj, ii))
            if len(comp) > 4:
                for j, i in comp:
                    bgc[j, i] = True
out[bgc] = 0

# 5. cắt + ép màu


def to_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz /= np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def quantize_lab(rgb, k, iters=20):
    """k-means trong không gian Lab: xám và tím nhạt cách nhau xa hơn trong Lab nên không bị gộp như median cut RGB."""
    lab = to_lab(rgb.astype(np.float64))
    rng = np.random.default_rng(0)
    cen = lab[rng.choice(len(lab), 1)]
    for _ in range(k - 1):  # khởi tạo k-means++ (tất định nhờ seed 0)
        d = ((lab[:, None] - cen[None]) ** 2).sum(-1).min(1)
        cen = np.vstack([cen, lab[rng.choice(len(lab), 1, p=d / d.sum())]])
    for _ in range(iters):
        lbl = ((lab[:, None] - cen[None]) ** 2).sum(-1).argmin(1)
        for c in range(k):
            if (lbl == c).any():
                cen[c] = lab[lbl == c].mean(0)
    pal = np.array([rgb[lbl == c].mean(0) if (lbl == c).any() else [0, 0, 0] for c in range(k)])
    return np.round(pal[lbl]).astype(np.uint8)

ys, xs = np.nonzero(out[..., 3])
out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
m = out[..., 3] > 0
pix = out[..., :3][m]
out[..., :3][m] = quantize_lab(pix, a.colors)
Image.fromarray(out, "RGBA").save(a.dst)
print(f"pitch {P:.2f}, lưới {nx}x{ny}, sprite {out.shape[1]}x{out.shape[0]}, độ dời ô tối đa {np.abs(dy).max():.0f}/{np.abs(dx).max():.0f} px")

if a.debug:
    dbg = Image.fromarray(im.astype(np.uint8)).convert("RGB")
    px = dbg.load()
    for j, cy in enumerate(cys):
        for i, cx in enumerate(cxs):
            y, x = int(cy + dy[j, i]), int(cx + dx[j, i])
            for k in range(-2, 3):
                if 0 <= y < H and 0 <= x + k < W: px[x + k, y] = (0, 255, 0)
                if 0 <= y + k < H and 0 <= x < W: px[x, y + k] = (0, 255, 0)
    dbg.save(a.debug)
