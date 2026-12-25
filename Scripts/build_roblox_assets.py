#!/usr/bin/env python3
"""Roblox R6 Stylized Asset Builder for Soul Slayers — Batch 2.

Produces clean, natural, iconic Roblox R6 characters (SmoothPlastic aesthetic,
crisp 2D anime faces, chunky UGC hair & accessories, bright studio previews)
while keeping full R6 armature, Motor6D bones, attachments, Blender Actions,
and .blend / .fbx / .glb / standalone weapon exports.

Usage:
  blender --background --python build_roblox_assets.py -- --ids ByakuyaKuchiki,GrimmjowJaegerjaquez
  blender --background --python build_roblox_assets.py -- --batch all
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent
TEX_DIR = BASE_DIR / "Textures"
PREVIEW_DIR = BASE_DIR / "Previews"
WEAPONS_DIR = BASE_DIR / "Weapons"

sys.path.insert(0, str(SCRIPT_DIR))
from character_specs import ALL_CHARACTERS
from roblox_mesh_lib import (
    get_r6_metrics,
    build_roblox_head,
    build_roblox_torso,
    build_roblox_arm,
    build_roblox_leg,
    build_roblox_weapon,
)
from r6_rig_builder import (
    count_mesh_tris,
    create_root_part,
    build_r6_armature,
    build_blender_actions,
)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_roblox_materials(spec):
    """Create clean SmoothPlastic Roblox materials + dedicated crisp 2D face decal material."""
    char_id = spec["id"]
    cat = spec["category"]
    tdir = TEX_DIR / cat / char_id

    def load_img(p, colorspace="sRGB"):
        img = bpy.data.images.load(str(p), check_existing=True)
        img.colorspace_settings.name = colorspace
        try:
            img.pack()
        except Exception:
            pass
        return img

    img_alb = load_img(tdir / f"{char_id}_albedo.png", "sRGB")
    img_rgh = load_img(tdir / f"{char_id}_roughness.png", "Non-Color")
    img_met = load_img(tdir / f"{char_id}_metallic.png", "Non-Color")
    img_emi = load_img(tdir / f"{char_id}_emission.png", "sRGB")
    img_face = load_img(tdir / f"{char_id}_face.png", "sRGB")

    def create_mat(name, rough_val=0.58, metal_val=0.0, coat=0.0, em_strength=0.0, use_atlas_maps=True, custom_img=None):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (500, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (180, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tex_alb = nt.nodes.new("ShaderNodeTexImage")
        tex_alb.image = custom_img if custom_img is not None else img_alb
        tex_alb.location = (-360, 220)
        nt.links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])

        if use_atlas_maps and custom_img is None:
            tex_rgh = nt.nodes.new("ShaderNodeTexImage")
            tex_rgh.image = img_rgh
            tex_rgh.location = (-360, -40)
            nt.links.new(tex_rgh.outputs["Color"], bsdf.inputs["Roughness"])

            tex_met = nt.nodes.new("ShaderNodeTexImage")
            tex_met.image = img_met
            tex_met.location = (-360, -280)
            if metal_val > 0.0:
                bsdf.inputs["Metallic"].default_value = metal_val
            else:
                nt.links.new(tex_met.outputs["Color"], bsdf.inputs["Metallic"])
        else:
            bsdf.inputs["Roughness"].default_value = rough_val
            bsdf.inputs["Metallic"].default_value = metal_val

        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.35

        if coat > 0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat

        if em_strength > 0.0 and custom_img is None:
            tex_emi = nt.nodes.new("ShaderNodeTexImage")
            tex_emi.image = img_emi
            tex_emi.location = (-360, -520)
            nt.links.new(tex_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = em_strength
        return mat

    # 0: Main SmoothPlastic body/cloth/hair
    m_main = create_mat(f"Mat_{char_id}_Main", rough_val=0.60, metal_val=0.0)
    # 1: Clean Accent / Trim / Weapon Metal
    m_accent = create_mat(f"Mat_{char_id}_AccentMetal", rough_val=0.38, metal_val=0.45, coat=0.12)
    mats = [m_main, m_accent]

    # 2: Optional Energy / Glow material
    es = spec.get("emission_strength", 0.0)
    if es > 0.05:
        m_emiss = create_mat(f"Mat_{char_id}_Energy", rough_val=0.28, metal_val=0.1, coat=0.2, em_strength=min(es, 1.35))
        mats.append(m_emiss)

    # Last: Dedicated crisp 2D Roblox anime face decal material
    face_mat_idx = len(mats)
    m_face = create_mat(f"Mat_{char_id}_Face", rough_val=0.58, metal_val=0.0, use_atlas_maps=False, custom_img=img_face)
    mats.append(m_face)

    return mats, face_mat_idx


def setup_roblox_studio_render(m, out_png, res=640, samples=16):
    """Bright, clean Roblox Studio-style showcase lighting & framing."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out_png)
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium Contrast"

    world = bpy.data.worlds.new("RobloxStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        # Clean balanced slate-blue studio backdrop so both black & white outfits pop!
        bg.inputs[0].default_value = (0.085, 0.105, 0.155, 1.0)
        bg.inputs[1].default_value = 0.85

    hs = m["hs"]
    mid_z = m["total_height"] * 0.52
    temp_objs = []

    # Clean circular Roblox baseplate disc
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.92 * hs, depth=0.05, location=(0, 0, -0.025))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("PreviewFloorMat")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.18, 0.21, 0.28, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.52
    floor.data.materials.append(fmat)
    temp_objs.append(floor)

    def add_area_light(name, loc, target, energy, size, color):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lobj)
        lobj.location = Vector(loc)
        direction = Vector(target) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        temp_objs.append(lobj)

    target = (0, 0, mid_z)
    add_area_light("KeyLight", (2.2 * hs, -3.4 * hs, 2.6 * hs), target, 200 * hs * hs, 2.4, (1.0, 0.97, 0.93))
    add_area_light("FillLight", (-2.6 * hs, -2.6 * hs, 1.8 * hs), target, 95 * hs * hs, 3.0, (0.80, 0.89, 1.0))
    add_area_light("RimLight", (0.0, 3.0 * hs, 2.4 * hs), target, 175 * hs * hs, 2.0, (0.88, 0.86, 1.0))

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 48
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_loc = Vector((0.95 * hs, -3.65 * hs, m["total_height"] * 0.55))
    cam_obj.location = cam_loc
    direction = Vector((0.0, 0.0, mid_z)) - cam_loc
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    temp_objs.append(cam_obj)

    return temp_objs, fmat


def export_standalone_weapon(weapon_obj, spec):
    WEAPONS_DIR.mkdir(parents=True, exist_ok=True)
    wname = weapon_obj.name
    old_parent = weapon_obj.parent
    old_loc = weapon_obj.location.copy()
    old_rot = weapon_obj.rotation_euler.copy()
    old_mat = weapon_obj.matrix_world.copy()

    bpy.ops.object.select_all(action="DESELECT")
    weapon_obj.parent = None
    weapon_obj.location = Vector((0, 0, 0))
    weapon_obj.rotation_euler = (0, 0, 0)
    weapon_obj.select_set(True)
    bpy.context.view_layer.objects.active = weapon_obj

    fbx_p = WEAPONS_DIR / f"{wname}.fbx"
    glb_p = WEAPONS_DIR / f"{wname}.glb"
    bpy.ops.export_scene.fbx(filepath=str(fbx_p), use_selection=True, apply_unit_scale=True, path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=str(glb_p), use_selection=True, export_format="GLB")

    weapon_obj.parent = old_parent
    weapon_obj.location = old_loc
    weapon_obj.rotation_euler = old_rot
    weapon_obj.matrix_world = old_mat
    return fbx_p, glb_p


def build_one_character(spec, render_preview=True):
    reset_scene()
    char_id = spec["id"]
    cat = spec["category"]
    out_dir = BASE_DIR / cat
    out_dir.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    col = bpy.data.collections.new(char_id)
    bpy.context.scene.collection.children.link(col)

    mats, face_mat_idx = make_roblox_materials(spec)
    m = get_r6_metrics(spec)

    head_obj = build_roblox_head(spec, m, mats, col, face_mat_idx=face_mat_idx)
    torso_obj = build_roblox_torso(spec, m, mats, col)
    rarm_obj = build_roblox_arm(spec, m, mats, col, side=1)
    larm_obj = build_roblox_arm(spec, m, mats, col, side=-1)
    rleg_obj = build_roblox_leg(spec, m, mats, col, side=1)
    lleg_obj = build_roblox_leg(spec, m, mats, col, side=-1)
    root_obj = create_root_part(spec, m, col)

    body_objs = [head_obj, torso_obj, rarm_obj, larm_obj, rleg_obj, lleg_obj]
    total_tris = sum(count_mesh_tris(o) for o in body_objs)

    weapon_obj = build_roblox_weapon(spec, m, mats, col)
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

    blend_path = out_dir / f"{char_id}.blend"
    fbx_path = out_dir / f"{char_id}.fbx"
    glb_path = out_dir / f"{char_id}.glb"
    preview_path = PREVIEW_DIR / f"{char_id}.png"

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        apply_unit_scale=True,
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_actions=True,
        path_mode="COPY",
        embed_textures=True,
    )
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        use_selection=True,
        export_format="GLB",
        export_animations=True,
    )

    export_standalone_weapon(weapon_obj, spec)

    if render_preview:
        temp_objs, fmat = setup_roblox_studio_render(m, preview_path, res=640, samples=16)
        bpy.ops.render.render(write_still=True)
        for o in temp_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.materials.remove(fmat)

    info = {
        "id": char_id,
        "name": spec["name"],
        "category": cat,
        "priority": spec["priority"],
        "body_triangles": total_tris,
        "weapon_triangles": weapon_tris,
        "total_with_weapon": total_tris + weapon_tris,
        "materials": len(mats),
        "actions": actions,
        "weapon_name": weapon_obj.name,
        "height_m": round(m["total_height"], 3),
        "style": "Roblox R6 Stylized",
        "files": {
            "blend": str(blend_path.relative_to(BASE_DIR)),
            "fbx": str(fbx_path.relative_to(BASE_DIR)),
            "glb": str(glb_path.relative_to(BASE_DIR)),
            "preview": str(preview_path.relative_to(BASE_DIR)),
        },
    }
    print(f"BUILT_ROBLOX {char_id} | body_tris={total_tris} | weapon_tris={weapon_tris} | mats={len(mats)} | actions={len(actions)}")
    return info


def main():
    argv = sys.argv
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    target_ids = None
    no_preview = "--no-preview" in args
    for i, a in enumerate(args):
        if a == "--ids" and i + 1 < len(args):
            target_ids = set(x.strip() for x in args[i + 1].split(",") if x.strip())

    specs = [s for s in ALL_CHARACTERS if s["id"] in target_ids] if target_ids else ALL_CHARACTERS

    results = []
    for spec in specs:
        results.append(build_one_character(spec, render_preview=not no_preview))

    if not target_ids:
        out_log = BASE_DIR / "Reports" / "build_log_roblox_all.json"
        out_log.parent.mkdir(parents=True, exist_ok=True)
        out_log.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Roblox R6 build complete: {len(results)} characters built.")


if __name__ == "__main__":
    main()
