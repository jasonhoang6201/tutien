"""
Video AI → sprite: tách khung, xóa nền trắng, cắt theo khung bao chung, thu về pixel art theo bảng màu ảnh mẫu.

Chạy:
  python3 tools/art/video_to_sprite.py art/build/video/out.mp4            → art/build/video/frames/*.png, contact.png
  python3 tools/art/video_to_sprite.py art/build/video/out.mp4 --pick 0,6,10,12,13,14,20 --hold 0:2,13:3
      → chỉ giữ các khung trong --pick; --hold i:n giữ khung thứ i (theo chỉ số video) thêm n nhịp.
      ghi art/build/video/sprite-sheet.png và docs/demo-nhan-vat/video-chem.gif

Tham số: --height chiều cao sprite (px, mặc định 64), --colors số màu bảng (mặc định 24), --fps nhịp GIF (12).
Nền: video có nền trắng; điểm gần trắng nối liền với mép ảnh bị xóa (flood fill từ mép), điểm trắng bên trong nhân vật giữ lại.
"""
import argparse, glob, os, shutil, subprocess

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "art/build/video")
REF = os.path.join(ROOT, "art/tieu-viem/0/anh-mau-base.png")
GIF = os.path.join(ROOT, "docs/demo-nhan-vat/video-chem.gif")
BG = (58, 74, 62)


def extract(video, d):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, os.path.join(d, "%03d.png")], check=True)
    return [Image.open(p).convert("RGB") for p in sorted(glob.glob(os.path.join(d, "*.png")))]


def cut_bg(im, tol=38):
    """Trả về RGBA: nền gần trắng nối với mép thành trong suốt."""
    w, h = im.size
    a = np.asarray(im).astype(int)
    white = (a.min(-1) > 255 - tol)
    m = Image.fromarray((white * 255).astype(np.uint8)).copy()
    # flood fill từ mọi điểm trắng ở mép; điểm đã tô mang giá trị 128
    for x in range(0, w, 4):
        for y in (0, h - 1):
            if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
    for y in range(0, h, 4):
        for x in (0, w - 1):
            if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
    bg = np.asarray(m) == 128
    rgba = np.dstack([a, np.where(bg, 0, 255)]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def palette(n):
    ref = Image.open(REF).convert("RGB")
    a = np.asarray(ref)
    keep = a.min(-1) < 230                          # bỏ nền trắng của ảnh mẫu
    px = a[keep].reshape(-1, 1, 3)
    return Image.fromarray(px.astype(np.uint8)).quantize(n, method=Image.Quantize.MEDIANCUT)


def pixelize(rgba, box, height, pal):
    c = rgba.crop(box)
    s = height / c.height
    size = (max(1, round(c.width * s)), height)
    small = c.resize(size, Image.BOX)
    a = np.asarray(small)
    alpha = a[..., 3] > 140
    rgb = Image.fromarray(a[..., :3]).quantize(palette=pal, dither=Image.Dither.NONE).convert("RGB")
    out = np.dstack([np.asarray(rgb), np.where(alpha, 255, 0)]).astype(np.uint8)
    out = Image.fromarray(out, "RGBA")
    # viền 1 px màu tối nhất của bảng quanh hình, giống nét viền của ảnh mẫu
    al = np.pad(alpha, 1)
    edge = (~alpha) & (al[:-2, 1:-1] | al[2:, 1:-1] | al[1:-1, :-2] | al[1:-1, 2:])
    p = pal.getpalette()
    dark = min((tuple(p[i:i + 3]) for i in range(0, len(p), 3) if any(p[i:i + 3])), key=sum)
    o = np.asarray(out).copy(); o[edge] = (*dark, 255)
    return Image.fromarray(o, "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--pick", default="")
    ap.add_argument("--hold", default="")
    ap.add_argument("--height", type=int, default=64)
    ap.add_argument("--colors", type=int, default=24)
    ap.add_argument("--fps", type=int, default=12)
    o = ap.parse_args()

    frames = [cut_bg(f) for f in extract(o.video, os.path.join(OUT, "raw"))]
    # khung bao chung của mọi khung: vị trí chân giữ nguyên giữa các khung
    boxes = [f.getchannel("A").getbbox() for f in frames]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    pal = palette(o.colors)
    # tỉ lệ theo chiều cao nhân vật ở khung 0, để cả đòn vung không làm nhỏ người
    h0 = boxes[0][3] - boxes[0][1]
    height = round(o.height * (box[3] - box[1]) / h0)
    spr = [pixelize(f, box, height, pal) for f in frames]
    print(f"{len(spr)} khung, khung bao {box}, sprite {spr[0].size}")

    fd = os.path.join(OUT, "frames"); shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd)
    for i, s in enumerate(spr): s.save(os.path.join(fd, f"{i:03d}.png"))
    w, h = spr[0].size; cols = 10; S = 3
    sheet = Image.new("RGB", (cols * (w + 2) * S, ((len(spr) + cols - 1) // cols) * (h + 10) * S), BG)
    d = ImageDraw.Draw(sheet)
    for i, s in enumerate(spr):
        x, y = (i % cols) * (w + 2) * S, (i // cols) * (h + 10) * S
        sheet.paste(s.resize((w * S, h * S), Image.NEAREST), (x, y + 10 * S), s.resize((w * S, h * S), Image.NEAREST))
        d.text((x + 2, y + 2), str(i), fill=(255, 255, 255))
    sheet.save(os.path.join(OUT, "contact.png"))
    print("ghi", os.path.join(OUT, "contact.png"))

    if not o.pick: return
    pick = [int(x) for x in o.pick.split(",")]
    hold = {int(k): int(v) for k, v in (p.split(":") for p in o.hold.split(",") if p)}
    seq = []
    for i in pick: seq += [i] * (1 + hold.get(i, 0))
    strip = Image.new("RGBA", (w * len(pick), h))
    for j, i in enumerate(pick): strip.paste(spr[i], (j * w, 0))
    strip.save(os.path.join(OUT, "sprite-sheet.png"))
    S = 4
    gif = []
    for i in seq:
        bg = Image.new("RGBA", (w, h), (*BG, 255)); bg.alpha_composite(spr[i])
        gif.append(bg.resize((w * S, h * S), Image.NEAREST).convert("P", palette=Image.ADAPTIVE, colors=255))
    gif[0].save(GIF, save_all=True, append_images=gif[1:], duration=round(1000 / o.fps), loop=0, disposal=2)
    print("ghi", GIF)


main()
