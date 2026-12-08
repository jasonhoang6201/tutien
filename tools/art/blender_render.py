"""
Render nhân vật 3D ra ảnh từng khung cho 8 hướng, để pixelize.py ép thành sprite pixel.

Chạy (không mở giao diện):
  /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/art/blender_render.py -- <config.json>
  /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/art/blender_render.py -- --test <thư mục ra>

config.json:
  {
    "name": "tieu-viem-0",
    "model": "art/tieu-viem/model.fbx",          # mô hình có xương (Mixamo: tải "With Skin")
    "anims": { "walk": "art/tieu-viem/walk.fbx",  # mỗi animation một file (Mixamo: "Without Skin", "In Place")
               "idle": "art/tieu-viem/idle.fbx" },
    "out": "art/build/tieu-viem-0",
    "height_px": 96, "frame": [192, 176], "foot": [96, 160],
    "elevation": 30, "fps": 12, "supersample": 4, "toon_steps": 3
  }

Đầu ra: <out>/raw/<anim>/<hướng>/<khung>.png (RGBA, độ phân giải × supersample) + <out>/raw/manifest.json.
Hướng 0..7: đông, đông nam, nam, tây nam, tây, tây bắc, bắc, đông bắc (cùng quy ước góc `face` của sim, y hướng xuống).
"""
import json, math, os, sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

DEFAULTS = {"height_px": 96, "frame": [192, 176], "foot": [96, 160], "elevation": 30, "fps": 12, "supersample": 4, "toon_steps": 3}


# ---------- dựng cảnh ----------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_model(path):
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=True)
    elif ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        raise SystemExit(f"không đọc được định dạng {ext}")
    return [o for o in bpy.data.objects if o not in before]


def import_action(path, armature):
    """Lấy action từ một file animation (cùng tên xương), gắn vào armature chính rồi xóa object thừa."""
    objs = import_model(path)
    act = None
    for o in objs:
        if o.type == "ARMATURE" and o.animation_data and o.animation_data.action:
            act = o.animation_data.action
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    if act is None:
        raise SystemExit(f"{path}: không có animation")
    act.use_fake_user = True
    return act


RIM_AMOUNT = 0.45
# (ngưỡng độ sáng khuếch tán, hệ số nhân màu gốc)
SHADE_BANDS = [(0.0, (0.40, 0.34, 0.62, 1)), (0.22, (0.78, 0.74, 0.92, 1)), (0.48, (1.0, 1.0, 1.0, 1)), (0.86, (1.28, 1.18, 1.0, 1))]
RIM_COLOR = (0.07, 0.08, 0.11, 1)  # cộng vào màu gốc: ngả lam lạnh


def toon_materials(steps):
    """Thay shader mỗi vật liệu: độ sáng khuếch tán → bậc thang `steps` tông → nhân màu gốc (texture hoặc màu) → emission."""
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not bsdf or not out:
            continue
        base_in = bsdf.inputs["Base Color"]
        base_link = base_in.links[0].from_socket if base_in.is_linked else None
        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        s2r = nt.nodes.new("ShaderNodeShaderToRGB")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        emit = nt.nodes.new("ShaderNodeEmission")
        ramp.color_ramp.interpolation = "CONSTANT"
        els = ramp.color_ramp.elements
        # bậc tông kiểu Sea of Stars: vùng tối ngả tím lạnh, vùng giữa giữ màu gốc, vệt sáng ngả vàng ấm
        bands = SHADE_BANDS[:steps] if steps <= len(SHADE_BANDS) else SHADE_BANDS
        els[0].position, els[0].color = 0.0, bands[0][1]
        els[1].position, els[1].color = bands[1][0], bands[1][1]
        for pos, col in bands[2:]:
            e = els.new(pos); e.color = col
        nt.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
        nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mix.inputs["A"])
        if base_link:
            nt.links.new(base_link, mix.inputs["B"])
        else:
            mix.inputs["B"].default_value = base_in.default_value
        # viền sáng ở mép hình (mặt nghiêng so với camera): tách bóng nhân vật khỏi nền tối, nhất là áo đen
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        rim = nt.nodes.new("ShaderNodeValToRGB"); rim.color_ramp.interpolation = "CONSTANT"
        rim.color_ramp.elements[0].color = (0, 0, 0, 1); rim.color_ramp.elements[1].position = 0.72; rim.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(lw.outputs["Facing"], rim.inputs["Fac"])
        amt = nt.nodes.new("ShaderNodeMath"); amt.operation = "MULTIPLY"; amt.inputs[1].default_value = RIM_AMOUNT
        nt.links.new(rim.outputs["Color"], amt.inputs[0])
        bright = nt.nodes.new("ShaderNodeMix"); bright.data_type = "RGBA"; bright.blend_type = "ADD"; bright.inputs["Factor"].default_value = 1.0
        if base_link:
            nt.links.new(base_link, bright.inputs["A"])
        else:
            bright.inputs["A"].default_value = base_in.default_value
        bright.inputs["B"].default_value = RIM_COLOR
        fin = nt.nodes.new("ShaderNodeMix"); fin.data_type = "RGBA"; fin.blend_type = "MIX"
        nt.links.new(amt.outputs["Value"], fin.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], fin.inputs["A"])
        nt.links.new(bright.outputs["Result"], fin.inputs["B"])
        nt.links.new(fin.outputs["Result"], emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])


def setup_render(cfg):
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue
    fw, fh = cfg["frame"]
    ss = cfg["supersample"]
    sc.render.resolution_x, sc.render.resolution_y = fw * ss, fh * ss
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    try:
        sc.eevee.taa_render_samples = 8
    except AttributeError:
        pass
    if cfg.get("lines", True):
        sc.render.use_freestyle = True
        sc.render.line_thickness_mode = "ABSOLUTE"
        sc.render.line_thickness = 1.0
        fs = bpy.context.view_layer.freestyle_settings
        ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("lines")
        ls.select_by_visibility = True
        # viền ngoài, chỗ một phần che phần khác, và ranh giới giữa 2 vật liệu (tay–áo, tóc–mặt); không lấy đường gấp của mesh
        for k in ("select_silhouette", "select_border", "select_external_contour", "select_contour", "select_material_boundary"):
            setattr(ls, k, True)
        ls.select_crease = False
        fs.crease_angle = math.radians(cfg.get("crease_deg", 120))
        if ls.linestyle is None:
            ls.linestyle = bpy.data.linestyles.new("ink")
        ls.linestyle.color = (0.05, 0.035, 0.07)
        ls.linestyle.thickness = ss * cfg.get("line_px", 1.0) * (sc.render.resolution_y / (cfg["frame"][1] * ss))
    world = bpy.data.worlds.new("w")
    world.color = (0, 0, 0)
    sc.world = world


def setup_camera_light(cfg, height_m):
    """Camera trực giao nhìn từ phía nam, chếch `elevation` độ; chân nhân vật rơi đúng pixel `foot` của khung."""
    sc = bpy.context.scene
    e = math.radians(cfg["elevation"])
    fw, fh = cfg["frame"]
    fx, fy = cfg["foot"]
    upp = height_m * math.cos(e) / cfg["height_px"]  # mét trên mỗi pixel
    cam_d = bpy.data.cameras.new("cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = max(fw, fh) * upp
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    d = Vector((0, -math.cos(e), math.sin(e)))  # hướng từ mục tiêu tới camera
    u = Vector((0, math.sin(e), math.cos(e)))   # hướng "lên" của khung hình
    r = Vector((1, 0, 0))
    # điểm thế giới nằm giữa khung = chân + dịch theo (tâm khung - pixel chân)
    T = u * ((fy - fh / 2) * upp) + r * ((fw / 2 - fx) * upp)
    cam.location = T + d * 20
    cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    # đèn chính trên-trái-trước, cố định theo camera nên mọi hướng nhân vật đều sáng cùng phía trên màn hình
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), math.radians(-35), math.radians(-20))
    sc.collection.objects.link(sun)


def normalize(objs, armature):
    """Đặt chân ở gốc toạ độ và trả về chiều cao (m) của mô hình ở tư thế nghỉ."""
    meshes = [o for o in objs if o.type == "MESH"]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    zmin, zmax = min(p.z for p in pts), max(p.z for p in pts)
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
    cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    root = armature or meshes[0]
    root.location -= Vector((cx, cy, zmin))
    return zmax - zmin


def render_all(cfg, armature, root, actions):
    sc = bpy.context.scene
    out = os.path.join(cfg["out"], "raw")
    manifest = {"name": cfg["name"], "frame": cfg["frame"], "foot": cfg["foot"], "supersample": cfg["supersample"], "fps": cfg["fps"], "anims": {}}
    base_rot = root.rotation_euler.z
    for name, act in actions.items():
        if armature is not None:
            armature.animation_data_create()
            armature.animation_data.action = act
            # Blender 4.4+: action có slot; gán slot đầu tiên nếu có
            slots = getattr(act, "slots", None)
            if slots and len(slots):
                armature.animation_data.action_slot = slots[0]
        f0, f1 = (int(act.frame_range[0]), int(act.frame_range[1])) if act else (1, 1)
        scene_fps = sc.render.fps / sc.render.fps_base
        step = max(1.0, scene_fps / cfg["fps"])
        frames = []
        t = float(f0)
        while t < f1 - 1e-3 or not frames:
            frames.append(t)
            t += step
        manifest["anims"][name] = {"frames": len(frames), "loop": True}
        for d in range(8):
            # hướng d (góc d*45°, y màn hình hướng xuống); mô hình gốc nhìn về camera (-Y) = hướng nam (d = 2)
            root.rotation_euler.z = base_rot + math.radians(90 - d * 45)
            for k, fr in enumerate(frames):
                sc.frame_set(int(fr), subframe=fr - int(fr))
                path = os.path.join(out, name, str(d), f"{k}.png")
                os.makedirs(os.path.dirname(path), exist_ok=True)
                sc.render.filepath = path
                bpy.ops.render.render(write_still=True)
        root.rotation_euler.z = base_rot
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("RENDER_DONE", out)


# ---------- nhân vật thử: hình người ghép khối + xương + 2 animation, để kiểm tra pipeline khi chưa có mô hình thật ----------
def build_test_character():
    import bmesh
    arm_d = bpy.data.armatures.new("rig")
    arm = bpy.data.objects.new("rig", arm_d)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    B = {}
    def bone(name, h, t, parent=None):
        b = arm_d.edit_bones.new(name); b.head, b.tail = h, t
        if parent: b.parent = B[parent]
        B[name] = b
    bone("hips", (0, 0, 0.95), (0, 0, 1.1))
    bone("chest", (0, 0, 1.1), (0, 0, 1.45), "hips")
    bone("head", (0, 0, 1.5), (0, 0, 1.75), "chest")
    for s, x in (("L", 0.2), ("R", -0.2)):
        bone("arm" + s, (x, 0, 1.42), (x * 1.1, 0, 0.95), "chest")
        bone("leg" + s, (x * 0.5, 0, 0.95), (x * 0.5, 0, 0.08), "hips")
    bpy.ops.object.mode_set(mode="OBJECT")

    def mat(name, rgb):
        m = bpy.data.materials.new(name); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgb + (1,)
        return m
    M = {"robe": mat("robe", (0.05, 0.045, 0.06)), "panel": mat("panel", (0.45, 0.04, 0.05)), "skin": mat("skin", (0.8, 0.55, 0.4)),
         "hair": mat("hair", (0.03, 0.025, 0.035)), "steel": mat("steel", (0.45, 0.47, 0.52)), "xich": mat("xich", (0.12, 0.08, 0.06))}
    def part(name, kind, loc, size, m, bone_name, rot=(0, 0, 0)):
        if kind == "ball": bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=loc)
        elif kind == "cyl": bpy.ops.mesh.primitive_cylinder_add(vertices=20, location=loc, rotation=rot)
        else: bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
        o = bpy.context.active_object; o.name = name; o.scale = size; o.data.materials.append(M[m])
        bpy.ops.object.shade_smooth() if kind != "cube" else None
        bpy.context.view_layer.update()
        mw = o.matrix_world.copy()
        o.parent = arm; o.parent_type = "BONE"; o.parent_bone = bone_name
        bpy.context.view_layer.update()
        o.matrix_world = mw
        return o
    part("torso", "cyl", (0, 0, 1.25), (0.2, 0.14, 0.22), "robe", "chest")
    part("panel", "cube", (0, -0.13, 1.2), (0.07, 0.03, 0.22), "panel", "chest")
    part("skirt", "cyl", (0, 0, 0.75), (0.22, 0.17, 0.3), "robe", "hips")
    part("skirtp", "cube", (0, -0.17, 0.72), (0.08, 0.03, 0.3), "panel", "hips")
    part("head", "ball", (0, 0, 1.62), (0.12, 0.12, 0.14), "skin", "head")
    part("hair", "ball", (0, 0.03, 1.67), (0.13, 0.12, 0.12), "hair", "head")
    part("bun", "ball", (0, 0.05, 1.82), (0.06, 0.06, 0.06), "hair", "head")
    for s, x in (("L", 0.2), ("R", -0.2)):
        part("sh" + s, "ball", (x, 0, 1.43), (0.09, 0.09, 0.07), "steel", "chest")
        part("arm" + s, "cyl", (x * 1.05, 0, 1.18), (0.05, 0.05, 0.24), "robe", "arm" + s)
        part("leg" + s, "cyl", (x * 0.5, 0, 0.5), (0.07, 0.07, 0.45), "robe", "leg" + s)
    part("xich", "cube", (0.05, 0.2, 1.1), (0.09, 0.025, 0.6), "xich", "chest", rot=(0, math.radians(35), 0))

    def make_action(name, keys):
        arm.animation_data_create()
        act = bpy.data.actions.new(name); act.use_fake_user = True
        arm.animation_data.action = act
        for f, pose in keys:
            for bn, ang in pose.items():
                pb = arm.pose.bones[bn]; pb.rotation_mode = "XYZ"; pb.rotation_euler = (ang, 0, 0)
                pb.keyframe_insert("rotation_euler", frame=f)
        return act
    walk = make_action("walk", [(1, {"legL": 0.5, "legR": -0.5, "armL": -0.4, "armR": 0.4}), (13, {"legL": -0.5, "legR": 0.5, "armL": 0.4, "armR": -0.4}), (25, {"legL": 0.5, "legR": -0.5, "armL": -0.4, "armR": 0.4})])
    walk.frame_range = (1, 25)
    idle = make_action("idle", [(1, {"chest": 0.0}), (25, {"chest": 0.06}), (49, {"chest": 0.0})])
    idle.frame_range = (1, 49)
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    return arm, objs, {"walk": walk, "idle": idle}


def main():
    if argv and argv[0] == "--test":
        out = argv[1] if len(argv) > 1 else "art/build/test"
        cfg = {**DEFAULTS, "name": "test", "out": out}
        reset()
        bpy.context.scene.render.fps = 24
        arm, objs, actions = build_test_character()
        root = arm
    else:
        with open(argv[0]) as f:
            cfg = {**DEFAULTS, **json.load(f)}
        reset()
        objs = import_model(cfg["model"])
        arm = next((o for o in objs if o.type == "ARMATURE"), None)
        root = arm or next(o for o in objs if o.type == "MESH")
        actions = {name: import_action(p, arm) for name, p in cfg.get("anims", {}).items()}
        if not actions:
            actions = {"idle": None}
    root.rotation_mode = "XYZ"
    h = normalize(objs, arm)
    toon_materials(cfg["toon_steps"])
    setup_render(cfg)
    setup_camera_light(cfg, h)
    render_all(cfg, arm, root, actions)


if __name__ == "__main__" and not globals().get("_AS_MODULE"):
    main()
