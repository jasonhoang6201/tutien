"""
Khung xương 18 khớp cho đòn chém hướng south-east, để gửi PixelLab animate-with-skeleton-v3.

Tư thế soạn tay theo nhịp đòn sword-slash của pixelfx (lùi, giơ thước qua đầu, khuỵu giữ, chém "snap",
theo đà, hồi). Toạ độ khớp tính bằng pixel trong khung tĩnh 56×61 (art/tieu-viem/0/khong-thuoc/south-east.png),
rồi đặt khung tĩnh vào canvas CW×CH (OX, OY) để tư thế giơ cao và bước dài không ra ngoài ảnh.
Tay cầm thước: LEFT (tay bên phải màn hình ở hướng south-east, cùng bên với thước ở khung tĩnh).

Chạy: python3 tools/art/attack_skeleton.py  → art/tieu-viem/0/skeleton/attack-south-east.json + preview.png
"""
import json, math, os
from PIL import Image, ImageDraw

SRC = "art/tieu-viem/0/khong-thuoc/south-east.png"
OUT = "art/tieu-viem/0/skeleton"
CW, CH, OX, OY = 96, 96, 20, 26

# khớp ở tư thế đứng của khung tĩnh (đo trên ảnh)
REST = {
    "NOSE": (19, 22), "RIGHT EYE": (15, 20), "LEFT EYE": (21, 20), "RIGHT EAR": (10, 20), "LEFT EAR": (27, 19),
    "NECK": (19, 26),
    "RIGHT SHOULDER": (11, 29), "RIGHT ELBOW": (9, 35), "RIGHT ARM": (9, 40),
    "LEFT SHOULDER": (26, 28), "LEFT ELBOW": (29, 34), "LEFT ARM": (30, 38),
    "RIGHT HIP": (15, 42), "RIGHT KNEE": (13, 49), "RIGHT LEG": (12, 56),
    "LEFT HIP": (23, 42), "LEFT KNEE": (24, 49), "LEFT LEG": (25, 56),
}
HEAD = ["NOSE", "RIGHT EYE", "LEFT EYE", "RIGHT EAR", "LEFT EAR"]
UPPER = HEAD + ["NECK", "RIGHT SHOULDER", "RIGHT ELBOW", "RIGHT ARM", "LEFT SHOULDER", "LEFT ELBOW", "LEFT ARM"]
HIPS = ["RIGHT HIP", "LEFT HIP"]


def pose(dx=0, dy=0, crouch=0, lean=0, **set_):
    """dx, dy: dời cả người (px); crouch: hạ hông + thân, gối khuỵu ra hai bên; lean: dời thân trên thêm theo x
    (dương = đổ về trước, sang phải màn hình). set_: đặt thẳng toạ độ một khớp (tên khớp viết hoa, cách = _),
    đã tính cả dx, dy."""
    p = {}
    for k, (x, y) in REST.items():
        if k in UPPER: x, y = x + dx + lean, y + dy + crouch
        elif k in HIPS: x, y = x + dx + lean * 0.4, y + dy + crouch
        elif k.endswith("KNEE"): x, y = x + dx + (crouch * 0.6 if k.startswith("LEFT") else -crouch * 0.6), y + dy + crouch * 0.5
        else: x, y = x + dx, y + dy
        p[k] = (x, y)
    for k, v in set_.items(): p[k.replace("_", " ")] = v
    return p


UP, FORE = 6.5, 5.0   # độ dài cánh tay trên / cẳng tay (px), đo ở khung tĩnh


def arm(p, side, a_up, a_fore):
    """Đặt khuỷu và cổ tay theo góc (độ trên màn hình: 0 = phải, 90 = xuống, -90 = lên), giữ nguyên độ dài xương."""
    sx, sy = p[f"{side} SHOULDER"]
    ex, ey = sx + UP * math.cos(math.radians(a_up)), sy + UP * math.sin(math.radians(a_up))
    p[f"{side} ELBOW"] = (ex, ey)
    p[f"{side} ARM"] = (ex + FORE * math.cos(math.radians(a_fore)), ey + FORE * math.sin(math.radians(a_fore)))
    return p


def F(body, wpn, off, **legs):
    """body: tham số pose(); wpn / off: góc (cánh tay trên, cẳng tay) của tay cầm thước (LEFT) / tay kia (RIGHT)."""
    p = pose(*body[:2], crouch=body[2], lean=body[3], **legs)
    if wpn: arm(p, "LEFT", *wpn)
    if off: arm(p, "RIGHT", *off)
    return p


STEP = dict(LEFT_KNEE=(31, 51), LEFT_LEG=(33, 58), RIGHT_KNEE=(13, 51), RIGHT_LEG=(9, 58))
DEEP = dict(LEFT_KNEE=(32, 53), LEFT_LEG=(33, 58), RIGHT_KNEE=(13, 53), RIGHT_LEG=(9, 58))
# tay cầm thước = LEFT. Thứ tự và nhịp theo sword-slash: 3 khung lấy đà, chém, 2 khung theo đà, 2 khung hồi
FRAMES = [
    F((-2, -1, 0, 0), (70, -60), None),                    # 0 lùi nửa bước, thước đưa lên trước ngực
    F((-3, -1, 1, -1), (-95, -145), (110, 75)),           # 1 giơ thước qua đầu, ra sau
    F((-4, -1, 3, -2), (-120, -170), (120, 60)),          # 2 khuỵu giữ, ngả ra sau, thước kéo hết về sau đầu
    F((3, 2, 2, 2), (25, 35), (165, 175), **STEP),         # 3 chém: lao tới, chân trái bước dài, tay duỗi xuống trước-phải
    F((4, 3, 4, 2), (55, 80), (170, 185), **DEEP),         # 4 theo đà: thước đi tiếp xuống thấp, khuỵu sâu
    F((4, 3, 5, 2), (60, 85), (170, 185), **DEEP),         # 5 giữ theo đà
    F((2, 1, 2, 1), (65, 78), (125, 100), LEFT_KNEE=(28, 50), LEFT_LEG=(29, 57)),   # 6 hồi: rút chân, đứng lên
    F((1, 0, 1, 0), None, None),                           # 7 về gần tư thế đứng
]


def to_kp(p):
    return [{"label": k, "x": round((x + OX + 0.5) / CW, 4), "y": round((y + OY + 0.5) / CH, 4)} for k, (x, y) in p.items()]


BONES = [("NECK", "NOSE"), ("NECK", "RIGHT SHOULDER"), ("RIGHT SHOULDER", "RIGHT ELBOW"), ("RIGHT ELBOW", "RIGHT ARM"),
         ("NECK", "LEFT SHOULDER"), ("LEFT SHOULDER", "LEFT ELBOW"), ("LEFT ELBOW", "LEFT ARM"),
         ("NECK", "RIGHT HIP"), ("RIGHT HIP", "RIGHT KNEE"), ("RIGHT KNEE", "RIGHT LEG"),
         ("NECK", "LEFT HIP"), ("LEFT HIP", "LEFT KNEE"), ("LEFT KNEE", "LEFT LEG"), ("RIGHT HIP", "LEFT HIP")]


def draw(p, s=4, sprite=None):
    im = Image.new("RGBA", (CW * s, CH * s), (44, 58, 51, 255))
    if sprite is not None: im.alpha_composite(sprite.resize((sprite.width * s, sprite.height * s), Image.NEAREST), (OX * s, OY * s))
    d = ImageDraw.Draw(im)
    P = {k: ((x + OX + 0.5) * s, (y + OY + 0.5) * s) for k, (x, y) in p.items()}
    for a, b in BONES:
        col = (255, 200, 60) if "LEFT" in a + b and ("ELBOW" in a + b or "ARM" in a + b) else (120, 220, 255)
        d.line([P[a], P[b]], fill=col, width=3)
    # thước: kéo dài cẳng tay cầm thước thêm 30 px
    ex, ey = P["LEFT ELBOW"]; wx, wy = P["LEFT ARM"]; l = math.hypot(wx - ex, wy - ey) or 1
    d.line([(wx, wy), (wx + (wx - ex) / l * 30 * s, wy + (wy - ey) / l * 30 * s)], fill=(220, 40, 40), width=5)
    for k, (x, y) in P.items(): d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255))
    return im


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    spr = Image.open(SRC).convert("RGBA")
    json.dump({"canvas": [CW, CH], "offset": [OX, OY], "first_frame_keypoints": to_kp(REST), "keypoints": [to_kp(f) for f in FRAMES]},
              open(f"{OUT}/attack-south-east.json", "w"), indent=1)
    tiles = [draw(REST, sprite=spr)] + [draw(f) for f in FRAMES]
    sheet = Image.new("RGBA", (len(tiles) * CW * 4, CH * 4))
    for i, t in enumerate(tiles): sheet.alpha_composite(t, (i * CW * 4, 0))
    sheet.save(f"{OUT}/preview.png")
    gif = [draw(f).convert("RGB") for f in FRAMES]
    # nhịp xem thử theo sword-slash: lấy đà dài, chém và theo đà nhanh, giữ, hồi
    gif[0].save(f"{OUT}/preview.gif", save_all=True, append_images=gif[1:], duration=[160, 160, 200, 80, 80, 200, 160, 300], loop=0)
    print("ok", len(FRAMES), "khung")
