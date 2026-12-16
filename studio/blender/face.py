"""Face acting: expressions, blinks, lip movement, from CC0 ARKit-style face units (MakeHuman faceunits01).
  ensure(body)                          → loads the 52 face shape keys once (weight 0)
  expression(body, "shocked", frame)    → blends to a preset over ~6 frames
  blinks(body, a, b)                    → natural blinks every 2.5–5 s
  lipsync(body, wav, a, fps)            → jaw/lips follow the voice loudness"""
import math, os, random, wave
import bpy
import numpy as np
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.services.locationservice import LocationService

UNITS = None
EXPR = {
    "neutral": {},
    "smile": {"mouthSmileLeft": .75, "mouthSmileRight": .75, "cheekSquintLeft": .35, "cheekSquintRight": .35, "eyeSquintLeft": .2, "eyeSquintRight": .2},
    "big_smile": {"mouthSmileLeft": 1, "mouthSmileRight": 1, "jawOpen": .25, "cheekSquintLeft": .6, "cheekSquintRight": .6},
    "shocked": {"jawOpen": .55, "eyeWideLeft": .9, "eyeWideRight": .9, "browInnerUp": .9, "browOuterUpLeft": .7, "browOuterUpRight": .7, "mouthFunnel": .25},
    "worried": {"browInnerUp": .8, "mouthFrownLeft": .5, "mouthFrownRight": .5, "mouthStretchLeft": .2, "mouthStretchRight": .2},
    "thinking": {"browDownLeft": .4, "browOuterUpRight": .5, "mouthPressLeft": .4, "mouthRight": .3, "eyeSquintLeft": .3},
    "disgust": {"noseSneerLeft": .8, "noseSneerRight": .8, "mouthUpperUpLeft": .6, "mouthUpperUpRight": .6, "browDownLeft": .5, "browDownRight": .5},
    "pain": {"eyeSquintLeft": .9, "eyeSquintRight": .9, "browDownLeft": .7, "browDownRight": .7, "mouthStretchLeft": .7, "mouthStretchRight": .7, "jawOpen": .2},
    "smirk": {"mouthSmileLeft": .6, "mouthDimpleLeft": .4, "browOuterUpLeft": .3},
}


def _units_dir():
    return os.path.join(LocationService.get_user_data(), "targets", "faceunits")


def ensure(body):
    global UNITS
    d = _units_dir()
    names = sorted(f[:-7] for f in os.listdir(d) if f.endswith(".target"))
    for n in names:
        if not body.data.shape_keys or n not in body.data.shape_keys.key_blocks:
            TargetService.load_target(body, os.path.join(d, n + ".target"), weight=0.0, name=n)
    UNITS = names
    # eyebrow meshes ride on the face surface so brows move with the expression
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == body.parent and "eyebrow" in o.name.lower():
            m = o.modifiers.new("follow_face", "SURFACE_DEFORM"); m.target = body
            with bpy.context.temp_override(object=o, active_object=o):
                bpy.ops.object.surfacedeform_bind(modifier=m.name)
    return names


def _key(body, unit, frame, value):
    kb = body.data.shape_keys.key_blocks.get(unit)
    if kb is not None:
        kb.value = value
        kb.keyframe_insert("value", frame=frame)


def expression(body, name, frame, blend=6, prev=None, strength=1.3, jaw=True):
    """Blend from `prev` (dict or preset name) to preset `name`, landing at frame+blend.
    strength > 1 exaggerates for readability on a phone screen. jaw=False when lip-sync drives the jaw."""
    p = EXPR.get(prev, prev) if isinstance(prev, str) else (prev or {})
    t = {u: min(1.0, v * strength) for u, v in EXPR[name].items()}
    for u in set(p) | set(t):
        if u == "jawOpen" and not jaw:
            continue
        _key(body, u, frame, p.get(u, 0))
        _key(body, u, frame + blend, t.get(u, 0))
    return t


def blinks(body, a, b, fps=30, seed=1):
    r = random.Random(seed); f = a + r.randint(10, 40)
    while f < b - 6:
        for u in ("eyeBlinkLeft", "eyeBlinkRight"):
            _key(body, u, f - 1, 0); _key(body, u, f + 2, 1); _key(body, u, f + 5, 0)
        f += int(fps * r.uniform(2.5, 5.0))


def lipsync(body, wav_path, a, fps=30, base_open=None, gain=1.6):
    """Jaw + lips follow the voice: RMS loudness per frame → jawOpen, with a little funnel/close variety.
    base_open: {frame: value} expression jaw offsets (e.g. shocked) added on top."""
    with wave.open(wav_path) as w:
        sr, n = w.getframerate(), w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32)
        if w.getnchannels() > 1:
            x = x.reshape(-1, w.getnchannels()).mean(1)
    x /= 32768.0
    hop = sr / fps
    frames = int(len(x) / hop)
    rms = np.array([np.sqrt(np.mean(x[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-9) for i in range(frames)])
    env = np.clip((rms / (np.percentile(rms, 95) + 1e-6)) * gain - 0.15, 0, 1)
    env = np.convolve(env, [0.25, 0.5, 0.25], mode="same")  # smooth, like real jaw motion
    for i, v in enumerate(env):
        f = a + i
        _key(body, "jawOpen", f, min(1.0, 0.45 * v + (base_open or {}).get(f, 0)))
        _key(body, "mouthFunnel", f, 0.25 * v * (0.5 + 0.5 * math.sin(i * 0.9)))
        _key(body, "mouthClose", f, 0.15 * (1 - v))
    return frames
