"""
Dò bàn tay cầm thước trong chuỗi khung PixelLab (khung đã nới PAD, 80×85).

Bàn tay chỉ 2–6 pixel màu da. Mặt là cụm da lớn nhất; các cụm da còn lại là tay.
Tay cầm thước ở khung 0 là cụm gần điểm chuôi của khung tĩnh (GRIP0). Các khung sau chọn cụm gần tay ở
khung trước nhất; nhảy quá MAX_JUMP px hoặc không thấy cụm nào thì giữ vị trí khung trước (tay bị thân che).
"""
import numpy as np

MAX_JUMP = 16


def skin(a):
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    return (a[..., 3] > 0) & (r > 190) & (g > 115) & (b > 75) & (r > b + 40)


def blobs(m):
    lab = np.zeros(m.shape, int); out = []; H, W = m.shape
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]: continue
        n = len(out) + 1; lab[y0, x0] = n; st = [(y0, x0)]; pts = []
        while st:
            y, x = st.pop(); pts.append((x, y))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n; st.append((ny, nx))
        out.append(np.array(pts, float))
    return out


def hands(fr):
    bs = blobs(skin(fr))
    if not bs: return []
    face = max(range(len(bs)), key=lambda i: len(bs[i]))
    return [b.mean(0) for i, b in enumerate(bs) if i != face]


def track(frames, start):
    """frames: danh sách khung; start: (x, y) tay cầm thước ở khung đầu. Trả danh sách (x, y, thấy_hay_không)."""
    prev = np.array(start, float); out = []
    for f in frames:
        hs = hands(f)
        if hs:
            d = [np.hypot(*(h - prev)) for h in hs]; i = int(np.argmin(d))
            if d[i] <= MAX_JUMP:
                prev = hs[i]; out.append((prev[0], prev[1], True)); continue
        out.append((prev[0], prev[1], False))
    return out
