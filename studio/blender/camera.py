"""Camera moves as presets (keyframed, eased). Add a move = add a function."""
import math
import bpy
import studio

MOVES = {}


def move(name):
    def deco(fn):
        MOVES[name] = fn
        return fn
    return deco


def _key(obj, prop, frame, value):
    setattr(obj, prop, value); obj.keyframe_insert(prop, frame=frame)


@move("static")
def _static(c, t, a, b, o):
    pass


@move("push_in")
def _push(c, t, a, b, o):
    _key(c, "location", a, (o.get("side", 0), -o.get("dist", 3.8), 1.25))
    _key(c, "location", b, (o.get("side", 0), -o.get("dist", 3.8) * 0.72, 1.35))


@move("orbit")
def _orbit(c, t, a, b, o):
    d = o.get("dist", 3.8)
    for i, f in enumerate((a, (a + b) // 2, b)):
        ang = math.radians(-30 + 30 * i)
        _key(c, "location", f, (d * math.sin(ang), -d * math.cos(ang), 1.3))


@move("crash_zoom")
def _crash(c, t, a, b, o):
    _key(c.data, "lens", a, 35); _key(c.data, "lens", min(b, a + 8), 85)


def setup(o, a, b):
    c, t = studio.camera(target=tuple(o.get("target", (0, 0, 0.95))), dist=o.get("dist", 3.8), height=1.25, lens=o.get("lens", 45))
    MOVES[o.get("move", "static")](c, t, a, b, o)
    return c
