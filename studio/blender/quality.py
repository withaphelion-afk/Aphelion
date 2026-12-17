"""Three render levels, same scene code. Pick with --quality.
draft   = seconds per frame on any machine, for checking motion/framing.
preview = half resolution, for approving a look.
final   = 1080x1920 30fps, what gets posted."""
import bpy
from studio import EEVEE

PRESETS = {
    "draft":   dict(scale=25, engine="CYCLES", samples=6, eevee_samples=4),
    "preview": dict(scale=50, engine="AUTO", samples=24, eevee_samples=16),
    "final":   dict(scale=100, engine="CYCLES", samples=48, eevee_samples=64),  # 1080x1920 master; adaptive + denoiser make 48 look like 128 at ~1/3 the time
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


def _optix() -> bool:
    try:
        return bpy.context.preferences.addons["cycles"].preferences.compute_device_type == "OPTIX"
    except Exception:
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
        e = s.eevee
        for k, v in dict(use_raytracing=name != "draft", ray_tracing_method="SCREEN", use_shadows=True,
                         shadow_ray_count=2 if name.startswith("final") else 1, shadow_step_count=8,
                         use_volumetric_shadows=True, fast_gi_method="GLOBAL_ILLUMINATION",
                         use_fast_gi=True, fast_gi_resolution="2", horizon_quality=0.75).items():
            try:
                setattr(e, k, v)
            except (AttributeError, TypeError):
                pass
        try:
            e.ray_tracing_options.resolution_scale = "1" if name.startswith("final") else "2"
            e.ray_tracing_options.use_denoise = True
        except (AttributeError, TypeError):
            pass
    else:
        r.engine = "CYCLES"
        s.cycles.device = "GPU" if gpu else "CPU"
        s.cycles.samples, s.cycles.use_denoising = q["samples"], True
        s.cycles.use_adaptive_sampling = True
        s.cycles.adaptive_threshold = 0.02
        s.cycles.denoiser = "OPTIX" if gpu and _optix() else "OPENIMAGEDENOISE"
        s.cycles.max_bounces, s.cycles.glossy_bounces, s.cycles.transparent_max_bounces = 8, 4, 16
        r.use_persistent_data = True  # keep BVH/textures between frames: same image, much faster animation
    r.image_settings.file_format = "PNG"
    r.use_motion_blur = name.startswith("final")
    return {"engine": r.engine, "gpu": gpu, "scale": q["scale"]}
