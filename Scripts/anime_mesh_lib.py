#!/usr/bin/env python3
"""High-quality stylized Anime 3D procedural geometry builder for Blender 4.0 (Soul Slayers Batch 2)."""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

# UV zones matching generate_textures.py (Blender UV origin = bottom-left)
UV_ZONES = {
    "primary": (0.03, 0.47, 0.53, 0.97),
    "secondary": (0.53, 0.97, 0.53, 0.97),
    "skin": (0.03, 0.47, 0.27, 0.47),
    "hair": (0.03, 0.47, 0.03, 0.23),
    "accent": (0.53, 0.97, 0.27, 0.47),
    "weapon": (0.53, 0.73, 0.03, 0.23),
    "energy": (0.78, 0.97, 0.03, 0.23),
}

BUILD_PROFILES = {
    "heroic_lean":      {"shoulder": 1.00, "chest": 1.00, "waist": 0.92, "arm": 0.96, "leg": 1.00, "head": 1.00},
    "broad_regal":      {"shoulder": 1.16, "chest": 1.12, "waist": 1.02, "arm": 1.08, "leg": 1.08, "head": 0.99},
    "slender_predator": {"shoulder": 0.92, "chest": 0.92, "waist": 0.82, "arm": 0.88, "leg": 0.94, "head": 1.00},
    "muscular_giant":   {"shoulder": 1.24, "chest": 1.20, "waist": 1.06, "arm": 1.22, "leg": 1.14, "head": 0.96},
    "athletic_sharp":   {"shoulder": 1.04, "chest": 1.02, "waist": 0.90, "arm": 1.02, "leg": 1.02, "head": 1.00},
    "armored_titan":    {"shoulder": 1.28, "chest": 1.22, "waist": 1.08, "arm": 1.20, "leg": 1.16, "head": 0.95},
    "monster_broad":    {"shoulder": 1.32, "chest": 1.28, "waist": 1.12, "arm": 1.28, "leg": 1.18, "head": 1.04},
    "colossal_guardian":{"shoulder": 1.38, "chest": 1.34, "waist": 1.24, "arm": 1.34, "leg": 1.28, "head": 1.02},
    "monk_heavy":       {"shoulder": 1.20, "chest": 1.24, "waist": 1.28, "arm": 1.16, "leg": 1.14, "head": 1.04},
}


def ensure_uv_layer(bm):
    uv_layer = bm.loops.layers.uv.verify()
    return uv_layer


def assign_zone_uv(bm, faces, zone_name, mode="planar_y"):
    uv_layer = ensure_uv_layer(bm)
    u0, u1, v0, v1 = UV_ZONES[zone_name]
    verts = {v for f in faces for v in f.verts}
    if not verts:
        return
    xs = [v.co.x for v in verts]
    ys = [v.co.y for v in verts]
    zs = [v.co.z for v in verts]
    dx = max(1e-4, max(xs) - min(xs))
    dy = max(1e-4, max(ys) - min(ys))
    dz = max(1e-4, max(zs) - min(zs))
    x0, y0, z0 = min(xs), min(ys), min(zs)
    for f in faces:
        for loop in f.loops:
            co = loop.vert.co
            if mode == "planar_y":
                tx = (co.x - x0) / dx
                ty = (co.z - z0) / dz
            else:
                tx = (co.x - x0 + co.y - y0) / (dx + dy)
                ty = (co.z - z0) / dz
            # Keep safe padding away from quadrant seam
            loop[uv_layer].uv = (u0 + tx * (u1 - u0), v0 + ty * (v1 - v0))


def assign_face_front_uv(bm, faces, zone_name="skin"):
    """Map front of face onto the eye/mouth region of Q3 (only used if planar texture face desired)."""
    uv_layer = ensure_uv_layer(bm)
    u0, u1, v0, v1 = UV_ZONES[zone_name]
    # Use upper-center clean skin patch for side/back, subtle gradient
    for f in faces:
        for loop in f.loops:
            loop[uv_layer].uv = (u0 + 0.04, v0 + 0.08)


def loft_rings(bm, rings, closed_caps=True, zone="primary", mat_index=0):
    """Connect list of vertex rings (each ring = list of Vector of equal length)."""
    n_rings = len(rings)
    n_seg = len(rings[0])
    v_rings = []
    for ring in rings:
        v_rings.append([bm.verts.new(p) for p in ring])
    created_faces = []
    for r in range(n_rings - 1):
        r0 = v_rings[r]
        r1 = v_rings[r + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            try:
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index = mat_index
                f.smooth = True
                created_faces.append(f)
            except ValueError:
                pass
    if closed_caps and n_seg >= 3:
        try:
            f_bot = bm.faces.new(list(reversed(v_rings[0])))
            f_bot.material_index = mat_index
            f_bot.smooth = True
            created_faces.append(f_bot)
        except ValueError:
            pass
        try:
            f_top = bm.faces.new(v_rings[-1])
            f_top.material_index = mat_index
            f_top.smooth = True
            created_faces.append(f_top)
        except ValueError:
            pass
    assign_zone_uv(bm, created_faces, zone)
    return created_faces


def ellipse_ring(center, rx, ry, segs=16, tilt_x=0.0, tilt_y=0.0, dent_front=0.0, flatten_back=0.0):
    pts = []
    cx, cy, cz = center
    rot = Euler((tilt_x, tilt_y, 0.0)).to_matrix()
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        x = math.cos(a) * rx
        y = math.sin(a) * ry
        if y < 0 and dent_front != 0.0:
            y *= (1.0 - dent_front * abs(math.cos(a * 0.5)))
        if y > 0 and flatten_back != 0.0:
            y *= (1.0 - flatten_back)
        p = rot @ Vector((x, y, 0.0)) + Vector((cx, cy, cz))
        pts.append(p)
    return pts


def add_swept_strand(bm, points, radii, width_scale=1.0, segs=8, zone="hair", mat_index=0, flatten_normal=None):
    """Build a smooth tapered curved lock/horn/ribbon/tendril along a 3D spine."""
    rings = []
    n = len(points)
    for i, p in enumerate(points):
        if i == 0:
            tangent = (points[1] - points[0]).normalized()
        elif i == n - 1:
            tangent = (points[-1] - points[-2]).normalized()
        else:
            tangent = (points[i + 1] - points[i - 1]).normalized()
        if tangent.length < 1e-6:
            tangent = Vector((0, 0, 1))
        ref = flatten_normal if flatten_normal is not None else Vector((0, 1, 0))
        if abs(tangent.dot(ref)) > 0.92:
            ref = Vector((1, 0, 0))
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()
        rad = max(0.002, radii[i])
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            offset = side * (math.cos(a) * rad * width_scale) + up * (math.sin(a) * rad * 0.58)
            ring.append(p + offset)
        rings.append(ring)
    return loft_rings(bm, rings, closed_caps=True, zone=zone, mat_index=mat_index)


def add_uv_sphere(bm, center, rx, ry, rz, segs=16, rings=12, zone="skin", mat_index=0):
    ret = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    verts = ret["verts"]
    for v in verts:
        v.co = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz)) + Vector(center)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_index
        f.smooth = True
    assign_zone_uv(bm, faces, zone)
    return faces, verts


def add_sculpted_box(bm, center, sx, sy, sz, bevel=0.015, segs=2, zone="accent", mat_index=0, rot_euler=None):
    mat = Matrix.Translation(center)
    if rot_euler is not None:
        mat = mat @ Euler(rot_euler).to_matrix().to_4x4()
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    edges = list({e for v in verts for e in v.link_edges})
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segs, affect='EDGES', clamp_overlap=True)
    faces = list({f for v in verts if v.is_valid for f in v.link_faces})
    for f in faces:
        f.material_index = mat_index
        f.smooth = True
    assign_zone_uv(bm, faces, zone)
    return faces


def finalize_bmesh_object(bm, name, materials, collection, target_obj_origin=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    for m in materials:
        obj.data.materials.append(m)
    for poly in obj.data.polygons:
        poly.use_smooth = True

    if target_obj_origin is not None:
        # Shift vertices so object origin sits cleanly at R6 joint pivot
        delta = Vector(target_obj_origin)
        for v in obj.data.vertices:
            v.co -= delta
        obj.location = delta
    return obj


# ==============================================================================
# R6 CHARACTER PART BUILDERS
# ==============================================================================

def get_r6_metrics(spec):
    hs = spec.get("height_scale", 1.0)
    bp = BUILD_PROFILES.get(spec.get("build", "heroic_lean"), BUILD_PROFILES["heroic_lean"])
    # Approximate Roblox R6 proportions in meters (Z-up, facing -Y)
    hip_z = 0.88 * hs
    torso_bot_z = hip_z
    torso_top_z = torso_bot_z + 0.56 * hs
    neck_z = torso_top_z + 0.04 * hs
    head_center_z = neck_z + 0.19 * hs
    shoulder_x = 0.245 * hs * bp["shoulder"]
    shoulder_z = torso_top_z - 0.07 * hs
    hip_x = 0.115 * hs * bp["leg"]
    return {
        "hs": hs,
        "bp": bp,
        "hip_z": hip_z,
        "torso_bot_z": torso_bot_z,
        "torso_top_z": torso_top_z,
        "neck_z": neck_z,
        "head_center_z": head_center_z,
        "shoulder_x": shoulder_x,
        "shoulder_z": shoulder_z,
        "hip_x": hip_x,
        "total_height": head_center_z + 0.18 * hs,
    }


def build_anime_head(spec, m, materials, collection):
    """Build stylized sculpted Anime head, eyes, brows, nose, ears, hair, mask, hat, horns, beard."""
    bm = bmesh.new()
    hs = m["hs"]
    bp = m["bp"]
    cz = m["head_center_z"]
    r_head = 0.135 * hs * bp["head"]
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0
    mat_emiss = 2 if len(materials) > 2 else mat_accent

    # Neck tapering into torso
    neck_rings = [
        ellipse_ring((0, 0.005 * hs, m["torso_top_z"] - 0.04 * hs), 0.072 * hs, 0.068 * hs, segs=18),
        ellipse_ring((0, 0.002 * hs, m["neck_z"] + 0.02 * hs), 0.056 * hs, 0.056 * hs, segs=18),
        ellipse_ring((0, -0.002 * hs, m["neck_z"] + 0.09 * hs), 0.052 * hs, 0.054 * hs, segs=18),
    ]
    loft_rings(bm, neck_rings, zone="skin", mat_index=mat_main)

    # Sculpted Anime Cranium + Tapered Jaw/Chin
    head_ret = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
    h_verts = head_ret["verts"]
    for v in h_verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Slightly narrow jaw & pull chin forward (-Y is forward)
        sx = r_head * 0.94
        sy = r_head * 1.02
        sz = r_head * 1.14
        if z < -0.15:
            t = min(1.0, (-z - 0.15) / 0.85)
            sx *= (1.0 - 0.42 * t)
            if y < 0:
                y -= 0.16 * t
                sy *= (1.0 - 0.14 * t)
            else:
                sy *= (1.0 - 0.28 * t)
        if z > 0.2:
            sx *= (1.0 + 0.05 * math.sin((z - 0.2) * 2.2))
        v.co = Vector((x * sx, y * sy, cz + z * sz))
    h_faces = list({f for v in h_verts for f in v.link_faces})
    for f in h_faces:
        f.material_index = mat_main
        f.smooth = True
    assign_face_front_uv(bm, h_faces, "skin")

    # Stylized Ears
    for side in (-1, 1):
        add_uv_sphere(
            bm,
            (side * r_head * 0.92, 0.01 * hs, cz - 0.01 * hs),
            0.022 * hs, 0.032 * hs, 0.044 * hs,
            segs=10, rings=8, zone="skin", mat_index=mat_main,
        )

    # Stylized Nose bridge & tip (-Y)
    nose_pts = [
        Vector((0, -r_head * 0.94, cz + 0.015 * hs)),
        Vector((0, -r_head * 1.07, cz - 0.025 * hs)),
        Vector((0, -r_head * 0.96, cz - 0.042 * hs)),
    ]
    add_swept_strand(bm, nose_pts, [0.012 * hs, 0.014 * hs, 0.008 * hs], width_scale=0.85, segs=8, zone="skin", mat_index=mat_main)

    # Anime Eyes (layered recessed sclera + iris + glossy highlight)
    eye_z = cz + 0.012 * hs
    eye_y = -r_head * 0.89
    eye_sep = r_head * 0.42
    sclera_zone = "primary" if spec.get("dark_sclera") else "accent"
    for side in (-1, 1):
        if spec.get("has_eyepatch") and side == 1:
            # Kenpachi's eyepatch strap & patch
            add_uv_sphere(bm, (side * eye_sep * 0.95, eye_y - 0.012 * hs, eye_z), 0.044 * hs, 0.022 * hs, 0.032 * hs, segs=12, rings=8, zone="primary", mat_index=mat_main)
            strap_pts = [
                Vector((side * eye_sep, eye_y - 0.01 * hs, eye_z)),
                Vector((side * r_head * 0.98, 0.0, eye_z + 0.03 * hs)),
                Vector((0, r_head * 1.02, eye_z + 0.05 * hs)),
                Vector((-side * r_head * 0.96, 0.0, eye_z + 0.03 * hs)),
            ]
            add_swept_strand(bm, strap_pts, [0.012 * hs] * 4, width_scale=0.6, segs=6, zone="primary", mat_index=mat_main)
            continue
        # Upper lash/brow arc
        brow_pts = [
            Vector((side * (eye_sep - 0.030 * hs), eye_y - 0.008 * hs, eye_z + 0.028 * hs)),
            Vector((side * eye_sep, eye_y - 0.020 * hs, eye_z + 0.036 * hs)),
            Vector((side * (eye_sep + 0.034 * hs), eye_y + 0.002 * hs, eye_z + 0.030 * hs)),
        ]
        add_swept_strand(bm, brow_pts, [0.006 * hs, 0.008 * hs, 0.005 * hs], width_scale=1.1, segs=6, zone="hair", mat_index=mat_main)
        # Sclera disc
        add_uv_sphere(bm, (side * eye_sep, eye_y - 0.005 * hs, eye_z), 0.028 * hs, 0.014 * hs, 0.017 * hs, segs=12, rings=8, zone=sclera_zone, mat_index=mat_main)
        # Iris (emissive accent for Soul King / Segunda / Rift Sovereign, crisp color for others)
        iris_mat = mat_emiss if spec.get("emission_strength", 0) > 0.6 else mat_accent
        add_uv_sphere(bm, (side * eye_sep, eye_y - 0.016 * hs, eye_z), 0.015 * hs, 0.010 * hs, 0.015 * hs, segs=10, rings=8, zone="energy", mat_index=iris_mat)

    # Mouth curve
    mouth_pts = [
        Vector((-0.026 * hs, -r_head * 0.90, cz - 0.072 * hs)),
        Vector((0.0, -r_head * 0.95, cz - 0.069 * hs)),
        Vector((0.026 * hs, -r_head * 0.90, cz - 0.072 * hs)),
    ]
    add_swept_strand(bm, mouth_pts, [0.004 * hs, 0.005 * hs, 0.004 * hs], width_scale=0.8, segs=6, zone="hair", mat_index=mat_main)

    # Glasses (Oetsu, Reishi Archivist)
    if spec.get("has_glasses"):
        for side in (-1, 1):
            gx = side * eye_sep
            pts = []
            for k in range(13):
                a = 2 * math.pi * k / 12
                pts.append(Vector((gx + math.cos(a) * 0.036 * hs, eye_y - 0.030 * hs, eye_z + math.sin(a) * 0.024 * hs)))
            add_swept_strand(bm, pts, [0.0045 * hs] * len(pts), width_scale=1.0, segs=6, zone="accent", mat_index=mat_accent)
        add_sculpted_box(bm, (0, eye_y - 0.030 * hs, eye_z + 0.004 * hs), 0.028 * hs, 0.008 * hs, 0.006 * hs, bevel=0.001, zone="accent", mat_index=mat_accent)

    # Beard & Mustache (Yhwach, Jidanbo, Ichibe)
    if spec.get("has_mustache"):
        for side in (-1, 1):
            pts = [
                Vector((0, -r_head * 0.96, cz - 0.055 * hs)),
                Vector((side * 0.048 * hs, -r_head * 0.88, cz - 0.066 * hs)),
                Vector((side * 0.088 * hs, -r_head * 0.72, cz - 0.082 * hs)),
            ]
            add_swept_strand(bm, pts, [0.015 * hs, 0.014 * hs, 0.006 * hs], width_scale=1.2, segs=8, zone="hair", mat_index=mat_main)
    if spec.get("has_beard"):
        for i in range(-3, 4):
            t = i / 3.0
            pts = [
                Vector((t * 0.065 * hs, -r_head * 0.78 + abs(t) * 0.03 * hs, cz - 0.09 * hs)),
                Vector((t * 0.058 * hs, -r_head * 0.84 + abs(t) * 0.04 * hs, cz - 0.16 * hs)),
                Vector((t * 0.042 * hs, -r_head * 0.76 + abs(t) * 0.05 * hs, cz - 0.24 * hs)),
            ]
            add_swept_strand(bm, pts, [0.020 * hs, 0.017 * hs, 0.005 * hs], width_scale=1.25, segs=8, zone="hair", mat_index=mat_main)

    # Hair Styles (unique layered sculpted anime strands per style!)
    _build_anime_hair(bm, spec, cz, r_head, hs, mat_main, mat_accent, mat_emiss)

    # Masks / Helmets / Hats / Crowns / Horns
    if spec.get("has_jaw_mask"):
        # Grimmjow jaw hollow mask fragment on right cheek
        for k in range(4):
            x = r_head * (0.35 + k * 0.18)
            y = -r_head * (0.82 - k * 0.14)
            z = cz - 0.065 * hs - k * 0.006 * hs
            add_sculpted_box(bm, (x, y, z), 0.024 * hs, 0.028 * hs, 0.042 * hs, bevel=0.004 * hs, zone="accent", mat_index=mat_accent, rot_euler=(0, 0, -0.35))
    if spec.get("has_side_helm"):
        # Ulquiorra / Hueco Scout side helmet fragment
        for side in (-1, 1):
            if side == 1 and spec["id"] == "UlquiorraCifer_BaseForm":
                continue
            pts = [
                Vector((side * r_head * 0.65, -r_head * 0.62, cz + r_head * 0.78)),
                Vector((side * r_head * 1.05, -r_head * 0.30, cz + r_head * 0.52)),
                Vector((side * r_head * 1.08, 0.08 * hs, cz + r_head * 0.36)),
                Vector((side * r_head * 0.90, 0.32 * hs, cz + r_head * 0.40)),
            ]
            add_swept_strand(bm, pts, [0.032 * hs, 0.042 * hs, 0.030 * hs, 0.012 * hs], width_scale=1.1, segs=8, zone="accent", mat_index=mat_accent)
    if spec.get("has_hollow_mask"):
        # Sculpted hollow skull mask over upper/full face
        add_uv_sphere(bm, (0, -r_head * 0.80, cz + 0.015 * hs), r_head * 0.96, r_head * 0.48, r_head * 1.04, segs=18, rings=12, zone="accent", mat_index=mat_accent)
    if spec.get("has_horns") == "curved_bull":
        for side in (-1, 1):
            pts = [
                Vector((side * r_head * 0.62, -r_head * 0.25, cz + r_head * 0.76)),
                Vector((side * r_head * 1.25, -r_head * 0.42, cz + r_head * 1.15)),
                Vector((side * r_head * 1.62, -r_head * 0.68, cz + r_head * 1.48)),
                Vector((side * r_head * 1.38, -r_head * 0.86, cz + r_head * 1.92)),
            ]
            add_swept_strand(bm, pts, [0.038 * hs, 0.030 * hs, 0.020 * hs, 0.005 * hs], width_scale=0.95, segs=10, zone="accent", mat_index=mat_accent)
    elif spec.get("has_horns") == "beast_tusks":
        for side in (-1, 1):
            pts = [
                Vector((side * r_head * 0.75, -r_head * 0.45, cz + r_head * 0.68)),
                Vector((side * r_head * 1.45, -r_head * 0.25, cz + r_head * 1.22)),
                Vector((side * r_head * 1.80, 0.05 * hs, cz + r_head * 1.65)),
            ]
            add_swept_strand(bm, pts, [0.044 * hs, 0.028 * hs, 0.006 * hs], width_scale=1.0, segs=10, zone="accent", mat_index=mat_accent)
    if spec.get("has_skull_antlers"):
        # Rudbornn Chelute iconic branching bone antlers
        for side in (-1, 1):
            main_pts = [
                Vector((side * r_head * 0.70, 0.0, cz + r_head * 0.75)),
                Vector((side * r_head * 1.55, 0.04 * hs, cz + r_head * 1.35)),
                Vector((side * r_head * 2.15, 0.10 * hs, cz + r_head * 2.10)),
                Vector((side * r_head * 1.95, 0.16 * hs, cz + r_head * 2.75)),
            ]
            add_swept_strand(bm, main_pts, [0.036 * hs, 0.028 * hs, 0.020 * hs, 0.008 * hs], width_scale=1.0, segs=10, zone="accent", mat_index=mat_accent)
            # Sub-branches
            for bi, (bx, bz) in enumerate([(1.25, 1.45), (1.75, 1.95), (1.45, 2.25)]):
                sub = [
                    Vector((side * r_head * bx, 0.04 * hs, cz + r_head * (bz - 0.15))),
                    Vector((side * r_head * (bx + 0.45 * (1 if bi % 2 == 0 else -0.6)), -0.06 * hs, cz + r_head * (bz + 0.42))),
                ]
                add_swept_strand(bm, sub, [0.018 * hs, 0.005 * hs], width_scale=1.0, segs=8, zone="accent", mat_index=mat_accent)
    if spec.get("has_rift_crown"):
        # Rift Sovereign floating faceted obsidian/void crown halo
        for k in range(7):
            a = -math.pi * 0.7 + k * (math.pi * 1.4 / 6.0)
            cx_k = math.sin(a) * r_head * 1.48
            cy_k = math.cos(a) * r_head * 0.52 + 0.06 * hs
            h_k = (0.14 if k == 3 else 0.095 if k in (2, 4) else 0.065) * hs
            add_sculpted_box(bm, (cx_k, cy_k, cz + r_head * 1.32 + h_k * 0.45), 0.032 * hs, 0.022 * hs, h_k, bevel=0.005 * hs, zone="energy", mat_index=mat_emiss, rot_euler=(0, a * 0.35, 0))
    if spec.get("has_bucket_hat"):
        # Urahara iconic striped bucket hat
        hat_rings = [
            ellipse_ring((0, 0, cz + r_head * 0.56), r_head * 1.88, r_head * 1.88, segs=28),
            ellipse_ring((0, 0, cz + r_head * 0.62), r_head * 1.40, r_head * 1.40, segs=28),
            ellipse_ring((0, 0, cz + r_head * 0.98), r_head * 1.08, r_head * 1.12, segs=28),
            ellipse_ring((0, 0, cz + r_head * 1.24), r_head * 0.90, r_head * 0.94, segs=28),
        ]
        loft_rings(bm, hat_rings, zone="primary", mat_index=mat_main)
        band_rings = [
            ellipse_ring((0, 0, cz + r_head * 0.64), r_head * 1.12, r_head * 1.16, segs=28),
            ellipse_ring((0, 0, cz + r_head * 0.78), r_head * 1.10, r_head * 1.14, segs=28),
        ]
        loft_rings(bm, band_rings, closed_caps=False, zone="accent", mat_index=mat_accent)
    if spec.get("has_officer_cap"):
        # Wandenreich peaked military cap
        cap_rings = [
            ellipse_ring((0, 0, cz + r_head * 0.68), r_head * 1.10, r_head * 1.15, segs=24),
            ellipse_ring((0, 0.01 * hs, cz + r_head * 1.06), r_head * 1.22, r_head * 1.28, segs=24),
            ellipse_ring((0, 0.02 * hs, cz + r_head * 1.18), r_head * 1.14, r_head * 1.20, segs=24),
        ]
        loft_rings(bm, cap_rings, zone="primary", mat_index=mat_main)
        # Visor brim
        add_sculpted_box(bm, (0, -r_head * 1.12, cz + r_head * 0.62), r_head * 1.68, r_head * 0.76, 0.018 * hs, bevel=0.005 * hs, zone="secondary", mat_index=mat_accent, rot_euler=(0.18, 0, 0))

    return finalize_bmesh_object(bm, "Head_mesh", materials, collection, target_obj_origin=(0, 0, m["neck_z"]))


def _build_anime_hair(bm, spec, cz, r_head, hs, mat_main, mat_accent, mat_emiss):
    style = spec.get("hair_style", "slicked_back_brown")
    rng = random.Random(sum(ord(c) for c in spec["id"]))
    if style == "bald_monk_head":
        return

    # Base hair cap hugging cranium so zero bald gaps show
    cap_ret = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
    cap_verts = cap_ret["verts"]
    keep_faces = set()
    for v in cap_verts:
        # Push slightly outside skull, pull back for hair volume
        v.co = Vector((v.co.x * r_head * 1.02, v.co.y * r_head * 1.08 + 0.016 * hs, cz + v.co.z * r_head * 1.18 + 0.018 * hs))
        if v.co.z < cz - 0.015 * hs and v.co.y < -0.02 * hs:
            v.co.z = cz + 0.04 * hs
            v.co.y += 0.05 * hs
    for v in cap_verts:
        for f in v.link_faces:
            f.material_index = mat_main
            f.smooth = True
            keep_faces.add(f)
    assign_zone_uv(bm, keep_faces, "hair")

    def strand_count_and_shape(n, length_mult, flare, sweep_back, spike_rad):
        for i in range(n):
            a = -math.pi * 0.92 + (i / max(1, n - 1)) * (math.pi * 1.84)
            sx = math.sin(a) * r_head * 0.90
            sy = -math.cos(a) * r_head * 0.80 + 0.04 * hs
            if abs(a) < 0.35:
                # Bangs frame forehead
                sy -= 0.02 * hs
                len_l = length_mult * 0.55 * rng.uniform(0.85, 1.15)
                pts = [
                    Vector((sx * 0.85, sy, cz + r_head * 1.05)),
                    Vector((sx * 0.95, sy - 0.055 * hs, cz + r_head * (0.48 - 0.25 * len_l))),
                    Vector((sx * (0.85 + flare * 0.3), sy - 0.025 * hs, cz + r_head * (0.10 - 0.45 * len_l))),
                ]
            else:
                len_l = length_mult * rng.uniform(0.82, 1.22)
                pts = [
                    Vector((sx * 0.78, sy * 0.85, cz + r_head * 1.06)),
                    Vector((sx * (1.08 + flare * 0.42), sy * (1.08 + sweep_back * 0.35), cz + r_head * (0.38 - 0.28 * len_l))),
                    Vector((sx * (1.16 + flare * 0.75), sy * (1.18 + sweep_back * 0.70) + 0.06 * hs * sweep_back, cz + r_head * (-0.30 - 1.15 * len_l))),
                    Vector((sx * (1.04 + flare * 0.90), sy * (1.20 + sweep_back * 0.85) + 0.12 * hs * sweep_back, cz + r_head * (-0.65 - 1.85 * len_l))),
                ]
            add_swept_strand(
                bm, pts,
                [spike_rad * hs, spike_rad * 0.95 * hs, spike_rad * 0.58 * hs, 0.005 * hs],
                width_scale=1.25, segs=7, zone="hair", mat_index=mat_main,
            )

    if "long_flowing" in style:
        strand_count_and_shape(22, 1.55, 0.22, 0.95, 0.036)
    elif "wild_spiky_bells" in style:
        strand_count_and_shape(24, 0.95, 0.88, 0.45, 0.038)
        # Kenpachi's golden hair bells
        for i in range(6):
            a = -math.pi * 0.7 + i * (math.pi * 1.4 / 5)
            bx = math.sin(a) * r_head * 1.68
            by = -math.cos(a) * r_head * 1.25 + 0.05 * hs
            add_uv_sphere(bm, (bx, by, cz + r_head * 0.28), 0.022 * hs, 0.022 * hs, 0.026 * hs, segs=10, rings=8, zone="accent", mat_index=mat_accent)
    elif "spiky_swept" in style or "spiky_hero" in style:
        strand_count_and_shape(22, 0.85, 0.65, 0.85, 0.034)
    elif "tattered_spiky" in style:
        strand_count_and_shape(20, 0.92, 0.45, 0.55, 0.032)
    elif "noble_straight" in style:
        strand_count_and_shape(20, 1.25, 0.14, 0.75, 0.030)
        # Byakuya Kenseikan noble hairpieces
        for hx, hz in [(0.02 * hs, cz + r_head * 1.18), (r_head * 0.72, cz + r_head * 0.35)]:
            add_sculpted_box(bm, (hx, -0.02 * hs, hz), 0.038 * hs, 0.032 * hs, 0.072 * hs, bevel=0.004 * hs, zone="accent", mat_index=mat_accent)
    elif "dreadlocks" in style:
        strand_count_and_shape(18, 1.05, 0.40, 0.65, 0.026)
    elif "neat_ponytail" in style:
        strand_count_and_shape(14, 0.48, 0.18, 0.55, 0.028)
        # Flowing back ponytail
        pt_pts = [
            Vector((0, r_head * 0.95, cz + r_head * 0.45)),
            Vector((0, r_head * 1.48, cz + r_head * 0.15)),
            Vector((0, r_head * 1.62, cz - r_head * 0.65)),
            Vector((0, r_head * 1.42, cz - r_head * 1.35)),
        ]
        add_swept_strand(bm, pt_pts, [0.042 * hs, 0.056 * hs, 0.040 * hs, 0.010 * hs], width_scale=1.1, segs=10, zone="hair", mat_index=mat_main)
    elif "mystic_silver" in style:
        strand_count_and_shape(22, 1.75, 0.18, 0.85, 0.032)
    elif "beast_mane" in style:
        strand_count_and_shape(28, 1.25, 0.92, 0.85, 0.048)
    elif "void_energy_crest" in style:
        for i in range(13):
            t = (i / 12.0) - 0.5
            pts = [
                Vector((t * r_head * 1.1, 0.02 * hs, cz + r_head * 0.95)),
                Vector((t * r_head * 1.45, 0.16 * hs, cz + r_head * (1.68 - abs(t) * 0.7))),
                Vector((t * r_head * 1.25, 0.34 * hs, cz + r_head * (2.15 - abs(t) * 1.0))),
            ]
            add_swept_strand(bm, pts, [0.034 * hs, 0.022 * hs, 0.006 * hs], width_scale=0.85, segs=7, zone="energy", mat_index=mat_emiss)
    else:
        strand_count_and_shape(18, 0.72, 0.25, 0.65, 0.032)


def build_anime_torso(spec, m, materials, collection):
    """Build sculpted torso, outfit coat/haori/armor, obi sash, pauldrons, cape, wings, hollow hole, Hogyoku."""
    bm = bmesh.new()
    hs = m["hs"]
    bp = m["bp"]
    z0 = m["torso_bot_z"]
    z1 = m["torso_top_z"]
    zh = z1 - z0
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0
    mat_emiss = 2 if len(materials) > 2 else mat_accent

    sw = 0.235 * hs * bp["shoulder"]
    cw = 0.220 * hs * bp["chest"]
    ww = 0.168 * hs * bp["waist"]
    pw = 0.185 * hs * bp["waist"]
    cd = 0.132 * hs * bp["chest"]
    wd = 0.105 * hs * bp["waist"]

    # Sculpted anatomically tapered torso
    torso_rings = [
        ellipse_ring((0, 0, z0 - 0.04 * hs), pw, wd * 1.04, segs=22),
        ellipse_ring((0, -0.005 * hs, z0 + zh * 0.22), ww, wd, segs=22),
        ellipse_ring((0, -0.010 * hs, z0 + zh * 0.56), cw * 0.96, cd * 0.98, segs=22),
        ellipse_ring((0, -0.006 * hs, z0 + zh * 0.84), sw, cd * 0.94, segs=22),
        ellipse_ring((0, 0.0, z1 + 0.02 * hs), sw * 0.66, cd * 0.68, segs=22),
    ]
    loft_rings(bm, torso_rings, zone="primary", mat_index=mat_main)

    # Flared cross-lapel collar (kimono/coat V-neck)
    for side in (-1, 1):
        lapel_pts = [
            Vector((side * sw * 0.42, -cd * 0.72, z1 + 0.02 * hs)),
            Vector((side * cw * 0.34, -cd * 1.06, z0 + zh * 0.66)),
            Vector((side * 0.015 * hs, -wd * 1.08, z0 + zh * 0.26)),
        ]
        add_swept_strand(bm, lapel_pts, [0.036 * hs, 0.040 * hs, 0.030 * hs], width_scale=1.15, segs=8, zone="secondary", mat_index=mat_main)

    # High collar (Aizen, Ulquiorra, Grimmjow, Jugram, Yhwach, Wandenreich Officer, Trade Master)
    if spec.get("has_high_collar"):
        c_rings = [
            ellipse_ring((0, 0.02 * hs, z1 - 0.02 * hs), sw * 0.68, cd * 0.78, segs=20),
            ellipse_ring((0, 0.035 * hs, z1 + 0.12 * hs), sw * 0.80, cd * 0.88, segs=20),
        ]
        loft_rings(bm, c_rings, closed_caps=False, zone="primary", mat_index=mat_main)

    # Obi sash / Belt around waist
    if spec.get("has_obi_sash") or spec.get("has_pauldrons"):
        obi_rings = [
            ellipse_ring((0, -0.004 * hs, z0 + zh * 0.02), ww * 1.12, wd * 1.16, segs=22),
            ellipse_ring((0, -0.006 * hs, z0 + zh * 0.20), ww * 1.08, wd * 1.12, segs=22),
        ]
        loft_rings(bm, obi_rings, zone="accent", mat_index=mat_accent)
        # Front knotted ribbon bow / buckle
        add_sculpted_box(bm, (0, -wd * 1.20, z0 + zh * 0.12), 0.095 * hs, 0.045 * hs, 0.068 * hs, bevel=0.010 * hs, zone="accent", mat_index=mat_accent)

    # Captain Haori / Coat Tails flaring below waist
    if spec.get("has_haori") or spec.get("outfit") in (
        "sternritter_coat", "espada_commander_coat", "espada_long_coat",
        "quincy_king_coat", "soul_king_mantle", "hogyoku_robes", "merchant_trench",
        "archivist_robe", "mystic_oracle_robe", "sternritter_officer", "forge_master_coat",
    ):
        coat_rings = [
            ellipse_ring((0, 0.03 * hs, z0 - 0.36 * hs), pw * 1.72, wd * 1.75, segs=24),
            ellipse_ring((0, 0.02 * hs, z0 - 0.18 * hs), pw * 1.38, wd * 1.42, segs=24),
            ellipse_ring((0, 0.005 * hs, z0 + zh * 0.08), ww * 1.14, wd * 1.18, segs=24),
        ]
        coat_zone = "secondary" if spec.get("has_haori") else "primary"
        loft_rings(bm, coat_rings, closed_caps=False, zone=coat_zone, mat_index=mat_main)

    # Armored Pauldrons (Yhwach SK, Rift Sovereign, Jidanbo)
    if spec.get("has_pauldrons"):
        for side in (-1, 1):
            px = side * (sw * 1.16)
            pz = z1 - 0.03 * hs
            add_uv_sphere(bm, (px, 0, pz), 0.125 * hs, 0.135 * hs, 0.095 * hs, segs=16, rings=10, zone="primary", mat_index=mat_main)
            add_sculpted_box(bm, (px + side * 0.04 * hs, 0, pz + 0.03 * hs), 0.095 * hs, 0.18 * hs, 0.026 * hs, bevel=0.006 * hs, zone="accent", mat_index=mat_accent, rot_euler=(0, side * -0.42, 0))

    # Glowing Hogyoku Orb (Sosuke Aizen — Hogyoku Form)
    if spec.get("has_hogyoku_orb"):
        add_uv_sphere(bm, (0, -cd * 1.06, z0 + zh * 0.62), 0.056 * hs, 0.040 * hs, 0.056 * hs, segs=16, rings=12, zone="energy", mat_index=mat_emiss)
        # Ornate gold bezel ring
        ring_pts = []
        for k in range(17):
            a = 2 * math.pi * k / 16
            ring_pts.append(Vector((math.cos(a) * 0.072 * hs, -cd * 1.04, z0 + zh * 0.62 + math.sin(a) * 0.072 * hs)))
        add_swept_strand(bm, ring_pts, [0.009 * hs] * len(ring_pts), segs=6, zone="accent", mat_index=mat_accent)

    # Hollow Hole ring on chest
    if spec.get("has_hollow_hole"):
        ring_pts = []
        for k in range(15):
            a = 2 * math.pi * k / 14
            ring_pts.append(Vector((math.cos(a) * 0.050 * hs, -cd * 1.02, z0 + zh * 0.62 + math.sin(a) * 0.050 * hs)))
        add_swept_strand(bm, ring_pts, [0.010 * hs] * len(ring_pts), segs=6, zone="primary", mat_index=mat_main)

    # Royal Prayer Beads (Ichibe Hyosube)
    if spec.get("has_beads"):
        for k in range(11):
            a = -math.pi * 0.78 + k * (math.pi * 1.56 / 10)
            bx = math.sin(a) * sw * 0.86
            by = -math.cos(a) * cd * 1.08
            bz = z1 - 0.16 * hs + abs(math.sin(a)) * 0.14 * hs
            add_uv_sphere(bm, (bx, by, bz), 0.044 * hs, 0.044 * hs, 0.044 * hs, segs=12, rings=10, zone="accent", mat_index=mat_accent)

    # Scarf (Byakuya Ginrei, Karakura Guide, Hueco Guide)
    if spec.get("has_scarf"):
        s_pts = [
            Vector((math.sin(a) * sw * 0.76, -math.cos(a) * cd * 0.86, z1 + 0.03 * hs))
            for a in [2 * math.pi * k / 16 for k in range(17)]
        ]
        add_swept_strand(bm, s_pts, [0.038 * hs] * len(s_pts), width_scale=1.25, segs=8, zone="accent", mat_index=mat_accent)
        # Trailing scarf tail flowing behind
        tail = [
            Vector((0.08 * hs, cd * 0.78, z1 + 0.02 * hs)),
            Vector((0.18 * hs, cd * 1.65, z0 + zh * 0.55)),
            Vector((0.28 * hs, cd * 2.25, z0 - 0.12 * hs)),
        ]
        add_swept_strand(bm, tail, [0.048 * hs, 0.056 * hs, 0.028 * hs], width_scale=1.6, segs=8, zone="accent", mat_index=mat_accent)

    # Flowing Cape / Mantle
    if spec.get("has_cape"):
        cape_pts_l = []
        for s_row in range(5):
            t = s_row / 4.0
            zz = z1 + 0.02 * hs - t * (zh + 0.72 * hs)
            yy = cd * (0.95 + t * 2.25)
            hw = sw * (1.02 + t * 0.88)
            row = []
            for k in range(9):
                u = (k / 4.0) - 1.0
                x = u * hw
                y = yy - (u * u) * 0.12 * hs + math.sin(u * 4.5) * 0.025 * hs * t
                row.append(Vector((x, y, zz)))
            cape_pts_l.append(row)
        # Build double-sided cape sheet with slight thickness
        v_grid = [[bm.verts.new(p) for p in row] for row in cape_pts_l]
        c_faces = []
        for r in range(len(v_grid) - 1):
            for c in range(len(v_grid[0]) - 1):
                f = bm.faces.new((v_grid[r][c], v_grid[r][c + 1], v_grid[r + 1][c + 1], v_grid[r + 1][c]))
                f.material_index = mat_main
                f.smooth = True
                c_faces.append(f)
        assign_zone_uv(bm, c_faces, "secondary")

    # Fur Pelt (Grand Fisher)
    if spec.get("has_fur_pelt"):
        rng = random.Random(42)
        for i in range(18):
            a = -math.pi * 0.8 + i * (math.pi * 1.6 / 17)
            pts = [
                Vector((math.sin(a) * sw * 1.15, math.cos(a) * cd * 0.95, z1 + 0.04 * hs)),
                Vector((math.sin(a) * sw * 1.38, math.cos(a) * cd * 1.28, z1 - 0.18 * hs - rng.uniform(0, 0.12 * hs))),
            ]
            add_swept_strand(bm, pts, [0.052 * hs, 0.012 * hs], width_scale=1.1, segs=7, zone="hair", mat_index=mat_main)

    # Yhwach Soul King Shadow Mantle Tendrils & Floating Eyes
    if spec.get("has_shadow_mantle"):
        for side in (-1, 1):
            for k in range(3):
                pts = [
                    Vector((side * (sw * (0.65 + k * 0.22)), cd * 0.95, z1 - k * 0.08 * hs)),
                    Vector((side * (sw * (1.55 + k * 0.35)), cd * 1.85, z1 + (0.28 - k * 0.22) * hs)),
                    Vector((side * (sw * (2.10 + k * 0.25)), cd * 2.40, z0 - (0.05 + k * 0.22) * hs)),
                ]
                add_swept_strand(bm, pts, [0.068 * hs, 0.048 * hs, 0.012 * hs], width_scale=1.45, segs=8, zone="primary", mat_index=mat_main)
        # Subtle glowing Soul King eyes embedded on chest/shoulder mantle
        for ex, ey, ez in [(0.0, -cd * 1.05, z0 + zh * 0.65), (-0.16 * hs, -cd * 1.00, z1 - 0.04 * hs), (0.16 * hs, -cd * 1.00, z1 - 0.04 * hs)]:
            add_uv_sphere(bm, (ex, ey, ez), 0.022 * hs, 0.012 * hs, 0.014 * hs, segs=10, rings=8, zone="energy", mat_index=mat_emiss)

    # Ulquiorra Segunda Etapa Bat Wings & Tail (cleanly stitched wing membranes)
    if spec.get("has_bat_wings"):
        for side in (-1, 1):
            p0 = Vector((side * sw * 0.42, cd * 1.02, z1 - 0.08 * hs))
            p1 = Vector((side * 0.56 * hs, cd * 1.78, z1 + 0.48 * hs))
            p2 = Vector((side * 1.12 * hs, cd * 2.25, z1 + 0.68 * hs))
            p3 = Vector((side * 1.56 * hs, cd * 2.38, z1 + 0.22 * hs))
            arm_pts = [p0, p1, p2, p3]
            add_swept_strand(bm, arm_pts, [0.052 * hs, 0.042 * hs, 0.032 * hs, 0.012 * hs], width_scale=1.1, segs=8, zone="primary", mat_index=mat_main)
            # Wing finger tips fanning cleanly beneath the wing arch
            t_inner = Vector((side * 0.36 * hs, cd * 1.55, z0 - 0.14 * hs))
            t_mid1  = Vector((side * 0.72 * hs, cd * 1.98, z0 - 0.32 * hs))
            t_mid2  = Vector((side * 1.14 * hs, cd * 2.26, z0 - 0.22 * hs))
            t_outer = Vector((side * 1.48 * hs, cd * 2.38, z0 + 0.06 * hs))
            ribs = [(p1, t_inner), (p1, t_mid1), (p2, t_mid2), (p3, t_outer)]
            for r_start, r_end in ribs:
                add_swept_strand(bm, [r_start, r_end], [0.022 * hs, 0.007 * hs], width_scale=0.9, segs=6, zone="primary", mat_index=mat_main)
            # Stitched membrane panels joining consecutive wing bones & tips
            mem_quads = [
                (p0, p1, t_mid1, t_inner),
                (p1, p2, t_mid2, t_mid1),
                (p2, p3, t_outer, t_mid2),
            ]
            m_faces = []
            for a, b, c, d in mem_quads:
                try:
                    f = bm.faces.new((bm.verts.new(a), bm.verts.new(b), bm.verts.new(c), bm.verts.new(d)))
                    f.material_index = mat_main
                    f.smooth = True
                    m_faces.append(f)
                except ValueError:
                    pass
            assign_zone_uv(bm, m_faces, "secondary")
    if spec.get("has_tail"):
        t_pts = [
            Vector((0, cd * 1.02, z0 + 0.04 * hs)),
            Vector((0.08 * hs, cd * 2.15, z0 - 0.12 * hs)),
            Vector((-0.12 * hs, cd * 3.10, z0 - 0.28 * hs)),
            Vector((0.10 * hs, cd * 3.85, z0 - 0.08 * hs)),
            Vector((0.28 * hs, cd * 4.35, z0 + 0.16 * hs)),
        ]
        add_swept_strand(bm, t_pts, [0.042 * hs, 0.032 * hs, 0.024 * hs, 0.016 * hs, 0.006 * hs], width_scale=1.0, segs=8, zone="primary", mat_index=mat_main)

    # Aizen Hogyoku Transcendent Seraph/Butterfly Wings
    if spec.get("has_seraph_wings"):
        for side in (-1, 1):
            for layer in range(3):
                ang = 0.48 - layer * 0.44
                pts = [
                    Vector((side * sw * 0.42, cd * 1.02, z1 - 0.08 * hs - layer * 0.06 * hs)),
                    Vector((side * (0.62 + layer * 0.06) * hs, cd * 1.65, z1 + (0.48 - layer * 0.36) * hs)),
                    Vector((side * (1.18 - layer * 0.08) * hs, cd * 1.98, z1 + (0.72 - layer * 0.56) * hs)),
                    Vector((side * (1.42 - layer * 0.12) * hs, cd * 2.12, z1 + (0.42 - layer * 0.68) * hs)),
                ]
                add_swept_strand(bm, pts, [0.056 * hs, 0.088 * hs, 0.072 * hs, 0.018 * hs], width_scale=1.9, segs=8, zone="accent", mat_index=mat_accent)
                # Glowing tip gem
                add_uv_sphere(bm, pts[-1], 0.038 * hs, 0.022 * hs, 0.038 * hs, segs=10, rings=8, zone="energy", mat_index=mat_emiss)

    # Rift Sovereign Floating Dimensional Shards Halo
    if spec.get("has_floating_shards"):
        for k in range(8):
            a = -math.pi * 0.78 + k * (math.pi * 1.56 / 7.0)
            sx_k = math.sin(a) * 0.92 * hs
            sy_k = cd * 1.95
            sz_k = z1 + 0.18 * hs + math.cos(a) * 0.46 * hs
            add_sculpted_box(bm, (sx_k, sy_k, sz_k), 0.072 * hs, 0.030 * hs, 0.28 * hs, bevel=0.008 * hs, zone="energy", mat_index=mat_emiss, rot_euler=(0.15, a * 0.8, 0.2))

    return finalize_bmesh_object(bm, "Torso_mesh", materials, collection, target_obj_origin=(0, 0, z0))


def build_anime_arm(spec, m, materials, collection, side=1):
    """Build articulated stylized Anime arm with shoulder, sleeve/gauntlet, forearm, sculpted hand & fingers."""
    bm = bmesh.new()
    hs = m["hs"]
    bp = m["bp"]
    sx = side * m["shoulder_x"]
    sz = m["shoulder_z"]
    arm_r = 0.068 * hs * bp["arm"]
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0

    # Rounded sculpted deltoid shoulder cap (eliminates tube-like top edge)
    add_uv_sphere(bm, (sx, 0, sz + 0.01 * hs), arm_r * 1.18, arm_r * 1.14, arm_r * 1.12, segs=14, rings=10, zone="primary", mat_index=mat_main)
    # Slight relaxed heroic A-pose flare outward
    out = side * 0.06 * hs
    arm_rings = [
        ellipse_ring((sx, 0, sz + 0.04 * hs), arm_r * 1.15, arm_r * 1.12, segs=16),
        ellipse_ring((sx + out * 0.35, -0.01 * hs, sz - 0.14 * hs), arm_r * 1.02, arm_r * 1.00, segs=16),
        ellipse_ring((sx + out * 0.75, -0.025 * hs, sz - 0.32 * hs), arm_r * 0.94, arm_r * 0.94, segs=16),
        ellipse_ring((sx + out * 1.05, -0.045 * hs, sz - 0.50 * hs), arm_r * 0.82, arm_r * 0.84, segs=16),
    ]
    sleeve_zone = "primary"
    loft_rings(bm, arm_rings, zone=sleeve_zone, mat_index=mat_main)

    # Flared kimono sleeve cuff or gauntlet cuff
    if spec.get("has_haori") or "kimono" in spec.get("outfit", "") or "robes" in spec.get("outfit", ""):
        cuff_rings = [
            ellipse_ring((sx + out * 0.72, -0.02 * hs, sz - 0.30 * hs), arm_r * 1.12, arm_r * 1.15, segs=16),
            ellipse_ring((sx + out * 1.08, -0.035 * hs, sz - 0.48 * hs), arm_r * 1.48, arm_r * 1.56, segs=16),
        ]
        loft_rings(bm, cuff_rings, closed_caps=False, zone="secondary", mat_index=mat_main)
    else:
        add_sculpted_box(bm, (sx + out * 1.0, -0.04 * hs, sz - 0.47 * hs), arm_r * 1.72, arm_r * 1.72, 0.055 * hs, bevel=0.008 * hs, zone="accent", mat_index=mat_accent)

    # Sculpted Hand (palm + thumb + 4 slightly curled fingers)
    hx = sx + out * 1.12
    hy = -0.05 * hs
    hz = sz - 0.56 * hs
    add_uv_sphere(bm, (hx, hy, hz), arm_r * 0.78, arm_r * 0.62, arm_r * 0.86, segs=12, rings=8, zone="skin", mat_index=mat_main)
    # Thumb
    thumb = [
        Vector((hx - side * arm_r * 0.58, hy - 0.02 * hs, hz + 0.01 * hs)),
        Vector((hx - side * arm_r * 0.82, hy - 0.05 * hs, hz - 0.04 * hs)),
    ]
    add_swept_strand(bm, thumb, [0.018 * hs, 0.011 * hs], segs=6, zone="skin", mat_index=mat_main)
    # 4 Fingers
    for fi in range(4):
        fx = hx + (fi - 1.5) * 0.022 * hs
        f_pts = [
            Vector((fx, hy - 0.01 * hs, hz - 0.038 * hs)),
            Vector((fx, hy - 0.035 * hs, hz - 0.088 * hs)),
        ]
        add_swept_strand(bm, f_pts, [0.012 * hs, 0.008 * hs], segs=6, zone="skin", mat_index=mat_main)

    name = "RightArm_mesh" if side == 1 else "LeftArm_mesh"
    return finalize_bmesh_object(bm, name, materials, collection, target_obj_origin=(sx, 0, sz))


def build_anime_leg(spec, m, materials, collection, side=1):
    """Build stylized pleated hakama/trousers/armored boots seamlessly attached to hip joint."""
    bm = bmesh.new()
    hs = m["hs"]
    bp = m["bp"]
    hx = side * m["hip_x"]
    hz = m["hip_z"]
    lr = 0.092 * hs * bp["leg"]
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0

    is_hakama = spec.get("has_haori") or "kimono" in spec.get("outfit", "") or "shihakusho" in spec.get("outfit", "")
    leg_rings = [
        ellipse_ring((hx, 0, hz + 0.03 * hs), lr * (1.24 if is_hakama else 1.08), lr * 1.12, segs=18),
        ellipse_ring((hx, -0.01 * hs, hz - 0.28 * hs), lr * (1.42 if is_hakama else 1.00), lr * (1.35 if is_hakama else 1.02), segs=18),
        ellipse_ring((hx, 0.0, hz - 0.58 * hs), lr * (1.28 if is_hakama else 0.88), lr * (1.22 if is_hakama else 0.90), segs=18),
        ellipse_ring((hx, 0.0, hz - 0.78 * hs), lr * 0.78, lr * 0.82, segs=18),
    ]
    loft_rings(bm, leg_rings, zone="secondary", mat_index=mat_main)

    # Boot / Armored Greave / Foot
    foot_z = hz - 0.84 * hs
    add_sculpted_box(bm, (hx, -0.045 * hs, foot_z), lr * 1.38, lr * 2.15, 0.092 * hs, bevel=0.018 * hs, zone="accent" if spec["category"] == "Bosses" else "primary", mat_index=mat_accent if spec["category"] == "Bosses" else mat_main)
    if spec.get("has_pauldrons"):
        # Knee guard
        add_uv_sphere(bm, (hx, -lr * 0.98, hz - 0.42 * hs), lr * 0.65, lr * 0.48, lr * 0.62, segs=12, rings=8, zone="accent", mat_index=mat_accent)

    name = "RightLeg_mesh" if side == 1 else "LeftLeg_mesh"
    return finalize_bmesh_object(bm, name, materials, collection, target_obj_origin=(hx, 0, hz))


# ==============================================================================
# STANDALONE EQUIPPABLE WEAPON BUILDER
# ==============================================================================

def build_weapon(spec, m, materials, collection):
    """Build equippable weapon as a separate object oriented around local grip origin (0,0,0)."""
    bm = bmesh.new()
    hs = m["hs"]
    wtype = spec.get("weapon", "senbonzakura_katana")
    wname = spec.get("weapon_name", f"{spec['id']}_Weapon")
    mat_main = 0
    mat_accent = 1 if len(materials) > 1 else 0
    mat_emiss = 2 if len(materials) > 2 else mat_accent

    def build_katana(length=1.18, width=0.042, curve=0.08, blade_zone="weapon", blade_mat=mat_accent):
        # Hilt (tsuka)
        add_swept_strand(bm, [Vector((0, 0, -0.22 * hs)), Vector((0, 0, 0.08 * hs))], [0.022 * hs, 0.020 * hs], width_scale=1.15, segs=10, zone="primary", mat_index=mat_main)
        # Pommel
        add_uv_sphere(bm, (0, 0, -0.23 * hs), 0.024 * hs, 0.024 * hs, 0.018 * hs, segs=10, rings=8, zone="accent", mat_index=mat_accent)
        # Guard (tsuba)
        add_sculpted_box(bm, (0, 0, 0.09 * hs), 0.11 * hs, 0.07 * hs, 0.016 * hs, bevel=0.004 * hs, zone="accent", mat_index=mat_accent)
        # Curved Blade
        pts = [
            Vector((0, 0, 0.10 * hs)),
            Vector((0, -curve * 0.25 * hs, 0.10 * hs + length * 0.35 * hs)),
            Vector((0, -curve * 0.72 * hs, 0.10 * hs + length * 0.72 * hs)),
            Vector((0, -curve * 1.15 * hs, 0.10 * hs + length * hs)),
        ]
        add_swept_strand(bm, pts, [width * hs, width * 0.92 * hs, width * 0.72 * hs, 0.004 * hs], width_scale=0.22, segs=8, zone=blade_zone, mat_index=blade_mat)

    if wtype in ("senbonzakura_katana", "kyoka_suigetsu_base", "kyoka_suigetsu_transcendent", "pantera_katana", "murcielago_katana", "hollow_bone_blade", "wooden_bokken"):
        b_zone = "energy" if wtype == "kyoka_suigetsu_transcendent" else "weapon"
        b_mat = mat_emiss if wtype == "kyoka_suigetsu_transcendent" else mat_accent
        build_katana(length=1.15, width=0.044, curve=0.08, blade_zone=b_zone, blade_mat=b_mat)
    elif wtype == "notched_cleaver_blade":
        # Kenpachi massive jagged cleaver blade
        add_swept_strand(bm, [Vector((0, 0, -0.26 * hs)), Vector((0, 0, 0.12 * hs))], [0.026 * hs, 0.024 * hs], width_scale=1.1, segs=10, zone="accent", mat_index=mat_accent)
        add_sculpted_box(bm, (0, 0, 0.14 * hs), 0.16 * hs, 0.07 * hs, 0.024 * hs, bevel=0.005 * hs, zone="accent", mat_index=mat_accent)
        add_sculpted_box(bm, (0, -0.02 * hs, 0.78 * hs), 0.18 * hs, 0.028 * hs, 1.24 * hs, bevel=0.006 * hs, zone="weapon", mat_index=mat_accent)
    elif wtype in ("quincy_reishi_broadsword", "quincy_paladin_sword", "quincy_royal_sword", "quincy_rapier"):
        l = 1.38 if "broadsword" in wtype or "paladin" in wtype else 1.22
        w = 0.095 if "broadsword" in wtype or "paladin" in wtype else 0.036
        add_swept_strand(bm, [Vector((0, 0, -0.26 * hs)), Vector((0, 0, 0.10 * hs))], [0.022 * hs, 0.022 * hs], segs=10, zone="accent", mat_index=mat_accent)
        # Quincy crossguard
        add_sculpted_box(bm, (0, 0, 0.12 * hs), 0.28 * hs, 0.05 * hs, 0.042 * hs, bevel=0.008 * hs, zone="accent", mat_index=mat_accent)
        b_mat = mat_emiss if wtype == "quincy_reishi_broadsword" else mat_accent
        b_zone = "energy" if wtype == "quincy_reishi_broadsword" else "weapon"
        pts = [
            Vector((0, 0, 0.14 * hs)),
            Vector((0, 0, 0.14 * hs + l * 0.72 * hs)),
            Vector((0, 0, 0.14 * hs + l * hs)),
        ]
        add_swept_strand(bm, pts, [w * hs, w * 0.78 * hs, 0.005 * hs], width_scale=0.26, segs=8, zone=b_zone, mat_index=b_mat)
    elif wtype == "lanza_del_relampago":
        # Ulquiorra glowing green energy javelin
        pts = [
            Vector((0, 0, -0.82 * hs)),
            Vector((0, 0, 0.65 * hs)),
            Vector((0, 0, 1.38 * hs)),
        ]
        add_swept_strand(bm, pts, [0.020 * hs, 0.026 * hs, 0.006 * hs], segs=10, zone="energy", mat_index=mat_emiss)
        # Cross flare energy blades
        for side in (-1, 1):
            add_sculpted_box(bm, (side * 0.12 * hs, 0, 0.72 * hs), 0.22 * hs, 0.024 * hs, 0.06 * hs, bevel=0.005 * hs, zone="energy", mat_index=mat_emiss, rot_euler=(0, side * 0.35, 0))
    elif wtype == "rift_greatsword":
        # Rift Sovereign monumental energy greatsword
        add_swept_strand(bm, [Vector((0, 0, -0.34 * hs)), Vector((0, 0, 0.14 * hs))], [0.032 * hs, 0.030 * hs], segs=10, zone="primary", mat_index=mat_main)
        add_sculpted_box(bm, (0, 0, 0.16 * hs), 0.36 * hs, 0.08 * hs, 0.07 * hs, bevel=0.012 * hs, zone="accent", mat_index=mat_accent)
        add_sculpted_box(bm, (0, 0, 0.96 * hs), 0.20 * hs, 0.042 * hs, 1.54 * hs, bevel=0.010 * hs, zone="primary", mat_index=mat_main)
        # Inner rift energy core strip
        add_sculpted_box(bm, (0, 0, 0.98 * hs), 0.065 * hs, 0.052 * hs, 1.34 * hs, bevel=0.008 * hs, zone="energy", mat_index=mat_emiss)
    elif wtype == "twin_battle_axes":
        # Jidanbo giant gatekeeper battle axe
        add_swept_strand(bm, [Vector((0, 0, -0.45 * hs)), Vector((0, 0, 1.15 * hs))], [0.038 * hs, 0.034 * hs], segs=10, zone="primary", mat_index=mat_main)
        for side in (-1, 1):
            add_sculpted_box(bm, (side * 0.24 * hs, 0, 0.98 * hs), 0.42 * hs, 0.048 * hs, 0.56 * hs, bevel=0.012 * hs, zone="weapon", mat_index=mat_accent, rot_euler=(0, side * 0.14, 0))
    elif wtype == "giant_hollow_cleaver":
        add_swept_strand(bm, [Vector((0, 0, -0.40 * hs)), Vector((0, 0, 0.15 * hs))], [0.036 * hs, 0.032 * hs], segs=10, zone="accent", mat_index=mat_accent)
        add_sculpted_box(bm, (0, -0.02 * hs, 0.88 * hs), 0.26 * hs, 0.05 * hs, 1.42 * hs, bevel=0.010 * hs, zone="weapon", mat_index=mat_accent)
    elif wtype == "arbol_skull_staff":
        add_swept_strand(bm, [Vector((0, 0, -0.68 * hs)), Vector((0, 0, 1.12 * hs))], [0.028 * hs, 0.026 * hs], segs=10, zone="primary", mat_index=mat_main)
        add_uv_sphere(bm, (0, 0, 1.22 * hs), 0.11 * hs, 0.11 * hs, 0.13 * hs, segs=14, rings=10, zone="accent", mat_index=mat_accent)
    elif wtype == "ichimonji_brush":
        add_swept_strand(bm, [Vector((0, 0, -0.78 * hs)), Vector((0, 0, 0.95 * hs))], [0.028 * hs, 0.030 * hs], segs=10, zone="primary", mat_index=mat_main)
        # Giant calligraphy bristle tip
        add_swept_strand(bm, [Vector((0, 0, 0.95 * hs)), Vector((0, 0, 1.32 * hs)), Vector((0, 0, 1.56 * hs))], [0.068 * hs, 0.092 * hs, 0.012 * hs], segs=12, zone="primary", mat_index=mat_main)
    elif wtype == "forge_hammer":
        add_swept_strand(bm, [Vector((0, 0, -0.25 * hs)), Vector((0, 0, 0.68 * hs))], [0.026 * hs, 0.026 * hs], segs=10, zone="primary", mat_index=mat_main)
        add_sculpted_box(bm, (0, 0, 0.72 * hs), 0.18 * hs, 0.36 * hs, 0.18 * hs, bevel=0.015 * hs, zone="weapon", mat_index=mat_accent)
    elif wtype == "benihime_cane":
        add_swept_strand(bm, [Vector((0, 0, -0.72 * hs)), Vector((0, 0, 0.14 * hs))], [0.022 * hs, 0.024 * hs], segs=10, zone="weapon", mat_index=mat_main)
        hook = [Vector((0, 0, 0.14 * hs)), Vector((0, -0.05 * hs, 0.22 * hs)), Vector((0, -0.14 * hs, 0.18 * hs))]
        add_swept_strand(bm, hook, [0.024 * hs, 0.022 * hs, 0.016 * hs], segs=8, zone="weapon", mat_index=mat_main)
    elif wtype == "reishi_tome_staff":
        add_swept_strand(bm, [Vector((0, 0, -0.68 * hs)), Vector((0, 0, 0.88 * hs))], [0.022 * hs, 0.022 * hs], segs=10, zone="accent", mat_index=mat_accent)
        add_sculpted_box(bm, (0, -0.02 * hs, 0.96 * hs), 0.22 * hs, 0.06 * hs, 0.26 * hs, bevel=0.008 * hs, zone="energy", mat_index=mat_emiss)
    elif wtype == "soul_hourglass_staff":
        add_swept_strand(bm, [Vector((0, 0, -0.68 * hs)), Vector((0, 0, 0.78 * hs))], [0.022 * hs, 0.022 * hs], segs=10, zone="accent", mat_index=mat_accent)
        add_uv_sphere(bm, (0, 0, 0.98 * hs), 0.10 * hs, 0.10 * hs, 0.14 * hs, segs=14, rings=10, zone="energy", mat_index=mat_emiss)
    elif wtype == "trade_ledger_scale":
        add_sculpted_box(bm, (0, -0.04 * hs, 0.06 * hs), 0.24 * hs, 0.18 * hs, 0.04 * hs, bevel=0.006 * hs, zone="primary", mat_index=mat_main)
        add_sculpted_box(bm, (0, -0.04 * hs, 0.10 * hs), 0.20 * hs, 0.02 * hs, 0.18 * hs, bevel=0.004 * hs, zone="accent", mat_index=mat_accent)
    else:
        # Karakura Spirit Badge / Compact Blade
        add_sculpted_box(bm, (0, -0.02 * hs, 0.14 * hs), 0.18 * hs, 0.03 * hs, 0.22 * hs, bevel=0.006 * hs, zone="energy", mat_index=mat_emiss)

    return finalize_bmesh_object(bm, wname, materials, collection)
