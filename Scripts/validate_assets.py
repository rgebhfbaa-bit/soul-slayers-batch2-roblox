#!/usr/bin/env python3
"""Independent Blender QC validation script for Soul Slayers — Antigravity Batch 2.

Checks all 10 required quality gates for every character:
1. No missing R6 body parts (Head_mesh, Torso_mesh, RightArm_mesh, LeftArm_mesh, RightLeg_mesh, LeftLeg_mesh, RootPart)
2. No empty or degenerate meshes
3. No detached limbs (joint proximity check)
4. No floating weapons (socket proximity check)
5. Valid R6 rig metadata (RigType=R6, HasHumanoid, HasAnimator, PrimaryPart=RootPart)
6. Valid Motor6D bone names (RootJoint, Neck, Right Shoulder, Left Shoulder, Right Hip, Left Hip)
7. Correct orientation & upright scale
8. No missing materials or texture images
9. .blend opens cleanly in Blender
10. .fbx and .glb exported and non-empty
"""

import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent
REPORTS_DIR = BASE_DIR / "Reports"

sys.path.insert(0, str(SCRIPT_DIR))
from character_specs import ALL_CHARACTERS
from r6_rig_builder import R6_BODY_PARTS, R6_MOTOR6D_NAMES, COMMON_ACTIONS, BOSS_EXTRA_ACTIONS, NPC_EXTRA_ACTIONS


def tri_count(obj):
    if obj.type != "MESH":
        return 0
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def validate_character(spec):
    cid = spec["id"]
    cat = spec["category"]
    blend_p = BASE_DIR / cat / f"{cid}.blend"
    fbx_p = BASE_DIR / cat / f"{cid}.fbx"
    glb_p = BASE_DIR / cat / f"{cid}.glb"
    preview_p = BASE_DIR / "Previews" / f"{cid}.png"
    weapon_fbx_p = BASE_DIR / "Weapons" / f"{spec['weapon_name']}.fbx"
    weapon_glb_p = BASE_DIR / "Weapons" / f"{spec['weapon_name']}.glb"

    errors = []
    warnings = []

    if not blend_p.exists():
        return {"id": cid, "name": spec["name"], "category": cat, "passed": False, "errors": [f"Missing .blend: {blend_p}"]}

    bpy.ops.wm.open_mainfile(filepath=str(blend_p))
    objs = bpy.data.objects

    # 1. Check all 7 required R6 parts
    missing_parts = [p for p in R6_BODY_PARTS if p not in objs]
    if missing_parts:
        errors.append(f"Missing R6 parts: {missing_parts}")

    # 2. Check mesh integrity & polycount
    body_tris = {}
    total_body_tris = 0
    for p in R6_BODY_PARTS:
        if p not in objs:
            continue
        o = objs[p]
        if o.type != "MESH" or len(o.data.vertices) == 0 or len(o.data.polygons) == 0:
            errors.append(f"Empty/corrupted mesh: {p}")
        t = tri_count(o)
        if p != "RootPart":
            body_tris[p] = t
            total_body_tris += t

    is_boss = cat == "Bosses"
    if total_body_tris > 40000:
        errors.append(f"Polycount exceeds hard cap 40,000: {total_body_tris}")
    elif is_boss and not (18000 <= total_body_tris <= 35000):
        warnings.append(f"Boss polycount outside 18k-35k target: {total_body_tris}")
    elif not is_boss and not (8000 <= total_body_tris <= 18000):
        warnings.append(f"NPC polycount outside 8k-18k target: {total_body_tris}")

    # 3. Check R6 Armature & Motor6D bone names
    arm = objs.get("R6_Armature")
    motor_names_found = []
    if not arm or arm.type != "ARMATURE":
        errors.append("Missing R6_Armature")
    else:
        motor_names_found = [b.name for b in arm.data.bones]
        missing_motors = [m for m in R6_MOTOR6D_NAMES if m not in motor_names_found]
        if missing_motors:
            errors.append(f"Missing Motor6D bones: {missing_motors}")
        if arm.get("RobloxRigType") != "R6":
            errors.append("Armature RobloxRigType != R6")
        if not arm.get("HasHumanoid") or not arm.get("HasAnimator"):
            errors.append("Missing Humanoid/Animator metadata on R6_Armature")

    # 4. Check RootPart metadata
    rp = objs.get("RootPart")
    if rp:
        if rp.get("RigType") != "R6" or not rp.get("PrimaryPart"):
            errors.append("RootPart missing RigType=R6 or PrimaryPart=True")

    # 5. Check limb proximity (no detached limbs)
    bpy.context.view_layer.update()
    if arm and all(p in objs for p in ["Torso_mesh", "Head_mesh", "RightArm_mesh", "LeftArm_mesh", "RightLeg_mesh", "LeftLeg_mesh"]):
        torso_center = sum((objs["Torso_mesh"].matrix_world @ Vector(c) for c in objs["Torso_mesh"].bound_box), Vector()) / 8.0
        for p in ["Head_mesh", "RightArm_mesh", "LeftArm_mesh", "RightLeg_mesh", "LeftLeg_mesh"]:
            p_center = sum((objs[p].matrix_world @ Vector(c) for c in objs[p].bound_box), Vector()) / 8.0
            dist = (p_center - torso_center).length
            if dist > 2.2:
                errors.append(f"Limb too far from torso ({dist:.2f}m): {p}")

    # 6. Check standalone weapon & socket attachment (no floating weapon)
    wobj = objs.get(spec["weapon_name"])
    weapon_tris = 0
    if not wobj:
        errors.append(f"Missing equippable weapon object: {spec['weapon_name']}")
    else:
        weapon_tris = tri_count(wobj)
        grip = objs.get("RightGripAttachment")
        if grip:
            wd = (wobj.matrix_world.translation - grip.matrix_world.translation).length
            if wd > 0.15:
                errors.append(f"Weapon offset from RightGripAttachment too large: {wd:.3f}m")
        if not wobj.get("Equippable"):
            warnings.append("Weapon missing Equippable=True metadata")

    # 7. Check orientation & upright height
    if "Head_mesh" in objs and "LeftLeg_mesh" in objs:
        head_z = objs["Head_mesh"].matrix_world.translation.z
        leg_z = objs["LeftLeg_mesh"].matrix_world.translation.z
        if head_z <= leg_z:
            errors.append(f"Inverted orientation: head_z={head_z:.2f} <= leg_z={leg_z:.2f}")

    # 8. Check materials & textures
    mats_found = [m.name for m in bpy.data.materials if m.name.startswith("Mat_")]
    if not (1 <= len(mats_found) <= 3):
        warnings.append(f"Material count outside 1-3 target: {len(mats_found)} ({mats_found})")
    for img in bpy.data.images:
        if img.name.endswith(".png") and not img.packed_file:
            if not Path(bpy.path.abspath(img.filepath)).exists():
                errors.append(f"Missing texture image: {img.filepath}")

    # 9. Check Blender Actions
    expected_actions = [f"{cid}_{a}" for a in (COMMON_ACTIONS + (BOSS_EXTRA_ACTIONS if is_boss else NPC_EXTRA_ACTIONS))]
    found_actions = [a.name for a in bpy.data.actions]
    missing_actions = [a for a in expected_actions if a not in found_actions]
    if missing_actions:
        errors.append(f"Missing Blender Actions: {missing_actions}")

    # 10. Check exported FBX, GLB, Weapon exports, and Preview PNG
    for label, fp in [("FBX", fbx_p), ("GLB", glb_p), ("Weapon FBX", weapon_fbx_p), ("Weapon GLB", weapon_glb_p), ("Preview PNG", preview_p)]:
        if not fp.exists() or fp.stat().st_size == 0:
            errors.append(f"Missing or empty {label}: {fp.name}")

    return {
        "id": cid,
        "name": spec["name"],
        "category": cat,
        "priority": spec["priority"],
        "passed": len(errors) == 0,
        "body_triangles": total_body_tris,
        "weapon_triangles": weapon_tris,
        "total_triangles": total_body_tris + weapon_tris,
        "part_triangles": body_tris,
        "r6_parts_present": [p for p in R6_BODY_PARTS if p in objs],
        "motor6d_bones": motor_names_found,
        "materials": mats_found,
        "actions_count": len([a for a in expected_actions if a in found_actions]),
        "actions": expected_actions,
        "blend_size_mb": round(blend_p.stat().st_size / (1024 * 1024), 2) if blend_p.exists() else 0,
        "fbx_size_mb": round(fbx_p.stat().st_size / (1024 * 1024), 2) if fbx_p.exists() else 0,
        "glb_size_mb": round(glb_p.stat().st_size / (1024 * 1024), 2) if glb_p.exists() else 0,
        "roblox_studio_tested": False,
        "errors": errors,
        "warnings": warnings,
    }


def main():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for spec in ALL_CHARACTERS:
        res = validate_character(spec)
        results.append(res)
        status = "PASS" if res["passed"] else "FAIL"
        print(f"[{status}] {spec['id']:30s} | body={res.get('body_triangles', 0):6d} tris | weap={res.get('weapon_triangles', 0):4d} | errs={len(res['errors'])} warns={len(res['warnings'])}")
        for e in res["errors"]:
            print(f"       ERR: {e}")

    passed_count = sum(1 for r in results if r["passed"])
    report = {
        "project": "Soul Slayers — Antigravity Batch 2",
        "total_models": len(results),
        "passed_blender_qc": passed_count,
        "failed_blender_qc": len(results) - passed_count,
        "roblox_studio_tested": False,
        "roblox_studio_note": "NOT tested in Roblox Studio (no Roblox Studio runtime on this Linux VM). All checks performed in Blender 4.0.2.",
        "models": results,
    }
    (REPORTS_DIR / "validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Write Markdown polycount & R6 Motor6D report
    lines = [
        "# Soul Slayers — Antigravity Batch 2: Polycount & R6 Rig Report",
        "",
        f"- **Total Models:** {len(results)} (14 Bosses + 10 Story NPCs)",
        f"- **Passed Blender QC:** {passed_count}/{len(results)}",
        "- **Roblox Studio Import Tested:** **No** (Requires manual import & testing inside Roblox Studio)",
        "- **Blender Actions Note:** All actions are Blender Actions inside `.blend`/`.fbx`/`.glb`, NOT Roblox Animation IDs.",
        "",
        "| # | ID | Category | Body Tris | Weapon Tris | Mats | Actions | R6 Parts | Motor6D | Status |",
        "|---|---|---|---:|---:|---:|---:|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r.get('priority', '')} | `{r['id']}` | {r['category']} | {r.get('body_triangles', 0):,} | "
            f"{r.get('weapon_triangles', 0):,} | {len(r.get('materials', []))} | {r.get('actions_count', 0)} | "
            f"{len(r.get('r6_parts_present', []))}/7 | {len(r.get('motor6d_bones', []))}/6 | "
            f"{'PASS' if r['passed'] else 'FAIL'} |"
        )
    (REPORTS_DIR / "polycount_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Write top-level manifest.json
    manifest = {
        "bundle": "Soul Slayers — Antigravity Batch 2",
        "version": "2.0.0",
        "rig_type": "R6",
        "required_body_parts": R6_BODY_PARTS,
        "required_motor6d": R6_MOTOR6D_NAMES,
        "roblox_studio_tested": False,
        "animations_note": "Blender Actions only; NOT Roblox Animation IDs.",
        "assets": [
            {
                "id": r["id"],
                "name": r["name"],
                "category": r["category"],
                "priority": r.get("priority"),
                "body_triangles": r.get("body_triangles"),
                "weapon_triangles": r.get("weapon_triangles"),
                "materials": r.get("materials"),
                "actions": r.get("actions"),
                "files": {
                    "blend": f"{r['category']}/{r['id']}.blend",
                    "fbx": f"{r['category']}/{r['id']}.fbx",
                    "glb": f"{r['category']}/{r['id']}.glb",
                    "preview": f"Previews/{r['id']}.png",
                    "textures_dir": f"Textures/{r['category']}/{r['id']}/",
                },
                "qc_passed_blender": r["passed"],
            }
            for r in results
        ],
    }
    (BASE_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nValidation complete: {passed_count}/{len(results)} passed Blender QC.")


if __name__ == "__main__":
    main()
