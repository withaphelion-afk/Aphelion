"""Shot JSON → Blender scene. Phase 1 has the 'studio' scene; more types register here.
shot = {"scene": "studio", "duration": 3.0, "fps": 30, "characters": [{"look": "ari"}],
        "camera": {"move": "push_in"}}"""
import bpy
import studio
import character
import camera as cam
import face
import motion
import env

SCENES = {}


def scene(name):
    def deco(fn):
        SCENES[name] = fn
        return fn
    return deco


def actor(c, fps):
    """Character from a shot entry: {"look", "x", "y", "perform": [[action, secs, expression?], ...]}."""
    body, arm = character.build_character(c.get("look", "ari"))
    arm.location.x, arm.location.y = c.get("x", 0.0), c.get("y", 0.0)
    bpy.context.view_layer.update()
    plan = c.get("perform") or []
    if plan:
        face.ensure(body)
        motion.perform(arm, [(p[0], p[1]) for p in plan], fps=fps)
        f, prev = 1, None
        for p in plan:  # expressions land with each action
            if len(p) > 2:
                prev = face.expression(body, p[2], f, prev=prev)
            f += round(p[1] * fps)
        face.blinks(body, 1, f, fps)
    return body, arm


@scene("studio")
def _studio(shot):
    studio.blue_studio(); _cast(shot)


def _cast(shot):
    out = []; tracked = False
    for c in shot.get("characters", [{"look": "ari"}]):
        body, arm = actor(c, shot.get("fps", 30))
        if c.get("xray"):
            opt = c["xray"] if isinstance(c["xray"], dict) else {}
            want = bool(opt.get("organs")) or bool(shot.get("track"))
            anchors = env.xray(body, arm, organs=want)
            if anchors and shot.get("track") and not tracked:
                s = bpy.context.scene; tracked = True
                env.track(arm, shot["track"], anchors, s.frame_start, s.frame_end)
        out.append((body, arm))
    return out


@scene("outdoor")
def _outdoor(shot):
    env.outdoor(shot.get("time", "day"), shot.get("ground", "grass")); _cast(shot)


@scene("space")
def _space(shot):
    env.space(shot.get("earth", True)); _cast(shot)


@scene("xray")
def _xray(shot):
    """Studio, but every character is x-rayed (darker backdrop so the glow reads)."""
    studio.blue_studio(top=(0.0, 0.02, 0.12), bottom=(0.0, 0.06, 0.25))
    for c in shot.setdefault("characters", [{"look": "ari"}]):
        c["xray"] = c.get("xray") or True
    _cast(shot)


@scene("versus")
def _versus(shot):
    """Two characters side by side (left vs right), split backdrop tint."""
    studio.blue_studio()
    cs = shot.setdefault("characters", [{"look": "ari"}, {"look": "mira"}])
    for c, x in zip(cs, (-0.55, 0.55)):
        c.setdefault("x", x)
    _cast(shot)


def build(shot):
    fps = shot.get("fps", 30)
    studio.reset(fps=fps)
    s = bpy.context.scene
    plan_len = max((sum(p[1] for p in c.get("perform", [])) for c in shot.get("characters", [])), default=0)
    s.frame_start, s.frame_end = 1, max(2, round((shot.get("duration") or plan_len or 3.0) * fps))
    SCENES[shot.get("scene", "studio")](shot)
    cam.setup(shot.get("camera", {}), s.frame_start, s.frame_end)
    s.frame_set(s.frame_start)
    return s
