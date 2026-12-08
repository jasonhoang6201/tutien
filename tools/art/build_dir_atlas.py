"""
Ghép atlas 8 hướng cho nhân vật từ output PixelLab, thước vẽ bằng code.

Chạy: python3 tools/art/build_dir_atlas.py [--preview docs/demo-nhan-vat/pixellab-anim.gif]

PixelLab vẽ lại cả khung mỗi lần sinh nên thước đổi màu, đổi hình, có lúc đổi tay. Vì vậy thân người và thước tách:
  - Thân: khung tĩnh đã xoá thước (NOSWORD) và hoạt cảnh sinh từ khung đó (ANIM_KT), khóa màu về bảng màu khung tĩnh.
  - Thước: một sprite cố định (sword_layer.SWORD) xoay sẵn 72 góc, dán vào khung.

Hướng: chỉ 5 hướng gốc (south, south-east, east, north-east, north) có ảnh. south-west ← south-east,
west ← east, north-west ← north-east lật ngang.

Animation trong atlas (khung "<tên>-<hướng>-<k>"):
  idle      khung tĩnh không thước + thước ở chỗ tay của khung tĩnh gốc; 3 khung sau nửa trên hạ 1 px (thở), 4 fps
  walk      8 khung PixelLab không thước; thước giữ góc nghỉ, dời theo trọng tâm thân. 12 fps
  windup    3 khung: thân tĩnh lùi 1 → 3 px, thước lùi trên cung chém tới quá điểm đầu (hướng nhìn - 80°) 15°
  strike    5 khung: va chạm (thân tiến 3 px, thước ở hướng nhìn + 80°, smear phủ cả cung), quá đà kèm smear ngắn,
            theo đà, 2 khung hồi về tư thế nghỉ. Cung là elip quanh ngực
            (ARC_C, ARC_R, dẹt ARC_FLAT); đoạn xa nhất phía trên vẽ sau thân.
  seal      bắt ấn, 8 khung PixelLab cũ (thước PixelLab, chỉ khóa màu), 16 fps
  cast      khung 4 và 5 của seal
  kneel     6 khung PixelLab cũ (thước PixelLab, chỉ khóa màu)
  meditate  6 khung PixelLab cũ (thước PixelLab, chỉ khóa màu)
seal/kneel/meditate còn dùng thước PixelLab vì chưa sinh lại từ khung không thước (cần 15 lượt).
Client chạy windup/strike theo tiến độ đòn đánh, kneel/meditate chạy 1 lần rồi giữ khung cuối.
"""
import argparse, json, math, os

import numpy as np
from PIL import Image

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sword_layer import Sworder, palette_lock, paste_sword, BEHIND, CRB, HOT

ap = argparse.ArgumentParser()
ap.add_argument("--preview", default="")
a = ap.parse_args()

ROT = "art/tieu-viem/0/pixellab-v3-south"
ANIM = "art/tieu-viem/0/pixellab-anim"
ANIM_KT = "art/tieu-viem/0/pixellab-anim-kt"   # hoạt cảnh sinh từ nhân vật không cầm thước
NOSWORD = "art/tieu-viem/0/khong-thuoc"        # khung tĩnh đã xoá thước
OUT, NAME = "packages/client/src/assets/hero", "tieu-viem-pl"
PAD = 12
DIRS = ["south", "south-east", "east", "north-east", "north", "north-west", "west", "south-west"]
MIRROR = {"south-west": "south-east", "west": "east", "north-west": "north-east"}
# vector hướng nhìn trên màn hình (y hướng xuống) để dời khung windup/strike
VEC = {"south": (0, 1), "south-east": (1, 1), "east": (1, 0), "north-east": (1, -1), "north": (0, -1),
       "north-west": (-1, -1), "west": (-1, 0), "south-west": (-1, 1)}


def load(p):
    return np.asarray(Image.open(p).convert("RGBA")).copy()


def static(d, src=ROT):
    im = load(f"{src}/{d}.png")
    return np.pad(im, ((PAD, PAD), (PAD, PAD), (0, 0)))


FW0, FH0 = static("south").shape[1], static("south").shape[0]
# chân: hàng thấp nhất có pixel của khung south, giữa khung theo chiều ngang
FOOT0 = [FW0 // 2, int(np.nonzero(static("south")[..., 3].any(1))[0].max())]


def frames_of(kind, d, base=ANIM):
    path = f"{base}/{kind}-{d}"
    if not os.path.isdir(path): return None
    ks = sorted((int(f[:-4]) for f in os.listdir(path) if f.endswith(".png")))
    fr = [load(f"{path}/{k}.png") for k in ks[1:]]
    return [f if f.shape[:2] == (FH0, FW0) else np.asarray(Image.fromarray(f).resize((FW0, FH0), Image.NEAREST)) for f in fr]


def shift(im, dx, dy):
    out = np.zeros_like(im)
    H, W = im.shape[:2]
    ys, xs = np.nonzero(im[..., 3])
    ty, tx = ys + dy, xs + dx
    ok = (ty >= 0) & (ty < H) & (tx >= 0) & (tx < W)
    out[ty[ok], tx[ok]] = im[ys[ok], xs[ok]]
    return out


def breathe(im):
    # nửa trên (trên đầu gối) hạ 1 px, chân giữ nguyên
    cut = FOOT0[1] - 14
    out = im.copy()
    top = np.zeros_like(im); top[:cut] = im[:cut]
    out[:cut] = 0
    m = shift(top, 0, 1)
    sel = m[..., 3] > 0
    out[sel] = m[sel]
    return out


SW = Sworder({d: static(d) for d in VEC if d not in MIRROR})
# tâm cung chém (ngực) trong khung đã nới, bán kính, tỉ lệ dẹt của cung trên mặt đất
ARC_C, ARC_R, ARC_FLAT = (40, 47), 8, 0.55


def centroid(im):
    ys, xs = np.nonzero(im[..., 3])
    return np.array([xs.mean(), ys.min()])


def with_sword(body, d, gx, gy, ang, behind=None):
    out = body.copy()
    palette_lock(out, SW.pal[d])
    paste_sword(out, gx, gy, ang, behind=(d in BEHIND) if behind is None else behind)
    return out


def arc_frame(body, d, th):
    """Thước trên cung chém: góc th quanh ngực (0 = phải màn hình, 90° = xuống). Đoạn cung xa nhất phía trên (sin < -0,6) vẽ sau thân."""
    t = math.radians(th)
    gx, gy = ARC_C[0] + ARC_R * math.cos(t), ARC_C[1] + ARC_R * ARC_FLAT * math.sin(t)
    ang = math.atan2(ARC_FLAT * math.sin(t), math.cos(t))
    return with_sword(body, d, gx, gy, ang, behind=math.sin(t) < -0.6)


# màu vệt smear: đầu vệt gần trắng, mép ngoài cam, thân đỏ theo vết nứt của thước, đuôi đỏ đậm và thưa dần
SM_LEAD, SM_HOT, SM_MID, SM_TAIL = (255, 236, 200), HOT, CRB, (122, 14, 24)
# bán kính vệt tính từ điểm cầm dọc theo thước (lưỡi x 8..33): mép ngoài cố định ở mũi + 2 px,
# mép trong từ SM_OUT - 2 (đuôi, vệt mảnh) tới SM_IN (đầu, vệt dày) nên vệt có hình lưỡi liềm
SM_IN, SM_OUT = 18, 35
# vệt có thể vượt khung 80×85 của thân, nên mọi khung được nới thêm EXT px mỗi cạnh
EXT = 14


def ext(im):
    return np.pad(im, ((EXT, EXT), (EXT, EXT), (0, 0)))


def smear(out, th0, th1, fade=1.0):
    """Vẽ vệt chém (smear) vào khung đã nới EXT, theo đường lưỡi thước quét từ góc th0 tới th1 trên cung chém.
    Phần cung phía sau thân (sin < 0) chỉ vẽ vào pixel trống. fade < 1: chỉ giữ đoạn cuối của vệt (khung sau va chạm)."""
    H, W = out.shape[:2]
    body = out[..., 3] > 0
    k = np.full((H, W), -1.0)          # tiến độ dọc vệt 0 (đuôi) .. 1 (đầu) của pixel, -1 = không thuộc vệt
    rr = np.zeros((H, W))
    n = max(2, int(abs(th1 - th0) / 1.5))
    for i in range(n + 1):
        u = i / n
        t = math.radians(th0 + (th1 - th0) * u)
        gx, gy = EXT + ARC_C[0] + ARC_R * math.cos(t), EXT + ARC_C[1] + ARC_R * ARC_FLAT * math.sin(t)
        a = math.atan2(ARC_FLAT * math.sin(t), math.cos(t))
        r_in = SM_OUT - 2 - (SM_OUT - 2 - SM_IN) * u ** 0.8
        for r in np.arange(r_in, SM_OUT, 0.5):
            x, y = int(round(gx + r * math.cos(a))), int(round(gy + r * math.sin(a)))
            if not (0 <= x < W and 0 <= y < H): continue
            if math.sin(t) < 0 and body[y, x]: continue
            if u > k[y, x]: k[y, x], rr[y, x] = u, (r - r_in) / max(1, SM_OUT - r_in)
    ys, xs = np.nonzero(k >= 1 - fade)
    for y, x in zip(ys, xs):
        u = (k[y, x] - (1 - fade)) / fade
        # đuôi thưa dần bằng ô cờ
        if u < 0.2 and (x % 2 or y % 2): continue
        if u < 0.45 and (x + y) % 2: continue
        c = SM_LEAD if u > 0.93 or (u > 0.6 and rr[y, x] > 0.85) else SM_HOT if rr[y, x] > 0.6 and u > 0.3 else SM_MID if u > 0.35 else SM_TAIL
        out[y, x, :3] = c; out[y, x, 3] = 255


def arc_smear(body, d, th, th0, fade=1.0):
    """Khung đã nới EXT: vệt smear từ th0 tới th, thước ở th."""
    out = ext(body)
    palette_lock(out, SW.pal[d])
    smear(out, th0, th, fade)
    t = math.radians(th)
    gx, gy = EXT + ARC_C[0] + ARC_R * math.cos(t), EXT + ARC_C[1] + ARC_R * ARC_FLAT * math.sin(t)
    paste_sword(out, gx, gy, math.atan2(ARC_FLAT * math.sin(t), math.cos(t)), behind=math.sin(t) < -0.6)
    return out


def build(d):
    st = static(d, NOSWORD)
    g0, a0 = SW.tpl[d]["grip_abs"], SW.tpl[d]["ang"]
    c0 = centroid(st)
    rest = lambda body: with_sword(body, d, *(np.array(g0) + np.round(centroid(body) - c0)), a0)
    walk = frames_of("walk", d, ANIM_KT)
    # bắt ấn, quỳ, thiền: tạm dùng khung cũ (thước do PixelLab vẽ), chỉ khóa màu. Dò thước cũ bằng Sworder sai ở
    # east / north-east / north vì PixelLab cắm thước xuống đất hoặc đổi tay; cần sinh lại từ nhân vật không thước.
    def redo(fr):
        if not fr: return None
        out = [f.copy() for f in fr]
        for f in out: palette_lock(f, SW.pal_all[d])
        return out
    seal, kneel, med = redo(frames_of("seal", d)), redo(frames_of("kneel", d)), redo(frames_of("meditate", d))
    vx, vy = VEC[d]
    phi = math.degrees(math.atan2(vy, vx))
    # cung chém quét qua hướng nhìn; điểm đầu lệch 80° để khi gồng (giữ khung windup cuối) thước không bị thân che
    ths, the = phi - 80, phi + 80
    # lấy đà: thân lùi dần 1 → 3 px, thước về điểm đầu cung (khung gồng giữ khung cuối; lùi quá ths thì hướng east
    # và north-east thước vào vùng sau thân, bị che hết)
    back = lambda n: shift(st, -n * vx, -n * max(0, vy))
    windup = [arc_frame(back(1), d, ths + 35), arc_frame(back(2), d, ths + 12), arc_frame(back(3), d, ths)]
    # ra đòn (client giữ mỗi khung một thời lượng riêng, xem STRIKE_T trong GameScene.ts):
    #   0 va chạm: thân lao tới 3 px, thước ở cuối cung, smear phủ cả cung (khung này đứng yên khi hit-stop)
    #   1 thước đi quá cuối cung 15°, smear còn đoạn cuối
    #   2 theo đà: thước dừng, không smear;  3-4 hồi: thân và thước về dần tư thế nghỉ
    lunge = lambda n: shift(st, n * vx, n * vy)
    strike = [arc_smear(lunge(3), d, the, ths), arc_smear(lunge(3), d, the + 15, ths, fade=0.4)] + \
             [ext(f) for f in (arc_frame(lunge(2), d, the + 18), arc_frame(lunge(1), d, the + 5), rest(lunge(1)))]
    idle = rest(st)
    E = lambda fr: [ext(f) for f in fr]
    return {
        "idle": E([idle, idle, idle, breathe(idle), breathe(idle), breathe(idle)]),
        "walk": E([rest(f) for f in walk] if walk else [idle] * 8),
        "seal": E(seal or [idle] * 8),
        "cast": E([seal[4], seal[5]] if seal else [idle, idle]),
        "windup": E(windup),
        "strike": strike,
        "kneel": E(kneel or [shift(idle, 0, 3)] * 6),
        "meditate": E(med or [idle] * 6),
    }


# windup/strike chạy theo tiến độ (client), fps ở đây chỉ dùng cho GIF xem trước
FPS = {"idle": 4, "walk": 12, "seal": 16, "cast": 4, "windup": 24, "strike": 16, "kneel": 10, "meditate": 8}
anims = {}
for d in DIRS:
    if d in MIRROR:
        anims[d] = {k: [f[:, ::-1].copy() for f in v] for k, v in build(MIRROR[d]).items()}
    else:
        anims[d] = build(d)

FW, FH, FOOT = FW0 + 2 * EXT, FH0 + 2 * EXT, [FOOT0[0] + EXT, FOOT0[1] + EXT]
frames = [(f"{k}-{d}-{i}", f) for d in DIRS for k, v in anims[d].items() for i, f in enumerate(v)]
cols = 16
rows = math.ceil(len(frames) / cols)
atlas = Image.new("RGBA", (cols * FW, rows * FH))
meta = {"frames": {}, "meta": {"image": f"{NAME}.png", "size": {"w": cols * FW, "h": rows * FH}, "scale": "1",
                               "tutien": {"foot": FOOT, "dirs": DIRS,
                                          "anims": {k: {"fps": FPS[k], "frames": len(anims["south"][k])} for k in FPS}}}}
for i, (key, f) in enumerate(frames):
    x, y = (i % cols) * FW, (i // cols) * FH
    atlas.paste(Image.fromarray(f, "RGBA"), (x, y))
    meta["frames"][key] = {"frame": {"x": x, "y": y, "w": FW, "h": FH}, "rotated": False, "trimmed": False,
                           "spriteSourceSize": {"x": 0, "y": 0, "w": FW, "h": FH}, "sourceSize": {"w": FW, "h": FH},
                           "pivot": {"x": FOOT[0] / FW, "y": FOOT[1] / FH}}
# số khung mỗi hướng phải bằng nhau, client đọc chung từ meta.tutien.anims
for d in DIRS:
    for k in FPS:
        assert len(anims[d][k]) == len(anims["south"][k]), (d, k)
os.makedirs(OUT, exist_ok=True)
atlas.save(f"{OUT}/{NAME}.png")
json.dump(meta, open(f"{OUT}/{NAME}.json", "w"))
print(f"{len(frames)} khung {FW}x{FH}, chân {FOOT} -> {OUT}/{NAME}.png ({atlas.width}x{atlas.height})")

if a.preview:
    s, step = 3, 1 / 24
    show = ["idle", "walk", "seal", "attack", "kneel", "meditate"]
    total = int(2 / step)
    imgs = []
    for t in range(total):
        c = Image.new("RGBA", (8 * (FW * s + 4) + 4, len(show) * (FH * s + 4) + 4), (58, 74, 62, 255))
        for r, k in enumerate(show):
            for j, d in enumerate(DIRS):
                if k == "attack":
                    fr = anims[d]["windup"] + anims[d]["strike"]; f = fr[int(t * step * 14) % len(fr)]
                else:
                    # kneel/meditate chạy 1 lần rồi giữ khung cuối, như trong game
                    fr = anims[d][k]; i = int(t * step * FPS[k])
                    f = fr[min(i, len(fr) - 1) if k in ("kneel", "meditate") else i % len(fr)]
                c.alpha_composite(Image.fromarray(f, "RGBA").resize((FW * s, FH * s), Image.NEAREST), (4 + j * (FW * s + 4), 4 + r * (FH * s + 4)))
        imgs.append(c.convert("RGB"))
    imgs[0].save(a.preview, save_all=True, append_images=imgs[1:], duration=int(step * 1000), loop=0)
    print("preview", a.preview)
