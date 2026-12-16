"""Camera = framing + move, auto-following a subject (no drift, always composed for 9:16).

shot["camera"] = {"frame": "full|medium|closeup|macro|wide", "on": "head|root|wrist.R|<object name>",
                  "move": "static|push_in|pull_out|orbit|crash_zoom|handheld|rise", "angle": 0 (deg around subject),
                  "tilt": 0 (deg, + looks down from above), "lens": 40}
Follow is baked: the subject point is sampled every frame, smoothed, then keyed, so motion is
silky (no constraint jitter). Close framings get real depth of field."""
import math
import bpy
from mathutils import Vector

MOVES = {}
# how much of the subject fits vertically (m), and where the subject point sits in frame (0 = centre, + = above)
FRAMES = {"wide": (4.5, 0.0), "full": (2.9, 0.08), "medium": (1.5, 0.06), "closeup": (0.5, 0.05), "macro": (0.16, 0.0)}
AIM_BONE = {"full": "spine03", "medium": "neck01", "closeup": "head", "macro": "head", "wide": "spine03"}


def move(name):
    def deco(fn):
        MOVES[name] = fn
        return fn
    return deco


def _subject_points(o, a, b):
    """World positions of the follow point for frames a..b (smoothed)."""
    scene = bpy.context.scene
    on = o.get("on")
    arms = [x for x in scene.objects if x.type == "ARMATURE"]
    arm = arms[0] if arms else None
    obj = scene.objects.get(on) if on else None
    frame = o.get("frame", "full")
    bone = on if (arm and on and on in arm.pose.bones) else AIM_BONE.get(frame, "spine03")
    pts, spread = [], []
    for f in range(a, b + 1):
        scene.frame_set(f)
        if obj is not None:
            p = obj.matrix_world.translation.copy()
        elif arm is not None and bone in arm.pose.bones:
            ps = []  # several characters (versus/crowd) → frame their centre
            for ar in arms:
                pb = ar.pose.bones[bone]
                ps.append(ar.matrix_world @ ((pb.head + pb.tail) / 2 if frame in ("closeup", "macro") else pb.head))
            p = sum(ps, Vector()) / len(ps)
            spread.append(max((abs(a.x - b.x) for a in ps for b in ps), default=0.0))
        else:
            p = Vector(o.get("target", (0, 0, 1.0)))
        pts.append(p)
    o["_spread"] = max(spread, default=0.0)  # widest gap between characters → frame must fit all of them
    k = o.get("smooth", 12)  # frames; bigger = calmer camera
    out = []
    for i in range(len(pts)):
        win = pts[max(0, i - k):i + k + 1]
        out.append(sum(win, Vector()) / len(win))
    return out


def _vfov(cam):
    s = bpy.context.scene.render
    sensor = cam.data.sensor_width  # AUTO fit: applies to the larger dimension (height in 9:16)
    return 2 * math.atan(sensor / 2 / cam.data.lens) if s.resolution_y >= s.resolution_x else 2 * math.atan(sensor * s.resolution_y / s.resolution_x / 2 / cam.data.lens)


def setup(o, a, b):
    scene = bpy.context.scene
    bpy.ops.object.camera_add(); cam = bpy.context.object; cam.name = "cam"
    cam.data.lens = o.get("lens", 40 if o.get("frame") not in ("closeup", "macro") else 65)
    scene.camera = cam
    bpy.ops.object.empty_add(); aim = bpy.context.object; aim.name = "cam_aim"
    tr = cam.constraints.new("TRACK_TO"); tr.target = aim; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    frame = o.get("frame", "full")
    size, bias = FRAMES[frame]
    dist0 = (size / 2) / math.tan(_vfov(cam) / 2)
    pts = _subject_points(o, a, b)
    if o.get("_spread"):  # 9:16 frame is narrow: make sure every character fits horizontally (+0.9 m for arms)
        size = max(size, (o["_spread"] + 0.9) * 16 / 9)
        dist0 = (size / 2) / math.tan(_vfov(cam) / 2)
    ang, tilt = math.radians(o.get("angle", 0)), math.radians(o.get("tilt", 6))
    mv = MOVES[o.get("move", "static")]
    for i, f in enumerate(range(a, b + 1)):
        t = i / max(1, b - a)
        d, da, dt, dz = mv(t, o)
        dist = dist0 * d
        A = ang + math.radians(da); T = tilt + math.radians(dt)
        p = pts[i] + Vector((0, 0, -bias * size + dz))
        off = Vector((math.sin(A) * math.cos(T), -math.cos(A) * math.cos(T), math.sin(T))) * dist
        if f == a or f == b or i % 2 == 0:
            aim.location = p; aim.keyframe_insert("location", frame=f)
            cam.location = p + off; cam.keyframe_insert("location", frame=f)
            if mv is MOVES["crash_zoom"]:
                cam.data.lens = o.get("lens", 40) * (1 + 1.4 * min(1, t * 6)); cam.data.keyframe_insert("lens", frame=f)
    if frame in ("closeup", "macro") or o.get("dof"):
        cam.data.dof.use_dof = True; cam.data.dof.focus_object = aim
        cam.data.dof.aperture_fstop = o.get("fstop", 2.0 if frame == "closeup" else 1.4)
    if o.get("move") == "handheld":
        for axis in range(3):
            fc = None
            ad = cam.animation_data
            # small noise on top of the baked path
            for fcu in _fcurves(cam):
                if fcu.data_path == "location" and fcu.array_index == axis:
                    fc = fcu
            if fc:
                m = fc.modifiers.new("NOISE"); m.scale = 18; m.strength = 0.012 * dist0; m.phase = axis * 13
    return cam


def _fcurves(obj):
    ad = obj.animation_data
    act = ad and ad.action
    if not act:
        return []
    if hasattr(act, "fcurves") and act.fcurves:
        return list(act.fcurves)
    out = []  # Blender 4.4+/5 layered actions
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += list(cb.fcurves)
    return out


# moves: t in 0..1 → (distance factor, extra angle deg, extra tilt deg, extra height m). Eased.
ease = lambda t: t * t * (3 - 2 * t)


@move("static")
def _static(t, o): return 1.0, 0, 0, 0


@move("handheld")
def _hand(t, o): return 1.0, 0, 0, 0


@move("push_in")
def _push(t, o): return 1.0 - 0.15 * ease(t), 0, 0, 0


@move("pull_out")
def _pull(t, o): return 0.75 + 0.35 * ease(t), 0, 0, 0


@move("orbit")
def _orbit(t, o): return 1.0, -35 + 70 * ease(t), 0, 0


@move("rise")
def _rise(t, o): return 1.0, 0, -5 + 35 * ease(t), 0


@move("crash_zoom")
def _crash(t, o): return 1.0, 0, 0, 0
