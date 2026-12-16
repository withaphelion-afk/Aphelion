"""Shot JSON → Blender scene. Phase 1 has the 'studio' scene; more types register here.
shot = {"scene": "studio", "duration": 3.0, "fps": 30, "characters": [{"look": "ari"}],
        "camera": {"move": "push_in"}}"""
import bpy
import studio
import character
import camera as cam
import face
import motion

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
    studio.blue_studio()
    for c in shot.get("characters", [{"look": "ari"}]):
        actor(c, shot.get("fps", 30))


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
