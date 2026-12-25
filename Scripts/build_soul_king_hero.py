#!/usr/bin/env python3
"""Hero-tier Roblox R6 builder for Yhwach — Soul King Form (Bleach Anime Accurate).

Features:
- Iconic towering regal R6 proportions (1.28x height) with clean SmoothPlastic shading
- Custom 512x512 2D Roblox Almighty face (multi-pupil crimson eyes, dark sclera, sharp mustache & beard)
- Custom 1024x1024 overflowing black shadow mantle texture with glowing red Almighty eyes
- Layered gold-trimmed Quincy high collar, regal pauldrons, armored vambraces & boots
- Flowing layered dark hair, floating crimson eye-aura halo behind back
- Giant glowing blue-white Reishi broadsword with gold Quincy crossguard
- Full R6 rig, 6 Motor6D bones, attachments, 11 Boss Blender Actions
"""

import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent
TEX_DIR = BASE_DIR / "Textures" / "Bosses" / "Yhwach_SoulKingForm"
OUT_DIR = BASE_DIR / "Bosses"
PREVIEW_DIR = BASE_DIR / "Previews"
WEAPONS_DIR = BASE_DIR / "Weapons"


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def lerp_rgb(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def smooth_grad(draw, box, c_top, c_bot, steps=64):
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    for i in range(steps):
        t0 = i / steps
        t1 = (i + 1) / steps
        yy0 = y0 + int(h * t0)
        yy1 = min(y1, y0 + int(h * t1) + 1)
        draw.rectangle([x0, yy0, x1, yy1], fill=lerp_rgb(c_top, c_bot, (t0 + t1) * 0.5))


def draw_almighty_eye(d, cx, cy, rx, ry, iris_col=(230, 38, 42), pupil_count=3, sclera_col=(20, 14, 22), outline_col=(10, 6, 12)):
    """Draw a crisp stylized Bleach Almighty eye with multiple pupils."""
    pts = [
        (cx - rx, cy),
        (cx - int(rx * 0.45), cy - ry),
        (cx + int(rx * 0.45), cy - ry),
        (cx + rx, cy),
        (cx + int(rx * 0.45), cy + int(ry * 0.85)),
        (cx - int(rx * 0.45), cy + int(ry * 0.85)),
    ]
    d.polygon(pts, fill=sclera_col, outline=outline_col)
    ir = int(ry * 0.86)
    d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=iris_col)
    d.ellipse([cx - int(ir * 0.82), cy - int(ir * 0.82), cx + int(ir * 0.82), cy + int(ir * 0.82)], fill=lerp_rgb(iris_col, (255, 110, 100), 0.35))
    # Multiple Almighty pupils
    pr = max(4, int(ir * 0.24))
    if pupil_count == 3:
        offsets = [(0, -int(ir * 0.32)), (-int(ir * 0.34), int(ir * 0.22)), (int(ir * 0.34), int(ir * 0.22))]
    else:
        offsets = [(0, 0), (-int(ir * 0.36), 0), (int(ir * 0.36), 0)]
    for ox, oy in offsets:
        d.ellipse([cx + ox - pr, cy + oy - pr, cx + ox + pr, cy + oy + pr], fill=(10, 6, 12))
    # Crisp highlight
    hr = max(3, int(ir * 0.16))
    d.ellipse([cx - int(ir * 0.45) - hr, cy - int(ir * 0.48) - hr, cx - int(ir * 0.45) + hr, cy - int(ir * 0.48) + hr], fill=(255, 240, 240))
    # Bold upper lid
    d.line([(cx - rx - 4, cy + 2), (cx - int(rx * 0.45), cy - ry), (cx + int(rx * 0.45), cy - ry), (cx + rx + 4, cy + 2)], fill=outline_col, width=max(3, rx // 7))


def generate_soul_king_textures():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    SIZE = 1024

    obsidian = (18, 15, 24)
    obsidian_hi = (38, 30, 48)
    obsidian_deep = (8, 6, 12)
    gold = (212, 168, 76)
    gold_hi = (250, 222, 138)
    gold_lo = (128, 92, 34)
    skin = (232, 206, 190)
    hair = (16, 14, 22)
    reishi_blue = (72, 204, 255)
    crimson = (224, 34, 42)

    albedo = Image.new("RGB", (SIZE, SIZE), obsidian)
    rough = Image.new("L", (SIZE, SIZE), 152)
    metal = Image.new("L", (SIZE, SIZE), 0)
    emiss = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))

    da = ImageDraw.Draw(albedo)
    dr = ImageDraw.Draw(rough)
    dm = ImageDraw.Draw(metal)
    de = ImageDraw.Draw(emiss)

    # Q1 (0..512, 0..512): Primary regal black coat + gold trim
    smooth_grad(da, (0, 0, 512, 512), obsidian_hi, obsidian_deep)
    da.rectangle([0, 468, 512, 494], fill=gold)
    da.rectangle([0, 10, 512, 24], fill=gold)
    dr.rectangle([0, 0, 512, 512], fill=138)
    dm.rectangle([0, 0, 512, 512], fill=35)

    # Q2 (512..1024, 0..512): Shadow Mantle / Cape with embedded glowing crimson Almighty eyes!
    smooth_grad(da, (512, 0, 1024, 512), (24, 16, 30), (6, 4, 10))
    rng = random.Random(777)
    eye_positions = [
        (610, 95, 34, 20), (745, 78, 42, 24), (890, 105, 36, 22),
        (575, 205, 38, 22), (700, 190, 48, 28), (845, 215, 40, 24), (955, 185, 30, 18),
        (625, 320, 44, 26), (775, 310, 38, 22), (910, 330, 42, 24),
        (595, 430, 34, 20), (725, 425, 46, 26), (865, 435, 36, 20),
    ]
    for ex, ey, erx, ery in eye_positions:
        # Soft red aura glow on emissive map
        de.ellipse([ex - erx - 8, ey - ery - 8, ex + erx + 8, ey + ery + 8], fill=(160, 18, 24))
        draw_almighty_eye(da, ex, ey, erx, ery, iris_col=(235, 42, 46), pupil_count=3, sclera_col=(24, 10, 16))
        draw_almighty_eye(de, ex, ey, erx, ery, iris_col=(255, 45, 45), pupil_count=3, sclera_col=(70, 8, 14))
    emiss_blur = emiss.filter(ImageFilter.GaussianBlur(radius=3))
    de = ImageDraw.Draw(emiss)
    dr.rectangle([512, 0, 1024, 512], fill=145)
    dm.rectangle([512, 0, 1024, 512], fill=0)

    # Q3 (0..512, 512..768): Clean Skin
    smooth_grad(da, (0, 512, 512, 768), lerp_rgb(skin, (255, 246, 240), 0.12), lerp_rgb(skin, (145, 100, 84), 0.14))
    dr.rectangle([0, 512, 512, 768], fill=160)
    dm.rectangle([0, 512, 512, 768], fill=0)

    # Q4 (0..512, 768..1024): Flowing obsidian hair with subtle violet-slate sheen
    smooth_grad(da, (0, 768, 512, 1024), (48, 42, 62), (10, 8, 14))
    da.rectangle([0, 848, 512, 878], fill=(64, 54, 82))
    dr.rectangle([0, 768, 512, 1024], fill=120)
    dm.rectangle([0, 768, 512, 1024], fill=0)

    # Q5 (512..1024, 512..768): Royal Gold Trim / Armor
    smooth_grad(da, (512, 512, 1024, 768), gold_hi, gold_lo)
    dr.rectangle([512, 512, 1024, 768], fill=68)
    dm.rectangle([512, 512, 1024, 768], fill=215)

    # Q6a (512..768, 768..1024): Glowing Reishi Cyan-Blue Broadsword
    smooth_grad(da, (512, 768, 768, 1024), (190, 245, 255), reishi_blue)
    dr.rectangle([512, 768, 768, 1024], fill=42)
    dm.rectangle([512, 768, 768, 1024], fill=40)
    de.rectangle([512, 768, 768, 1024], fill=(65, 195, 255))

    # Q6b (768..1024, 768..1024): Crimson Almighty Energy Orbs
    smooth_grad(da, (768, 768, 1024, 1024), (255, 85, 85), crimson)
    dr.rectangle([768, 768, 1024, 1024], fill=45)
    dm.rectangle([768, 768, 1024, 1024], fill=10)
    de.rectangle([768, 768, 1024, 1024], fill=(245, 42, 46))

    # Keep crisp painted eyes merged with soft glow
    emiss_final = Image.blend(emiss, emiss_blur, 0.35)

    albedo.save(TEX_DIR / "Yhwach_SoulKingForm_albedo.png")
    rough.save(TEX_DIR / "Yhwach_SoulKingForm_roughness.png")
    metal.save(TEX_DIR / "Yhwach_SoulKingForm_metallic.png")
    emiss_final.save(TEX_DIR / "Yhwach_SoulKingForm_emission.png")

    # Dedicated 512x512 Almighty Face (rendered at 2x for super crisp lines)
    S = 1024
    face = Image.new("RGB", (S, S), skin)
    fd = ImageDraw.Draw(face)
    smooth_grad(fd, (0, 0, S, S), lerp_rgb(skin, (255, 246, 240), 0.14), lerp_rgb(skin, (150, 105, 88), 0.16))

    cx = S // 2
    eye_y = int(S * 0.45)
    eye_dx = int(S * 0.175)
    for side in (-1, 1):
        ex = cx + side * eye_dx
        draw_almighty_eye(fd, ex, eye_y, 102, 56, iris_col=(230, 36, 40), pupil_count=3, sclera_col=(18, 12, 20), outline_col=(12, 8, 14))
        # Fierce regal dark eyebrows
        brow_y = eye_y - 82
        if side == -1:
            fd.line([(ex - 112, brow_y - 16), (ex + 98, brow_y + 24)], fill=hair, width=22)
        else:
            fd.line([(ex - 98, brow_y + 24), (ex + 112, brow_y - 16)], fill=hair, width=22)

    # Iconic Yhwach dark sweeping mustache & royal beard
    mouth_y = int(S * 0.65)
    fd.polygon([
        (cx, mouth_y - 46),
        (cx - 145, mouth_y + 10),
        (cx - 112, mouth_y + 42),
        (cx, mouth_y - 8),
        (cx + 112, mouth_y + 42),
        (cx + 145, mouth_y + 10),
    ], fill=hair)
    # Sharp grin/stern line peeking subtly under mustache
    fd.line([(cx - 56, mouth_y + 14), (cx + 56, mouth_y + 10)], fill=(28, 18, 22), width=10)
    # Sculpted dark beard
    fd.polygon([
        (cx - 126, mouth_y + 48),
        (cx + 126, mouth_y + 48),
        (cx + 96, S - 42),
        (cx, S - 12),
        (cx - 96, S - 42),
    ], fill=hair)
    # Subtle lower highlight on beard so it reads clearly in Roblox
    fd.line([(cx, mouth_y + 62), (cx, S - 36)], fill=(48, 40, 58), width=8)

    face.resize((512, 512), Image.Resampling.LANCZOS).save(TEX_DIR / "Yhwach_SoulKingForm_face.png")
    print("Generated Soul King Yhwach anime-accurate textures & Almighty face.")


def build_in_blender():
    import bpy
    import bmesh
    from mathutils import Vector, Euler

    sys.path.insert(0, str(SCRIPT_DIR))
    from character_specs import ALL_CHARACTERS
    from roblox_mesh_lib import (
        ensure_uv_layer,
        assign_zone_uv,
        add_r6_box,
        add_r6_cyl,
        add_hair_spike,
        _finish_obj,
        get_r6_metrics,
    )
    from r6_rig_builder import count_mesh_tris, create_root_part, build_r6_armature, build_blender_actions

    spec = next(s for s in ALL_CHARACTERS if s["id"] == "Yhwach_SoulKingForm")
    # Towering final-boss proportions while keeping clean R6 silhouette!
    spec = dict(spec)
    spec["height_scale"] = 1.28

    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Yhwach_SoulKingForm")
    bpy.context.scene.collection.children.link(col)

    def load_img(name, cs="sRGB"):
        img = bpy.data.images.load(str(TEX_DIR / name), check_existing=True)
        img.colorspace_settings.name = cs
        try:
            img.pack()
        except Exception:
            pass
        return img

    img_alb = load_img("Yhwach_SoulKingForm_albedo.png", "sRGB")
    img_rgh = load_img("Yhwach_SoulKingForm_roughness.png", "Non-Color")
    img_met = load_img("Yhwach_SoulKingForm_metallic.png", "Non-Color")
    img_emi = load_img("Yhwach_SoulKingForm_emission.png", "sRGB")
    img_face = load_img("Yhwach_SoulKingForm_face.png", "sRGB")

    def make_mat(name, rough=0.55, metal=0.0, coat=0.0, em_strength=0.0, custom_img=None):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = custom_img if custom_img is not None else img_alb
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

        if custom_img is None:
            tex_r = nt.nodes.new("ShaderNodeTexImage")
            tex_r.image = img_rgh
            nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
            tex_m = nt.nodes.new("ShaderNodeTexImage")
            tex_m.image = img_met
            if metal > 0.0:
                bsdf.inputs["Metallic"].default_value = metal
            else:
                nt.links.new(tex_m.outputs["Color"], bsdf.inputs["Metallic"])
        else:
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = metal

        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.35
        if coat > 0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
        if em_strength > 0.0 and custom_img is None:
            tex_e = nt.nodes.new("ShaderNodeTexImage")
            tex_e.image = img_emi
            nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = em_strength
        return mat

    m_main = make_mat("Mat_Yhwach_SoulKingForm_Main", rough=0.58, metal=0.0)
    m_gold = make_mat("Mat_Yhwach_SoulKingForm_AccentMetal", rough=0.30, metal=0.80, coat=0.20)
    m_energy = make_mat("Mat_Yhwach_SoulKingForm_Energy", rough=0.25, metal=0.1, coat=0.25, em_strength=2.2)
    m_face = make_mat("Mat_Yhwach_SoulKingForm_Face", rough=0.56, metal=0.0, custom_img=img_face)
    mats = [m_main, m_gold, m_energy, m_face]

    m = get_r6_metrics(spec)
    hs = m["hs"]

    # 1. HEAD (Roblox rounded cylinder + crisp Almighty 2D face + wild flowing dark hair)
    bm = bmesh.new()
    cz, r, h = m["head_center_z"], m["head_r"], m["head_h"]
    add_r6_cyl(bm, (0, 0, cz), r, h, verts_n=32, bevel=r * 0.28, zone="skin", mat_index=0)

    # Curved front face decal
    uv_layer = ensure_uv_layer(bm)
    segs_u, segs_v = 12, 8
    arc_half = math.radians(50)
    r_face = r + 0.003 * hs
    z_bot, z_top = cz - h * 0.36, cz + h * 0.36
    fv_grid = []
    for j in range(segs_v + 1):
        tv = j / segs_v
        z = z_bot + tv * (z_top - z_bot)
        row = []
        for i in range(segs_u + 1):
            tu = i / segs_u
            ang = -arc_half + tu * (2.0 * arc_half)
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

    # Hair crown & iconic long wild swept-back hair
    add_r6_cyl(bm, (0, r * 0.10, cz + h * 0.28), r * 1.16, h * 0.52, verts_n=24, bevel=r * 0.18, zone="hair", mat_index=0)
    add_r6_box(bm, (0, r * 0.72, cz - h * 0.40), (r * 2.15, r * 0.70, h * 1.95), bevel=r * 0.22, zone="hair", mat_index=0)
    for i in range(5):
        t = (i / 4.0) * 2.0 - 1.0
        add_hair_spike(bm, (t * r * 0.74, -r * 0.72, cz + h * 0.44), (t * r * 0.90, -r * 1.08, cz + h * (0.20 if abs(t) < 0.5 else 0.04)), r_base=r * 0.30, segs=6, zone="hair")
    for side in (-1, 1):
        add_hair_spike(bm, (side * r * 0.96, -r * 0.25, cz + h * 0.24), (side * r * 1.18, -r * 0.62, cz - h * 0.52), r_base=r * 0.28, segs=6, zone="hair")
    # Swept back wild hair plumes
    for i in range(7):
        t = (i / 6.0) * 2.0 - 1.0
        add_hair_spike(bm, (t * r * 0.85, r * 0.65, cz + h * 0.15), (t * r * 1.15, r * 1.38, cz - h * 0.95), r_base=r * 0.34, segs=6, zone="hair")
    head_obj = _finish_obj(bm, "Head_mesh", mats, col)

    # 2. TORSO (Regal Quincy coat + gold collar + massive Almighty shadow mantle + floating crimson eye halo)
    bm = bmesh.new()
    tw, td, th = m["torso_w"], m["torso_d"], m["torso_h"]
    tz = (m["torso_bot_z"] + m["torso_top_z"]) * 0.5
    add_r6_box(bm, (0, 0, tz), (tw, td, th), bevel=0.022 * hs, zone="primary", mat_index=0)
    # Royal gold chest sash / X-emblem stripes + belt
    add_r6_box(bm, (0, -td * 0.52, tz + th * 0.06), (tw * 0.16, 0.03 * hs, th * 0.88), bevel=0.008 * hs, zone="accent", mat_index=1)
    add_r6_box(bm, (0, 0, m["torso_bot_z"] + th * 0.11), (tw * 1.08, td * 1.14, th * 0.14), bevel=0.014 * hs, zone="accent", mat_index=1)
    add_r6_box(bm, (0, -td * 0.58, m["torso_bot_z"] + th * 0.11), (tw * 0.24, 0.04 * hs, th * 0.18), bevel=0.010 * hs, zone="accent", mat_index=1)
    # High regal upturned Quincy collar with gold edge
    add_r6_box(bm, (0, td * 0.22, m["torso_top_z"] + 0.10 * hs), (tw * 0.92, td * 0.82, 0.22 * hs), bevel=0.020 * hs, zone="primary", mat_index=0)
    add_r6_box(bm, (0, td * 0.22, m["torso_top_z"] + 0.20 * hs), (tw * 0.96, td * 0.86, 0.04 * hs), bevel=0.010 * hs, zone="accent", mat_index=1)
    # Broad regal gold-trimmed shoulder pauldrons
    for side in (-1, 1):
        add_r6_box(bm, (side * tw * 0.62, 0, m["torso_top_z"] + 0.04 * hs), (0.34 * hs, td * 1.32, 0.16 * hs), bevel=0.026 * hs, zone="primary", mat_index=0, rot=(0, side * 0.18, 0))
        add_r6_box(bm, (side * tw * 0.64, 0, m["torso_top_z"] + 0.10 * hs), (0.36 * hs, td * 1.36, 0.045 * hs), bevel=0.010 * hs, zone="accent", mat_index=1, rot=(0, side * 0.18, 0))

    # MASSIVE flowing Soul King Shadow Mantle (mapped to Q2 = "secondary" which has the glowing red Almighty eyes!)
    # Central wide flowing cloak + 2 billowing side shadow wings/panels
    add_r6_box(bm, (0, td * 0.68, tz - th * 0.22), (tw * 1.56, 0.10 * hs, th * 1.78), bevel=0.026 * hs, zone="secondary", mat_index=2, rot=(0.14, 0, 0))
    for side in (-1, 1):
        add_r6_box(bm, (side * tw * 0.92, td * 0.82, tz - th * 0.16), (tw * 0.68, 0.09 * hs, th * 1.62), bevel=0.026 * hs, zone="secondary", mat_index=2, rot=(0.18, side * 0.22, -side * 0.18))
        # Overflowing dark shadow tendrils flaring outward like Bleach manga/anime!
        for k in range(3):
            add_hair_spike(
                bm,
                (side * tw * (0.72 + k * 0.16), td * 0.72, m["torso_top_z"] - k * 0.22 * hs),
                (side * tw * (1.42 + k * 0.20), td * 1.05, m["torso_top_z"] + (0.48 - k * 0.36) * hs),
                r_base=0.095 * hs,
                segs=6,
                zone="secondary",
                mat_index=2,
            )

    # Floating glowing crimson Almighty eye-aura halo orbiting behind shoulders!
    halo_r = 0.88 * hs
    halo_cz = m["torso_top_z"] + 0.16 * hs
    for i in range(7):
        ang = math.radians(-125 + i * (250 / 6.0))
        ox = math.sin(ang) * halo_r
        oz = halo_cz + math.cos(ang) * halo_r * 0.72
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.056 * hs)
        for v in ret["verts"]:
            v.co += Vector((ox, td * 1.12, oz))
        faces = list({f for v in ret["verts"] for f in v.link_faces})
        for f in faces:
            f.material_index = 2
            f.smooth = True
        assign_zone_uv(bm, faces, "energy")

    torso_obj = _finish_obj(bm, "Torso_mesh", mats, col)

    # 3. ARMS (R6 blocks with gold royal vambraces)
    def make_arm(side):
        bm = bmesh.new()
        aw, ad, ah = m["arm_w"], m["arm_d"], m["arm_h"]
        sx = side * m["shoulder_x"]
        az = m["torso_top_z"] - ah * 0.5
        add_r6_box(bm, (sx, 0, az + ah * 0.12), (aw, ad, ah * 0.76), bevel=0.020 * hs, zone="primary", mat_index=0)
        add_r6_box(bm, (sx, 0, az - ah * 0.36), (aw * 0.98, ad * 0.98, ah * 0.28), bevel=0.022 * hs, zone="skin", mat_index=0)
        add_r6_box(bm, (sx, 0, az - ah * 0.20), (aw * 1.10, ad * 1.10, ah * 0.12), bevel=0.014 * hs, zone="accent", mat_index=1)
        return _finish_obj(bm, "RightArm_mesh" if side == 1 else "LeftArm_mesh", mats, col)

    rarm_obj = make_arm(1)
    larm_obj = make_arm(-1)

    # 4. LEGS (R6 blocks with royal dark boots & gold trim)
    def make_leg(side):
        bm = bmesh.new()
        lw, ld, lh = m["leg_w"], m["leg_d"], m["leg_h"]
        lx = side * m["hip_x"]
        lz = lh * 0.5
        add_r6_box(bm, (lx, 0, lz + lh * 0.10), (lw, ld, lh * 0.80), bevel=0.020 * hs, zone="primary", mat_index=0)
        add_r6_box(bm, (lx, -0.015 * hs, lh * 0.11), (lw * 1.06, ld * 1.14, lh * 0.22), bevel=0.020 * hs, zone="primary", mat_index=0)
        add_r6_box(bm, (lx, -0.015 * hs, lh * 0.22), (lw * 1.08, ld * 1.16, lh * 0.045), bevel=0.010 * hs, zone="accent", mat_index=1)
        return _finish_obj(bm, "RightLeg_mesh" if side == 1 else "LeftLeg_mesh", mats, col)

    rleg_obj = make_leg(1)
    lleg_obj = make_leg(-1)

    # 5. GIANT QUINCY REISHI BROADSWORD
    bm = bmesh.new()
    add_r6_cyl(bm, (0, 0, -0.14 * hs), 0.030 * hs, 0.42 * hs, verts_n=12, zone="primary", mat_index=0)
    # Ornate gold pommel & Quincy cross-guard
    add_r6_box(bm, (0, 0, -0.36 * hs), (0.09 * hs, 0.09 * hs, 0.07 * hs), bevel=0.016 * hs, zone="accent", mat_index=1)
    add_r6_box(bm, (0, 0, 0.08 * hs), (0.36 * hs, 0.08 * hs, 0.065 * hs), bevel=0.014 * hs, zone="accent", mat_index=1)
    add_r6_box(bm, (0, 0, 0.08 * hs), (0.08 * hs, 0.12 * hs, 0.18 * hs), bevel=0.014 * hs, zone="accent", mat_index=1)
    # Glowing cyan-blue Reishi blade (mapped to Q6a = "weapon" which emits cyan glow!)
    add_r6_box(bm, (0, 0, 0.80 * hs), (0.16 * hs, 0.042 * hs, 1.38 * hs), bevel=0.012 * hs, zone="weapon", mat_index=2)
    add_hair_spike(bm, (0, 0, 1.48 * hs), (0, 0, 1.82 * hs), r_base=0.085 * hs, segs=4, zone="weapon", mat_index=2)
    weapon_obj = _finish_obj(bm, "Reishi_Broadsword_Yhwach_SK", mats, col)
    weapon_obj.location = Vector((m["shoulder_x"] + 0.04 * hs, -0.06 * hs, m["torso_bot_z"] + 0.04 * hs))
    weapon_obj.rotation_euler = Euler((math.radians(-62), math.radians(28), math.radians(-26)))

    root_obj = create_root_part(spec, m, col)
    body_objs = [head_obj, torso_obj, rarm_obj, larm_obj, rleg_obj, lleg_obj]
    total_tris = sum(count_mesh_tris(o) for o in body_objs)
    weapon_tris = count_mesh_tris(weapon_obj)

    body_dict = {
        "Head_mesh": head_obj,
        "Torso_mesh": torso_obj,
        "RightArm_mesh": rarm_obj,
        "LeftArm_mesh": larm_obj,
        "RightLeg_mesh": rleg_obj,
        "LeftLeg_mesh": lleg_obj,
        "RootPart": root_obj,
    }
    arm_obj = build_r6_armature(spec, m, body_dict, weapon_obj, col)
    actions = build_blender_actions(arm_obj, spec)

    blend_p = OUT_DIR / "Yhwach_SoulKingForm.blend"
    fbx_p = OUT_DIR / "Yhwach_SoulKingForm.fbx"
    glb_p = OUT_DIR / "Yhwach_SoulKingForm.glb"
    prev_p = PREVIEW_DIR / "Yhwach_SoulKingForm.png"

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_p))
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_p), use_selection=True, apply_unit_scale=True,
        add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True,
        path_mode="COPY", embed_textures=True,
    )
    bpy.ops.export_scene.gltf(filepath=str(glb_p), use_selection=True, export_format="GLB", export_animations=True)

    # Export standalone weapon
    old_parent = weapon_obj.parent
    old_loc, old_rot, old_mat = weapon_obj.location.copy(), weapon_obj.rotation_euler.copy(), weapon_obj.matrix_world.copy()
    bpy.ops.object.select_all(action="DESELECT")
    weapon_obj.parent = None
    weapon_obj.location = Vector((0, 0, 0))
    weapon_obj.rotation_euler = (0, 0, 0)
    weapon_obj.select_set(True)
    bpy.context.view_layer.objects.active = weapon_obj
    bpy.ops.export_scene.fbx(filepath=str(WEAPONS_DIR / f"{weapon_obj.name}.fbx"), use_selection=True, apply_unit_scale=True, path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=str(WEAPONS_DIR / f"{weapon_obj.name}.glb"), use_selection=True, export_format="GLB")
    weapon_obj.parent = old_parent
    weapon_obj.location, weapon_obj.rotation_euler, weapon_obj.matrix_world = old_loc, old_rot, old_mat

    # Dramatic clean showcase render (768x768, 28 samples)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(prev_p)
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"

    world = bpy.data.worlds.new("SoulKingWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.032, 0.068, 1.0)
        bg.inputs[1].default_value = 0.75

    mid_z = m["total_height"] * 0.54
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.05 * hs, depth=0.05, location=(0, 0, -0.025))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("SKFloorMat")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.10, 0.08, 0.14, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.42
    floor.data.materials.append(fmat)

    def add_light(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()

    add_light("Key", (2.4 * hs, -3.5 * hs, 2.7 * hs), (0, 0, mid_z), 260 * hs * hs, 2.6, (1.0, 0.96, 0.90))
    add_light("Fill", (-2.8 * hs, -2.4 * hs, 1.8 * hs), (0, 0, mid_z), 120 * hs * hs, 3.0, (0.76, 0.86, 1.0))
    add_light("CrimsonRim", (0.0, 3.2 * hs, 2.5 * hs), (0, 0, mid_z), 260 * hs * hs, 2.2, (1.0, 0.36, 0.38))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 44
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = Vector((1.05 * hs, -4.15 * hs, m["total_height"] * 0.56))
    cam_o.rotation_euler = (Vector((0, 0, mid_z)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o

    bpy.ops.render.render(write_still=True)

    # Update build log entry
    log_p = BASE_DIR / "Reports" / "build_log_roblox_all.json"
    if log_p.exists():
        rows = json.loads(log_p.read_text(encoding="utf-8"))
        for row in rows:
            if row["id"] == "Yhwach_SoulKingForm":
                row["body_triangles"] = total_tris
                row["weapon_triangles"] = weapon_tris
                row["total_with_weapon"] = total_tris + weapon_tris
                row["materials"] = len(mats)
                row["height_m"] = round(m["total_height"], 3)
                row["style"] = "Roblox R6 Hero (Bleach Soul King)"
        log_p.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    print(f"BUILT_SOUL_KING_HERO | body_tris={total_tris} | weapon_tris={weapon_tris} | mats={len(mats)} | actions={len(actions)}")


if __name__ == "__main__":
    if "--blender" in sys.argv:
        build_in_blender()
    else:
        generate_soul_king_textures()
