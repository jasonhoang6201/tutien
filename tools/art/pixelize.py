"""
Ép ảnh render (blender_render.py) thành sprite pixel và đóng atlas cho Phaser.

Chạy: python3 tools/art/pixelize.py <thư mục out của blender_render> [--colors 48] [--outline selective|dark|none]

Các bước cho mỗi khung:
  1. Thu nhỏ theo hệ số supersample bằng trung bình ô (box), giữ màu trung bình của mỗi pixel nghệ thuật.
  2. Alpha: pixel có độ phủ ≥ 50% thành đặc, còn lại trong suốt (không có viền mờ).
  3. Ép về một bảng màu chung cho cả nhân vật (median cut trên toàn bộ khung), không dither, để mọi khung dùng đúng các màu đó.
  4. Viền 1 px quanh hình: "selective" = màu pixel bên trong làm tối 55% (kiểu Sea of Stars), "dark" = một màu mực.
Đầu ra: <out>/<name>.png + <name>.json (atlas JSON hash của Phaser; khung tên "<anim>-<hướng>-<khung>", kèm pivot ở chân).
"""
import argparse, json, math, os

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--colors", type=int, default=48)
ap.add_argument("--outline", default="selective", choices=["selective", "dark", "none"])
args = ap.parse_args()

raw = os.path.join(args.out, "raw")
man = json.load(open(os.path.join(raw, "manifest.json")))
ss, (fw, fh), (fx, fy) = man["supersample"], man["frame"], man["foot"]
INK = np.array([12, 10, 16], np.uint8)


def shrink(path):
    a = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255
    h, w = a.shape[0] // ss, a.shape[1] // ss
    a = a[: h * ss, : w * ss].reshape(h, ss, w, ss, 4)
    alpha = a[..., 3].mean(axis=(1, 3))
    # màu trung bình có trọng số alpha (tránh viền đen do nền trong suốt)
    wsum = a[..., 3].sum(axis=(1, 3)) + 1e-6
    rgb = (a[..., :3] * a[..., 3:4]).sum(axis=(1, 3)) / wsum[..., None]
    return np.clip(rgb * 255, 0, 255).astype(np.uint8), alpha >= 0.5


frames = []  # (key, rgb, mask)
for anim, info in man["anims"].items():
    for d in range(8):
        for k in range(info["frames"]):
            rgb, mask = shrink(os.path.join(raw, anim, str(d), f"{k}.png"))
            frames.append((f"{anim}-{d}-{k}", rgb, mask))

# bảng màu chung: gom mọi pixel đặc của mọi khung
pix = np.concatenate([rgb[mask] for _, rgb, mask in frames])
sample = pix[:: max(1, len(pix) // 200000)]
pal_img = Image.fromarray(sample.reshape(1, -1, 3)).quantize(colors=args.colors, method=Image.MEDIANCUT, dither=Image.NONE)
palette = np.array(pal_img.getpalette()[: args.colors * 3], np.uint8).reshape(-1, 3)


def to_palette(rgb):
    flat = rgb.reshape(-1, 3).astype(np.int32)
    d = ((flat[:, None, :] - palette[None, :, :].astype(np.int32)) ** 2).sum(-1)
    return palette[d.argmin(1)].reshape(rgb.shape)


def outline(rgb, mask):
    out = np.zeros((*mask.shape, 4), np.uint8)
    out[mask, :3], out[mask, 3] = rgb[mask], 255
    if args.outline == "none":
        return out
    pad = np.pad(mask, 1)
    edge = ~mask & (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:])
    ys, xs = np.nonzero(edge)
    for y, x in zip(ys, xs):
        if args.outline == "dark":
            c = INK
        else:
            nb = [rgb[yy, xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx]]
            c = (np.mean(nb, axis=0) * 0.45).astype(np.uint8)
        out[y, x, :3], out[y, x, 3] = c, 255
    return out


cols = 16
rows = math.ceil(len(frames) / cols)
atlas = Image.new("RGBA", (cols * fw, rows * fh))
meta = {"frames": {}, "meta": {"image": f"{man['name']}.png", "size": {"w": cols * fw, "h": rows * fh}, "scale": "1",
        "tutien": {"fps": man["fps"], "foot": [fx, fy], "anims": man["anims"], "colors": args.colors}}}
for i, (key, rgb, mask) in enumerate(frames):
    img = outline(to_palette(rgb), mask)
    x, y = (i % cols) * fw, (i // cols) * fh
    atlas.paste(Image.fromarray(img, "RGBA"), (x, y))
    meta["frames"][key] = {"frame": {"x": x, "y": y, "w": fw, "h": fh}, "rotated": False, "trimmed": False,
                           "spriteSourceSize": {"x": 0, "y": 0, "w": fw, "h": fh}, "sourceSize": {"w": fw, "h": fh},
                           "pivot": {"x": fx / fw, "y": fy / fh}}
atlas.save(os.path.join(args.out, f"{man['name']}.png"), optimize=True)
json.dump(meta, open(os.path.join(args.out, f"{man['name']}.json"), "w"))
print(f"{len(frames)} khung, {len(palette)} màu -> {os.path.join(args.out, man['name'] + '.png')} ({atlas.size[0]}x{atlas.size[1]})")
