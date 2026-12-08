"""
Đòn chém hướng south-east bằng Blender, giữ nguyên pixel của khung tĩnh.

Khác blender_render.py (render mô hình có texture rồi thu nhỏ, ra pixel trung bình): ở đây không thu nhỏ gì.
  1. Dựng các khối hộp (đầu, thân, váy, 2 cánh tay trên, 2 cẳng tay, 2 chân) đúng vị trí trên khung tĩnh
     art/tieu-viem/0/khong-thuoc/south-east.png. 1 đơn vị Blender = 1 pixel, camera trực giao nhìn thẳng,
     canvas 96×96, khung tĩnh đặt ở (OX, OY) như attack_skeleton.py.
  2. Render tư thế đứng: mỗi khối một màu ID (khối nào gần camera nhất giữ pixel đó), và từng khối riêng
     (toàn bộ diện tích khối, kể cả phần bị khối khác che).
  3. Texture từng khối = pixel khung tĩnh ở phần khối đó thấy được; phần bị che (ví dụ thân sau cánh tay)
     lấp bằng màu pixel gần nhất của chính khối đó. UV chiếu thẳng từ camera, lấy mẫu Closest,
     nên ở tư thế đứng ảnh render trùng từng pixel với khung tĩnh.
  4. Thước: mặt phẳng dán sprite draw_sword() (sword_layer.py), gắn ở cổ tay.
  5. Xoay khối theo khớp (forward kinematics tự tính, không dùng armature) và render từng khung 12 fps
     theo nhịp sword-slash của pixelfx: lấy đà từ -0,55 s, chém ở 0, hồi tới 0,86 s.

Chạy: blender -b -P tools/art/blender_proj.py   → art/build/proj/f_XX.png (+ id.png, rest.png)
Hậu kỳ (khóa màu, GIF): python3 tools/art/proj_post.py
"""
import math, os, sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "art"))
from sword_layer import draw_sword  # noqa: E402

SRC = os.path.join(ROOT, "art/tieu-viem/0/khong-thuoc/south-east.png")
OUT = os.path.join(ROOT, "art/build/proj")
CW, OX, OY = 96, 20, 26
SW, SH = 56, 61

# trục nhân vật trong toạ độ Blender (x phải màn hình, y vào trong màn hình, z lên)
# khung tĩnh vẽ ở góc chếch ELEV: trục "lên" của thế giới nghiêng về phía sau màn hình, hướng nam (về phía camera)
# đi xuống trên màn hình. Nhờ vậy đưa tay/thước về trước thì trên ảnh nó đi xuống, như góc nhìn 3/4.
ELEV = math.radians(30)
_ce, _se = math.cos(ELEV), math.sin(ELEV)
F = Vector((0.7071, -0.7071 * _ce, -0.7071 * _se))   # hướng mặt: south-east
L = Vector((0.7071, 0.7071 * _ce, 0.7071 * _se))     # bên trái nhân vật (north-east)
Z = Vector((0, -_se, _ce))                           # lên


def P(u, v, y=0.0):
    """Tâm pixel (u, v) của khung tĩnh → toạ độ Blender."""
    return Vector((u + OX - CW / 2 + 0.5, y, CW - (v + OY) - 0.5))


# ---- khối: (u0, u1, v0, v1) pixel khung tĩnh (gồm cả hai đầu), (y0, y1) chiều sâu, khớp cha ----
PARTS = {
    "legR":   ((6, 15, 43, 58), (-3, 2), "legR"),
    "legL":   ((18, 31, 43, 58), (-1, 4), "legL"),
    "robe":   ((5, 31, 38, 52), (-6, 5), "root"),
    "torso":  ((7, 30, 25, 41), (-4, 4), "chest"),
    "head":   ((5, 33, 0, 26), (-7, 7), "head"),
    "upR":    ((5, 13, 27, 34), (-10, -5), "shR"),
    "foreR":  ((4, 12, 35, 42), (-10, -5), "elR"),
    "upL":    ((24, 31, 27, 33), (-9, -5), "shL"),
    "foreL":  ((26, 33, 34, 40), (-9, -5), "elL"),
}
ARM_Y = -7.0
JOINTS = {   # tên: (pivot, cha)
    "root": (P(19, 42), None),
    "chest": (P(19, 40), "root"),
    "head": (P(19, 26), "chest"),
    "shR": (P(11, 29, ARM_Y), "chest"), "elR": (P(9, 35, ARM_Y), "shR"),
    "shL": (P(26, 28, ARM_Y), "chest"), "elL": (P(29, 34, ARM_Y), "shL"), "wrL": (P(30, 38, ARM_Y), "elL"),
    "legR": (P(15, 42), "root"), "legL": (P(23, 42), "root"),
}


# ---------------- cảnh ----------------
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 1
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.pixel_filter_type = "BOX"
    sc.cycles.filter_width = 0.01
    sc.cycles.max_bounces = 0
    sc.cycles.transparent_max_bounces = 64
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = CW
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Raw"
    sc.view_settings.look = "None"
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = CW
    cam.clip_start, cam.clip_end = 1, 1000
    co = bpy.data.objects.new("cam", cam)
    co.location = (0, -300, CW / 2)
    co.rotation_euler = (math.pi / 2, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    return sc


def np_image(name, arr):
    """arr: (h, w, 4) uint8, hàng 0 ở dưới (quy ước của Blender)."""
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set((arr.astype(np.float32) / 255).ravel())
    im.pack()
    return im


def read_png(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    a = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)
    bpy.data.images.remove(im)
    return np.round(a * 255).astype(np.uint8)


def material(name, image=None, color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.interpolation = "Closest"
        tex.extension = "CLIP"
        gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
        nt.links.new(gt.outputs[0], mix.inputs[0])
    else:
        em.inputs["Color"].default_value = (*color, 1)
        mix.inputs[0].default_value = 1
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def box(name, rect, depth):
    u0, u1, v0, v1 = rect
    x0, x1 = u0 + OX - CW / 2, u1 + 1 + OX - CW / 2
    z1, z0 = CW - (v0 + OY), CW - (v1 + 1 + OY)
    y0, y1 = depth
    vs = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    uv = me.uv_layers.new(name="uv")
    for loop in me.loops:   # chiếu thẳng từ camera
        x, _, z = vs[loop.vertex_index]
        uv.data[loop.index].uv = ((x + CW / 2) / CW, z / CW)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def sword_obj():
    img, (gx, gy) = draw_sword()            # 34×9, hàng 0 ở trên
    h, w = img.shape[:2]
    tex = np_image("xich", img[::-1])
    w0 = JOINTS["wrL"][0]
    # dài theo -Z (chuôi ở cổ tay, mũi xuống dưới), rộng theo F; mặt phẳng vuông góc L
    def at(sx, sy): return w0 + (-Z) * (sx - gx - 0.5) + F * (sy - gy - 0.5)
    vs = [at(0, 0), at(w, 0), at(w, h), at(0, h)]
    me = bpy.data.meshes.new("sword")
    me.from_pydata([tuple(v) for v in vs], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="uv")
    for loop, (u, v) in zip(me.loops, [(0, 1), (1, 1), (1, 0), (0, 0)]):
        uv.data[loop.index].uv = (u, v)
    ob = bpy.data.objects.new("sword", me)
    ob.data.materials.append(material("m_sword", image=tex))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------- texture chiếu ----------------
def fill_nearest(rgba, known, todo, iters=40):
    """Lấp pixel todo bằng màu láng giềng 4 hướng đã biết, lan dần (không lấy màu trong suốt)."""
    rgba, known = rgba.copy(), known.copy()
    for _ in range(iters):
        need = todo & ~known
        if not need.any(): break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            src_k = np.roll(known, (dy, dx), (0, 1))
            src_c = np.roll(rgba, (dy, dx), (0, 1))
            take = need & src_k
            rgba[take] = src_c[take]
            known |= take
            need &= ~take
    return rgba


def build_textures(objs):
    spr = read_png(SRC)                                   # hàng 0 ở dưới
    canvas = np.zeros((CW, CW, 4), np.uint8)
    r0 = CW - OY - SH                                     # hàng dưới cùng của khung tĩnh trong canvas
    canvas[r0:r0 + SH, OX:OX + SW] = spr
    opaque = canvas[..., 3] > 127
    names = list(objs)
    for i, n in enumerate(names):
        objs[n].data.materials.clear()
        objs[n].data.materials.append(material("id_" + n, color=((i + 1) * 20 / 255, 0, 0)))
    render(os.path.join(OUT, "id.png"))
    idimg = read_png(os.path.join(OUT, "id.png"))
    ids = np.where(idimg[..., 3] > 127, np.round(idimg[..., 0] / 20).astype(int) - 1, -1)
    full = {}
    for n in names:
        for m in names: objs[m].hide_render = m != n
        render(os.path.join(OUT, f"mask_{n}.png"))
        full[n] = read_png(os.path.join(OUT, f"mask_{n}.png"))[..., 3] > 127
    for m in names: objs[m].hide_render = False
    for i, n in enumerate(names):
        vis = (ids == i)
        known = vis & opaque
        hidden = full[n] & ~vis & opaque                 # bị khối khác che, trong hình nhân vật
        tex = np.zeros_like(canvas)
        tex[known] = canvas[known]
        tex = fill_nearest(tex, known, hidden)
        tex[~(known | hidden)] = 0
        objs[n].data.materials.clear()
        objs[n].data.materials.append(material("m_" + n, image=np_image("t_" + n, tex)))
        print(f"{n}: thấy {known.sum()} px, lấp {hidden.sum()} px")


# ---------------- tư thế ----------------
def rot(fwd=0.0, side=0.0, twist=0.0):
    """fwd: quay quanh trục L (dương = phần treo xuống đưa về phía trước); side: quanh trục F
    (dương = nghiêng sang trái nhân vật); twist: quanh Z (dương = xoay vai trái ra trước)."""
    q = Quaternion(Z, math.radians(twist)) @ Quaternion(F, math.radians(side)) @ Quaternion(L, math.radians(-fwd))
    return q.to_matrix().to_4x4()


ORDER = ["root", "chest", "head", "shR", "elR", "shL", "elL", "wrL", "legR", "legL"]


def fk(pose):
    """pose: {khớp: dict(fwd, side, twist)} + 'move': (tiến theo F, hạ xuống) → ma trận world từng khớp."""
    W = {}
    mv, down = pose.get("move", (0, 0))
    for j in ORDER:
        p, par = JOINTS[j]
        R = rot(**pose.get(j, {}))
        local = Matrix.Translation(p) @ R @ Matrix.Translation(-p)
        if par is None:
            local = Matrix.Translation(F * mv - Z * down) @ local
            W[j] = local
        else:
            W[j] = W[par] @ local
    return W


# khung khoá: (thời điểm s, kiểu chuyển sang khung sau, tư thế). "snap" = nhảy thẳng, không nội suy.
D = dict
REST = {"shL": D(fwd=10), "elL": D(fwd=25), "wrL": D(fwd=70), "shR": D(fwd=5), "elR": D(fwd=15)}
KEYS = [
    (-0.55, "ease", REST),
    (-0.42, "ease", {"move": (-2, 0), "chest": D(twist=-10, fwd=-4), "head": D(twist=6),
                     "shL": D(fwd=70, side=-10), "elL": D(fwd=60), "wrL": D(fwd=30),
                     "shR": D(fwd=30), "elR": D(fwd=40), "legL": D(fwd=-8), "legR": D(fwd=6)}),
    (-0.24, "ease", {"move": (-3, 1), "chest": D(twist=-14, fwd=-10), "head": D(twist=14, fwd=4),
                     "shL": D(fwd=150, side=-35), "elL": D(fwd=30), "wrL": D(fwd=10, twist=-60),
                     "shR": D(fwd=45, side=10), "elR": D(fwd=50), "legL": D(fwd=-10), "legR": D(fwd=8)}),
    (-0.08, "snap", {"move": (-3, 2), "chest": D(twist=-18, fwd=-14), "head": D(twist=18, fwd=6),
                     "shL": D(fwd=165, side=-40), "elL": D(fwd=45), "wrL": D(fwd=20, twist=-70),
                     "shR": D(fwd=50, side=12), "elR": D(fwd=60), "legL": D(fwd=-12), "legR": D(fwd=10)}),
    (0.00, "snap", {"move": (4, 2), "chest": D(twist=22, fwd=14), "head": D(twist=-10, fwd=-6),
                    "shL": D(fwd=75, side=-5), "elL": D(fwd=5), "wrL": D(fwd=0),
                    "shR": D(fwd=-35, side=25), "elR": D(fwd=30), "legL": D(fwd=28), "legR": D(fwd=-18)}),
    (0.06, "ease", {"move": (5, 3), "chest": D(twist=28, fwd=20), "head": D(twist=-14, fwd=-10),
                    "shL": D(fwd=50, side=-5), "elL": D(fwd=0), "wrL": D(fwd=0),
                    "shR": D(fwd=-40, side=28), "elR": D(fwd=30), "legL": D(fwd=30), "legR": D(fwd=-20)}),
    (0.26, "ease", {"move": (5, 3), "chest": D(twist=26, fwd=18), "head": D(twist=-12, fwd=-8),
                    "shL": D(fwd=46, side=-5), "elL": D(fwd=2), "wrL": D(fwd=0),
                    "shR": D(fwd=-38, side=26), "elR": D(fwd=30), "legL": D(fwd=30), "legR": D(fwd=-20)}),
    (0.55, "ease", {"move": (2, 1), "chest": D(twist=8, fwd=6), "head": D(twist=-4),
                    "shL": D(fwd=25), "elL": D(fwd=25), "wrL": D(fwd=55),
                    "shR": D(fwd=-5, side=8), "elR": D(fwd=20), "legL": D(fwd=12), "legR": D(fwd=-6)}),
    (0.86, "ease", REST),
]


def lerp_pose(a, b, k):
    out = {}
    for j in set(a) | set(b):
        if j == "move":
            pa, pb = a.get(j, (0, 0)), b.get(j, (0, 0))
            out[j] = tuple(x + (y - x) * k for x, y in zip(pa, pb))
            continue
        da, db = a.get(j, {}), b.get(j, {})
        out[j] = {f: da.get(f, 0) + (db.get(f, 0) - da.get(f, 0)) * k for f in set(da) | set(db)}
    return out


def pose_at(t):
    for (t0, how, p0), (t1, _, p1) in zip(KEYS, KEYS[1:]):
        if t0 <= t < t1:
            if how == "snap": return p0
            k = (t - t0) / (t1 - t0)
            k = k * k * (3 - 2 * k)
            return lerp_pose(p0, p1, k)
    return KEYS[-1][2]


def apply(objs, sword, pose):
    W = fk(pose)
    for n, (_, _, j) in PARTS.items():
        objs[n].matrix_world = W[j]
    sword.matrix_world = W["wrL"]


def main():
    os.makedirs(OUT, exist_ok=True)
    scene()
    objs = {n: box(n, r, d) for n, (r, d, _) in PARTS.items()}
    build_textures(objs)
    render(os.path.join(OUT, "rest.png"))                # phải trùng khung tĩnh
    sword = sword_obj()
    fps, t0, t1 = 12, -0.55, 0.86
    n = int(round((t1 - t0) * fps)) + 1
    for i in range(n):
        t = t0 + i / fps
        apply(objs, sword, pose_at(t + 1e-6))
        render(os.path.join(OUT, f"f_{i:02d}.png"))
        print(f"khung {i}: t={t:+.3f}")


main()
