#!/usr/bin/env python3
"""Build BOTH Bleach Soul King (Reio / Adnyeus) Hero Roblox R6 assets:
1. Reio_PrimeForm  — Prime/Free divine Soul King (white-gold robes, 4-pupil Almighty eyes,
                     floating celestial halo rings, long flowing hair, radiant divine blade)
2. Reio_SealedForm — Sealed Soul King inside a faceted glowing amber-gold Crystal Cocoon
                     with orbiting golden seal rings.

Both export .blend, .fbx, .glb, standalone weapon (for Prime), and 768x768 studio previews.
"""

import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent
OUT_DIR = BASE_DIR / "Bosses"
TEX_ROOT = BASE_DIR / "Textures" / "Bosses"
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


def draw_reio_almighty_eye(d, cx, cy, rx, ry):
    """Draw the original Soul King (Reio) Almighty eye with 4 distinct glowing pupils."""
    outline = (16, 18, 28)
    sclera = (22, 26, 44)
    pts = [
        (cx - rx, cy),
        (cx - int(rx * 0.48), cy - ry),
        (cx + int(rx * 0.48), cy - ry),
        (cx + rx, cy),
        (cx + int(rx * 0.48), cy + int(ry * 0.88)),
        (cx - int(rx * 0.48), cy + int(ry * 0.88)),
    ]
    d.polygon(pts, fill=sclera, outline=outline)
    ir = int(ry * 0.88)
    # Radiant gold-cyan divine iris
    d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=(238, 198, 92))
    d.ellipse([cx - int(ir * 0.78), cy - int(ir * 0.78), cx + int(ir * 0.78), cy + int(ir * 0.78)], fill=(120, 224, 255))
    # 4 iconic original Almighty pupils (diamond arrangement)
    pr = max(4, int(ir * 0.21))
    dist = int(ir * 0.36)
    for ox, oy in ((0, -dist), (0, dist), (-dist, 0), (dist, 0)):
        d.ellipse([cx + ox - pr, cy + oy - pr, cx + ox + pr, cy + oy + pr], fill=(12, 14, 22))
    # Crisp divine highlight
    hr = max(3, int(ir * 0.14))
    d.ellipse([cx - int(ir * 0.42) - hr, cy - int(ir * 0.44) - hr, cx - int(ir * 0.42) + hr, cy - int(ir * 0.44) + hr], fill=(255, 255, 255))
    d.line([(cx - rx - 4, cy + 2), (cx - int(rx * 0.48), cy - ry), (cx + int(rx * 0.48), cy - ry), (cx + rx + 4, cy + 2)], fill=outline, width=max(3, rx // 8))


def generate_reio_textures():
    for cid in ("Reio_PrimeForm", "Reio_SealedForm"):
        tdir = TEX_ROOT / cid
        tdir.mkdir(parents=True, exist_ok=True)
        SIZE = 1024

        ivory = (242, 238, 230)
        ivory_lo = (196, 190, 182)
        gold = (224, 178, 76)
        gold_hi = (255, 234, 156)
        gold_lo = (138, 98, 32)
        skin = (240, 230, 220)
        hair = (26, 26, 40)
        cyan = (110, 225, 255)
        amber = (248, 196, 78)

        alb = Image.new("RGB", (SIZE, SIZE), ivory)
        rgh = Image.new("L", (SIZE, SIZE), 148)
        met = Image.new("L", (SIZE, SIZE), 0)
        emi = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))

        da, dr, dm, de = ImageDraw.Draw(alb), ImageDraw.Draw(rgh), ImageDraw.Draw(met), ImageDraw.Draw(emi)

        # Q1: Primary robes (ivory white + gold trim)
        smooth_grad(da, (0, 0, 512, 512), (252, 250, 246), ivory_lo)
        da.rectangle([0, 466, 512, 496], fill=gold)
        da.rectangle([0, 10, 512, 26], fill=gold)
        dr.rectangle([0, 0, 512, 512], fill=142)
        dm.rectangle([0, 0, 512, 512], fill=10)

        # Q2: Secondary celestial mantle / divine sash (deep twilight indigo + gold edge)
        smooth_grad(da, (512, 0, 1024, 512), (48, 46, 82), (18, 18, 36))
        da.rectangle([512, 466, 1024, 496], fill=gold)
        dr.rectangle([512, 0, 1024, 512], fill=148)
        dm.rectangle([512, 0, 1024, 512], fill=20)

        # Q3: Pale alabaster skin
        smooth_grad(da, (0, 512, 512, 768), (248, 240, 232), (218, 206, 196))
        dr.rectangle([0, 512, 512, 768], fill=158)
        dm.rectangle([0, 512, 512, 768], fill=0)

        # Q4: Flowing dark-indigo hair with divine sheen
        smooth_grad(da, (0, 768, 512, 1024), (62, 60, 92), (14, 14, 24))
        da.rectangle([0, 845, 512, 875], fill=(92, 92, 134))
        dr.rectangle([0, 768, 512, 1024], fill=120)
        dm.rectangle([0, 768, 512, 1024], fill=0)

        # Q5: Royal celestial gold
        smooth_grad(da, (512, 512, 1024, 768), gold_hi, gold_lo)
        dr.rectangle([512, 512, 1024, 768], fill=62)
        dm.rectangle([512, 512, 1024, 768], fill=220)

        # Q6a: Radiant cyan-white divine blade
        smooth_grad(da, (512, 768, 768, 1024), (230, 252, 255), cyan)
        dr.rectangle([512, 768, 768, 1024], fill=40)
        dm.rectangle([512, 768, 768, 1024], fill=40)
        de.rectangle([512, 768, 768, 1024], fill=(120, 230, 255))

        # Q6b: Glowing amber-gold halo / crystal energy
        smooth_grad(da, (768, 768, 1024, 1024), (255, 240, 175), amber)
        dr.rectangle([768, 768, 1024, 1024], fill=38)
        dm.rectangle([768, 768, 1024, 1024], fill=15)
        de.rectangle([768, 768, 1024, 1024], fill=(255, 198, 78))

        alb.save(tdir / f"{cid}_albedo.png")
        rgh.save(tdir / f"{cid}_roughness.png")
        met.save(tdir / f"{cid}_metallic.png")
        emi.save(tdir / f"{cid}_emission.png")

        # Dedicated 512x512 Reio Face (NO beard/mustache! Calm serene divine 4-pupil Almighty eyes)
        S = 1024
        face = Image.new("RGB", (S, S), skin)
        fd = ImageDraw.Draw(face)
        smooth_grad(fd, (0, 0, S, S), (248, 240, 232), (218, 206, 196))
        cx = S // 2
        eye_y = int(S * 0.48)
        eye_dx = int(S * 0.175)
        for side in (-1, 1):
            ex = cx + side * eye_dx
            draw_reio_almighty_eye(fd, ex, eye_y, 104, 62)
            brow_y = eye_y - 84
            fd.line([(ex - 96, brow_y + (0 if side == -1 else 8)), (ex + 96, brow_y + (8 if side == -1 else 0))], fill=hair, width=16)

        # Calm serene royal mouth
        mouth_y = int(S * 0.68)
        fd.line([(cx - 46, mouth_y), (cx + 46, mouth_y)], fill=(96, 76, 74), width=10)
        face.resize((512, 512), Image.Resampling.LANCZOS).save(tdir / f"{cid}_face.png")

    print("Generated textures and 4-pupil Almighty faces for Reio_PrimeForm & Reio_SealedForm.")


def _load_mats(bpy, tdir, cid, crystal=False):
    def load_img(name, cs="sRGB"):
        img = bpy.data.images.load(str(tdir / name), check_existing=True)
        img.colorspace_settings.name = cs
        try:
            img.pack()
        except Exception:
            pass
        return img

    img_alb = load_img(f"{cid}_albedo.png", "sRGB")
    img_rgh = load_img(f"{cid}_roughness.png", "Non-Color")
    img_met = load_img(f"{cid}_metallic.png", "Non-Color")
    img_emi = load_img(f"{cid}_emission.png", "sRGB")
    img_face = load_img(f"{cid}_face.png", "sRGB")

    def make_mat(name, rough=0.55, metal=0.0, coat=0.0, em_strength=0.0, custom_img=None, alpha=1.0):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        if custom_img is not None:
            ta = nt.nodes.new("ShaderNodeTexImage")
            ta.image = custom_img
            nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = metal
        elif alpha < 1.0:
            bsdf.inputs["Base Color"].default_value = (1.0, 0.80, 0.30, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.08
            bsdf.inputs["Metallic"].default_value = 0.05
            bsdf.inputs["Alpha"].default_value = alpha
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.20, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.65
            mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else "OPAQUE"
        else:
            ta = nt.nodes.new("ShaderNodeTexImage")
            ta.image = img_alb
            nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
            tr = nt.nodes.new("ShaderNodeTexImage")
            tr.image = img_rgh
            nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
            tm = nt.nodes.new("ShaderNodeTexImage")
            tm.image = img_met
            if metal > 0:
                bsdf.inputs["Metallic"].default_value = metal
            else:
                nt.links.new(tm.outputs["Color"], bsdf.inputs["Metallic"])
            if em_strength > 0:
                te = nt.nodes.new("ShaderNodeTexImage")
                te.image = img_emi
                nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = em_strength

        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.38
        if coat > 0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
        return mat

    mats = [
        make_mat(f"Mat_{cid}_Main", rough=0.56, metal=0.0),
        make_mat(f"Mat_{cid}_AccentMetal", rough=0.28, metal=0.82, coat=0.22),
        make_mat(f"Mat_{cid}_Energy", rough=0.22, metal=0.1, coat=0.25, em_strength=2.2),
        make_mat(f"Mat_{cid}_Face", rough=0.56, metal=0.0, custom_img=img_face),
    ]
    if crystal:
        mats.append(make_mat(f"Mat_{cid}_Crystal", alpha=0.28))
    return mats


def _build_reio_head(bm, bpy, bmesh, ensure_uv_layer, add_r6_cyl, add_r6_box, add_hair_spike, m):
    hs = m["hs"]
    cz, r, h = m["head_center_z"], m["head_r"], m["head_h"]
    add_r6_cyl(bm, (0, 0, cz), r, h, verts_n=32, bevel=r * 0.28, zone="skin", mat_index=0)

    # Curved 2D 4-pupil Almighty face decal
    uv_layer = ensure_uv_layer(bm)
    segs_u, segs_v = 12, 8
    arc_half = math.radians(50)
    r_face = r + 0.003 * hs
    z_bot, z_top = cz - h * 0.36, cz + h * 0.36
    fv_grid = []
    for j in range(segs_v + 1):
        z = z_bot + (j / segs_v) * (z_top - z_bot)
        row = []
        for i in range(segs_u + 1):
            ang = -arc_half + (i / segs_u) * (2.0 * arc_half)
            row.append(bm.verts.new((math.sin(ang) * r_face, -math.cos(ang) * r_face, z)))
        fv_grid.append(row)
    for j in range(segs_v):
        for i in range(segs_u):
            f = bm.faces.new((fv_grid[j][i], fv_grid[j][i + 1], fv_grid[j + 1][i + 1], fv_grid[j + 1][i]))
            f.material_index = 3
            f.smooth = True
            f.loops[0][uv_layer].uv = (i / segs_u, j / segs_v)
            f.loops[1][uv_layer].uv = ((i + 1) / segs_u, j / segs_v)
            f.loops[2][uv_layer].uv = ((i + 1) / segs_u, (j + 1) / segs_v)
            f.loops[3][uv_layer].uv = (i / segs_u, (j + 1) / segs_v)

    # Iconic long flowing divine dark-indigo hair
    add_r6_cyl(bm, (0, r * 0.08, cz + h * 0.28), r * 1.15, h * 0.52, verts_n=24, bevel=r * 0.18, zone="hair", mat_index=0)
    add_r6_box(bm, (0, r * 0.72, cz - h * 0.55), (r * 2.10, r * 0.62, h * 2.25), bevel=r * 0.22, zone="hair", mat_index=0)
    for i in range(5):
        t = (i / 4.0) * 2.0 - 1.0
        add_hair_spike(bm, (t * r * 0.72, -r * 0.74, cz + h * 0.44), (t * r * 0.84, -r * 1.08, cz + h * (0.20 if abs(t) < 0.5 else 0.05)), r_base=r * 0.28, segs=6, zone="hair")
    for side in (-1, 1):
        add_hair_spike(bm, (side * r * 0.96, -r * 0.25, cz + h * 0.24), (side * r * 1.16, -r * 0.58, cz - h * 0.68), r_base=r * 0.28, segs=6, zone="hair")


def _render_preview(bpy, Vector, m, out_png, bg_col, rim_col, res=768, samples=28):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out_png)
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"

    world = bpy.data.worlds.new("ReioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (*bg_col, 1.0)
        bg.inputs[1].default_value = 0.85

    hs = m["hs"]
    mid_z = m["total_height"] * 0.54
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.05 * hs, depth=0.05, location=(0, 0, -0.025))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("ReioFloorMat")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.14, 0.14, 0.22, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.45
    floor.data.materials.append(fmat)

    def add_light(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()

    add_light("Key", (2.4 * hs, -3.5 * hs, 2.7 * hs), (0, 0, mid_z), 260 * hs * hs, 2.6, (1.0, 0.97, 0.92))
    add_light("Fill", (-2.8 * hs, -2.4 * hs, 1.8 * hs), (0, 0, mid_z), 130 * hs * hs, 3.0, (0.80, 0.90, 1.0))
    add_light("Rim", (0.0, 3.2 * hs, 2.5 * hs), (0, 0, mid_z), 240 * hs * hs, 2.2, rim_col)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 42
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = Vector((1.05 * hs, -4.35 * hs, m["total_height"] * 0.56))
    cam_o.rotation_euler = (Vector((0, 0, mid_z)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o
    bpy.ops.render.render(write_still=True)


def build_both_in_blender():
    import bpy
    import bmesh
    from mathutils import Vector, Euler

    sys.path.insert(0, str(SCRIPT_DIR))
    from roblox_mesh_lib import (
        ensure_uv_layer, assign_zone_uv, add_r6_box, add_r6_cyl, add_hair_spike, _finish_obj, get_r6_metrics
    )
    from r6_rig_builder import count_mesh_tris, create_root_part, build_r6_armature, build_blender_actions

    results = []

    # ---- 1. PRIME REIO (Free Divine Soul King) ----
    cid = "Reio_PrimeForm"
    spec = {"id": cid, "name": "Reio — Soul King (Prime Form)", "category": "Bosses", "priority": 1, "height_scale": 1.32, "build": "broad_regal"}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new(cid)
    bpy.context.scene.collection.children.link(col)
    mats = _load_mats(bpy, TEX_ROOT / cid, cid, crystal=False)
    m = get_r6_metrics(spec)
    hs = m["hs"]
    tw, td, th = m["torso_w"], m["torso_d"], m["torso_h"]
    tz = (m["torso_bot_z"] + m["torso_top_z"]) * 0.5

    bm = bmesh.new()
    _build_reio_head(bm, bpy, bmesh, ensure_uv_layer, add_r6_cyl, add_r6_box, add_hair_spike, m)
    head_obj = _finish_obj(bm, "Head_mesh", mats, col)

    bm = bmesh.new()
    add_r6_box(bm, (0, 0, tz), (tw, td, th), bevel=0.022 * hs, zone="primary", mat_index=0)
    # Royal golden chest sash & waist belt
    add_r6_box(bm, (0, -td * 0.52, tz + th * 0.06), (tw * 0.18, 0.03 * hs, th * 0.88), bevel=0.008 * hs, zone="accent", mat_index=1)
    add_r6_box(bm, (0, 0, m["torso_bot_z"] + th * 0.11), (tw * 1.08, td * 1.14, th * 0.15), bevel=0.014 * hs, zone="accent", mat_index=1)
    # High golden collar + regal shoulder pauldrons
    add_r6_box(bm, (0, td * 0.22, m["torso_top_z"] + 0.10 * hs), (tw * 0.90, td * 0.80, 0.22 * hs), bevel=0.020 * hs, zone="primary", mat_index=0)
    add_r6_box(bm, (0, td * 0.22, m["torso_top_z"] + 0.20 * hs), (tw * 0.94, td * 0.84, 0.04 * hs), bevel=0.010 * hs, zone="accent", mat_index=1)
    for side in (-1, 1):
        add_r6_box(bm, (side * tw * 0.62, 0, m["torso_top_z"] + 0.04 * hs), (0.34 * hs, td * 1.32, 0.16 * hs), bevel=0.026 * hs, zone="accent", mat_index=1, rot=(0, side * 0.18, 0))
    # Flowing twilight indigo & gold divine cape
    add_r6_box(bm, (0, td * 0.62, tz - th * 0.24), (tw * 1.38, 0.08 * hs, th * 1.72), bevel=0.022 * hs, zone="secondary", mat_index=0, rot=(0.14, 0, 0))
    # Sacred floating celestial halo rings behind shoulders
    halo_cz = m["torso_top_z"] + 0.24 * hs
    for idx_r, rad in enumerate((0.68 * hs, 0.94 * hs)):
        segs = 28
        for i in range(segs):
            a0 = (i / segs) * 2.0 * math.pi
            x, z = math.cos(a0) * rad, halo_cz + math.sin(a0) * rad
            add_r6_box(bm, (x, td * 1.15 + idx_r * 0.06 * hs, z), (0.045 * hs, 0.045 * hs, 0.16 * hs),
                       bevel=0.008 * hs, zone="energy", mat_index=2, rot=(0, a0, 0))
    torso_obj = _finish_obj(bm, "Torso_mesh", mats, col)

    def mk_arm(side):
        bm = bmesh.new()
        aw, ad, ah = m["arm_w"], m["arm_d"], m["arm_h"]
        sx, az = side * m["shoulder_x"], m["torso_top_z"] - ah * 0.5
        add_r6_box(bm, (sx, 0, az + ah * 0.12), (aw, ad, ah * 0.76), bevel=0.020 * hs, zone="primary", mat_index=0)
        add_r6_box(bm, (sx, 0, az - ah * 0.36), (aw * 0.98, ad * 0.98, ah * 0.28), bevel=0.022 * hs, zone="skin", mat_index=0)
        add_r6_box(bm, (sx, 0, az - ah * 0.20), (aw * 1.10, ad * 1.10, ah * 0.12), bevel=0.014 * hs, zone="accent", mat_index=1)
        return _finish_obj(bm, "RightArm_mesh" if side == 1 else "LeftArm_mesh", mats, col)

    def mk_leg(side):
        bm = bmesh.new()
        lw, ld, lh = m["leg_w"], m["leg_d"], m["leg_h"]
        lx, lz = side * m["hip_x"], lh * 0.5
        add_r6_box(bm, (lx, 0, lz + lh * 0.10), (lw, ld, lh * 0.80), bevel=0.020 * hs, zone="primary", mat_index=0)
        add_r6_box(bm, (lx, -0.015 * hs, lh * 0.11), (lw * 1.06, ld * 1.14, lh * 0.22), bevel=0.020 * hs, zone="secondary", mat_index=0)
        add_r6_box(bm, (lx, -0.015 * hs, lh * 0.22), (lw * 1.08, ld * 1.16, lh * 0.045), bevel=0.010 * hs, zone="accent", mat_index=1)
        return _finish_obj(bm, "RightLeg_mesh" if side == 1 else "LeftLeg_mesh", mats, col)

    rarm_obj, larm_obj = mk_arm(1), mk_arm(-1)
    rleg_obj, lleg_obj = mk_leg(1), mk_leg(-1)
    root_obj = create_root_part(spec, m, col)

    # Radiant Divine Blade
    bm = bmesh.new()
    add_r6_cyl(bm, (0, 0, -0.14 * hs), 0.030 * hs, 0.42 * hs, verts_n=12, zone="accent", mat_index=1)
    add_r6_box(bm, (0, 0, 0.08 * hs), (0.34 * hs, 0.08 * hs, 0.07 * hs), bevel=0.014 * hs, zone="accent", mat_index=1)
    add_r6_box(bm, (0, 0, 0.78 * hs), (0.14 * hs, 0.038 * hs, 1.36 * hs), bevel=0.010 * hs, zone="weapon", mat_index=2)
    add_hair_spike(bm, (0, 0, 1.44 * hs), (0, 0, 1.78 * hs), r_base=0.076 * hs, segs=4, zone="weapon", mat_index=2)
    weapon_obj = _finish_obj(bm, "Reio_Divine_Blade", mats, col)
    weapon_obj.location = Vector((m["shoulder_x"] + 0.04 * hs, -0.06 * hs, m["torso_bot_z"] + 0.05 * hs))
    weapon_obj.rotation_euler = Euler((math.radians(-62), math.radians(26), math.radians(-24)))

    body_objs = [head_obj, torso_obj, rarm_obj, larm_obj, rleg_obj, lleg_obj]
    total_tris = sum(count_mesh_tris(o) for o in body_objs)
    weapon_tris = count_mesh_tris(weapon_obj)
    body_dict = {"Head_mesh": head_obj, "Torso_mesh": torso_obj, "RightArm_mesh": rarm_obj, "LeftArm_mesh": larm_obj, "RightLeg_mesh": rleg_obj, "LeftLeg_mesh": lleg_obj, "RootPart": root_obj}
    arm_obj = build_r6_armature(spec, m, body_dict, weapon_obj, col)
    actions = build_blender_actions(arm_obj, spec)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / f"{cid}.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(filepath=str(OUT_DIR / f"{cid}.fbx"), use_selection=True, apply_unit_scale=True, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT_DIR / f"{cid}.glb"), use_selection=True, export_format="GLB", export_animations=True)

    # Standalone weapon
    bpy.ops.object.select_all(action="DESELECT")
    op, ol, orot, om = weapon_obj.parent, weapon_obj.location.copy(), weapon_obj.rotation_euler.copy(), weapon_obj.matrix_world.copy()
    weapon_obj.parent = None; weapon_obj.location = Vector((0, 0, 0)); weapon_obj.rotation_euler = (0, 0, 0); weapon_obj.select_set(True)
    bpy.context.view_layer.objects.active = weapon_obj
    bpy.ops.export_scene.fbx(filepath=str(WEAPONS_DIR / f"{weapon_obj.name}.fbx"), use_selection=True, apply_unit_scale=True, path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=str(WEAPONS_DIR / f"{weapon_obj.name}.glb"), use_selection=True, export_format="GLB")
    weapon_obj.parent = op; weapon_obj.location, weapon_obj.rotation_euler, weapon_obj.matrix_world = ol, orot, om

    _render_preview(bpy, Vector, m, PREVIEW_DIR / f"{cid}.png", (0.06, 0.08, 0.14), (1.0, 0.88, 0.56))
    results.append({"id": cid, "name": spec["name"], "category": "Bosses", "priority": 0, "body_triangles": total_tris, "weapon_triangles": weapon_tris, "total_with_weapon": total_tris + weapon_tris, "materials": len(mats), "actions": actions, "weapon_name": weapon_obj.name, "height_m": round(m["total_height"], 3), "style": "Roblox R6 Hero (Bleach Prime Reio)"})
    print(f"BUILT {cid} | body_tris={total_tris} | weapon_tris={weapon_tris}")

    # ---- 2. SEALED REIO (Soul King in Amber-Gold Crystal Cocoon) ----
    cid2 = "Reio_SealedForm"
    spec2 = {"id": cid2, "name": "Reio — Soul King (Sealed Crystal)", "category": "Bosses", "priority": 0, "height_scale": 1.32, "build": "heroic_lean"}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col2 = bpy.data.collections.new(cid2)
    bpy.context.scene.collection.children.link(col2)
    mats2 = _load_mats(bpy, TEX_ROOT / cid2, cid2, crystal=True)
    m2 = get_r6_metrics(spec2)
    hs2 = m2["hs"]
    tw2, td2, th2 = m2["torso_w"], m2["torso_d"], m2["torso_h"]
    tz2 = (m2["torso_bot_z"] + m2["torso_top_z"]) * 0.5

    bm = bmesh.new()
    _build_reio_head(bm, bpy, bmesh, ensure_uv_layer, add_r6_cyl, add_r6_box, add_hair_spike, m2)
    head2 = _finish_obj(bm, "Head_mesh", mats2, col2)

    bm = bmesh.new()
    # Clean pale divine sealed torso with gold seal bands
    add_r6_box(bm, (0, 0, tz2), (tw2, td2, th2), bevel=0.024 * hs2, zone="primary", mat_index=0)
    add_r6_box(bm, (0, 0, tz2 + th2 * 0.14), (tw2 * 1.06, td2 * 1.12, 0.08 * hs2), bevel=0.014 * hs2, zone="accent", mat_index=1)
    add_r6_box(bm, (0, 0, tz2 - th2 * 0.18), (tw2 * 1.06, td2 * 1.12, 0.08 * hs2), bevel=0.014 * hs2, zone="accent", mat_index=1)
    torso2 = _finish_obj(bm, "Torso_mesh", mats2, col2)

    def mk_sealed_limb(name, pos, size):
        bm = bmesh.new()
        add_r6_box(bm, pos, size, bevel=0.022 * hs2, zone="primary", mat_index=0)
        return _finish_obj(bm, name, mats2, col2)

    rarm2 = mk_sealed_limb("RightArm_mesh", (m2["shoulder_x"], 0, m2["torso_top_z"] - m2["arm_h"] * 0.5), (m2["arm_w"], m2["arm_d"], m2["arm_h"]))
    larm2 = mk_sealed_limb("LeftArm_mesh", (-m2["shoulder_x"], 0, m2["torso_top_z"] - m2["arm_h"] * 0.5), (m2["arm_w"], m2["arm_d"], m2["arm_h"]))
    rleg2 = mk_sealed_limb("RightLeg_mesh", (m2["hip_x"], 0, m2["leg_h"] * 0.5), (m2["leg_w"], m2["leg_d"], m2["leg_h"]))
    lleg2 = mk_sealed_limb("LeftLeg_mesh", (-m2["hip_x"], 0, m2["leg_h"] * 0.5), (m2["leg_w"], m2["leg_d"], m2["leg_h"]))
    root2 = create_root_part(spec2, m2, col2)

    # Tall translucent golden-amber Crystal Cocoon enclosing Reio!
    bm = bmesh.new()
    mid_z2 = m2["total_height"] * 0.52
    add_r6_cyl(bm, (0, 0, mid_z2), 0.72 * hs2, m2["total_height"] * 1.06, verts_n=6, bevel=0.05 * hs2, zone="energy", mat_index=4, smooth=False)
    add_hair_spike(bm, (0, 0, m2["total_height"] * 0.96), (0, 0, m2["total_height"] * 1.32), r_base=0.68 * hs2, segs=6, zone="energy", mat_index=4)
    # Two golden seal rings orbiting the crystal
    for idx_r, tilt in enumerate((0.28, -0.28)):
        for i in range(24):
            a = (i / 24.0) * 2.0 * math.pi
            x, y = math.cos(a) * 0.92 * hs2, math.sin(a) * 0.92 * hs2
            z = mid_z2 + math.sin(a) * tilt * 0.85 * hs2
            add_r6_box(bm, (x, y, z), (0.05 * hs2, 0.05 * hs2, 0.16 * hs2), bevel=0.008 * hs2, zone="energy", mat_index=2, rot=(0, a, 0))
    crystal_obj = _finish_obj(bm, "Reio_Seal_Crystal", mats2, col2)

    body_objs2 = [head2, torso2, rarm2, larm2, rleg2, lleg2]
    total_tris2 = sum(count_mesh_tris(o) for o in body_objs2)
    crys_tris = count_mesh_tris(crystal_obj)
    body_dict2 = {"Head_mesh": head2, "Torso_mesh": torso2, "RightArm_mesh": rarm2, "LeftArm_mesh": larm2, "RightLeg_mesh": rleg2, "LeftLeg_mesh": lleg2, "RootPart": root2}
    arm2 = build_r6_armature(spec2, m2, body_dict2, crystal_obj, col2)
    actions2 = build_blender_actions(arm2, spec2)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / f"{cid2}.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    for o in col2.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm2
    bpy.ops.export_scene.fbx(filepath=str(OUT_DIR / f"{cid2}.fbx"), use_selection=True, apply_unit_scale=True, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT_DIR / f"{cid2}.glb"), use_selection=True, export_format="GLB", export_animations=True)

    _render_preview(bpy, Vector, m2, PREVIEW_DIR / f"{cid2}.png", (0.05, 0.05, 0.10), (1.0, 0.78, 0.28))
    results.append({"id": cid2, "name": spec2["name"], "category": "Bosses", "priority": 0, "body_triangles": total_tris2, "weapon_triangles": crys_tris, "total_with_weapon": total_tris2 + crys_tris, "materials": len(mats2), "actions": actions2, "weapon_name": crystal_obj.name, "height_m": round(m2["total_height"], 3), "style": "Roblox R6 Hero (Bleach Sealed Reio)"})
    print(f"BUILT {cid2} | body_tris={total_tris2} | crystal_tris={crys_tris}")

    # Save log
    log_p = BASE_DIR / "Reports" / "build_log_reio.json"
    log_p.parent.mkdir(parents=True, exist_ok=True)
    log_p.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if "--blender" in sys.argv:
        build_both_in_blender()
    else:
        generate_reio_textures()
