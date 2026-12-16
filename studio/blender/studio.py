"""Reusable stage: clean blue gradient studio, soft key light, camera presets. Cycles or Eevee."""
import math
import bpy


EEVEE = "BLENDER_EEVEE" if bpy.app.version >= (5, 0, 0) else "BLENDER_EEVEE_NEXT"  # renamed back in Blender 5


def reset(w=1080, h=1920, fps=30, engine="EEVEE"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y, s.render.fps = w, h, fps
    s.render.engine = EEVEE if engine == "EEVEE" else "CYCLES"
    if engine != "EEVEE":
        s.cycles.samples, s.cycles.use_denoising = 32, True
    # AgX handles skin highlights (no blown-out faces); the Punchy look keeps the brand blue saturated
    s.view_settings.view_transform = "AgX"
    for look in ("AgX - Punchy", "Punchy"):  # name differs between Blender versions
        try:
            s.view_settings.look = look
            break
        except TypeError:
            pass
    return s


def blue_studio(top=(0.0, 0.12, 0.9), bottom=(0.08, 0.45, 1.0)):
    """Infinite-looking backdrop: world gradient + curved floor that blends into it."""
    w = bpy.data.worlds.new("bg"); bpy.context.scene.world = w; w.use_nodes = True
    n = w.node_tree.nodes; l = w.node_tree.links; n.clear()
    tc, sep, ramp, bg, out = (n.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB", "ShaderNodeBackground", "ShaderNodeOutputWorld"))
    l.new(tc.outputs["Window"], sep.inputs[0]); l.new(sep.outputs["Y"], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (*bottom, 1); ramp.color_ramp.elements[1].color = (*top, 1)
    l.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0; l.new(bg.outputs[0], out.inputs[0])
    # shadow-catcher floor so the character grounds without a visible plane edge
    bpy.ops.mesh.primitive_plane_add(size=60); floor = bpy.context.object
    floor.is_shadow_catcher = True
    # lights: big soft key, rim, fill
    for loc, e, size in (((2.5, -3, 4), 420, 4), ((-3, 2, 3), 380, 3), ((-3, -3, 1.5), 140, 5)):
        bpy.ops.object.light_add(type="AREA", location=loc); L = bpy.context.object
        L.data.energy, L.data.size = e, size
        d = -L.location; L.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(target=(0, 0, 1.0), dist=4.5, height=1.2, lens=50, side=0.0):
    bpy.ops.object.camera_add(location=(side, -dist, height)); cam = bpy.context.object
    cam.data.lens = lens
    bpy.ops.object.empty_add(location=target); t = bpy.context.object; t.name = "cam_target"
    c = cam.constraints.new("TRACK_TO"); c.target = t; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    return cam, t
