"""
Ảnh sprite strip do GPT vẽ (nền xanh #00FF00) → khung pixel sạch, sprite sheet, GIF.

Chạy:
  python3 tools/art/gpt_sheet.py art/tieu-viem/0/gpt/chem-4.webp --block 7 --hold 1,3,1,5
    --block  cạnh khối (px ảnh GPT) gộp thành 1 pixel. Ảnh GPT không theo lưới cố định, nên mỗi khối lấy màu
             xuất hiện nhiều nhất (sau khi ép bảng màu) thay cho trung bình, để không trộn màu thành mờ.
    --hold   số nhịp (1 nhịp = 1000/fps ms) cho từng khung, theo thứ tự trái → phải
    --colors số màu bảng (mặc định 40), --fps (mặc định 12)
  → art/build/gpt/<tên>/f_*.png, sheet.png; docs/demo-nhan-vat/gpt-<tên>.gif

Tách khung: dòng trống chia sheet thành hàng, cột trống chia hàng thành khung (đọc trái → phải, trên → dưới).
Canh khung: trục dọc canh theo đáy (vạch chân); trục ngang canh theo tâm vùng da mặt.
"""
import argparse, os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BG = (58, 74, 62)
OUTLINE = (26, 16, 20)


def key_green(a):
    """True = pixel nhân vật. Bỏ cả pixel viền pha xanh (lục trội hơn đỏ và lam > 40)."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return ~((g > r + 40) & (g > b + 40))


def key_white(a, tol=30):
    """Nền trắng: điểm gần trắng nối liền với mép ảnh là nền (flood fill), điểm trắng bên trong nhân vật
    (lõi vệt chém, điểm sáng mắt) giữ lại. Trả về True = pixel nhân vật."""
    white = (a.min(-1) > 255 - tol)
    m = Image.fromarray((white * 255).astype(np.uint8)).copy()   # .copy(): fromarray dùng chung bộ nhớ, floodfill không ghi được
    h, w = white.shape
    for x in range(0, w, 3):
        for y in (0, h - 1):
            if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
    for y in range(0, h, 3):
        for x in (0, w - 1):
            if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
    return np.asarray(m) != 128


def despill(a, mask, ring=6):
    """Pixel nhân vật trong vòng `ring` px quanh nền xanh: kéo kênh lục về max(đỏ, lam), bỏ ánh xanh hắt lên tóc."""
    near = ~mask
    for _ in range(ring):
        n = np.pad(near, 1)
        near = near | n[:-2, 1:-1] | n[2:, 1:-1] | n[1:-1, :-2] | n[1:-1, 2:]
    a = a.copy()
    sel = near & mask
    a[..., 1][sel] = np.minimum(a[..., 1], np.maximum(a[..., 0], a[..., 2]))[sel]
    return a


def split(mask, min_gap=12, min_w=40):
    cols = mask.sum(0) > 2
    runs, x = [], 0
    while x < len(cols):
        if cols[x]:
            s = x
            gap = 0
            while x < len(cols) and gap < min_gap:
                gap = 0 if cols[x] else gap + 1
                x += 1
            runs.append((s, x - gap))
        x += 1
    return [r for r in runs if r[1] - r[0] >= min_w]


def mode_downscale(idx, alpha, B, P):
    """idx: chỉ số màu (H, W); alpha: bool. Mỗi khối B×B → 1 màu, trong suốt nếu < nửa khối có màu.
    Điểm của mỗi màu = số pixel × (1 + 1,5 × độ lệch độ sáng so với trung bình khối / 64). Lấy màu nhiều nhất
    thuần túy thì nét viền mảnh và điểm sáng nhỏ (lõi phát sáng trên thước) bị màu nền khối nuốt mất."""
    lum = P @ np.array([0.299, 0.587, 0.114])
    h, w = idx.shape[0] // B, idx.shape[1] // B
    out = np.full((h, w), -1, int)
    for y in range(h):
        for x in range(w):
            al = alpha[y * B:(y + 1) * B, x * B:(x + 1) * B]
            if al.mean() < 0.5: continue
            v = idx[y * B:(y + 1) * B, x * B:(x + 1) * B][al]
            cnt = np.bincount(v, minlength=len(P)).astype(float)
            m = lum[v].mean()
            out[y, x] = (cnt * (1 + 1.5 * np.abs(lum - m) / 64)).argmax()
    return out


def outline(f, P):
    """Viền 1 px màu tối nhất của bảng quanh hình (ô trong suốt kề ô có màu)."""
    dark = int((P @ np.array([0.299, 0.587, 0.114])).argmin())
    on = np.pad(f >= 0, 1)
    edge = (f < 0) & (on[:-2, 1:-1] | on[2:, 1:-1] | on[1:-1, :-2] | on[1:-1, 2:])
    f = f.copy(); f[edge] = dark
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("img")
    ap.add_argument("--block", type=int, default=4)
    ap.add_argument("--hold", default="")
    ap.add_argument("--colors", type=int, default=40)
    ap.add_argument("--fps", type=int, default=12)
    o = ap.parse_args()
    name = os.path.splitext(os.path.basename(o.img))[0]
    out_dir = os.path.join(ROOT, "art/build/gpt", name); os.makedirs(out_dir, exist_ok=True)

    im = Image.open(o.img)
    im = im.convert("RGBA") if "A" in im.getbands() else im.convert("RGB")
    a = np.asarray(im)
    a = a.astype(int)
    corners = a[[0, 0, -1, -1], [0, -1, 0, -1], :3]
    mask = key_white(a[..., :3]) if corners.min() > 225 else key_green(a)   # góc ảnh trắng → nền trắng
    if a.shape[-1] == 4: mask &= a[..., 3] > 127          # ảnh PNG có alpha: dùng luôn alpha
    a = despill(a[..., :3], mask).astype(np.uint8)
    im = Image.fromarray(a)
    # bảng màu lấy từ chính pixel nhân vật
    pal = Image.fromarray(a[mask].reshape(-1, 1, 3)).quantize(o.colors, method=Image.Quantize.FASTOCTREE)
    idx = np.asarray(im.quantize(palette=pal, dither=Image.Dither.NONE)).astype(int)
    P = np.array(pal.getpalette()[:3 * o.colors]).reshape(-1, 3)

    # sheet nhiều hàng: tách hàng theo các dòng trống, rồi tách khung trong từng hàng theo cột trống.
    # Trong một hàng, mọi khung dùng chung đỉnh và đáy hàng; giữa các hàng, khung canh theo đáy (vạch chân).
    boxes = []
    for y0, y1 in split(mask.T, min_gap=24, min_w=60):
        boxes += [(y0, y1, x0, x1) for x0, x1 in split(mask[y0:y1])]
    print("khung (y0, y1, x0, x1):", boxes)
    B = o.block
    frames, anchors = [], []
    for top, bot, x0, x1 in boxes:
        sub_a, sub_m, sub_i = a[top:bot, x0:x1].astype(int), mask[top:bot, x0:x1], idx[top:bot, x0:x1]
        # tâm vùng da mặt (màu da sáng, đỏ > lục > lam) làm mốc ngang
        r, g, b = sub_a[..., 0], sub_a[..., 1], sub_a[..., 2]
        skin = sub_m & (r > 200) & (g > 150) & (g < 215) & (b > 110) & (b < 190) & (r - b > 50)
        sx = np.nonzero(skin)[1]
        anchors.append((x0 + np.median(sx)) / B if len(sx) else (x0 + x1) / 2 / B)
        frames.append(np.pad(mode_downscale(sub_i, sub_m, B, P), 1, constant_values=-1))
        frames[-1] = outline(frames[-1], P)
        frames[-1] = (frames[-1], x0 / B)

    # canvas chung: đủ rộng cho mọi khung khi mốc mặt trùng nhau
    h = max(f.shape[0] for f, _ in frames)
    left = max(ax - x0 for (f, x0), ax in zip(frames, anchors))
    right = max(x0 + f.shape[1] - ax for (f, x0), ax in zip(frames, anchors))
    W = int(np.ceil(left + right)) + 2
    imgs = []
    for (f, x0), ax in zip(frames, anchors):
        rgba = np.zeros((h + 2, W, 4), np.uint8)
        ox = int(round(left - (ax - x0))) + 1
        oy = h - f.shape[0] + 1                               # canh đáy
        sub = rgba[oy:oy + f.shape[0], ox:ox + f.shape[1]]
        on = f >= 0
        sub[on, :3] = P[f[on]]; sub[on, 3] = 255
        imgs.append(Image.fromarray(rgba, "RGBA"))
    print(f"khung {W}×{h + 2} px, khối {B}")

    for i, f in enumerate(imgs): f.save(os.path.join(out_dir, f"f_{i}.png"))
    sheet = Image.new("RGBA", (W * len(imgs), h + 2))
    for i, f in enumerate(imgs): sheet.paste(f, (i * W, 0))
    sheet.save(os.path.join(out_dir, "sheet.png"))

    hold = [int(x) for x in o.hold.split(",")] if o.hold else [1] * len(imgs)
    S = 4
    gif = []
    for f in imgs:
        bg = Image.new("RGBA", f.size, (*BG, 255)); bg.alpha_composite(f)
        gif.append(bg.resize((f.width * S, f.height * S), Image.NEAREST).convert("P", palette=Image.ADAPTIVE, colors=255))
    dur = [round(1000 / o.fps) * n for n in hold]
    path = os.path.join(ROOT, "docs/demo-nhan-vat", f"gpt-{name}.gif")
    gif[0].save(path, save_all=True, append_images=gif[1:], duration=dur, loop=0, disposal=2)
    big = Image.new("RGBA", sheet.size, (*BG, 255)); big.alpha_composite(sheet)
    big.resize((sheet.width * S, sheet.height * S), Image.NEAREST).save(os.path.join(out_dir, "sheet_4x.png"))
    print("ghi", path)


main()
