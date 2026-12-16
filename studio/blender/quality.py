"""Three render levels, same scene code. Pick with --quality.
draft   = seconds per frame on any machine, for checking motion/framing.
preview = half resolution, for approving a look.
final   = 1080x1920 30fps, what gets posted."""
import bpy
from studio import EEVEE

PRESETS = {
    "draft":   dict(scale=25, engine="CYCLES", samples=6, eevee_samples=4),
    "preview": dict(scale=50, engine="AUTO", samples=24, eevee_samples=16),
    "final":   dict(scale=100, engine="CYCLES", samples=128, eevee_samples=64),  # crisp 1080x1920 master, path traced
    # no-compromise master: 2160x3840, path traced, denoised, motion blur
    "final4k": dict(scale=200, engine="CYCLES", samples=256, eevee_samples=128),
}


def has_gpu() -> bool:
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                if any(d.type == kind for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = d.type == kind
                    return True
            except TypeError:
                continue
    except Exception:
        pass
    return False


def apply(name: str, engine_override: str | None = None):
    q = PRESETS[name]; s = bpy.context.scene; r = s.render
    r.resolution_percentage = q["scale"]
    gpu = has_gpu()
    eng = engine_override or q["engine"]
    if eng == "AUTO":  # GPU laptop → Eevee (fast, great for a clean studio look); no GPU → Cycles CPU
        eng = "EEVEE" if gpu else "CYCLES"
    if eng == "EEVEE":
        r.engine = EEVEE
        s.eevee.taa_render_samples = q["eevee_samples"]
        try:
            s.eevee.use_raytracing = name != "draft"
        except AttributeError:
            pass
    else:
        r.engine = "CYCLES"
        s.cycles.device = "GPU" if gpu else "CPU"
        s.cycles.samples, s.cycles.use_denoising = q["samples"], True
        s.cycles.use_adaptive_sampling = True
    r.image_settings.file_format = "PNG"
    r.use_motion_blur = name.startswith("final")
    return {"engine": r.engine, "gpu": gpu, "scale": q["scale"]}
