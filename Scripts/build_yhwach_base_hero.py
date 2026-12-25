#!/usr/bin/env python3
"""Hero-tier Roblox R6 builder for Yhwach — Base Form (Wandenreich Quincy Emperor, NOT Soul King).

Features:
- Clean white & obsidian Wandenreich imperial Quincy coat with crisp red & gold trim
- Regal upturned collar, layered shoulder mantle/cape (NO Soul King shadow eyes!)
- Iconic dark flowing hair, stern Yhwach mustache & beard, sharp normal red-brown eyes
- Ornate royal Quincy broadsword (Yhwach_Royal_Sword)
- Full R6 rig, 6 Motor6D bones, 11 Boss Blender Actions
"""

import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent
TEX_DIR = BASE_DIR / "Textures" / "Bosses" / "Yhwach_BaseForm"
OUT_DIR = BASE_DIR / "Bosses"
PREVIEW_DIR = BASE_DIR / "Previews"
WEAPONS_DIR = BASE_DIR / "Weapons"


def lerp_rgb(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def smooth_grad(draw, box, c_top, c_bot, steps=64):
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    for i in range(steps):
        t0, t1 = i / steps, (i + 1) / steps
        yy0 = y0 + int(h * t0)
        yy1 = min(y1, y0 + int(h * t1) + 1)
        draw.rectangle([x0, yy0, x1, yy1], fill=lerp_rgb(c_top, c_bot, (t0 + t1) * 0.5))


def generate_yhwach_base_textures():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    SIZE = 1024

    white = (242, 242, 246)
    white_lo = (198, 200, 210)
    black = (22, 22, 28)
    black_hi = (44, 44, 54)
    gold = (214, 174, 82)
    crimson = (182, 36, 44)
    skin = (232, 206, 190)
    hair = (18, 16, 22)
    steel = (210, 220, 232)

    alb = Image.new("RGB", (SIZE, SIZE), white)
    rgh = Image.new("L", (SIZE, SIZE), 150)
    met = Image.new("L", (SIZE, SIZE), 0)
    emi = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))
    da, dr, dm, de = ImageDraw.Draw(alb), ImageDraw.Draw(rgh), ImageDraw.Draw(met), ImageDraw.Draw(emi)

    # Q1: Primary Wandenreich crisp white imperial coat with gold hem
    smooth_grad(da, (0, 0, 512, 512), (252, 252, 255), white_lo)
    da.rectangle([0, 468, 512, 496], fill=gold)
    da.rectangle([0, 456, 512, 468], fill=crimson)
    dr.rectangle([0, 0, 512, 512], fill=146)
    dm.rectangle([0, 0, 512, 512], fill=5)

    # Q2: Secondary obsidian cloak / trousers with crimson lining
    smooth_grad(da, (512, 0, 1024, 512), black_hi, (12, 12, 16))
    da.rectangle([512, 466, 1024, 492], fill=crimson)
    dr.rectangle([512, 0, 1024, 512], fill=148)
    dm.rectangle([512, 0, 1024, 512], fill=10)

    # Q3: Clean skin
    smooth_grad(da, (0, 512, 512, 768), lerp_rgb(skin, (255, 246, 240), 0.12), lerp_rgb(skin, (150, 105, 88), 0.14))
    dr.rectangle([0, 512, 512, 768], fill=160)
    dm.rectangle([0, 512, 512, 768], fill=0)

    # Q4: Dark flowing hair
    smooth_grad(da, (0, 768, 512, 1024), (48, 44, 58), (12, 10, 16))
    da.rectangle([0, 845, 512, 875], fill=(64, 58, 76))
    dr.rectangle([0, 768, 512, 1024], fill=122)
    dm.rectangle([0, 768, 512, 1024], fill=0)

    # Q5: Royal gold trim / Quincy cross-guard
    smooth_grad(da, (512, 512, 1024, 768), (252, 224, 140), (132, 94, 34))
    dr.rectangle([512, 512, 1024, 768], fill=68)
    dm.rectangle([512, 512, 1024, 768], fill=215)

    # Q6a: Forged steel blade
    smooth_grad(da, (512, 768, 768, 1024), (242, 248, 255), (140, 150, 168))
    dr.rectangle([512, 768, 768, 1024], fill=55)
    dm.rectangle([512, 768, 768, 1024], fill=200)

    # Q6b: Subtle Quincy blue accent
    smooth_grad(da, (768, 768, 1024, 1024), (160, 225, 255), (55, 160, 240))
    dr.rectangle([768, 768, 1024, 1024], fill=50)
    de.rectangle([768, 768, 1024, 1024], fill=(45, 145, 225))

    alb.save(TEX_DIR / "Yhwach_BaseForm_albedo.png")
    rgh.save(TEX_DIR / "Yhwach_BaseForm_roughness.png")
    met.save(TEX_DIR / "Yhwach_BaseForm_metallic.png")
    emi.save(TEX_DIR / "Yhwach_BaseForm_emission.png")

    # Dedicated 512x512 Base Yhwach Face (NORMAL stern eyes, NO multi-pupil Almighty!)
    S = 1024
    face = Image.new("RGB", (S, S), skin)
    fd = ImageDraw.Draw(face)
    smooth_grad(fd, (0, 0, S, S), lerp_rgb(skin, (255, 246, 240), 0.12), lerp_rgb(skin, (150, 105, 88), 0.14))

    cx = S // 2
    eye_y = int(S * 0.45)
    eye_dx = int(S * 0.175)
    for side in (-1, 1):
        ex = cx + side * eye_dx
        pts = [(ex - 96, eye_y), (ex - 44, eye_y - 46), (ex + 44, eye_y - 46), (ex + 96, eye_y), (ex + 44, eye_y + 40), (ex - 44, eye_y + 40)]
        fd.polygon(pts, fill=(248, 248, 252), outline=(18, 16, 20))
        fd.ellipse([ex - 38, eye_y - 38, ex + 38, eye_y + 38], fill=(138, 38, 42))
        fd.ellipse([ex - 18, eye_y - 18, ex + 18, eye_y + 18], fill=(16, 12, 16))
        fd.ellipse([ex - 20, eye_y - 24, ex - 4, eye_y - 8], fill=(255, 255, 255))
        fd.line([(ex - 100, eye_y + 2), (ex - 44, eye_y - 46), (ex + 44, eye_y - 46), (ex + 100, eye_y + 2)], fill=(18, 16, 20), width=14)
        brow_y = eye_y - 74
        if side == -1:
            fd.line([(ex - 106, brow_y - 12), (ex + 92, brow_y + 20)], fill=hair, width=20)
        else:
            fd.line([(ex - 92, brow_y + 20), (ex + 106, brow_y - 12)], fill=hair, width=20)

    mouth_y = int(S * 0.65)
    fd.polygon([(cx, mouth_y - 44), (cx - 140, mouth_y + 10), (cx - 108, mouth_y + 40), (cx, mouth_y - 8), (cx + 108, mouth_y + 40), (cx + 140, mouth_y + 10)], fill=hair)
    fd.line([(cx - 52, mouth_y + 14), (cx + 52, mouth_y + 10)], fill=(28, 18, 22), width=10)
    fd.polygon([(cx - 120, mouth_y + 46), (cx + 120, mouth_y + 46), (cx + 90, S - 46), (cx, S - 14), (cx - 90, S - 46)], fill=hair)

    face.resize((512, 512), Image.Resampling.LANCZOS).save(TEX_DIR / "Yhwach_BaseForm_face.png")
    print("Generated Base Yhwach (Quincy Emperor) textures & face.")


def build_in_blender():
    import bpy
    import bmesh
    from mathutils import Vector, Euler

    sys.path.insert(0, str(SCRIPT_DIR))
    from character_specs import ALL_CHARACTERS
    from roblox_mesh_lib import ensure_uv_layer, add_r6_box, add_r6_cyl, add_hair_spike, _finish_obj, get_r6_metrics
    from r6_rig_builder import count_mesh_tris, create_root_part, build_r6_armature, build_blender_actions

    spec = next(s for s in ALL_CHARACTERS if s["id"] == "Yhwach_BaseForm")
    spec = dict(spec)
    spec["height_scale"] = 1.18

    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Yhwach_BaseForm")
    bpy.context.scene.collection.children.link(col)

    def load_img(name, cs="sRGB"):
        img = bpy.data.images.load(str(TEX_DIR / name), check_existing=True)
        img.colorspace_settings.name = cs
        try:
            img.pack()
        except Exception:
            pass
        return img

    img_alb = load_img("Yhwach_BaseForm_albedo.png", "sRGB")
    img_rgh = load_img("Yhwach_BaseForm_roughness.png", "Non-Color")
    img_met = load_img("Yhwach_BaseForm_metallic.png", "Non-Color")
    img_emi = load_img("Yhwach_BaseForm_emission.png", "sRGB")
    img_face = load_img("Yhwach_BaseForm_face.png", "sRGB")

    def make_mat(name, rough=0.56, metal=0.0, coat=0.0, em_strength=0.0, custom_img=None):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        ta = nt.nodes.new("ShaderNodeTexImage")
        ta.image = custom_img if custom_img is not None else img_alb
        nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
        if custom_img is None:
            tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = img_rgh
            nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
            tm = nt.nodes.new("ShaderNodeTexImage"); tm.image = img_met
            if metal > 0:
                bsdf.inputs["Metallic"].default_value = metal
            else:
                nt.links.new(tm.outputs["Color"], bsdf.inputs["Metallic"])
            if em_strength > 0:
                te = nt.nodes.new("ShaderNodeTexImage"); te.image = img_emi
                nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = em_strength
        else:
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = metal
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.35
        if coat > 0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
        return mat

    mats = [
        make_mat("Mat_Yhwach_BaseForm_Main", rough=0.58, metal=0.0),
        make_mat("Mat_Yhwach_BaseForm_AccentMetal", rough=0.30, metal=0.78, coat=0.18),
        make_mat("Mat_Yhwach_BaseForm_Energy", rough=0.28, metal=0.1, em_strength=0.9),
        make_mat("Mat_Yhwach_BaseForm_Face", rough=0.56, metal=0.0, custom_img=img_face),
    ]

    m = get_r6_metrics(spec)
    hs = m["hs"]
    tw, td, th = m["torso_w"], m["torso_d"], m["torso_h"]
    tz = (m["torso_bot_z"] + m["torso_top_z"]) * 0.5

    # HEAD
    bm = bmesh.new()
    cz, r, h = m["head_center_z"], m["head_r"], m["head_h"]
    add_r6_cyl(bm, (0, 0, cz), r, h, verts_n=32, bevel=r * 0.28, zone="skin", mat_index=0)
    uv_layer = ensure_uv_layer(bm)
    segs_u, segs_v = 12, 8
    arc_half = math.radians(50)
    r_face = r + 0.003 * hs
    z_bot, z_top = cz - h * 0.36, cz + h * 0.36
    fv = []
    for j in range(segs_v + 1):
        z = z_bot + (j / segs_v) * (z_top - z_bot)
        row = []
        for i in range(segs_u + 1):
            ang = -arc_half + (i / segs_u) * (2.0 * arc_half)
            row.append(bm.verts.new((math.sin(ang) * r_face, -math.cos(ang) * r_face, z)))
        fv.append(row)
    for j in range(segs_v):
        for i in range(segs_u):
            f = bm.faces.new((fv[j][i], fv[j][i + 1], fv[j + 1][i + 1], fv[j + 1][i]))
            f.material_index = 3; f.smooth = True
            f.loops[0][uv_layer].uv = (i / segs_u, j / segs_v)
            f.loops[1][uv_layer].uv = ((i + 1) / segs_u, j / segs_v)
            f.loops[2][uv_layer].uv = ((i + 1) / segs_u, (j + 1) / segs_v)
            f.loops[3][uv_layer].uv = (i / segs_u, (j + 1) / segs_v)

    add_r6_cyl(bm, (0, r * 0.10, cz + h * 0.28), r * 1.15, h * 0.52, verts_n=24, bevel=r * 0.18, zone="hair", mat_index=0)
    add_r6_box(bm, (0, r * 0.72, cz - h * 0.45), (r * 2.12, r * 0.65, h * 1.95), bevel=r * 0.22, zone="hair", mat_index=0)
    for i in range(5):
        t = (i / 4.0) * 2.0 - 1.0
        add_hair_spike(bm, (t * r * 0.72, -r * 0.72, cz + h * 0.44), (t * r * 0.88, -r * 1.08, cz + h * (0.20 if abs(t) < 0.5 else 0.05)), r_base=r * 0.29, segs=6, zone="hair")
    for side in (-1, 1):
        add_hair_spike(bm, (side * r * 0.96, -r * 0.25, cz + h * 0.24), (side * r * 1.16, -r * 0.60, cz - h * 0.55), r_base=r * 0.27, segs=6, zone="hair")
    head_obj = _finish_obj(bm, "Head_mesh", mats, col)

    # TORSO (Clean Wandenreich white coat + black/crimson cape, NO Soul King eyes!)
    bm = bmesh.new()
    add_r6_box(bm, (0, 0, tz), (tw, td, th), bevel=0.022 * hs, zone="primary", mat_index=0)
    add_r6_box(bm, (0, -td * 0.52, tz + th * 0.06), (tw * 0.18, 0.03 * hs, th * 0.88), bevel=0.008 * hs, zone="secondary", mat_index=0)
    add_r6_box(bm, (0, 0, m["torso_bot_z"] + th * 0.11), (tw * 1.08, td * 1.14, th * 0.14), bevel=0.014 * hs, zone="accent", mat_index=1)
    add_r6_box(bm, (0, -td * 0.58, m["torso_bot_z"] + th * 0.11), (tw * 0.24, 0.04 * hs, th * 0.18), bevel=0.010 * hs, zone="accent", mat_index=1)
    add_r6_box(bm, (0, td * 0.22, m["torso_top_z"] + 0.09 * hs), (tw * 0.86, td * 0.78, 0.20 * hs), bevel=0.020 * hs, zone="primary", mat_index=0)
    for side in (-1, 1):
        add_r6_box(bm, (side * tw * 0.60, 0, m["torso_top_z"] + 0.03 * hs), (0.30 * hs, td * 1.26, 0.14 * hs), bevel=0.024 * hs, zone="secondary", mat_index=0, rot=(0, side * 0.16, 0))
    # Classic dark imperial cape with crimson bottom trim
    add_r6_box(bm, (0, td * 0.62, tz - th * 0.24), (tw * 1.32, 0.08 * hs, th * 1.66), bevel=0.022 * hs, zone="secondary", mat_index=0, rot=(0.14, 0, 0))
    torso_obj = _finish_obj(bm, "Torso_mesh", mats, col)

    def mk_arm(side):
        bm = bmesh.new()
        aw, ad, ah = m["arm_w"], m["arm_d"], m["arm_h"]
        sx, az = side * m["shoulder_x"], m["torso_top_z"] - ah * 0.5
        add_r6_box(bm, (sx, 0, az + ah * 0.12), (aw, ad, ah * 0.76), bevel=0.020 * hs, zone="primary", mat_index=0)
        add_r6_box(bm, (sx, 0, az - ah * 0.36), (aw * 0.98, ad * 0.98, ah * 0.28), bevel=0.022 * hs, zone="skin", mat_index=0)
        add_r6_box(bm, (sx, 0, az - ah * 0.20), (aw * 1.08, ad * 1.08, ah * 0.11), bevel=0.014 * hs, zone="accent", mat_index=1)
        return _finish_obj(bm, "RightArm_mesh" if side == 1 else "LeftArm_mesh", mats, col)

    def mk_leg(side):
        bm = bmesh.new()
        lw, ld, lh = m["leg_w"], m["leg_d"], m["leg_h"]
        lx, lz = side * m["hip_x"], lh * 0.5
        add_r6_box(bm, (lx, 0, lz + lh * 0.10), (lw, ld, lh * 0.80), bevel=0.020 * hs, zone="secondary", mat_index=0)
        add_r6_box(bm, (lx, -0.015 * hs, lh * 0.11), (lw * 1.06, ld * 1.14, lh * 0.22), bevel=0.020 * hs, zone="secondary", mat_index=0)
        add_r6_box(bm, (lx, -0.015 * hs, lh * 0.22), (lw * 1.08, ld * 1.16, lh * 0.045), bevel=0.010 * hs, zone="accent", mat_index=1)
        return _finish_obj(bm, "RightLeg_mesh" if side == 1 else "LeftLeg_mesh", mats, col)

    rarm_obj, larm_obj = mk_arm(1), mk_arm(-1)
    rleg_obj, lleg_obj = mk_leg(1), mk_leg(-1)
    root_obj = create_root_part(spec, m, col)

    # Yhwach Royal Quincy Sword
    bm = bmesh.new()
    add_r6_cyl(bm, (0, 0, -0.14 * hs), 0.028 * hs, 0.38 * hs, verts_n=12, zone="secondary", mat_index=0)
    add_r6_box(bm, (0, 0, 0.08 * hs), (0.32 * hs, 0.075 * hs, 0.06 * hs), bevel=0.012 * hs, zone="accent", mat_index=1)
    add_r6_box(bm, (0, 0, 0.72 * hs), (0.12 * hs, 0.036 * hs, 1.24 * hs), bevel=0.010 * hs, zone="weapon", mat_index=1)
    add_hair_spike(bm, (0, 0, 1.34 * hs), (0, 0, 1.62 * hs), r_base=0.064 * hs, segs=4, zone="weapon", mat_index=1)
    weapon_obj = _finish_obj(bm, "Yhwach_Royal_Sword", mats, col)
    weapon_obj.location = Vector((m["shoulder_x"] + 0.04 * hs, -0.05 * hs, m["torso_bot_z"] + 0.05 * hs))
    weapon_obj.rotation_euler = Euler((math.radians(-62), math.radians(26), math.radians(-24)))

    body_objs = [head_obj, torso_obj, rarm_obj, larm_obj, rleg_obj, lleg_obj]
    total_tris = sum(count_mesh_tris(o) for o in body_objs)
    weapon_tris = count_mesh_tris(weapon_obj)
    body_dict = {"Head_mesh": head_obj, "Torso_mesh": torso_obj, "RightArm_mesh": rarm_obj, "LeftArm_mesh": larm_obj, "RightLeg_mesh": rleg_obj, "LeftLeg_mesh": lleg_obj, "RootPart": root_obj}
    arm_obj = build_r6_armature(spec, m, body_dict, weapon_obj, col)
    actions = build_blender_actions(arm_obj, spec)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "Yhwach_BaseForm.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(filepath=str(OUT_DIR / "Yhwach_BaseForm.fbx"), use_selection=True, apply_unit_scale=True, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT_DIR / "Yhwach_BaseForm.glb"), use_selection=True, export_format="GLB", export_animations=True)

    # Standalone weapon
    bpy.ops.object.select_all(action="DESELECT")
    op, ol, orot, om = weapon_obj.parent, weapon_obj.location.copy(), weapon_obj.rotation_euler.copy(), weapon_obj.matrix_world.copy()
    weapon_obj.parent = None; weapon_obj.location = Vector((0, 0, 0)); weapon_obj.rotation_euler = (0, 0, 0); weapon_obj.select_set(True)
    bpy.context.view_layer.objects.active = weapon_obj
    bpy.ops.export_scene.fbx(filepath=str(WEAPONS_DIR / f"{weapon_obj.name}.fbx"), use_selection=True, apply_unit_scale=True, path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=str(WEAPONS_DIR / f"{weapon_obj.name}.glb"), use_selection=True, export_format="GLB")
    weapon_obj.parent = op; weapon_obj.location, weapon_obj.rotation_euler, weapon_obj.matrix_world = ol, orot, om

    # Render clean studio preview
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"; scene.cycles.samples = 24; scene.cycles.use_denoising = False
    scene.render.resolution_x = 768; scene.render.resolution_y = 768
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEW_DIR / "Yhwach_BaseForm.png")
    scene.view_settings.view_transform = "Filmic"; scene.view_settings.look = "Medium Contrast"

    world = bpy.data.worlds.new("YWWorld"); scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value = (0.085, 0.095, 0.145, 1.0); bg.inputs[1].default_value = 0.85

    mid_z = m["total_height"] * 0.54
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.0 * hs, depth=0.05, location=(0, 0, -0.025))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("YWFloor"); fmat.use_nodes = True
    fmat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.16, 0.18, 0.25, 1.0)
    floor.data.materials.append(fmat)

    def add_l(name, loc, e, s, c):
        ld = bpy.data.lights.new(name=name, type="AREA"); ld.energy, ld.size, ld.color = e, s, c
        lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo); lo.location = Vector(loc)
        lo.rotation_euler = (Vector((0, 0, mid_z)) - lo.location).to_track_quat("-Z", "Y").to_euler()

    add_l("Key", (2.3 * hs, -3.5 * hs, 2.7 * hs), 220 * hs * hs, 2.6, (1.0, 0.97, 0.93))
    add_l("Fill", (-2.7 * hs, -2.5 * hs, 1.8 * hs), 110 * hs * hs, 3.0, (0.82, 0.90, 1.0))
    add_l("Rim", (0.0, 3.1 * hs, 2.5 * hs), 185 * hs * hs, 2.2, (0.95, 0.82, 0.82))

    cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 45
    cam_o = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam_o)
    cam_o.location = Vector((1.0 * hs, -3.95 * hs, m["total_height"] * 0.56))
    cam_o.rotation_euler = (Vector((0, 0, mid_z)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o
    bpy.ops.render.render(write_still=True)

    print(f"BUILT Yhwach_BaseForm | body_tris={total_tris} | weapon_tris={weapon_tris} | actions={len(actions)}")


if __name__ == "__main__":
    if "--blender" in sys.argv:
        build_in_blender()
    else:
        generate_yhwach_base_textures()
