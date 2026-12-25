#!/usr/bin/env python3
"""Authentic, clean Roblox R6 stylized 3D geometry builder for Blender 4.0.

Replaces the semi-realistic pinched lofted geometry with iconic Roblox R6 proportions:
- Classic smooth-beveled blocky Torso, Arms, and Legs (SmoothPlastic look)
- Iconic rounded cylinder-bevel Roblox Head with crisp 2D anime face decal
- Clean chunky Roblox UGC-style anime hair, scarves, hats, haoris, capes, horns, wings, pauldrons
- Clean bold anime weapons attached to RightGripAttachment
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

# UV zones matching generate_roblox_textures.py (Blender UV origin = bottom-left)
UV_ZONES = {
    "primary":   (0.03, 0.47, 0.53, 0.97),
    "secondary": (0.53, 0.97, 0.53, 0.97),
    "skin":      (0.03, 0.47, 0.27, 0.47),
    "hair":      (0.03, 0.47, 0.03, 0.23),
    "accent":    (0.53, 0.97, 0.27, 0.47),
    "weapon":    (0.53, 0.72, 0.03, 0.23),
    "energy":    (0.78, 0.97, 0.03, 0.23),
}

# Classic Roblox R6 proportions stay clean & recognizable; slight width/scale personality only
BUILD_PROFILES = {
    "heroic_lean":      {"torso_w": 1.00, "torso_d": 1.00, "arm": 1.00, "leg": 1.00, "head": 1.00},
    "broad_regal":      {"torso_w": 1.08, "torso_d": 1.04, "arm": 1.04, "leg": 1.02, "head": 1.00},
    "slender_predator": {"torso_w": 0.96, "torso_d": 0.96, "arm": 0.96, "leg": 0.98, "head": 1.00},
    "muscular_giant":   {"torso_w": 1.12, "torso_d": 1.06, "arm": 1.08, "leg": 1.04, "head": 0.98},
    "athletic_sharp":   {"torso_w": 1.02, "torso_d": 1.00, "arm": 1.00, "leg": 1.00, "head": 1.00},
    "armored_titan":    {"torso_w": 1.14, "torso_d": 1.08, "arm": 1.08, "leg": 1.06, "head": 0.98},
    "monster_broad":    {"torso_w": 1.16, "torso_d": 1.10, "arm": 1.12, "leg": 1.08, "head": 1.02},
    "colossal_guardian":{"torso_w": 1.18, "torso_d": 1.12, "arm": 1.14, "leg": 1.10, "head": 1.02},
    "monk_heavy":       {"torso_w": 1.10, "torso_d": 1.12, "arm": 1.06, "leg": 1.04, "head": 1.02},
}


def ensure_uv_layer(bm):
    return bm.loops.layers.uv.verify()


def assign_zone_uv(bm, faces, zone_name):
    uv_layer = ensure_uv_layer(bm)
    u0, u1, v0, v1 = UV_ZONES[zone_name]
    verts = {v for f in faces for v in f.verts}
    if not verts:
        return
    xs = [v.co.x for v in verts]
    zs = [v.co.z for v in verts]
    dx = max(1e-4, max(xs) - min(xs))
    dz = max(1e-4, max(zs) - min(zs))
    x0, z0 = min(xs), min(zs)
    for f in faces:
        for loop in f.loops:
            co = loop.vert.co
            tx = max(0.0, min(1.0, (co.x - x0) / dx))
            ty = max(0.0, min(1.0, (co.z - z0) / dz))
            loop[uv_layer].uv = (u0 + tx * (u1 - u0), v0 + ty * (v1 - v0))


def assign_full_uv(bm, faces, u_range=(0.0, 1.0), v_range=(0.0, 1.0)):
    """Map faces directly onto a full dedicated texture (used for crisp 2D Roblox face decal)."""
    uv_layer = ensure_uv_layer(bm)
    verts = {v for f in faces for v in f.verts}
    if not verts:
        return
    xs = [v.co.x for v in verts]
    zs = [v.co.z for v in verts]
    dx = max(1e-4, max(xs) - min(xs))
    dz = max(1e-4, max(zs) - min(zs))
    x0, z0 = min(xs), min(zs)
    for f in faces:
        for loop in f.loops:
            co = loop.vert.co
            tx = max(0.0, min(1.0, (co.x - x0) / dx))
            ty = max(0.0, min(1.0, (co.z - z0) / dz))
            loop[uv_layer].uv = (
                u_range[0] + tx * (u_range[1] - u_range[0]),
                v_range[0] + ty * (v_range[1] - v_range[0]),
            )


def add_r6_box(bm, center, size, bevel=0.018, segs=2, zone="primary", mat_index=0, rot=(0, 0, 0), smooth=True):
    """Create a clean, smooth-beveled Roblox R6 part block."""
    sx, sy, sz = size
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    for v in verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    edges = list({e for v in verts for e in v.link_edges})
    if bevel > 0.0:
        b_ret = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=min(bevel, min(sx, sy, sz) * 0.28),
            segments=segs,
            affect="EDGES",
            clamp_overlap=True,
        )
        new_verts = {v for v in b_ret["verts"] if v.is_valid}
        all_verts = [v for v in (set(verts) | new_verts) if v.is_valid]
    else:
        all_verts = [v for v in verts if v.is_valid]

    if any(abs(a) > 1e-5 for a in rot):
        rm = Euler(rot).to_matrix()
        for v in all_verts:
            v.co = rm @ v.co
    c_vec = Vector(center)
    for v in all_verts:
        v.co += c_vec

    faces = list({f for v in all_verts for f in v.link_faces if f.is_valid})
    for f in faces:
        f.material_index = mat_index
        f.smooth = smooth
    assign_zone_uv(bm, faces, zone)
    return faces


def add_r6_cyl(bm, center, radius, depth, verts_n=20, bevel=0.0, zone="primary", mat_index=0, rot=(0, 0, 0), smooth=True):
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=verts_n,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    vs = [v for v in ret["verts"] if v.is_valid]
    if bevel > 0.0:
        cap_edges = [e for e in {e for v in vs for e in v.link_edges} if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            b_ret = bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=3, affect="EDGES", clamp_overlap=True)
            vs = [v for v in (set(vs) | set(b_ret["verts"])) if v.is_valid]
    if any(abs(a) > 1e-5 for a in rot):
        rm = Euler(rot).to_matrix()
        for v in vs:
            v.co = rm @ v.co
    c_vec = Vector(center)
    for v in vs:
        v.co += c_vec
    faces = list({f for v in vs for f in v.link_faces if f.is_valid})
    for f in faces:
        f.material_index = mat_index
        f.smooth = smooth
    assign_zone_uv(bm, faces, zone)
    return faces


def add_hair_spike(bm, base_pos, tip_pos, r_base=0.055, segs=6, zone="hair", mat_index=0):
    """Chunky, clean stylized Roblox UGC anime hair spike."""
    b = Vector(base_pos)
    t = Vector(tip_pos)
    axis = t - b
    length = axis.length
    if length < 1e-4:
        return []
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=True,
        segments=segs,
        radius1=r_base,
        radius2=r_base * 0.10,
        depth=length,
    )
    vs = ret["verts"]
    quat = Vector((0, 0, 1)).rotation_difference(axis.normalized())
    rm = quat.to_matrix()
    mid = (b + t) * 0.5
    for v in vs:
        v.co = rm @ v.co + mid
    faces = list({f for v in vs for f in v.link_faces})
    for f in faces:
        f.material_index = mat_index
        f.smooth = True
    assign_zone_uv(bm, faces, zone)
    return faces


def get_r6_metrics(spec):
    hs = spec.get("height_scale", 1.0)
    bp = BUILD_PROFILES.get(spec.get("build", "heroic_lean"), BUILD_PROFILES["heroic_lean"])
    # Classic Roblox R6 proportions (Z-up, facing -Y)
    # 1 stud ~= 0.28m -> Leg = 2 studs (0.56), Torso = 2x2x1 (0.56x0.56x0.28), Head = 1.2x1.2x1.2 (~0.34)
    # Slightly scaled up cleanly so silhouettes read heroically in Roblox & previews
    leg_h = 0.62 * hs
    hip_z = leg_h
    torso_bot_z = hip_z
    torso_h = 0.60 * hs
    torso_top_z = torso_bot_z + torso_h
    torso_w = 0.58 * hs * bp["torso_w"]
    torso_d = 0.30 * hs * bp["torso_d"]
    arm_w = 0.27 * hs * bp["arm"]
    arm_d = 0.27 * hs * bp["arm"]
    arm_h = 0.58 * hs
    leg_w = 0.275 * hs * bp["leg"]
    leg_d = 0.275 * hs * bp["leg"]
    head_r = 0.195 * hs * bp["head"]
    head_h = 0.36 * hs * bp["head"]
    neck_z = torso_top_z + 0.01 * hs
    head_center_z = neck_z + head_h * 0.48
    shoulder_x = torso_w * 0.5 + arm_w * 0.5 + 0.008 * hs
    shoulder_z = torso_top_z - 0.02 * hs
    hip_x = leg_w * 0.5 + 0.006 * hs
    return {
        "hs": hs,
        "bp": bp,
        "hip_z": hip_z,
        "torso_bot_z": torso_bot_z,
        "torso_top_z": torso_top_z,
        "torso_w": torso_w,
        "torso_d": torso_d,
        "torso_h": torso_h,
        "arm_w": arm_w,
        "arm_d": arm_d,
        "arm_h": arm_h,
        "leg_w": leg_w,
        "leg_d": leg_d,
        "leg_h": leg_h,
        "head_r": head_r,
        "head_h": head_h,
        "neck_z": neck_z,
        "head_center_z": head_center_z,
        "shoulder_x": shoulder_x,
        "shoulder_z": shoulder_z,
        "hip_x": hip_x,
        "total_height": head_center_z + head_h * 0.55,
    }


def _finish_obj(bm, name, materials, collection):
    mesh = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    for mat in materials:
        obj.data.materials.append(mat)
    return obj


def build_roblox_head(spec, m, materials, collection, face_mat_idx=None):
    """Build iconic smooth rounded Roblox R6 head + crisp 2D anime face decal + stylized hair & accessories."""
    bm = bmesh.new()
    hs = m["hs"]
    cz = m["head_center_z"]
    r = m["head_r"]
    h = m["head_h"]
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0
    mat_emiss = 2 if len(materials) > 2 else mat_accent

    # Iconic Roblox rounded cylinder-bevel head!
    add_r6_cyl(bm, (0, 0, cz), r, h, verts_n=28, bevel=r * 0.30, zone="skin", mat_index=mat_main, smooth=True)

    # Curved front face decal panel (sits 0.004m in front of cylinder, facing -Y)
    if face_mat_idx is not None:
        uv_layer = ensure_uv_layer(bm)
        segs_u = 10
        segs_v = 6
        arc_half = math.radians(48)
        fv_grid = []
        r_face = r + 0.003 * hs
        z_bot = cz - h * 0.34
        z_top = cz + h * 0.34
        for j in range(segs_v + 1):
            tv = j / segs_v
            z = z_bot + tv * (z_top - z_bot)
            row = []
            for i in range(segs_u + 1):
                tu = i / segs_u
                ang = -arc_half + tu * (2.0 * arc_half)
                # -Y is front: x = sin(ang), y = -cos(ang)
                x = math.sin(ang) * r_face
                y = -math.cos(ang) * r_face
                row.append(bm.verts.new((x, y, z)))
            fv_grid.append(row)
        face_faces = []
        for j in range(segs_v):
            for i in range(segs_u):
                f = bm.faces.new((fv_grid[j][i], fv_grid[j][i + 1], fv_grid[j + 1][i + 1], fv_grid[j + 1][i]))
                f.material_index = face_mat_idx
                f.smooth = True
                face_faces.append(f)
                # Direct UV mapping for crisp non-flipped face decal
                u0, u1 = i / segs_u, (i + 1) / segs_u
                v0, v1 = j / segs_v, (j + 1) / segs_v
                loops = f.loops
                loops[0][uv_layer].uv = (u0, v0)
                loops[1][uv_layer].uv = (u1, v0)
                loops[2][uv_layer].uv = (u1, v1)
                loops[3][uv_layer].uv = (u0, v1)

    # Stylized Roblox Hair Cap (sits cleanly over top & back of head)
    style = spec.get("hair_style", "spiky_short")
    rng = random.Random(sum(ord(c) for c in spec["id"]))
    is_bald = style in ("bald_monk", "bald_helmet", "none")

    if not is_bald:
        # Clean rounded hair crown
        add_r6_cyl(bm, (0, r * 0.08, cz + h * 0.24), r * 1.12, h * 0.56, verts_n=20, bevel=r * 0.20, zone="hair", mat_index=mat_main)
        # Back hair shell
        add_r6_box(bm, (0, r * 0.62, cz + h * 0.02), (r * 2.02, r * 0.90, h * 0.95), bevel=r * 0.24, zone="hair", mat_index=mat_main)
        # Front bangs (clean chunky Roblox anime locks framed cleanly above eyes)
        bang_count = 5
        for i in range(bang_count):
            t = (i / (bang_count - 1)) * 2.0 - 1.0
            bx = t * r * 0.72
            bz = cz + h * 0.44
            tip_x = bx + t * r * 0.10
            tip_z = cz + h * (0.16 if abs(t) < 0.5 else 0.04)
            add_hair_spike(bm, (bx, -r * 0.78, bz), (tip_x, -r * 1.10, tip_z), r_base=r * 0.30, segs=6, zone="hair")

        # Side hair locks framing face
        for side in (-1, 1):
            add_hair_spike(bm, (side * r * 0.92, -r * 0.35, cz + h * 0.22),
                           (side * r * 1.04, -r * 0.68, cz - h * 0.32), r_base=r * 0.26, segs=6, zone="hair")

        # Distinct style silhouettes
        if any(k in style for k in ("spiky", "wild", "void")):
            for i in range(9):
                ang = (i / 9.0) * 2.0 * math.pi
                bx = math.cos(ang) * r * 0.72
                by = math.sin(ang) * r * 0.65 + r * 0.15
                bz = cz + h * 0.34
                tx = bx * 1.65 + rng.uniform(-0.02, 0.02) * hs
                ty = by * 1.55 + r * 0.22
                tz = bz + r * rng.uniform(0.65, 1.18)
                add_hair_spike(bm, (bx, by, bz), (tx, ty, tz), r_base=r * 0.34, segs=5, zone="hair")
            if "bells" in style:
                # Kenpachi's golden hair tip bells!
                for side in (-1, 1):
                    add_r6_cyl(bm, (side * r * 1.18, r * 0.25, cz + h * 0.44), r * 0.13, r * 0.18, verts_n=10, zone="accent", mat_index=mat_accent)
        elif any(k in style for k in ("long", "noble", "flowing", "swept")):
            # Long flowing anime hair block in back
            add_r6_box(bm, (0, r * 0.88, cz - h * 0.56), (r * 1.98, r * 0.56, h * 1.38), bevel=r * 0.20, zone="hair", mat_index=mat_main)
            for i in range(5):
                t = (i / 4.0) * 2.0 - 1.0
                add_hair_spike(bm, (t * r * 0.72, r * 0.85, cz - h * 0.90),
                               (t * r * 0.78, r * 1.02, cz - h * 1.48), r_base=r * 0.26, segs=6, zone="hair")
            if "kenseikan" in style:
                # Byakuya's iconic white noble hairpiece
                add_r6_box(bm, (0, -r * 0.18, cz + h * 0.58), (r * 0.42, r * 0.28, r * 0.36), bevel=r * 0.06, zone="secondary", mat_index=mat_main)
        elif "mane" in style:
            for i in range(10):
                ang = (i / 10.0) * 2.0 * math.pi
                add_hair_spike(bm, (math.cos(ang) * r * 0.82, math.sin(ang) * r * 0.72, cz + h * 0.18),
                               (math.cos(ang) * r * 1.45, math.sin(ang) * r * 1.35, cz - h * 0.28),
                               r_base=r * 0.38, segs=6, zone="hair")

    # Iconic headgear & head accessories
    if spec.get("has_hat") == "bucket_striped" or "Urahara" in spec["id"]:
        # Urahara's iconic green-white bucket hat
        add_r6_cyl(bm, (0, 0, cz + h * 0.52), r * 1.48, h * 0.14, verts_n=24, bevel=0.015 * hs, zone="primary", mat_index=mat_main)
        add_r6_cyl(bm, (0, 0, cz + h * 0.72), r * 1.06, h * 0.40, verts_n=20, bevel=0.02 * hs, zone="secondary", mat_index=mat_main)

    if spec.get("has_horns"):
        for side in (-1, 1):
            base = (side * r * 0.78, -r * 0.10, cz + h * 0.40)
            mid = (side * r * 1.55, -r * 0.22, cz + h * 0.80)
            tip = (side * r * 1.25, -r * 0.48, cz + h * 1.28)
            add_hair_spike(bm, base, mid, r_base=r * 0.26, segs=7, zone="secondary", mat_index=mat_accent)
            add_hair_spike(bm, mid, tip, r_base=r * 0.18, segs=7, zone="accent", mat_index=mat_accent)

    if spec.get("has_rift_crown") or spec.get("has_crown"):
        for i in range(6):
            ang = math.radians(-70 + i * 28)
            bx = math.sin(ang) * r * 1.02
            by = -math.cos(ang) * r * 0.96
            add_hair_spike(bm, (bx, by, cz + h * 0.50), (bx * 1.18, by * 1.12, cz + h * 1.12),
                           r_base=r * 0.14, segs=5, zone="energy" if spec.get("has_rift_crown") else "accent",
                           mat_index=mat_emiss if spec.get("has_rift_crown") else mat_accent)

    if spec.get("has_hollow_mask"):
        # Clean stylized white Hollow skull mask covering forehead/eyes
        add_r6_box(bm, (0, -r * 0.94, cz + h * 0.18), (r * 1.58, r * 0.34, h * 0.48), bevel=r * 0.08, zone="secondary", mat_index=mat_main)

    return _finish_obj(bm, "Head_mesh", materials, collection)


def build_roblox_torso(spec, m, materials, collection):
    """Build classic smooth-beveled Roblox R6 Torso + outfits, scarf, haori, cape, wings, pauldrons."""
    bm = bmesh.new()
    hs = m["hs"]
    tw, td, th = m["torso_w"], m["torso_d"], m["torso_h"]
    tz = (m["torso_bot_z"] + m["torso_top_z"]) * 0.5
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0
    mat_emiss = 2 if len(materials) > 2 else mat_accent

    # Classic Roblox R6 Torso Block!
    add_r6_box(bm, (0, 0, tz), (tw, td, th), bevel=0.022 * hs, segs=2, zone="primary", mat_index=mat_main)

    # Clean layered lapel / collar V-trim
    outfit = spec.get("outfit", "")
    if "haori" in outfit or spec.get("has_haori"):
        # Crisp white/secondary Captain Haori open jacket sides
        for side in (-1, 1):
            add_r6_box(bm, (side * tw * 0.32, -td * 0.06, tz), (tw * 0.42, td * 1.12, th * 1.02),
                       bevel=0.016 * hs, zone="secondary", mat_index=mat_main)
        # Clean obi sash belt
        add_r6_box(bm, (0, 0, m["torso_bot_z"] + th * 0.12), (tw * 1.08, td * 1.14, th * 0.17),
                   bevel=0.016 * hs, zone="secondary", mat_index=mat_main)
    else:
        # Clean diagonal/center trim stripe
        add_r6_box(bm, (0, -td * 0.51, tz + th * 0.08), (tw * 0.24, 0.03 * hs, th * 0.72),
                   bevel=0.008 * hs, zone="secondary", mat_index=mat_main)
        # Clean waist belt + buckle
        add_r6_box(bm, (0, 0, m["torso_bot_z"] + th * 0.11), (tw * 1.06, td * 1.12, th * 0.15),
                   bevel=0.014 * hs, zone="accent", mat_index=mat_accent)
        add_r6_box(bm, (0, -td * 0.58, m["torso_bot_z"] + th * 0.11), (tw * 0.22, 0.04 * hs, th * 0.18),
                   bevel=0.010 * hs, zone="accent", mat_index=mat_accent)

    # High collar (Aizen, Grimmjow, Yhwach, etc.)
    if spec.get("has_high_collar"):
        add_r6_box(bm, (0, td * 0.10, m["torso_top_z"] + 0.07 * hs), (tw * 0.76, td * 0.92, 0.18 * hs),
                   bevel=0.018 * hs, zone="primary", mat_index=mat_main)

    # Byakuya's iconic scarf
    if spec.get("has_scarf"):
        add_r6_box(bm, (0, 0, m["torso_top_z"] + 0.03 * hs), (tw * 0.92, td * 1.18, 0.12 * hs),
                   bevel=0.025 * hs, zone="secondary", mat_index=mat_accent)
        add_r6_box(bm, (tw * 0.28, td * 0.62, tz + th * 0.04), (0.14 * hs, 0.06 * hs, th * 0.92),
                   bevel=0.014 * hs, zone="secondary", mat_index=mat_accent)

    # Hogyoku orb on chest
    if spec.get("has_hogyoku_orb"):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.068 * hs)
        for v in ret["verts"]:
            v.co += Vector((0, -td * 0.56, tz + th * 0.16))
        faces = list({f for v in ret["verts"] for f in v.link_faces})
        for f in faces:
            f.material_index = mat_emiss
            f.smooth = True
        assign_zone_uv(bm, faces, "energy")

    # Hollow hole on chest
    if spec.get("has_hollow_hole"):
        add_r6_cyl(bm, (0, -td * 0.52, tz + th * 0.12), 0.065 * hs, 0.03 * hs, verts_n=16,
                   zone="accent", mat_index=mat_accent, rot=(math.pi * 0.5, 0, 0))

    # Shoulder Pauldrons
    if spec.get("has_pauldrons"):
        for side in (-1, 1):
            add_r6_box(bm, (side * (tw * 0.58), 0, m["torso_top_z"] + 0.02 * hs),
                       (0.28 * hs, td * 1.24, 0.18 * hs), bevel=0.028 * hs,
                       zone="accent", mat_index=mat_accent, rot=(0, side * 0.20, 0))

    # Cape / Mantle
    if spec.get("has_cape") or spec.get("has_shadow_mantle"):
        add_r6_box(bm, (0, td * 0.58, tz - th * 0.26), (tw * 1.12, 0.07 * hs, th * 1.48),
                   bevel=0.020 * hs, zone="secondary", mat_index=mat_main, rot=(0.12, 0, 0))

    # Seraph Wings (Aizen Hogyoku)
    if spec.get("has_seraph_wings"):
        for side in (-1, 1):
            for k in range(3):
                ang = side * (0.35 + k * 0.28)
                add_r6_box(bm, (side * (0.48 + k * 0.14) * hs, td * 0.72, tz + (0.28 - k * 0.14) * hs),
                           (0.68 * hs, 0.045 * hs, 0.16 * hs), bevel=0.015 * hs,
                           zone="energy" if k == 0 else "secondary",
                           mat_index=mat_emiss if k == 0 else mat_main,
                           rot=(0.08, -ang, side * 0.12))

    # Bat Wings (Ulquiorra Segunda Etapa)
    if spec.get("has_bat_wings"):
        for side in (-1, 1):
            add_r6_box(bm, (side * 0.62 * hs, td * 0.76, tz + 0.24 * hs),
                       (0.95 * hs, 0.055 * hs, 0.42 * hs), bevel=0.020 * hs,
                       zone="primary", mat_index=mat_main, rot=(0.14, -side * 0.34, side * 0.10))
            add_r6_box(bm, (side * 0.92 * hs, td * 0.84, tz + 0.08 * hs),
                       (0.56 * hs, 0.045 * hs, 0.34 * hs), bevel=0.018 * hs,
                       zone="primary", mat_index=mat_main, rot=(0.16, -side * 0.56, side * 0.18))

    # Floating Rift Shards (Rift Sovereign)
    if spec.get("has_floating_shards"):
        for side in (-1, 1):
            for k in range(2):
                add_r6_box(bm, (side * (0.62 + k * 0.18) * hs, td * 0.62, tz + (0.34 - k * 0.30) * hs),
                           (0.11 * hs, 0.07 * hs, 0.36 * hs), bevel=0.018 * hs,
                           zone="energy", mat_index=mat_emiss, rot=(0.15, side * 0.28, 0.2))

    # Fur pelt (Grand Fisher)
    if spec.get("has_fur_pelt"):
        add_r6_box(bm, (0, 0, m["torso_top_z"] + 0.02 * hs), (tw * 1.24, td * 1.32, 0.16 * hs),
                   bevel=0.040 * hs, zone="secondary", mat_index=mat_main)

    # Tail (Ulquiorra / Grand Fisher)
    if spec.get("has_tail"):
        add_r6_cyl(bm, (0, td * 1.05, m["torso_bot_z"] - 0.12 * hs), 0.042 * hs, 0.62 * hs, verts_n=10,
                   zone="primary", mat_index=mat_main, rot=(0.95, 0, 0))

    return _finish_obj(bm, "Torso_mesh", materials, collection)


def build_roblox_arm(spec, m, materials, collection, side=1):
    """Build classic smooth-beveled Roblox R6 Arm (no creepy sculpted fingers!)."""
    bm = bmesh.new()
    hs = m["hs"]
    aw, ad, ah = m["arm_w"], m["arm_d"], m["arm_h"]
    sx = side * m["shoulder_x"]
    az = m["torso_top_z"] - ah * 0.5
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0

    # Upper sleeve / main R6 arm block
    add_r6_box(bm, (sx, 0, az + ah * 0.12), (aw, ad, ah * 0.76), bevel=0.020 * hs, segs=2, zone="primary", mat_index=mat_main)
    # Clean blocky Roblox hand / wrist section (skin tone)
    add_r6_box(bm, (sx, 0, az - ah * 0.36), (aw * 0.98, ad * 0.98, ah * 0.28), bevel=0.022 * hs, segs=2, zone="skin", mat_index=mat_main)
    # Clean cuff accent band
    add_r6_box(bm, (sx, 0, az - ah * 0.22), (aw * 1.08, ad * 1.08, ah * 0.08), bevel=0.012 * hs, segs=2, zone="accent", mat_index=mat_accent)

    name = "RightArm_mesh" if side == 1 else "LeftArm_mesh"
    return _finish_obj(bm, name, materials, collection)


def build_roblox_leg(spec, m, materials, collection, side=1):
    """Build classic smooth-beveled Roblox R6 Leg with crisp pants & boot cuff."""
    bm = bmesh.new()
    hs = m["hs"]
    lw, ld, lh = m["leg_w"], m["leg_d"], m["leg_h"]
    lx = side * m["hip_x"]
    lz = lh * 0.5
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0

    # Main R6 leg block
    add_r6_box(bm, (lx, 0, lz + lh * 0.08), (lw, ld, lh * 0.84), bevel=0.020 * hs, segs=2, zone="secondary", mat_index=mat_main)
    # Clean stylized boot / sandal bottom block
    add_r6_box(bm, (lx, -0.015 * hs, lh * 0.09), (lw * 1.04, ld * 1.12, lh * 0.18), bevel=0.020 * hs, segs=2, zone="primary", mat_index=mat_accent)

    name = "RightLeg_mesh" if side == 1 else "LeftLeg_mesh"
    return _finish_obj(bm, name, materials, collection)


def build_roblox_weapon(spec, m, materials, collection):
    """Build clean, bold Roblox anime weapon attached naturally at right hand."""
    bm = bmesh.new()
    hs = m["hs"]
    wtype = spec.get("weapon", "katana")
    wname = spec.get("weapon_name", f"{spec['id']}_Weapon")
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0
    mat_emiss = 2 if len(materials) > 2 else mat_accent

    # Handle along +Z (origin at grip center for clean RightGripAttachment)
    if any(k in wtype for k in ("staff", "lanza", "spear")):
        length = 1.65 * hs
        add_r6_cyl(bm, (0, 0, length * 0.18), 0.026 * hs, length, verts_n=10, zone="accent", mat_index=mat_accent)
        # Bold anime tip
        add_hair_spike(bm, (0, 0, length * 0.65), (0, 0, length * 0.98), r_base=0.075 * hs, segs=4,
                       zone="energy", mat_index=mat_emiss)
    elif any(k in wtype for k in ("greatsword", "cleaver", "broadsword")):
        # Thick iconic anime greatsword / notched cleaver
        add_r6_cyl(bm, (0, 0, -0.10 * hs), 0.028 * hs, 0.34 * hs, verts_n=10, zone="primary", mat_index=mat_main)
        add_r6_box(bm, (0, 0, 0.09 * hs), (0.24 * hs, 0.07 * hs, 0.055 * hs), bevel=0.012 * hs, zone="accent", mat_index=mat_accent)
        add_r6_box(bm, (0, 0, 0.68 * hs), (0.17 * hs, 0.042 * hs, 1.14 * hs), bevel=0.012 * hs,
                   zone="energy" if "rift" in wtype or "reishi" in wtype else "weapon",
                   mat_index=mat_emiss if ("rift" in wtype or "reishi" in wtype) else mat_accent)
        add_hair_spike(bm, (0, 0, 1.24 * hs), (0, 0, 1.48 * hs), r_base=0.085 * hs, segs=4,
                       zone="energy" if "rift" in wtype or "reishi" in wtype else "weapon",
                       mat_index=mat_emiss if ("rift" in wtype or "reishi" in wtype) else mat_accent)
    else:
        # Clean bold Roblox anime katana / rapier / blade
        add_r6_cyl(bm, (0, 0, -0.09 * hs), 0.024 * hs, 0.30 * hs, verts_n=10, zone="primary", mat_index=mat_main)
        add_r6_box(bm, (0, 0, 0.08 * hs), (0.15 * hs, 0.09 * hs, 0.032 * hs), bevel=0.008 * hs, zone="accent", mat_index=mat_accent)
        add_r6_box(bm, (0, 0, 0.58 * hs), (0.062 * hs, 0.024 * hs, 0.98 * hs), bevel=0.006 * hs, zone="weapon", mat_index=mat_accent)
        add_hair_spike(bm, (0, 0, 1.06 * hs), (0, 0, 1.22 * hs), r_base=0.032 * hs, segs=4, zone="weapon", mat_index=mat_accent)

    # Position naturally in right hand angled forward-up (heroic Roblox idle grip!)
    obj = _finish_obj(bm, wname, materials, collection)
    obj.location = Vector((m["shoulder_x"] + 0.02 * hs, -0.05 * hs, m["torso_bot_z"] + 0.05 * hs))
    obj.rotation_euler = Euler((math.radians(-62), math.radians(24), math.radians(-24)))
    return obj
