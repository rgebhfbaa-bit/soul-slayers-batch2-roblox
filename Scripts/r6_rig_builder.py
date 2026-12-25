#!/usr/bin/env python3
"""Roblox R6 rig builder, Motor6D hierarchy, attachment sockets, polycount balancer, and Blender Actions."""

import math
import bpy
import bmesh
from mathutils import Vector, Euler

R6_BODY_PARTS = [
    "Head_mesh",
    "Torso_mesh",
    "RightArm_mesh",
    "LeftArm_mesh",
    "RightLeg_mesh",
    "LeftLeg_mesh",
    "RootPart",
]

R6_MOTOR6D_NAMES = [
    "RootJoint",
    "Neck",
    "Right Shoulder",
    "Left Shoulder",
    "Right Hip",
    "Left Hip",
]

COMMON_ACTIONS = ["Idle", "Walk", "Run", "CombatIdle", "Attack_01", "HitReact", "Death"]
BOSS_EXTRA_ACTIONS = ["BossIntro", "HeavyAttack", "SpecialAttack", "Transformation"]
NPC_EXTRA_ACTIONS = ["Talk", "IdleGesture", "Greeting"]


def count_mesh_tris(obj):
    if obj.type != "MESH":
        return 0
    me = obj.data
    me.calc_loop_triangles()
    return len(me.loop_triangles)


def total_rig_tris(body_objs):
    return sum(count_mesh_tris(o) for o in body_objs if o.name != "RootPart")


def balance_polycount(body_objs, spec):
    """Ensure character body mesh triangles land cleanly in target budget:
    NPC: 8,000–18,000 tris | Boss: 18,000–35,000 tris | Hard max: 40,000 tris.
    """
    is_boss = spec["category"] == "Bosses"
    min_tris = 18500 if is_boss else 8800
    max_tris = 34500 if is_boss else 17200
    target_tris = spec.get("target_tris", 26000 if is_boss else 12500)

    # First pass: apply gentle Catmull-Clark subsurf if under min_tris
    cur = total_rig_tris(body_objs)
    if cur < min_tris:
        # Subdivide Torso and Head first, then Limbs if still needed
        priority_order = ["Torso_mesh", "Head_mesh", "RightArm_mesh", "LeftArm_mesh", "RightLeg_mesh", "LeftLeg_mesh"]
        by_name = {o.name: o for o in body_objs}
        for nm in priority_order:
            if cur >= min_tris:
                break
            o = by_name.get(nm)
            if not o:
                continue
            mod = o.modifiers.new(name="R6_SmoothDetail", type="SUBSURF")
            mod.levels = 1
            mod.render_levels = 1
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=mod.name)
            cur = total_rig_tris(body_objs)

    # Second pass: if above max_tris, gently decimate proportional to each mesh's tri count
    cur = total_rig_tris(body_objs)
    if cur > max_tris:
        ratio = max(0.35, min(0.95, target_tris / float(cur)))
        for o in body_objs:
            if o.name == "RootPart":
                continue
            mod = o.modifiers.new(name="R6_BudgetDecimate", type="DECIMATE")
            mod.ratio = ratio
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=mod.name)
        cur = total_rig_tris(body_objs)

    return cur


def create_root_part(spec, m, collection):
    """Create Roblox HumanoidRootPart proxy named RootPart with exact R6 metadata."""
    hs = m["hs"]
    bm = bmesh.new()
    # Standard R6 HumanoidRootPart box (invisible / collision proxy in Roblox)
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.44 * hs, v.co.y * 0.24 * hs, v.co.z * 0.56 * hs))
    mesh = bpy.data.meshes.new("RootPart")
    bm.to_mesh(mesh)
    bm.free()

    root = bpy.data.objects.new("RootPart", mesh)
    root.location = Vector((0, 0, m["hip_z"] + 0.28 * hs))
    root.display_type = "WIRE"
    root.hide_render = True
    collection.objects.link(root)

    # Mandatory Roblox R6 metadata properties
    root["RobloxName"] = "HumanoidRootPart"
    root["RobloxClass"] = "Part"
    root["RigType"] = "R6"
    root["HasHumanoid"] = True
    root["HasAnimator"] = True
    root["PrimaryPart"] = True
    root["CanCollide"] = True
    root["Anchored"] = False
    root["Transparency"] = 1.0
    root["CharacterID"] = spec["id"]
    root["CharacterName"] = spec["name"]
    root["Category"] = spec["category"]
    root["Motor6D_Names"] = ",".join(R6_MOTOR6D_NAMES)
    root["AnimationNote"] = "Blender Actions only - NOT Roblox Animation IDs; convert & test in Roblox Studio."
    return root


def build_r6_armature(spec, m, body_dict, weapon_obj, collection):
    """Create R6_Armature with exact Motor6D bone names and rigid R6 skinning."""
    hs = m["hs"]
    arm_data = bpy.data.armatures.new("R6_Armature")
    arm_obj = bpy.data.objects.new("R6_Armature", arm_data)
    collection.objects.link(arm_obj)
    arm_obj.show_in_front = True

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    eb = arm_data.edit_bones

    # RootJoint (at HumanoidRootPart center -> Torso base)
    b_root = eb.new("RootJoint")
    b_root.head = Vector((0, 0, m["hip_z"]))
    b_root.tail = Vector((0, 0, m["torso_top_z"]))

    # Neck (Torso top -> Head crown)
    b_neck = eb.new("Neck")
    b_neck.head = Vector((0, 0, m["neck_z"]))
    b_neck.tail = Vector((0, 0, m["head_center_z"] + 0.16 * hs))
    b_neck.parent = b_root

    # Right Shoulder (+X side)
    b_rarm = eb.new("Right Shoulder")
    b_rarm.head = Vector((m["shoulder_x"], 0, m["shoulder_z"]))
    b_rarm.tail = Vector((m["shoulder_x"] + 0.05 * hs, -0.04 * hs, m["shoulder_z"] - 0.54 * hs))
    b_rarm.parent = b_root

    # Left Shoulder (-X side)
    b_larm = eb.new("Left Shoulder")
    b_larm.head = Vector((-m["shoulder_x"], 0, m["shoulder_z"]))
    b_larm.tail = Vector((-m["shoulder_x"] - 0.05 * hs, -0.04 * hs, m["shoulder_z"] - 0.54 * hs))
    b_larm.parent = b_root

    # Right Hip (+X side)
    b_rleg = eb.new("Right Hip")
    b_rleg.head = Vector((m["hip_x"], 0, m["hip_z"]))
    b_rleg.tail = Vector((m["hip_x"], 0, 0.04 * hs))
    b_rleg.parent = b_root

    # Left Hip (-X side)
    b_lleg = eb.new("Left Hip")
    b_lleg.head = Vector((-m["hip_x"], 0, m["hip_z"]))
    b_lleg.tail = Vector((-m["hip_x"], 0, 0.04 * hs))
    b_lleg.parent = b_root

    bpy.ops.object.mode_set(mode="OBJECT")

    # Bind each R6 mesh cleanly to its matching Motor6D bone (rigid R6 weighting)
    bone_map = {
        "Head_mesh": "Neck",
        "Torso_mesh": "RootJoint",
        "RightArm_mesh": "Right Shoulder",
        "LeftArm_mesh": "Left Shoulder",
        "RightLeg_mesh": "Right Hip",
        "LeftLeg_mesh": "Left Hip",
    }

    for part_name, bone_name in bone_map.items():
        obj = body_dict.get(part_name)
        if not obj:
            continue
        obj["CanCollide"] = part_name in ("Torso_mesh", "Head_mesh")
        obj["Anchored"] = False
        obj["RobloxPartName"] = part_name
        obj["Motor6D"] = bone_name
        # Parent to armature with rigid vertex group
        world_mat = obj.matrix_world.copy()
        obj.parent = arm_obj
        obj.matrix_world = world_mat
        vg = obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
        mod = obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm_obj

    # Parent RootPart to armature as reference proxy
    root_part = body_dict["RootPart"]
    root_world = root_part.matrix_world.copy()
    root_part.parent = arm_obj
    root_part.matrix_world = root_world

    # Create standard Roblox Attachments as Empties parented to bones
    attachments = {
        "RightGripAttachment": ("Right Shoulder", Vector((m["shoulder_x"] + 0.068 * hs, -0.05 * hs, m["shoulder_z"] - 0.56 * hs))),
        "LeftGripAttachment": ("Left Shoulder", Vector((-m["shoulder_x"] - 0.068 * hs, -0.05 * hs, m["shoulder_z"] - 0.56 * hs))),
        "BackAttachment": ("RootJoint", Vector((0, 0.14 * hs, m["torso_top_z"] - 0.22 * hs))),
        "NeckAttachment": ("RootJoint", Vector((0, 0, m["neck_z"]))),
        "HatAttachment": ("Neck", Vector((0, 0, m["head_center_z"] + 0.14 * hs))),
        "FaceAttachment": ("Neck", Vector((0, -0.13 * hs, m["head_center_z"]))),
    }
    attach_objs = {}
    for att_name, (bname, wpos) in attachments.items():
        emp = bpy.data.objects.new(att_name, None)
        emp.empty_display_type = "PLAIN_AXES"
        emp.empty_display_size = 0.06 * hs
        collection.objects.link(emp)
        emp.parent = arm_obj
        emp.parent_type = "BONE"
        emp.parent_bone = bname
        emp.location = Vector((0, 0, 0))
        # Compute local bone-relative offset in world space via matrix_parent_inverse
        bpy.context.view_layer.update()
        emp.matrix_world = arm_obj.matrix_world.copy()
        emp.matrix_world.translation = wpos
        emp["RobloxClass"] = "Attachment"
        emp["AttachmentName"] = att_name
        attach_objs[att_name] = emp

    # Attach standalone equippable weapon to RightGripAttachment (NOT merged into hand!)
    if weapon_obj is not None:
        grip = attach_objs["RightGripAttachment"]
        weapon_obj.parent = grip
        weapon_obj.location = Vector((0, 0, 0))
        # Heroic forward-outward combat grip (+X tilts +Z blade forward toward -Y)
        weapon_obj.rotation_euler = Euler((math.radians(58), math.radians(24), math.radians(-18)))
        weapon_obj["Equippable"] = True
        weapon_obj["AttachmentName"] = "RightGripAttachment"
        weapon_obj["CanCollide"] = False
        weapon_obj["Anchored"] = False
        weapon_obj["CharacterID"] = spec["id"]

    # Armature-level R6 metadata
    arm_obj["RobloxRigType"] = "R6"
    arm_obj["HasHumanoid"] = True
    arm_obj["HasAnimator"] = True
    arm_obj["PrimaryPart"] = "RootPart"
    arm_obj["Motor6D_Names"] = ",".join(R6_MOTOR6D_NAMES)
    arm_obj["CharacterID"] = spec["id"]
    arm_obj["CharacterName"] = spec["name"]
    arm_obj["Category"] = spec["category"]
    return arm_obj


def _kf(pb, frame, rot_xyz=None, loc_xyz=None):
    if rot_xyz is not None:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((math.radians(rot_xyz[0]), math.radians(rot_xyz[1]), math.radians(rot_xyz[2])), "XYZ")
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)
    if loc_xyz is not None:
        pb.location = Vector(loc_xyz)
        pb.keyframe_insert(data_path="location", frame=frame)


def build_blender_actions(arm_obj, spec):
    """Create organized Blender Actions (NOT Roblox Animation IDs) on the R6 Armature."""
    is_boss = spec["category"] == "Bosses"
    action_list = COMMON_ACTIONS + (BOSS_EXTRA_ACTIONS if is_boss else NPC_EXTRA_ACTIONS)
    arm_obj.animation_data_create()

    pbs = arm_obj.pose.bones
    created = []

    for act_name in action_list:
        act = bpy.data.actions.new(name=f"{spec['id']}_{act_name}")
        act.use_fake_user = True
        arm_obj.animation_data.action = act

        # Reset all bones to rest
        for pb in pbs:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (0, 0, 0)
            pb.location = (0, 0, 0)

        rj = pbs["RootJoint"]
        nk = pbs["Neck"]
        ra = pbs["Right Shoulder"]
        la = pbs["Left Shoulder"]
        rl = pbs["Right Hip"]
        ll = pbs["Left Hip"]

        if act_name == "Idle":
            _kf(rj, 1, (0, 0, 0), (0, 0, 0))
            _kf(rj, 25, (2, 0, 0), (0, 0, 0.015))
            _kf(rj, 49, (0, 0, 0), (0, 0, 0))
            _kf(nk, 1, (0, 0, 0)); _kf(nk, 25, (-2, 0, 2)); _kf(nk, 49, (0, 0, 0))
            _kf(ra, 1, (4, 0, 0)); _kf(ra, 25, (8, 0, -3)); _kf(ra, 49, (4, 0, 0))
            _kf(la, 1, (4, 0, 0)); _kf(la, 25, (7, 0, 3)); _kf(la, 49, (4, 0, 0))
        elif act_name == "Walk":
            for f, s in [(1, 1), (13, -1), (25, 1)]:
                _kf(rl, f, (26 * s, 0, 0))
                _kf(ll, f, (-26 * s, 0, 0))
                _kf(ra, f, (-22 * s, 0, 0))
                _kf(la, f, (22 * s, 0, 0))
                _kf(rj, f, (2, 3 * s, 0), (0, 0, 0.02 if s == 1 else 0.0))
        elif act_name == "Run":
            for f, s in [(1, 1), (9, -1), (17, 1)]:
                _kf(rl, f, (42 * s, 0, 0))
                _kf(ll, f, (-42 * s, 0, 0))
                _kf(ra, f, (-38 * s, 0, 0))
                _kf(la, f, (38 * s, 0, 0))
                _kf(rj, f, (12, 4 * s, 0), (0, 0, 0.035 if s == 1 else -0.01))
        elif act_name == "CombatIdle":
            _kf(rj, 1, (8, 0, -10)); _kf(rj, 20, (10, 0, -12), (0, 0, -0.02)); _kf(rj, 40, (8, 0, -10))
            _kf(ra, 1, (-35, 0, -15)); _kf(ra, 20, (-40, 0, -12)); _kf(ra, 40, (-35, 0, -15))
            _kf(la, 1, (-22, 0, 18)); _kf(la, 20, (-26, 0, 20)); _kf(la, 40, (-22, 0, 18))
            _kf(rl, 1, (-12, 0, 0)); _kf(ll, 1, (14, 0, 0))
        elif act_name == "Attack_01":
            _kf(rj, 1, (5, 0, -15)); _kf(rj, 10, (14, 0, 26)); _kf(rj, 22, (5, 0, -10))
            _kf(ra, 1, (-75, 0, -25)); _kf(ra, 10, (38, 0, 28)); _kf(ra, 22, (-20, 0, -10))
            _kf(la, 1, (-25, 0, 20)); _kf(la, 10, (18, 0, -10)); _kf(la, 22, (-15, 0, 15))
        elif act_name == "HitReact":
            _kf(rj, 1, (0, 0, 0)); _kf(rj, 6, (-22, 0, 8), (0, 0.04, 0)); _kf(rj, 16, (0, 0, 0), (0, 0, 0))
            _kf(nk, 1, (0, 0, 0)); _kf(nk, 6, (-18, 0, 12)); _kf(nk, 16, (0, 0, 0))
        elif act_name == "Death":
            _kf(rj, 1, (0, 0, 0), (0, 0, 0))
            _kf(rj, 18, (-88, 0, 6), (0, 0.35, -0.58))
            _kf(ra, 1, (0, 0, 0)); _kf(ra, 18, (-25, 0, -35))
            _kf(la, 1, (0, 0, 0)); _kf(la, 18, (-18, 0, 42))
        elif act_name == "BossIntro":
            _kf(rj, 1, (10, 0, 0), (0, 0, -0.05)); _kf(rj, 24, (-8, 0, 0), (0, 0, 0.06)); _kf(rj, 48, (0, 0, 0), (0, 0, 0))
            _kf(ra, 1, (0, 0, 0)); _kf(ra, 24, (-118, 0, -28)); _kf(ra, 48, (-20, 0, -8))
            _kf(la, 1, (0, 0, 0)); _kf(la, 24, (-105, 0, 26)); _kf(la, 48, (-12, 0, 10))
        elif act_name == "HeavyAttack":
            _kf(rj, 1, (-16, 0, -20)); _kf(rj, 16, (28, 0, 22)); _kf(rj, 32, (0, 0, 0))
            _kf(ra, 1, (-135, 0, -18)); _kf(ra, 16, (48, 0, 24)); _kf(ra, 32, (-12, 0, 0))
        elif act_name == "SpecialAttack":
            _kf(rj, 1, (-12, 0, 0), (0, 0, 0)); _kf(rj, 18, (-4, 0, 0), (0, 0, 0.22)); _kf(rj, 34, (22, 0, 0), (0, 0, 0))
            _kf(ra, 1, (-45, 0, -30)); _kf(ra, 18, (-125, 0, -45)); _kf(ra, 34, (-65, 0, 0))
            _kf(la, 1, (-45, 0, 30)); _kf(la, 18, (-125, 0, 45)); _kf(la, 34, (-65, 0, 0))
        elif act_name == "Transformation":
            _kf(rj, 1, (14, 0, 0), (0, 0, -0.06)); _kf(rj, 30, (-14, 0, 0), (0, 0, 0.26)); _kf(rj, 55, (0, 0, 0), (0, 0, 0))
            _kf(ra, 1, (-18, 0, 18)); _kf(ra, 30, (-112, 0, -52)); _kf(ra, 55, (-15, 0, -10))
            _kf(la, 1, (-18, 0, -18)); _kf(la, 30, (-112, 0, 52)); _kf(la, 55, (-15, 0, 10))
        elif act_name == "Talk":
            _kf(nk, 1, (0, 0, 0)); _kf(nk, 14, (8, 0, -6)); _kf(nk, 28, (-5, 0, 8)); _kf(nk, 42, (0, 0, 0))
            _kf(ra, 1, (-18, 0, -6)); _kf(ra, 18, (-42, 0, -14)); _kf(ra, 42, (-18, 0, -6))
        elif act_name == "IdleGesture":
            _kf(nk, 1, (0, 0, 0)); _kf(nk, 22, (4, 10, 6)); _kf(nk, 44, (0, 0, 0))
            _kf(la, 1, (0, 0, 0)); _kf(la, 22, (-32, 0, 18)); _kf(la, 44, (0, 0, 0))
        elif act_name == "Greeting":
            _kf(rj, 1, (0, 0, 0)); _kf(rj, 16, (18, 0, 0)); _kf(rj, 34, (0, 0, 0))
            _kf(ra, 1, (0, 0, 0)); _kf(ra, 14, (-88, 0, -18)); _kf(ra, 24, (-78, 0, -28)); _kf(ra, 34, (0, 0, 0))

        created.append(act.name)

    # Leave Idle action active at frame 1 for clean export & preview
    idle_act = bpy.data.actions.get(f"{spec['id']}_Idle")
    if idle_act:
        arm_obj.animation_data.action = idle_act
    bpy.context.scene.frame_set(1)
    return created
