"""
Thay thước trong khung PixelLab bằng một sprite thước cố định, và khóa màu thân về bảng màu khung tĩnh.

PixelLab vẽ lại cả khung ở mỗi lần sinh, nên thước đổi độ sáng, số vết nứt và hình dạng giữa các khung
(khung tĩnh 40 màu, khung hoạt cảnh 60–66 màu). Module này:
  1. Cắt thước khỏi khung tĩnh từng hướng (vùng REGION, bỏ da tay) làm mẫu dò.
  2. Ở mỗi khung hoạt cảnh: xoay mẫu theo 72 góc, dùng tương quan FFT tìm vị trí + góc khớp nhất
     (tổng bình phương sai khác màu; pixel trong suốt coi là màu nền). Ra điểm chuôi và góc thước.
  3. Xoá pixel dưới mẫu đã khớp (nới 1 px), vá lỗ trong thân bằng màu láng giềng.
  4. Vẽ sprite thước chuẩn SWORD (vẽ bằng code, nằm ngang, xoay sẵn kiểu rotsprite) tại chuôi với góc dò được.
     Hướng north / north-east vẽ thước sau thân, các hướng khác vẽ trước.
  5. Khóa màu: mọi pixel thân đổi về màu gần nhất trong bảng màu khung tĩnh cùng hướng (không tính thước).

build_dir_atlas.py dùng Sworder để lấy điểm cầm, góc nghỉ và bảng màu từ khung tĩnh, rồi gọi palette_lock và
paste_sword. Sworder.process (dò thước cũ rồi thay) chỉ đúng khi thước trong khung giống thước khung tĩnh; với bắt ấn,
quỳ, thiền nó dò sai ở east / north-east / north nên hiện không dùng.
"""
import math

import numpy as np

# ---- sprite thước chuẩn: nằm ngang, mũi hướng +x, chuôi ở gốc -------------------------------------
# màu lấy từ thước khung tĩnh south-east
O, BODY, DARK, MID = (5, 2, 2), (61, 15, 22), (43, 18, 21), (83, 12, 22)
EDGE, HI, POM = (105, 96, 90), (147, 132, 122), (125, 111, 101)
CR, CRB, HOT = (153, 9, 22), (215, 32, 31), (253, 129, 82)
GRIP, WRAP = (33, 31, 33), (83, 12, 22)


def draw_sword():
    """Thước 34×9: chuôi x 0..5, hộ thủ x 6..7, lưỡi x 8..33 cao 7 px, đầu vát góc. Điểm cầm (3, 4)."""
    W, H = 34, 9
    im = np.zeros((H, W, 4), np.uint8)

    def px(x, y, c):
        im[y, x, :3] = c; im[y, x, 3] = 255

    # chuôi: viền trên/dưới, giữa xen kẽ quấn đỏ sẫm
    for x in range(1, 6):
        px(x, 3, O); px(x, 5, O); px(x, 4, WRAP if x % 2 else GRIP)
    for y in range(2, 7): px(0, y, O)
    px(1, 2, O); px(1, 6, O); px(1, 4, POM)
    # hộ thủ
    for y in range(1, 8): px(6, y, O); px(7, y, O)
    for y in range(2, 7): px(6, y, EDGE)
    # lưỡi: hàng 1 và 7 là viền, 2 sáng, 3–5 thân có vết nứt, 6 tối
    x0, x1 = 8, 33
    for x in range(x0, x1 + 1):
        top, bot = 1, 7
        if x == x1: top, bot = 2, 6          # vát góc đầu thước
        px(x, top, O); px(x, bot, O)
        for y in range(top + 1, bot):
            if x == x1: px(x, y, O); continue
            c = HI if y == 2 else DARK if y == 6 else BODY
            if y == 2 and x % 5 == 0: c = EDGE
            px(x, y, c)
    # vết nứt: đường gấp khúc qua hàng 3..5, sáng dần về phía chuôi
    path = [(10, 4), (11, 4), (12, 3), (13, 3), (14, 4), (15, 5), (16, 5), (17, 4), (18, 4), (19, 3),
            (20, 3), (21, 4), (22, 5), (23, 5), (24, 4), (25, 3), (26, 3), (27, 4), (28, 4), (29, 5), (30, 4)]
    # vết nứt sáng ở nửa gần chuôi, tối dần về đầu thước; nhánh phụ ở hàng kề
    for i, (x, y) in enumerate(path):
        px(x, y, CRB if i < 14 else CR)
    for x, y in [(12, 4), (16, 4), (20, 4), (23, 4), (27, 5)]: px(x, y, CR)
    for x, y in [(10, 4), (11, 4), (17, 5)]: px(x, y, HOT)
    return im, (3, 4)


def scale2x(a):
    """EPX/Scale2x trên ảnh RGBA (so sánh cả 4 kênh)."""
    H, W = a.shape[:2]
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
    P = p[1:-1, 1:-1]; A = p[:-2, 1:-1]; B = p[1:-1, 2:]; C = p[1:-1, :-2]; D = p[2:, 1:-1]
    eq = lambda u, v: (u == v).all(-1)
    out = np.zeros((H * 2, W * 2, 4), a.dtype)
    cnd = lambda m, u: np.where(m[..., None], u, P)
    out[0::2, 0::2] = cnd(eq(C, A) & ~eq(C, D) & ~eq(A, B), A)
    out[0::2, 1::2] = cnd(eq(A, B) & ~eq(A, C) & ~eq(B, D), B)
    out[1::2, 0::2] = cnd(eq(D, C) & ~eq(D, B) & ~eq(C, A), C)
    out[1::2, 1::2] = cnd(eq(B, D) & ~eq(B, A) & ~eq(D, C), D)
    return out


def rotsprite(im, pivot, ang):
    """Xoay ảnh pixel quanh pivot theo góc ang (radian, chiều kim đồng hồ trên màn hình vì y hướng xuống).
    Phóng 8× bằng Scale2x, xoay lấy mẫu gần nhất, thu về 1× bằng pixel giữa mỗi ô 8×8.
    Trả (ảnh, pivot mới)."""
    big = scale2x(scale2x(scale2x(im)))
    k = 8
    H, W = im.shape[:2]
    px, py = (pivot[0] + 0.5) * k, (pivot[1] + 0.5) * k
    R = int(math.ceil(math.hypot(max(pivot[0], W - pivot[0]), max(pivot[1], H - pivot[1])))) + 2
    S = 2 * R + 1
    # tâm pixel đầu ra (1×) quanh pivot, lấy mẫu ngược về ảnh phóng
    ys, xs = np.mgrid[0:S, 0:S]
    dx, dy = (xs - R) * k, (ys - R) * k
    c, s = math.cos(-ang), math.sin(-ang)
    sx = px + dx * c - dy * s
    sy = py + dx * s + dy * c
    ix, iy = np.floor(sx).astype(int), np.floor(sy).astype(int)
    ok = (ix >= 0) & (iy >= 0) & (ix < big.shape[1]) & (iy < big.shape[0])
    out = np.zeros((S, S, 4), np.uint8)
    out[ok] = big[iy[ok], ix[ok]]
    return out, (R, R)


SWORD, SWORD_PIVOT = draw_sword()
N_ANG = 72
_ROT = {}


def sword_at(ang):
    i = round(ang / (2 * math.pi) * N_ANG) % N_ANG
    if i not in _ROT: _ROT[i] = rotsprite(SWORD, SWORD_PIVOT, i * 2 * math.pi / N_ANG)
    return _ROT[i]


# ---- mẫu dò từ khung tĩnh (toạ độ khung đã nới PAD = 12) --------------------------------------------
P = 12
# vùng chứa thước ở khung tĩnh 56×61 (x0, x1, y0, y1), cộng P khi dùng
REGION = {"south": (27, 56, 38, 61), "south-east": (31, 56, 33, 61), "east": (31, 56, 36, 61),
          "north-east": (0, 20, 34, 61), "north": (0, 20, 34, 61)}
BEHIND = {"north", "north-east"}
BG = np.array([58, 74, 62], float)


def is_skin(a):
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    return (r > 190) & (g > 120) & (b > 80) & (r > b + 40)


def fft_corr(img, ker):
    """Tương quan chéo 'valid' qua FFT: out[y,x] = sum ker * img[y:y+h, x:x+w]."""
    H, W = img.shape; h, w = ker.shape
    sh = (H + h, W + w)
    f = np.fft.irfft2(np.fft.rfft2(img, sh) * np.conj(np.fft.rfft2(ker, sh)), sh)
    return f[:H - h + 1, :W - w + 1]


class Sworder:
    def __init__(self, statics):
        """statics: {hướng: khung tĩnh đã nới P (RGBA uint8)} cho 5 hướng gốc."""
        self.tpl, self.pal, self.pal_all = {}, {}, {}
        for d, st in statics.items():
            x0, x1, y0, y1 = REGION[d]
            ys, xs = np.mgrid[:st.shape[0], :st.shape[1]]
            m = (st[..., 3] > 0) & (xs >= x0 + P) & (xs < x1 + P) & (ys >= y0 + P) & (ys < y1 + P) & ~is_skin(st)
            yy, xx = np.nonzero(m)
            # trục thước = trục chính PCA; chuôi = đầu gần thân (gần tâm khung theo x)
            pts = np.stack([xx, yy], 1).astype(float); c = pts.mean(0)
            u = np.linalg.svd(pts - c)[2][0]
            proj = (pts - c) @ u
            e1, e2 = c + u * proj.min(), c + u * proj.max()
            mid = st.shape[1] / 2
            grip, tip = (e1, e2) if abs(e1[0] - mid) < abs(e2[0] - mid) else (e2, e1)
            ang = math.atan2(tip[1] - grip[1], tip[0] - grip[0])
            crop = np.zeros_like(st); crop[m] = st[m]
            bx0, by0 = xx.min(), yy.min()
            t = crop[by0:yy.max() + 1, bx0:xx.max() + 1]
            self.tpl[d] = {"img": t, "grip": (grip[0] - bx0, grip[1] - by0), "ang": ang, "grip_abs": (grip[0], grip[1])}
            body = (st[..., 3] > 0) & ~m
            self.pal[d] = np.unique(st[body][:, :3], axis=0).astype(int)
            self.pal_all[d] = np.unique(st[st[..., 3] > 0][:, :3], axis=0).astype(int)

    def match(self, fr, d):
        """Tìm thước trong khung: trả (chuôi x, chuôi y, góc, điểm sai khác trung bình mỗi pixel)."""
        T = self.tpl[d]
        F = np.where(fr[..., 3:4] > 0, fr[..., :3].astype(float), BG) / 255
        F2 = (F ** 2).sum(-1)
        best = None
        for i in range(N_ANG):
            rot = i * 2 * math.pi / N_ANG
            t, piv = rotsprite(T["img"], tuple(int(round(v)) for v in T["grip"]), rot)
            m = t[..., 3] > 0
            if m.sum() < 10: continue
            ys, xs = np.nonzero(m); y0, x0 = ys.min(), xs.min()
            t = t[y0:ys.max() + 1, x0:xs.max() + 1]; m = m[y0:ys.max() + 1, x0:xs.max() + 1]
            Tc = t[..., :3].astype(float) / 255 * m[..., None]
            if t.shape[0] > F.shape[0] or t.shape[1] > F.shape[1]: continue
            ssd = fft_corr(F2, m.astype(float)) - 2 * sum(fft_corr(F[..., c], Tc[..., c]) for c in range(3)) + (Tc ** 2).sum()
            ssd /= m.sum()
            yx = np.unravel_index(np.argmin(ssd), ssd.shape)
            v = ssd[yx]
            if best is None or v < best[0]:
                gx = yx[1] + piv[0] - x0; gy = yx[0] + piv[1] - y0
                best = (v, gx, gy, T["ang"] + rot, (yx, t, m))
        v, gx, gy, ang, (yx, t, m) = best
        return gx, gy, ang, v, (yx, m)

    def process(self, fr, d, pose=None):
        """Trả (khung mới, (chuôi x, chuôi y, góc, điểm)). pose cho sẵn thì bỏ qua bước dò."""
        out = fr.copy()
        gx, gy, ang, v, (yx, m) = self.match(fr, d)
        if pose is not None: gx, gy, ang = pose
        # xoá pixel dưới mẫu khớp, nới 1 px; không xoá da tay
        H, W = fr.shape[:2]
        er = np.zeros((H, W), bool)
        h, w = m.shape
        er[yx[0]:yx[0] + h, yx[1]:yx[1] + w] |= m
        er = er | np.roll(er, 1, 0) | np.roll(er, -1, 0) | np.roll(er, 1, 1) | np.roll(er, -1, 1)
        er &= ~is_skin(fr)
        out[er] = 0
        palette_lock(out, self.pal[d])
        fill_holes(out, er)
        paste_sword(out, gx, gy, ang, behind=d in BEHIND, keep=er)
        return out, (gx, gy, ang, v)


def palette_lock(out, pal):
    """Đổi mọi pixel về màu gần nhất trong pal (trọng số kênh 3:4:2 cho gần cảm nhận mắt)."""
    a = out[..., 3] > 0
    if not a.any(): return
    cols = out[a][:, :3].astype(int)
    dist = ((cols[:, None, :] - pal[None]) ** 2 * np.array([3, 4, 2])).sum(-1)
    out[a, :3] = pal[dist.argmin(1)].astype(np.uint8)
    out[a, 3] = 255


def fill_holes(out, er):
    """Pixel đã xoá (er) mà >= 5/8 láng giềng còn thân thì lấy màu láng giềng phổ biến nhất; lặp 2 lần."""
    H, W = out.shape[:2]
    for _ in range(2):
        a = out[..., 3] > 0
        fill = []
        for y, x in zip(*np.nonzero(er & ~a)):
            nb = [tuple(out[y + dy, x + dx]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                  if (dy or dx) and 0 <= y + dy < H and 0 <= x + dx < W and out[y + dy, x + dx, 3] > 0]
            if len(nb) >= 5: fill.append((y, x, max(set(nb), key=nb.count)))
        for y, x, c in fill: out[y, x] = c


def paste_sword(out, gx, gy, ang, behind=False, keep=None):
    """Vẽ SWORD với điểm cầm tại (gx, gy), góc ang. behind=True: không đè pixel thân (trừ pixel trong keep)."""
    H, W = out.shape[:2]
    s, piv = sword_at(ang)
    ox, oy = int(round(gx)) - piv[0], int(round(gy)) - piv[1]
    ys, xs = np.nonzero(s[..., 3])
    ty, tx = ys + oy, xs + ox
    ok = (ty >= 0) & (ty < H) & (tx >= 0) & (tx < W)
    ys, xs, ty, tx = ys[ok], xs[ok], ty[ok], tx[ok]
    if behind:
        free = out[ty, tx, 3] == 0
        if keep is not None: free |= keep[ty, tx]
        ys, xs, ty, tx = ys[free], xs[free], ty[free], tx[free]
    out[ty, tx] = s[ys, xs]
