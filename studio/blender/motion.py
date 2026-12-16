"""Real motion on our character: CMU mocap (BVH) retargeted onto the MPFB 'default' rig, baked to keyframes.

Method (rest-pose independent): put both skeletons in a matching T-pose reference, then for every
frame give each mapped target bone the same world-space rotation *change* the source bone has
from its T-pose. Unmapped bones (twist bones, shoulders) follow their parents. The hip moves
are scaled by the leg-length ratio, so feet don't slide.
"""
import json, math, os
import bpy
from mathutils import Matrix, Quaternion

MAP = {  # CMU (Poser-friendly BVH) → MPFB default rig
    "hip": "root", "abdomen": "spine04", "chest": "spine02", "neck": "neck01", "head": "head",
    "lCollar": "clavicle.L", "lShldr": "upperarm01.L", "lForeArm": "lowerarm01.L", "lHand": "wrist.L",
    "rCollar": "clavicle.R", "rShldr": "upperarm01.R", "rForeArm": "lowerarm01.R", "rHand": "wrist.R",
    "lThigh": "upperleg01.L", "lShin": "lowerleg01.L", "lFoot": "foot.L",
    "rThigh": "upperleg01.R", "rShin": "lowerleg01.R", "rFoot": "foot.R",
}
MPFB_DATA = None


def _tpose_json():
    import bl_ext.user_default.mpfb as m
    return os.path.join(os.path.dirname(m.__file__), "data", "poses", "default_fk", "t-pose.json")


def _order(arm, names):
    depth = lambda b: 0 if b.parent is None else 1 + depth(b.parent)
    return sorted(names, key=lambda n: depth(arm.pose.bones[n]))


def _world_rot(arm, pb):
    return (arm.matrix_world @ pb.matrix).to_quaternion()


def import_bvh(path, fps):
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=path, global_scale=1.0, rotate_mode="NATIVE", axis_forward="-Z", axis_up="Y",
                            use_fps_scale=True, update_scene_fps=False, update_scene_duration=False)
    src = next(o for o in bpy.data.objects if o not in before)
    src.hide_render = True
    return src


def retarget(target, bvh_path, start=1, frames=None, src_range=None, yaw=0.0, fps=30):
    """Bake mocap onto `target` armature from scene frame `start`. src_range=(a,b) picks part of the clip
    (in clip frames at scene fps). Returns the number of baked frames."""
    scene = bpy.context.scene
    src = import_bvh(bvh_path, fps)
    act = src.animation_data.action
    a0, a1 = (int(x) for x in act.frame_range)
    a0 += 2  # these BVH files start with a calibration T-pose frame
    if src_range:
        a0, a1 = a0 + src_range[0], min(a1, a0 + src_range[1])
    n = frames or (a1 - a0 + 1)

    # reference poses: source = its rest (BVH zero pose is a T-pose); target = MPFB's T-pose
    ref_t = json.load(open(_tpose_json()))["bone_rotations"]
    for pb in target.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = ref_t.get(pb.name, (0, 0, 0))
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    tgt_ref = {t: _world_rot(target, target.pose.bones[t]) for t in MAP.values()}
    src_rest = {s: (src.matrix_world @ src.data.bones[s].matrix_local).to_quaternion() for s in MAP}
    # hip height ratio for root motion
    scene.frame_set(a0)  # BVH rest hip sits at the origin; the first frame's hip height is the real one
    s_hip = src.matrix_world @ src.pose.bones["hip"].head
    t_hip = target.matrix_world @ target.data.bones["root"].head_local
    scale = t_hip.z / max(1e-6, s_hip.z)
    yawq = Quaternion((0, 0, 1), math.radians(yaw))
    order = _order(target, list(MAP.values()))
    inv = {v: k for k, v in MAP.items()}
    held = {}
    for pb in target.pose.bones:  # quaternion mode; unmapped bones keep the T-pose reference
        q = pb.rotation_euler.to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q
        if pb.name not in inv:
            held[pb.name] = q
            pb.keyframe_insert("rotation_quaternion", frame=start)
    aw = target.matrix_world.to_quaternion().inverted()  # world → armature space
    base_loc = None
    for i in range(n):
        scene.frame_set(a0 + i)
        s_rot = {s_: _world_rot(src, src.pose.bones[s_]) for s_ in MAP}
        hip_w = src.matrix_world @ src.pose.bones["hip"].head
        if base_loc is None:
            base_loc = hip_w.copy()
        f = start + i
        for t in order:
            pb = target.pose.bones[t]
            delta = s_rot[inv[t]] @ src_rest[inv[t]].inverted()
            want = aw @ yawq @ delta @ yawq.inverted() @ tgt_ref[t]
            M = want.to_matrix().to_4x4()
            if t == "root":
                off = yawq @ ((hip_w - base_loc) * scale)
                M.translation = target.matrix_world.inverted() @ (t_hip + off)
            else:
                M.translation = pb.matrix.translation
            pb.matrix = M
            bpy.context.view_layer.update()
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if t == "root":
                pb.keyframe_insert("location", frame=f)
    bpy.data.objects.remove(src)
    ground_snap(target, start, start + n - 1)
    return n


def ground_snap(arm, a, b, floor=0.0, smooth=5):
    """Keep the lowest foot on the floor every frame (no floating/sinking from body-size differences).
    Offsets are smoothed so the body doesn't jitter."""
    scene = bpy.context.scene
    root = arm.pose.bones["root"]
    lows = []
    for f in range(a, b + 1):
        scene.frame_set(f)
        z = min((arm.matrix_world @ arm.pose.bones[n].tail).z for n in ("foot.L", "foot.R", "toe1-1.L", "toe1-1.R") if n in arm.pose.bones)
        lows.append(z)
    k = smooth
    sm = [sorted(lows[max(0, i - k):i + k + 1])[0] for i in range(len(lows))]  # rolling min: only lift/drop by contact
    for i, f in enumerate(range(a, b + 1)):
        scene.frame_set(f)
        M = root.matrix.copy()
        M.translation.z -= (sm[i] - floor) / max(arm.matrix_world.to_scale().z, 1e-6)
        root.matrix = M
        root.keyframe_insert("location", frame=f)
