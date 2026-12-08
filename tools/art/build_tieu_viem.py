"""
Dựng Tiêu Viêm bậc 0 trong Blender bằng script: mesh từng phần + xương + animation, rồi render qua blender_render.

Chạy:
  /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/art/build_tieu_viem.py -- <thư mục ra> [--views]
  --views: chỉ render 3 góc (trước, nghiêng, sau) ở độ phân giải cao để xem mô hình, không render đủ 8 hướng.

Quy ước: đơn vị mét, chân ở z = 0, nhân vật nhìn về -Y (hướng camera = nam). Mỗi phần cứng gắn vào một xương
(parent_type BONE), nên animation chỉ cần xoay xương. Ở 96 px mỗi pixel ~2 cm, nên chi tiết nhỏ hơn ~3 cm không cần dựng.
"""
import math, os, sys

import bpy, bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_render as R  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "art/build/tieu-viem-0"
VIEWS = "--views" in argv
PX = int(argv[argv.index("--px") + 1]) if "--px" in argv else 96


# ---------- màu: hex sRGB → linear cho Base Color ----------
def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)


MATS = {}


NOISE = {  # vật liệu có vân: (màu thứ hai, tỉ lệ vân, độ kéo dài theo trục z)
    "xich": ("#6e4c36", 28.0, 0.25),
}


def mat(name, hexc):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = lin(hexc)
    if name in NOISE:
        # vân chạm: noise theo toạ độ vật thể, ép về 2 màu (ColorRamp bậc thang) để sau khi ép pixel vẫn thành mảng rõ
        c2, scale, stretch = NOISE[name]
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0, 1.0, stretch)
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 3.0
        cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
        cr.color_ramp.elements[0].color = lin(hexc); cr.color_ramp.elements[1].position = 0.56; cr.color_ramp.elements[1].color = lin(c2)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = m
    return m


PAL = {
    "skin": "#e8a97e", "hair": "#7a4630", "robe": "#3a3a48", "robeD": "#26262f", "red": "#d62a3a", "redD": "#94182c",
    "steel": "#c8d2e6", "steelD": "#7d88a8", "belt": "#a2462e", "boot": "#2e3150", "eye": "#1c1426", "xich": "#5c3a28",
    "xichL": "#a8784e", "xichD": "#33231a", "scarf": "#262842", "lip": "#b06a5a", "white": "#ffffff",
}


# ---------- khối hình ----------
def finish(o, m, bevel=0.0, smooth=True, sub=0):
    o.data.materials.append(mat(m, PAL[m]))
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = 2
    if sub:
        s = o.modifiers.new("sub", "SUBSURF"); s.levels = sub; s.render_levels = sub
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def frustum(name, m, z0, z1, w0, d0, w1, d1, x=0.0, y=0.0, y1=None, x1=None, bevel=0.01, sub=0):
    """Khối hộp vát: mặt dưới w0×d0 ở z0, mặt trên w1×d1 ở z1 (rộng theo X, sâu theo Y)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    y1 = y if y1 is None else y1
    x1 = x if x1 is None else x1
    vs = [bm.verts.new((x + sx * w0 / 2, y + sy * d0 / 2, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    vs += [bm.verts.new((x1 + sx * w1 / 2, y1 + sy * d1 / 2, z1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([vs[i] for i in f])
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return finish(o, m, bevel=bevel, sub=sub)


def ellipsoid(name, m, c, r, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=c, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = r
    return finish(o, m)


def tube(name, m, a, b, r0, r1, verts=16):
    """Ống côn từ điểm a tới b, bán kính r0 → r1."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r0, radius2=r1, depth=d.length, location=(a + b) / 2)
    o = bpy.context.active_object; o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return finish(o, m)


def curve_tube(name, m, pts, radii):
    """Ống mềm theo đường cong qua các điểm (đuôi tóc, khăn)."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1.0; cu.bevel_resolution = 4
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for p, (x, y, z), r in zip(sp.points, pts, radii):
        p.co = (x, y, z, 1); p.radius = r
    sp.use_endpoint_u = True; sp.order_u = 3
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat(m, PAL[m]))
    return o


# ---------- xương ----------
BONES = [
    # tên, đầu, đuôi, cha
    ("hips", (0, 0, 0.92), (0, 0, 1.04), None),
    ("spine", (0, 0, 1.04), (0, 0, 1.22), "hips"),
    ("chest", (0, 0, 1.22), (0, 0, 1.44), "spine"),
    ("neck", (0, 0, 1.44), (0, 0, 1.52), "chest"),
    ("head", (0, 0, 1.52), (0, 0, 1.78), "neck"),
]
for s, x in (("L", 1), ("R", -1)):
    BONES += [
        (f"upper.{s}", (0.18 * x, 0, 1.40), (0.22 * x, 0.01, 1.13), "chest"),
        (f"fore.{s}", (0.22 * x, 0.01, 1.13), (0.24 * x, -0.02, 0.90), f"upper.{s}"),
        (f"hand.{s}", (0.24 * x, -0.02, 0.90), (0.245 * x, -0.03, 0.82), f"fore.{s}"),
        (f"thigh.{s}", (0.095 * x, 0, 0.92), (0.1 * x, 0, 0.5), "hips"),
        (f"shin.{s}", (0.1 * x, 0, 0.5), (0.1 * x, 0.01, 0.09), f"thigh.{s}"),
        (f"foot.{s}", (0.1 * x, 0.01, 0.09), (0.1 * x, -0.12, 0.03), f"shin.{s}"),
    ]


def build_armature():
    ad = bpy.data.armatures.new("rig")
    arm = bpy.data.objects.new("rig", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for name, h, t, p in BONES:
        b = ad.edit_bones.new(name); b.head, b.tail = h, t; b.roll = 0
        if p:
            b.parent = eb[p]; b.use_connect = False
        eb[name] = b
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm


def attach(arm, o, bone):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


# ---------- dựng nhân vật ----------
def build_body(arm):
    A = lambda o, b: PENDING.append((o, b))
    # đầu: da, mắt, lông mày; tóc là khối lớn hơn đặt lùi ra sau để lộ mặt
    A(ellipsoid("head", "skin", (0, 0, 1.63), (0.092, 0.098, 0.115)), "head")
    A(ellipsoid("jaw", "skin", (0, -0.018, 1.585), (0.07, 0.07, 0.07)), "head")
    for s in (1, -1):
        A(ellipsoid(f"eye{s}", "eye", (0.036 * s, -0.087, 1.632), (0.024, 0.01, 0.03)), "head")
        A(ellipsoid(f"eyeHi{s}", "white", (0.031 * s, -0.096, 1.645), (0.007, 0.004, 0.008)), "head")
        A(frustum(f"brow{s}", "hair", 1.668, 1.68, 0.046, 0.014, 0.05, 0.014, x=0.038 * s, x1=0.04 * s, y=-0.094, bevel=0.002), "head")
        A(ellipsoid(f"ear{s}", "skin", (0.092 * s, 0.005, 1.625), (0.014, 0.02, 0.028)), "head")
    A(ellipsoid("hair", "hair", (0, 0.022, 1.665), (0.104, 0.104, 0.118)), "head")
    for k, (x, z, sx) in enumerate(((-0.05, 1.70, 0.035), (0.0, 1.71, 0.04), (0.05, 1.70, 0.035), (-0.08, 1.66, 0.022), (0.08, 1.66, 0.022))):
        A(ellipsoid(f"bang{k}", "hair", (x, -0.06, z + 0.02), (sx, 0.028, 0.04), rot=(0.5, 0, -x * 4)), "head")
    for s in (1, -1):  # tóc mai dài xuống má
        A(ellipsoid(f"side{s}", "hair", (0.083 * s, -0.04, 1.6), (0.026, 0.04, 0.085)), "head")
    A(ellipsoid("bun", "hair", (0.0, 0.06, 1.79), (0.045, 0.045, 0.04)), "head")
    A(ellipsoid("tie", "red", (0.0, 0.06, 1.825), (0.03, 0.03, 0.018)), "head")
    A(curve_tube("tail", "hair", [(0.0, 0.06, 1.82), (0.03, 0.09, 1.88), (0.09, 0.14, 1.84), (0.13, 0.16, 1.74), (0.14, 0.15, 1.62), (0.12, 0.13, 1.54)], [0.022, 0.028, 0.028, 0.024, 0.017, 0.006]), "head")
    # cổ + khăn quấn cổ
    A(tube("neck", "skin", (0, 0, 1.44), (0, 0, 1.53), 0.045, 0.042), "neck")
    A(ellipsoid("scarf", "scarf", (0, 0.0, 1.47), (0.11, 0.1, 0.06)), "chest")
    A(ellipsoid("scarf2", "scarf", (0, -0.03, 1.42), (0.14, 0.11, 0.06)), "chest")
    A(curve_tube("scarfTail", "scarf", [(0.05, -0.08, 1.44), (0.07, -0.1, 1.36), (0.06, -0.11, 1.28)], [0.03, 0.025, 0.012]), "chest")
    # thân: áo đen, vạt đỏ trước ngực, dây chéo
    A(frustum("chest", "robe", 1.18, 1.45, 0.3, 0.19, 0.36, 0.2, sub=1, bevel=0.0), "chest")
    A(frustum("vest", "red", 1.14, 1.40, 0.2, 0.02, 0.18, 0.02, y=-0.098, y1=-0.104, bevel=0.004), "chest")
    A(frustum("strap", "robeD", 1.16, 1.43, 0.045, 0.02, 0.045, 0.02, x=-0.07, x1=0.09, y=-0.112, y1=-0.115, bevel=0.003), "chest")
    A(ellipsoid("chestClasp", "steel", (0.01, -0.12, 1.30), (0.028, 0.012, 0.028)), "chest")
    A(frustum("strap2", "robeD", 1.32, 1.44, 0.035, 0.02, 0.035, 0.02, x=0.09, x1=0.12, y=-0.11, y1=-0.105, bevel=0.003), "chest")
    A(frustum("waist", "robe", 1.0, 1.2, 0.27, 0.18, 0.29, 0.18, sub=1, bevel=0.0), "spine")
    A(ellipsoid("belt", "belt", (0, 0, 1.03), (0.155, 0.105, 0.04)), "hips")
    A(frustum("buckle", "steel", 1.01, 1.06, 0.05, 0.02, 0.05, 0.02, y=-0.105, bevel=0.004), "hips")
    A(frustum("pelvis", "robeD", 0.86, 1.02, 0.28, 0.17, 0.27, 0.17, sub=1, bevel=0.0), "hips")
    # vạt áo: tấm đỏ dài phía trước (theo hông), hai vạt đen hai bên theo đùi, vạt sau
    A(frustum("flapF", "red", 0.36, 1.0, 0.2, 0.025, 0.16, 0.025, y=-0.13, y1=-0.1, bevel=0.006), "hips")
    A(frustum("flapFtrim", "redD", 0.35, 0.39, 0.205, 0.028, 0.2, 0.028, y=-0.131, y1=-0.129, bevel=0.003), "hips")
    for s, b in ((1, "thigh.L"), (-1, "thigh.R")):
        A(frustum(f"flapS{s}", "robe", 0.32, 0.98, 0.07, 0.2, 0.05, 0.17, x=0.15 * s, x1=0.13 * s, bevel=0.006), b)
        A(frustum(f"flapStrim{s}", "steelD", 0.31, 0.34, 0.075, 0.205, 0.073, 0.2, x=0.15 * s, x1=0.15 * s, bevel=0.003), b)
    A(frustum("flapB", "robe", 0.34, 1.0, 0.26, 0.03, 0.22, 0.03, y=0.12, y1=0.09, bevel=0.006), "hips")
    # tay: ống tay áo đen, hộ cổ tay đen viền bạc, bàn tay; giáp vai bạc 2 lớp
    for s, x in (("L", 1), ("R", -1)):
        A(tube(f"upper{s}", "red", (0.18 * x, 0, 1.41), (0.22 * x, 0.01, 1.13), 0.064, 0.054), f"upper.{s}")
        A(ellipsoid(f"elbow{s}", "robe", (0.22 * x, 0.01, 1.13), (0.048, 0.048, 0.048)), f"upper.{s}")
        A(tube(f"fore{s}", "robeD", (0.22 * x, 0.01, 1.13), (0.24 * x, -0.02, 0.91), 0.05, 0.042), f"fore.{s}")
        A(tube(f"cuff{s}", "steel", (0.236 * x, -0.014, 0.955), (0.24 * x, -0.02, 0.925), 0.047, 0.046), f"fore.{s}")
        A(ellipsoid(f"hand{s}", "skin", (0.245 * x, -0.03, 0.86), (0.035, 0.03, 0.05)), f"hand.{s}")
        A(ellipsoid(f"paul{s}", "steel", (0.2 * x, 0.0, 1.43), (0.1, 0.095, 0.06), rot=(0, 0.45 * x, 0)), "chest")
        A(ellipsoid(f"paul2{s}", "steelD", (0.225 * x, 0.0, 1.38), (0.085, 0.085, 0.045), rot=(0, 0.6 * x, 0)), "chest")
        # chân: quần tối, ủng đen có tấm bạc ở gối, bàn chân
        A(tube(f"thigh{s}", "robeD", (0.095 * x, 0, 0.92), (0.1 * x, 0, 0.5), 0.075, 0.06), f"thigh.{s}")
        A(tube(f"shin{s}", "boot", (0.1 * x, 0, 0.52), (0.1 * x, 0.01, 0.09), 0.072, 0.06), f"shin.{s}")
        A(frustum(f"greave{s}", "steelD", 0.14, 0.44, 0.075, 0.03, 0.085, 0.03, x=0.1 * x, y=-0.062, y1=-0.07, bevel=0.012), f"shin.{s}")
        A(frustum(f"greaveL{s}", "steel", 0.40, 0.44, 0.08, 0.034, 0.085, 0.034, x=0.1 * x, y=-0.07, bevel=0.006), f"shin.{s}")
        A(ellipsoid(f"knee{s}", "steel", (0.1 * x, -0.045, 0.49), (0.05, 0.03, 0.06)), f"shin.{s}")
        A(frustum(f"bootTop{s}", "steelD", 0.33, 0.37, 0.13, 0.13, 0.13, 0.13, x=0.1 * x, y=0.005, bevel=0.01), f"shin.{s}")
        A(frustum(f"foot{s}", "boot", 0.0, 0.09, 0.09, 0.22, 0.08, 0.13, x=0.1 * x, y=-0.05, y1=-0.01, bevel=0.02), f"foot.{s}")


PENDING = []  # (object, xương): gắn vào xương sau khi đã đổi tỉ lệ, để phần và xương dịch cùng nhau đúng một lần

# Tỉ lệ kiểu Sea of Stars (~3,5 đầu): chân ngắn lại, thân ngắn lại, đầu to ra. Ánh xạ chiều cao z (m) theo từng đoạn.
LEG_K, TORSO_K, HEAD_K = 0.5, 0.72, 1.75
BODY_W = 1.22  # thân chibi bè ngang hơn
HIP_Z, NECK_Z = 0.92, 1.53


def remap_z(z):
    if z <= HIP_Z:
        return z * LEG_K
    if z <= NECK_Z:
        return HIP_Z * LEG_K + (z - HIP_Z) * TORSO_K
    return HIP_Z * LEG_K + (NECK_Z - HIP_Z) * TORSO_K + (z - NECK_Z)


def proportions(arm):
    """Dồn chiều cao mọi đỉnh mesh, điểm curve và xương theo remap_z; phần gắn xương đầu phóng HEAD_K quanh gáy.
    Thước giữ nguyên kích thước (vũ khí to là một nét nhận diện), chỉ dời vị trí theo ngực."""
    neck = Vector((0, 0, remap_z(NECK_Z)))
    big = Matrix.Translation(neck) @ Matrix.Scale(HEAD_K, 4) @ Matrix.Translation(-neck)
    bpy.context.view_layer.update()
    for o, bone in PENDING:
        mw = o.matrix_world.copy()
        if o.name.startswith("xich"):
            o.location.z = remap_z(o.location.z)
            continue
        fix = lambda w: (big @ Vector((w.x, w.y, remap_z(w.z)))) if bone == "head" else Vector((w.x * BODY_W, w.y * BODY_W, remap_z(w.z)))
        inv = mw.inverted()
        if o.type == "MESH":
            for v in o.data.vertices:
                v.co = inv @ fix(mw @ v.co)
        elif o.type == "CURVE":
            for sp in o.data.splines:
                for pt in sp.points:
                    w = fix(mw @ Vector(pt.co[:3]))
                    pt.co = (*(inv @ w), 1)
                    pt.radius *= HEAD_K if bone == "head" else 1
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for b in arm.data.edit_bones:
        for end in ("head", "tail"):
            v = getattr(b, end)
            w = Vector((v.x, v.y, remap_z(v.z)))
            if b.name != "head":
                w = Vector((w.x * BODY_W, w.y * BODY_W, w.z))
            if b.name == "head":
                w = big @ w
            setattr(b, end, w)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o, bone in PENDING:
        attach(arm, o, bone)


def build_xich(arm):
    """Huyền Trọng Xích: thước to bản nâu đen, gân sáng hai mép, các khối hoa văn; đeo chéo sau lưng."""
    parts = []
    L, W, T = 1.15, 0.27, 0.08
    parts.append(frustum("xich", "xich", -L / 2, L / 2, W, T, W * 0.92, T, bevel=0.012))
    for s in (1, -1):
        parts.append(frustum(f"xichEdge{s}", "xichL", -L / 2 + 0.03, L / 2 - 0.03, 0.02, T + 0.012, 0.02, T + 0.012, x=s * (W / 2 - 0.012), x1=s * (W * 0.46 - 0.012), bevel=0.004))
    parts.append(frustum("xichRidge", "xichD", -L / 2 + 0.1, L / 2 - 0.1, 0.03, T + 0.016, 0.026, T + 0.016, bevel=0.006))
    for k, z in enumerate((-L / 2 + 0.12, -0.1, L / 2 - 0.32)):
        parts.append(frustum(f"xichBand{k}", "xichL", z, z + 0.05, W * 1.02, T + 0.02, W * 1.0, T + 0.02, bevel=0.01))
    parts.append(frustum("xichGrip", "xichD", L / 2, L / 2 + 0.22, 0.05, 0.05, 0.045, 0.045, bevel=0.01))
    parts.append(frustum("xichGuard", "steelD", L / 2 - 0.02, L / 2 + 0.02, W * 1.05, T + 0.03, W * 1.05, T + 0.03, bevel=0.008))
    # gom thành một object, xoay chéo, đặt sau lưng
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    x = bpy.context.active_object
    # cầm ở tay trái (bên phải màn hình), lưỡi chĩa xuống chéo ra ngoài như ảnh tham khảo
    fist = arm.data.bones["hand.L"].tail_local.copy()
    d = Vector((0.78, -0.25, -0.5)).normalized()      # hướng lưỡi thước
    x.rotation_mode = "QUATERNION"
    x.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(-d)
    x.location = fist + d * (L / 2 + 0.09)
    attach(arm, x, "hand.L")
    return x


# ---------- animation ----------
def key(arm, f, pose, root_z=0.0):
    for pb in arm.pose.bones:
        pb.rotation_euler = pose.get(pb.name, (0, 0, 0))
        pb.keyframe_insert("rotation_euler", frame=f)
    hips = arm.pose.bones["hips"]
    hips.location = (0, 0, root_z)
    hips.keyframe_insert("location", frame=f)


def make_actions(arm):
    """Góc theo trục X cục bộ của xương (xương chân/tay hướng xuống: âm = đưa ra trước)."""
    arm.animation_data_create()
    rest_arm = {"upper.L": (0, 0.0, 0.3), "upper.R": (0, 0.0, -0.1), "fore.L": (-0.35, 0, 0), "fore.R": (-0.2, 0, 0)}
    acts = {}
    # đứng thở: 48 khung ở 24 fps
    idle = bpy.data.actions.new("idle"); idle.use_fake_user = True; arm.animation_data.action = idle
    for f, b in ((1, 0.0), (25, 1.0), (49, 0.0)):
        p = dict(rest_arm)
        p["chest"] = (-0.03 * b, 0, 0); p["head"] = (0.03 * b, 0, 0)
        p["upper.L"] = (0, 0, 0.08 + 0.03 * b); p["upper.R"] = (0, 0, -0.08 - 0.03 * b)
        key(arm, f, p, root_z=-0.006 * b)
    idle.frame_range = (1, 49); acts["idle"] = idle
    # đi bộ: 1 chu kỳ 24 khung. Chân: đùi lắc ±0.5 rad, gối gập mạnh khi chân đưa về trước (nhấc lên) và nhẹ khi tiếp đất;
    # tay lắc ngược chân, khuỷu gập thêm khi tay ra trước; hông xoay + nghiêng theo chân trụ, ngực xoay ngược hông; thân nhún 2 lần mỗi chu kỳ.
    walk = bpy.data.actions.new("walk"); walk.use_fake_user = True; arm.animation_data.action = walk
    for f in range(1, 26, 2):
        ph = (f - 1) / 24 * 2 * math.pi
        s, c = math.sin(ph), math.cos(ph)
        p = dict(rest_arm)
        p["thigh.L"] = (-0.5 * s, 0, 0); p["thigh.R"] = (0.5 * s, 0, 0)
        p["shin.L"] = (0.15 + 0.75 * max(0, c) ** 1.5, 0, 0); p["shin.R"] = (0.15 + 0.75 * max(0, -c) ** 1.5, 0, 0)
        p["foot.L"] = (0.3 * s - 0.2 * max(0, c), 0, 0); p["foot.R"] = (-0.3 * s - 0.2 * max(0, -c), 0, 0)
        p["upper.L"] = (0.12 * s, 0, 0.3); p["upper.R"] = (-0.45 * s, 0, -0.1)
        p["fore.L"] = (-0.35, 0, 0); p["fore.R"] = (-0.3 - 0.35 * max(0, s), 0, 0)
        p["hips"] = (0, -0.14 * s, 0.05 * s); p["chest"] = (-0.1, 0.2 * s, -0.03 * s); p["head"] = (0.08, -0.08 * s, 0)
        key(arm, f, p, root_z=-0.035 * (1 - abs(math.sin(ph))) + 0.01)
    walk.frame_range = (1, 25); acts["walk"] = walk
    return acts


def views(out):
    """3 góc ở độ phân giải cao (camera phối cảnh nhẹ) để xem mô hình."""
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 600, 800
    arm = bpy.data.objects["rig"]
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    for name, rz in (("truoc", 0), ("nghieng", 90), ("sau", 180), ("cheo", 35)):
        arm.rotation_euler.z = math.radians(rz)
        sc.render.filepath = os.path.join(out, f"view-{name}.png")
        bpy.ops.render.render(write_still=True)
    arm.rotation_euler.z = 0


def main():
    R.reset()
    sc = bpy.context.scene
    sc.render.fps = 24
    arm = build_armature()
    build_body(arm)
    proportions(arm)
    build_xich(arm)
    acts = make_actions(arm)
    arm.rotation_mode = "XYZ"
    meshes = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE")]
    h = R.normalize([o for o in meshes if o.type == "MESH"], arm)
    cfg = {**R.DEFAULTS, "name": "tieu-viem-0", "out": OUT, "height_px": PX, "frame": [int(PX * 2.7), int(PX * 1.8)], "foot": [int(PX * 1.35), int(PX * 1.62)], "line_px": 0.8, "supersample": 8}
    R.toon_materials(cfg["toon_steps"])
    R.setup_render(cfg)
    R.setup_camera_light(cfg, h)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, "tieu-viem-0.blend")))
    if VIEWS:
        views(OUT)
    else:
        R.render_all(cfg, arm, arm, acts)


main()
