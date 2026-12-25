#!/usr/bin/env python3
"""Main Blender 4.0 asset builder for Soul Slayers — Antigravity Batch 2.

Usage:
  blender --background --python build_assets.py -- --ids Yhwach_SoulKingForm,RiftSovereign
  blender --background --python build_assets.py -- --batch priority
  blender --background --python build_assets.py -- --batch all
"""

import json
import math
import os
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
from anime_mesh_lib import (
    get_r6_metrics,
    build_anime_head,
    build_anime_torso,
    build_anime_arm,
    build_anime_leg,
    build_weapon,
)
from r6_rig_builder import (
    balance_polycount,
    count_mesh_tris,
    create_root_part,
    build_r6_armature,
    build_blender_actions,
)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_materials(spec):
    """Create 2-3 clean PBR/stylized Anime materials wired to the character's 1024x1024 PNG atlas."""
    char_id = spec["id"]
    cat = spec["category"]
    tdir = TEX_DIR / cat / char_id

    albedo_path = tdir / f"{char_id}_albedo.png"
    rough_path = tdir / f"{char_id}_roughness.png"
    metal_path = tdir / f"{char_id}_metallic.png"
    emiss_path = tdir / f"{char_id}_emission.png"

    def load_img(p, colorspace="sRGB"):
        img = bpy.data.images.load(str(p), check_existing=True)
        img.colorspace_settings.name = colorspace
        try:
            img.pack()
        except Exception:
            pass
        return img

    img_alb = load_img(albedo_path, "sRGB")
    img_rgh = load_img(rough_path, "Non-Color")
    img_met = load_img(metal_path, "Non-Color")
    img_emi = load_img(emiss_path, "sRGB")

    def create_pbr_mat(name, rough_mult=1.0, metal_val=0.0, coat=0.0, em_strength=0.0):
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
        tex_alb.image = img_alb
        tex_alb.location = (-360, 220)
        nt.links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])

        tex_rgh = nt.nodes.new("ShaderNodeTexImage")
        tex_rgh.image = img_rgh
        tex_rgh.location = (-360, -40)
        math_rgh = nt.nodes.new("ShaderNodeMath")
        math_rgh.operation = "MULTIPLY"
        math_rgh.inputs[1].default_value = rough_mult
        math_rgh.location = (-80, -40)
        nt.links.new(tex_rgh.outputs["Color"], math_rgh.inputs[0])
        nt.links.new(math_rgh.outputs["Value"], bsdf.inputs["Roughness"])

        tex_met = nt.nodes.new("ShaderNodeTexImage")
        tex_met.image = img_met
        tex_met.location = (-360, -280)
        if metal_val > 0.0:
            bsdf.inputs["Metallic"].default_value = metal_val
        else:
            nt.links.new(tex_met.outputs["Color"], bsdf.inputs["Metallic"])

        if coat > 0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat

        if em_strength > 0.0:
            tex_emi = nt.nodes.new("ShaderNodeTexImage")
            tex_emi.image = img_emi
            tex_emi.location = (-360, -520)
            nt.links.new(tex_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = em_strength
        return mat

    # 1. Main Fabric/Skin/Hair Material (rich matte stylized anime cloth)
    m_main = create_pbr_mat(f"Mat_{char_id}_Main", rough_mult=1.18, metal_val=0.0, coat=0.0, em_strength=0.0)
    # 2. Accent / Armor / Metal Material
    m_accent = create_pbr_mat(f"Mat_{char_id}_AccentMetal", rough_mult=0.55, metal_val=0.72, coat=0.22, em_strength=0.0)
    mats = [m_main, m_accent]

    # 3. Targeted Emission Accent Material (only if character has restrained energy/eyes/orb)
    es = spec.get("emission_strength", 0.0)
    if es > 0.05:
        m_emiss = create_pbr_mat(f"Mat_{char_id}_Energy", rough_mult=0.32, metal_val=0.2, coat=0.4, em_strength=min(es, 1.5))
        mats.append(m_emiss)

    return mats


def setup_studio_render(m, out_png, res=768, samples=16):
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
    scene.view_settings.look = "Medium High Contrast"

    # Dark anime RPG studio world
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.048, 0.068, 1.0)
        bg.inputs[1].default_value = 0.8

    hs = m["hs"]
    mid_z = m["total_height"] * 0.54
    temp_objs = []

    # Ground pedestal disc (removed before saving .blend)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.95 * hs, depth=0.04, location=(0, 0, -0.02))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("PreviewFloorMat")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.08, 0.085, 0.11, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.42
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
    add_area_light("KeyLight", (2.4 * hs, -3.2 * hs, 2.8 * hs), target, 240 * hs * hs, 2.2, (1.0, 0.96, 0.92))
    add_area_light("FillLight", (-2.6 * hs, -2.2 * hs, 1.9 * hs), target, 95 * hs * hs, 2.8, (0.76, 0.86, 1.0))
    add_area_light("RimLight", (0.2 * hs, 3.0 * hs, 2.6 * hs), target, 220 * hs * hs, 2.0, (0.85, 0.78, 1.0))

    # Camera framed at slight heroic 3/4 front angle (-Y is front)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 45
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_loc = Vector((1.15 * hs, -3.85 * hs, m["total_height"] * 0.56))
    cam_obj.location = cam_loc
    direction = Vector((0.0, 0.0, mid_z)) - cam_loc
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    temp_objs.append(cam_obj)

    return temp_objs, fmat


def export_standalone_weapon(weapon_obj, spec):
    """Export standalone weapon asset into Weapons/ (.blend, .fbx, .glb)."""
    WEAPONS_DIR.mkdir(parents=True, exist_ok=True)
    wname = weapon_obj.name
    # Temporarily unparent for clean local origin export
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

    # Restore parenting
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

    mats = make_materials(spec)
    m = get_r6_metrics(spec)

    head_obj = build_anime_head(spec, m, mats, col)
    torso_obj = build_anime_torso(spec, m, mats, col)
    rarm_obj = build_anime_arm(spec, m, mats, col, side=1)
    larm_obj = build_anime_arm(spec, m, mats, col, side=-1)
    rleg_obj = build_anime_leg(spec, m, mats, col, side=1)
    lleg_obj = build_anime_leg(spec, m, mats, col, side=-1)
    root_obj = create_root_part(spec, m, col)

    body_objs = [head_obj, torso_obj, rarm_obj, larm_obj, rleg_obj, lleg_obj]
    total_tris = balance_polycount(body_objs, spec)

    weapon_obj = build_weapon(spec, m, mats, col)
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

    # Save .blend (clean, without preview lights/floor)
    blend_path = out_dir / f"{char_id}.blend"
    fbx_path = out_dir / f"{char_id}.fbx"
    glb_path = out_dir / f"{char_id}.glb"
    preview_path = PREVIEW_DIR / f"{char_id}.png"

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    # Export FBX & GLB (character + armature + weapon)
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

    # Export standalone weapon
    export_standalone_weapon(weapon_obj, spec)

    # Render preview PNG
    if render_preview:
        temp_objs, fmat = setup_studio_render(m, preview_path, res=640, samples=14)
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
        "files": {
            "blend": str(blend_path.relative_to(BASE_DIR)),
            "fbx": str(fbx_path.relative_to(BASE_DIR)),
            "glb": str(glb_path.relative_to(BASE_DIR)),
            "preview": str(preview_path.relative_to(BASE_DIR)),
        },
    }
    print(f"BUILT {char_id} | body_tris={total_tris} | weapon_tris={weapon_tris} | mats={len(mats)} | actions={len(actions)}")
    return info


def main():
    argv = sys.argv
    if "--" in argv:
        args = argv[argv.index("--") + 1 :]
    else:
        args = []

    target_ids = None
    batch = "all"
    no_preview = "--no-preview" in args
    for i, a in enumerate(args):
        if a == "--ids" and i + 1 < len(args):
            target_ids = set(x.strip() for x in args[i + 1].split(",") if x.strip())
        elif a == "--batch" and i + 1 < len(args):
            batch = args[i + 1]

    if target_ids:
        specs = [s for s in ALL_CHARACTERS if s["id"] in target_ids]
    elif batch == "priority":
        specs = [s for s in ALL_CHARACTERS if s["priority"] <= 6]
    elif batch == "bosses_rest":
        specs = [s for s in ALL_CHARACTERS if 7 <= s["priority"] <= 14]
    elif batch == "npcs":
        specs = [s for s in ALL_CHARACTERS if s["category"] == "StoryNPCs"]
    else:
        specs = ALL_CHARACTERS

    results = []
    for spec in specs:
        results.append(build_one_character(spec, render_preview=not no_preview))

    # Append/update partial build log
    out_log = BASE_DIR / "Reports" / f"build_log_{batch}.json"
    out_log.parent.mkdir(parents=True, exist_ok=True)
    out_log.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Batch '{batch}' complete: {len(results)} characters built.")


if __name__ == "__main__":
    main()
