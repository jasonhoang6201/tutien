"""
Dựng atlas animation từ một hoặc nhiều sprite tĩnh (mỗi tư thế một sprite): tách sprite thành phần
rồi dời từng phần theo từng khung.

Chạy: python3 tools/art/animate_parts.py art/tieu-viem/0/anim.json [--preview docs/demo-nhan-vat/anim.gif]

Cấu hình (JSON):
  out, name   thư mục ra và tên atlas
  pad         [trái, trên, phải, dưới] số pixel trống thêm quanh khung để phần dời không bị cắt
  palette     (tuỳ chọn) sprite gốc lấy bảng màu; mọi pixel của mọi tư thế đổi về màu gần nhất trong bảng này
              (khoảng cách trong Lab), để các tư thế GPT vẽ riêng không lệch tông với nhau
  sheets      danh sách tư thế, mỗi mục:
    src       sprite RGBA
    foot      [x, y] điểm chân trong toạ độ sprite. Mọi khung của mọi tư thế dùng chung một khung và một pivot;
              sprite được đặt sao cho điểm chân của nó trùng pivot
    facing    -1 nếu tư thế nhìn/đánh sang trái màn hình, 1 nếu sang phải (client lật theo hướng)
    parts     tên phần -> danh sách hình chữ nhật [x0, y0, x1, y1] (gồm cả hai đầu). Pixel thuộc phần đầu tiên
              có hình chữ nhật chứa nó; phần cuối nên phủ toàn ảnh. Bỏ trống = một phần "all"
    order     thứ tự vẽ, phần sau đè phần trước (mặc định theo thứ tự trong parts)
    anims     tên -> {fps, frames: [{phần: [dx, dy]}]}; phần không ghi thì đứng yên
  fix         (tuỳ chọn) "anim-k" -> [[x, y, "#rrggbb" | null]] sửa tay từng pixel, toạ độ trên khung chung

Đầu ra: <out>/<name>.png + <name>.json (atlas JSON hash của Phaser, khung "<anim>-<k>", pivot ở chân,
meta.tutien.anims = {tên: {fps, frames, facing}}), và GIF xem trước nếu có --preview.
"""
import argparse, json, math, os

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("cfg")
ap.add_argument("--preview", default="")
ap.add_argument("--scale", type=int, default=4)
a = ap.parse_args()
cfg = json.load(open(a.cfg))


def to_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz /= np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


pal = None
if cfg.get("palette"):
    p = np.asarray(Image.open(cfg["palette"]).convert("RGBA"))
    pal = np.unique(p[p[..., 3] > 0][:, :3], axis=0)
    pal_lab = to_lab(pal.astype(np.float64))


def load(path):
    img = np.asarray(Image.open(path).convert("RGBA")).copy()
    if pal is not None:
        m = img[..., 3] > 0
        lab = to_lab(img[..., :3][m].astype(np.float64))
        idx = ((lab[:, None] - pal_lab[None]) ** 2).sum(-1).argmin(1)
        img[..., :3][m] = pal[idx]
    return img


sheets = []
for sh in cfg["sheets"]:
    src = load(sh["src"])
    H, W, _ = src.shape
    parts = sh.get("parts") or {"all": [[0, 0, 9999, 9999]]}
    owner = np.full((H, W), "", object)
    for name, rects in parts.items():
        for x0, y0, x1, y1 in rects:
            sub = owner[max(0, y0):min(H, y1 + 1), max(0, x0):min(W, x1 + 1)]
            sub[sub == ""] = name
    layers = {}
    for name in parts:
        m = (owner == name) & (src[..., 3] > 0)
        lay = np.zeros_like(src); lay[m] = src[m]
        layers[name] = lay
    sheets.append({**sh, "img": src, "layers": layers, "order": sh.get("order") or list(parts)})

# khung chung: đủ chỗ cho mọi tư thế quanh điểm chân
pl, pt, pr, pb = cfg["pad"]
L = max(s["foot"][0] for s in sheets) + pl
R = max(s["img"].shape[1] - s["foot"][0] for s in sheets) + pr
U = max(s["foot"][1] for s in sheets) + pt
D = max(s["img"].shape[0] - s["foot"][1] for s in sheets) + pb
FW, FH = L + R, U + D


def compose(sh, offsets):
    fr = np.zeros((FH, FW, 4), np.uint8)
    ox, oy = L - sh["foot"][0], U - sh["foot"][1]
    for name in sh["order"]:
        dx, dy = offsets.get(name, (0, 0))
        lay = sh["layers"][name]
        ys, xs = np.nonzero(lay[..., 3])
        ty, tx = ys + oy + dy, xs + ox + dx
        ok = (ty >= 0) & (ty < FH) & (tx >= 0) & (tx < FW)
        fr[ty[ok], tx[ok]] = lay[ys[ok], xs[ok]]
    return fr


def hex2rgba(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)] + [255]


frames, anims_meta = [], {}
for sh in sheets:
    for an, info in sh["anims"].items():
        anims_meta[an] = {"fps": info["fps"], "frames": len(info["frames"]), "facing": sh.get("facing", -1)}
        for k, off in enumerate(info["frames"]):
            fr = compose(sh, off)
            for x, y, c in cfg.get("fix", {}).get(f"{an}-{k}", []):
                fr[y, x] = hex2rgba(c) if c else 0
            frames.append((f"{an}-{k}", fr))

os.makedirs(cfg["out"], exist_ok=True)
cols = 8
rows = math.ceil(len(frames) / cols)
atlas = Image.new("RGBA", (cols * FW, rows * FH))
meta = {"frames": {}, "meta": {"image": f"{cfg['name']}.png", "size": {"w": cols * FW, "h": rows * FH}, "scale": "1",
                               "tutien": {"foot": [L, U], "anims": anims_meta}}}
for i, (key, fr) in enumerate(frames):
    x, y = (i % cols) * FW, (i // cols) * FH
    atlas.paste(Image.fromarray(fr, "RGBA"), (x, y))
    meta["frames"][key] = {"frame": {"x": x, "y": y, "w": FW, "h": FH}, "rotated": False, "trimmed": False,
                           "spriteSourceSize": {"x": 0, "y": 0, "w": FW, "h": FH}, "sourceSize": {"w": FW, "h": FH},
                           "pivot": {"x": L / FW, "y": U / FH}}
atlas.save(os.path.join(cfg["out"], f"{cfg['name']}.png"))
json.dump(meta, open(os.path.join(cfg["out"], f"{cfg['name']}.json"), "w"))
print(f"{len(frames)} khung {FW}x{FH}, chân ({L},{U}), {len(anims_meta)} animation -> {cfg['out']}/{cfg['name']}.png")

if a.preview:
    # mỗi animation một ô, chạy song song; độ dài GIF = 2 lần chu kỳ dài nhất, bước 1/24 s
    s = a.scale
    names = list(anims_meta)
    by = dict(frames)
    step = 1 / 24
    period = max(anims_meta[n]["frames"] / anims_meta[n]["fps"] for n in names)
    total = int(round(period * 2 / step))
    cols_p = min(len(names), 5)
    rows_p = math.ceil(len(names) / cols_p)
    imgs = []
    for t in range(total):
        canvas = Image.new("RGBA", (cols_p * (FW * s + 8) + 8, rows_p * (FH * s + 8) + 8), (58, 74, 62, 255))
        for j, n in enumerate(names):
            k = int(t * step * anims_meta[n]["fps"]) % anims_meta[n]["frames"]
            im = Image.fromarray(by[f"{n}-{k}"], "RGBA").resize((FW * s, FH * s), Image.NEAREST)
            canvas.alpha_composite(im, (8 + (j % cols_p) * (FW * s + 8), 8 + (j // cols_p) * (FH * s + 8)))
        imgs.append(canvas.convert("RGB"))
    imgs[0].save(a.preview, save_all=True, append_images=imgs[1:], duration=int(step * 1000), loop=0)
    print("preview", a.preview, len(imgs), "khung")
