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
_REF = {}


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


def retarget(target, bvh_path, start=1, frames=None, src_range=None, yaw=None, fps=30, blend=8, face=(0, -1), damp=None):
    """Bake mocap onto `target` from scene frame `start`. src_range=(a,b) picks part of the clip (frames at scene fps).
    Continuity: the clip starts where the character currently stands (root xy at start-1), turned so it initially
    faces `face` (default: toward the camera, -Y), and blends from the previous pose over `blend` frames."""
    scene = bpy.context.scene
    src = import_bvh(bvh_path, fps)
    act = src.animation_data.action
    a0, a1 = (int(x) for x in act.frame_range)
    a0 += 2  # these BVH files start with a calibration T-pose frame
    if src_range:
        a0, a1 = a0 + src_range[0], min(a1, a0 + src_range[1])
    n = frames or (a1 - a0 + 1)

    # reference poses: source = its rest (BVH zero pose is a T-pose); target = MPFB's T-pose (cached per rig,
    # computed before any animation exists so keyed values can't leak into the reference)
    ref_t = json.load(open(_tpose_json()))["bone_rotations"]
    if target.name not in _REF:
        for pb in target.pose.bones:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = ref_t.get(pb.name, (0, 0, 0))
            pb.location = (0, 0, 0)
        bpy.context.view_layer.update()
        _REF[target.name] = ({t: _world_rot(target, target.pose.bones[t]) for t in MAP.values()},
                             {pb.name: pb.rotation_euler.to_quaternion() for pb in target.pose.bones})
    tgt_ref, ref_q = _REF[target.name]
    src_rest = {s: (src.matrix_world @ src.data.bones[s].matrix_local).to_quaternion() for s in MAP}
    # hip height ratio for root motion
    scene.frame_set(a0)  # BVH rest hip sits at the origin; the first frame's hip height is the real one
    s_hip = src.matrix_world @ src.pose.bones["hip"].head
    t_hip = target.matrix_world @ target.data.bones["root"].head_local
    scale = t_hip.z / max(1e-6, s_hip.z)
    def facing(lh, rh):  # forward direction in XY from the hip line (left→right thigh); verified against walk direction
        side = lh - rh
        return math.atan2(-side.x, side.y)
    # 1) yr: source rest orientation → target rest orientation (target rig faces -Y)
    rest = lambda b: src.matrix_world @ src.data.bones[b].head_local
    yr = Quaternion((0, 0, 1), -math.pi / 2 - facing(rest("lThigh"), rest("rThigh")))
    # 2) R: turn the whole performance so it starts facing `face` (or by an explicit yaw)
    scene.frame_set(a0)
    pose_ = lambda b: yr @ (src.matrix_world @ src.pose.bones[b].head)
    start_dir = facing(pose_("lThigh"), pose_("rThigh"))
    turn = math.radians(yaw) if yaw is not None else math.atan2(face[1], face[0]) - start_dir
    R = Quaternion((0, 0, 1), turn)
    # where the character stands now (continuity between clips)
    prev = None; here = None
    if start > 1 and target.animation_data and target.animation_data.action:
        scene.frame_set(start - 1)
        prev = {t: target.pose.bones[t].matrix.to_quaternion() for t in MAP.values()}
        here = target.matrix_world @ target.pose.bones["root"].head
    order = _order(target, list(MAP.values()))
    inv = {v: k for k, v in MAP.items()}
    for pb in target.pose.bones:  # quaternion mode; unmapped bones keep the T-pose reference
        pb.rotation_mode = "QUATERNION"
        if pb.name not in inv:
            pb.rotation_quaternion = ref_q[pb.name]
            pb.keyframe_insert("rotation_quaternion", frame=start)
    aw = target.matrix_world.to_quaternion().inverted()  # world → armature space
    base_loc = None; d_first = {}
    if damp:  # calm mode: reference = clip-average arm pose, so arms hover near their typical rest, not the first frame
        acc = {}
        for i in range(n):
            scene.frame_set(a0 + i)
            for t in order:
                if inv[t][1:] in ("Shldr", "ForeArm", "Hand", "Collar"):
                    q = _world_rot(src, src.pose.bones[inv[t]]) @ src_rest[inv[t]].inverted()
                    a_ = acc.setdefault(t, Quaternion((0, 0, 0, 0)))
                    if a_.dot(q) < 0: q = -q
                    acc[t] = a_ + q if a_.magnitude else q.copy()
        d_first = {t: q.normalized() for t, q in acc.items()}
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
            if damp and inv[t][1:] in ("Shldr", "ForeArm", "Hand", "Collar"):  # calm: shrink motion around the first pose
                d0 = d_first[t]
                delta = d0.slerp(delta, damp)
            want = aw @ R @ yr @ delta @ yr.inverted() @ tgt_ref[t]
            if prev and i < blend:  # ease out of the previous clip's pose
                want = prev[t].slerp(want, (i + 1) / (blend + 1))
            M = want.to_matrix().to_4x4()
            if t == "root":
                off = R @ yr @ ((hip_w - base_loc) * scale)
                anchor = t_hip.copy()
                if here is not None:
                    anchor.x, anchor.y = here.x, here.y
                M.translation = target.matrix_world.inverted() @ (anchor + off)
            else:
                M.translation = pb.matrix.translation
            pb.matrix = M
            bpy.context.view_layer.update()
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if t == "root":
                pb.keyframe_insert("location", frame=f)
    bpy.data.objects.remove(src)
    for a_ in list(bpy.data.actions):  # drop the imported clip's action
        if a_.users == 0:
            bpy.data.actions.remove(a_)
    ground_snap(target, start, start + n - 1)
    return n


LIB = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "motions.json")))


def mocap_root():
    for c in (os.environ.get("MOCAP_DIR"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".cache", "3d", "cmu", "CMU_EcstasyMotion_BVH")):
        if c and os.path.isdir(c):
            return c
    raise FileNotFoundError("mocap library missing: run ./setup3d.sh")


def perform(target, plan, fps=30, start=1):
    """plan = [("walk", 2.5), ("hands_head", 2.0), ...] → baked, blended, continuous. Returns end frame."""
    f = start
    for action, secs in plan:
        e = LIB[action]; n = max(2, round(secs * fps))
        r = e.get("range", [0, 9999]); rng = (round(r[0] * fps), round(r[1] * fps))
        f += retarget(target, os.path.join(mocap_root(), e["clip"]), start=f, frames=min(n, rng[1] - rng[0]), src_range=rng, fps=fps, damp=e.get("damp"))
    return f - 1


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
