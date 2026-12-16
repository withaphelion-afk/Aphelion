"""Shot JSON → Blender scene. Phase 1 has the 'studio' scene; more types register here.
shot = {"scene": "studio", "duration": 3.0, "fps": 30, "characters": [{"look": "ari"}],
        "camera": {"move": "push_in"}}"""
import bpy
import studio
import character
import camera as cam

SCENES = {}


def scene(name):
    def deco(fn):
        SCENES[name] = fn
        return fn
    return deco


@scene("studio")
def _studio(shot):
    studio.blue_studio()
    for i, c in enumerate(shot.get("characters", [{"look": "ari"}])):
        body, arm = character.build_character(c.get("look", "ari"))
        root = arm or body
        root.location.x = c.get("x", 0.0)


def build(shot):
    fps = shot.get("fps", 30)
    studio.reset(fps=fps)
    s = bpy.context.scene
    s.frame_start, s.frame_end = 1, max(2, round(shot.get("duration", 3.0) * fps))
    SCENES[shot.get("scene", "studio")](shot)
    cam.setup(shot.get("camera", {}), s.frame_start, s.frame_end)
    return s
