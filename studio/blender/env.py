"""Environments beyond the blue studio. All procedural (no downloads), all reusable by any shot."""
import math, random
import bpy
import mathutils


def _world(color_fn):
    w = bpy.data.worlds.new("world"); bpy.context.scene.world = w; w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links; n.clear()
    out = n.new("ShaderNodeOutputWorld"); color_fn(n, l, out); return w


def _mat(name, color, rough=0.6, emit=0.0, emit_color=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*(emit_color or color), 1); b.inputs["Emission Strength"].default_value = emit
    return m


def _sun(strength=4.0, elev=35, az=30):
    bpy.ops.object.light_add(type="SUN"); s = bpy.context.object
    s.data.energy, s.data.angle = strength, math.radians(1.5)
    s.rotation_euler = (math.radians(90 - elev), 0, math.radians(az)); return s


def outdoor(time="day", ground="grass"):
    """Physical sky + sun + large ground with procedural grass/asphalt/sand, soft distance haze."""
    elev = {"day": 40, "golden": 8, "dusk": 2}.get(time, 40)
    def sky(n, l, out):
        t = n.new("ShaderNodeTexSky")
        for k, v in dict(sky_type="NISHITA", sun_elevation=math.radians(elev), sun_rotation=math.radians(30),
                         altitude=50, air_density=1.0, dust_density=1.5).items():
            try: setattr(t, k, v)
            except (AttributeError, TypeError): pass
        bg = n.new("ShaderNodeBackground"); bg.inputs[1].default_value = 0.12
        l.new(t.outputs[0], bg.inputs[0]); l.new(bg.outputs[0], out.inputs[0])
    _world(sky); _sun(3.5 if time == "day" else 2.0, elev)
    bpy.ops.mesh.primitive_plane_add(size=400); g = bpy.context.object; g.name = "ground"
    base = {"grass": (0.05, 0.16, 0.03), "asphalt": (0.04, 0.04, 0.045), "sand": (0.45, 0.33, 0.18)}[ground]
    m = _mat("ground", base, 0.9); nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 40; noise.inputs["Detail"].default_value = 12
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*[c * 0.55 for c in base], 1); ramp.color_ramp.elements[1].color = (*[min(1, c * 1.6) for c in base], 1)
    nt.links.new(noise.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4
    nt.links.new(noise.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    g.data.materials.append(m)


def space(earth=True):
    """Black space, procedural star field, lit Earth-like planet with atmosphere glow."""
    def stars(n, l, out):
        tc = n.new("ShaderNodeTexCoord"); v = n.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 900
        r = n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = 0.0; r.color_ramp.elements[1].position = 0.035
        r.color_ramp.elements[0].color = (1, 1, 1, 1); r.color_ramp.elements[1].color = (0, 0, 0, 1)
        bg = n.new("ShaderNodeBackground"); bg.inputs[1].default_value = 1.2
        l.new(tc.outputs["Generated"], v.inputs["Vector"]); l.new(v.outputs["Distance"], r.inputs[0])
        l.new(r.outputs[0], bg.inputs[0]); l.new(bg.outputs[0], out.inputs[0])
    _world(stars); _sun(5.0, 25, -40)
    bpy.ops.object.light_add(type="AREA", location=(-2.5, -3, 2)); f = bpy.context.object  # cool fill so faces never go black
    f.data.energy, f.data.size, f.data.color = 260, 4, (0.6, 0.75, 1.0)
    f.rotation_euler = (-f.location).to_track_quat("-Z", "Y").to_euler()
    if earth:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=6, location=(0, 14, -2))
        e = bpy.context.object; e.name = "planet"; bpy.ops.object.shade_smooth()
        m = _mat("planet", (0.02, 0.08, 0.3), 0.35); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 2.2; no.inputs["Detail"].default_value = 14
        rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.52; rp.color_ramp.elements[1].position = 0.56
        rp.color_ramp.elements[0].color = (0.015, 0.06, 0.25, 1); rp.color_ramp.elements[1].color = (0.12, 0.2, 0.06, 1)
        nt.links.new(no.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"])
        e.data.materials.append(m)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=6.25, location=e.location)
        a = bpy.context.object; a.name = "atmosphere"; bpy.ops.object.shade_smooth()
        am = bpy.data.materials.new("atmo"); am.use_nodes = True; nt = am.node_tree; nt.nodes.clear()
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.25
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (0.25, 0.55, 1.0, 1); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader"); o = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(lw.outputs["Facing"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
        em.inputs[1].default_value = 3.0; nt.links.new(mx.outputs[0], o.inputs[0])
        try: am.surface_render_method = "BLENDED"
        except AttributeError: pass
        a.data.materials.append(am)


# ---------- X-ray: glass skin + glowing stylised skeleton that rides the rig ----------
BONES = {  # rig bone → (radius m, kind)
    "upperarm01": (0.022, "shaft"), "upperarm02": (0.02, "shaft"), "lowerarm01": (0.016, "shaft"), "lowerarm02": (0.015, "shaft"),
    "upperleg01": (0.03, "shaft"), "upperleg02": (0.028, "shaft"), "lowerleg01": (0.022, "shaft"), "lowerleg02": (0.02, "shaft"),
    "clavicle": (0.012, "shaft"), "foot": (0.02, "shaft"),
}
SPINE = ["spine05", "spine04", "spine03", "spine02", "spine01", "neck01", "neck02", "neck03"]


def xray(body, arm, skin_alpha=0.12, glow=(0.55, 0.85, 1.0), organs=False):
    """Turn a built character into an x-ray: see-through skin/clothes with rim glow, bones inside.
    Bones are our own stylised design (capsules, vertebrae, ribs, skull), parented to the rig so they move with the mocap."""
    glass = bpy.data.materials.new("xray_skin"); glass.use_nodes = True; nt = glass.node_tree; nt.nodes.clear()
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.35
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*glow, 1); em.inputs[1].default_value = 1.6
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.8
    nt.links.new(lw.outputs["Facing"], pw.inputs[0]); nt.links.new(pw.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    try: glass.surface_render_method = "BLENDED"
    except AttributeError: pass
    for ob in [c for c in arm.children if c.type == "MESH"]:
        ob.data.materials.clear(); ob.data.materials.append(glass)
        ob.visible_shadow = False
    bone_m = _mat("xray_bone", (0.92, 0.95, 1.0), 0.35, emit=0.6, emit_color=glow)
    pb = arm.pose.bones

    def attach(ob, bone):
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = bone
        ob.data.materials.append(bone_m); bpy.ops.object.shade_smooth()

    def capsule(bone, r):
        L = (arm.data.bones[bone].tail_local - arm.data.bones[bone].head_local).length
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=L * 0.92)
        c = bpy.context.object; c.rotation_euler = (math.radians(90), 0, 0)
        # bone-parented objects sit at the bone TAIL along local +Y; move to the middle
        c.location = (0, -L / 2, 0); attach(c, bone)
        for end in (-L * 0.04, -L * 0.96):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 1.45, segments=16, ring_count=8, location=(0, end, 0))
            attach(bpy.context.object, bone)

    for side in (".L", ".R"):
        for b, (r, kind) in BONES.items():
            if b + side in pb:
                capsule(b + side, r)
    for b in SPINE:
        if b in pb:
            L = (arm.data.bones[b].tail_local - arm.data.bones[b].head_local).length
            for k in range(2):
                bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.022, depth=L * 0.3, location=(0, -L * (0.25 + 0.5 * k), 0.02))
                v = bpy.context.object; v.rotation_euler = (math.radians(90), 0, 0); attach(v, b)
    for i, b in enumerate(["spine03", "spine03", "spine02", "spine02", "spine02"]):  # ribcage hoops
        if b in pb:
            bpy.ops.mesh.primitive_torus_add(major_radius=0.13 - 0.008 * i, minor_radius=0.007, location=(0, -0.03 - 0.045 * (i % 3), -0.035))
            t = bpy.context.object; t.scale = (1.0, 0.75, 1.0); attach(t, b)
    for b in ("pelvis.L", "pelvis.R"):
        if b in pb:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, segments=24, ring_count=12, location=(0, -0.05, 0))
            p = bpy.context.object; p.scale = (1.0, 0.55, 1.25); attach(p, b)
    if "head" in pb:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, segments=32, ring_count=16, location=(0, -0.06, 0.01))
        s = bpy.context.object; s.scale = (0.85, 1.0, 1.05); attach(s, "head")
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, segments=24, ring_count=12, location=(0, 0.02, 0.06))
        j = bpy.context.object; j.scale = (1.1, 0.7, 0.8); attach(j, "head")
    return organs_build(arm) if organs else {}


# ---------- Organs: soft warm glowing stylised anatomy riding the spine/neck bones ----------
# anchor = (bone, t along bone head→tail, side x, forward) in rest armature space; character faces -Y, own left = +X
ANCHORS = {
    "mouth": ("head", 0.30, 0.0, 0.075), "throat": ("neck02", 0.5, 0.0, 0.028), "chest": ("spine01", 0.5, 0.0, 0.035),
    "stomach": ("spine03", 0.35, 0.05, 0.045), "intestines": ("spine04", 0.5, 0.0, 0.05),
}


def _glow_mat(name, color, strength=2.2):
    """Same glow family as the skin: facing-weighted emission over transparency, tinted per organ."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*color, 1); em.inputs[1].default_value = strength
    em2 = nt.nodes.new("ShaderNodeEmission"); em2.inputs[0].default_value = (*color, 1); em2.inputs[1].default_value = strength * 0.35
    mx = nt.nodes.new("ShaderNodeMixShader"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(lw.outputs["Facing"], mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1])  # rim bright (facing=0 → first)
    nt.links.new(em2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    return m


def anchor_pos(arm, key):
    """Anchor in armature (rest) space."""
    bone, t, x, fwd = ANCHORS[key]
    b = arm.data.bones[bone]
    p = b.head_local.lerp(b.tail_local, t)
    return p + mathutils.Vector((x, -fwd, 0))


def organs_build(arm):
    pb = arm.pose.bones
    host = {"mouth": "head", "throat": "neck02", "chest": "spine01", "stomach": "spine03", "intestines": "spine04"}

    def to_local(bone, P):  # armature-space point → coords of an object parented to `bone` (origin at bone tail)
        b = arm.data.bones[bone]; L = (b.tail_local - b.head_local).length
        return (b.matrix_local @ mathutils.Matrix.Translation((0, L, 0))).inverted() @ mathutils.Vector(P)

    def attach(ob, bone, mat):
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = bone
        ob.data.materials.append(mat); bpy.ops.object.shade_smooth()

    def blob(bone, P, scale, mat, r=1.0):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=24, ring_count=12, location=to_local(bone, P))
        o = bpy.context.object; o.scale = scale; attach(o, bone, mat); return o

    def tube(bone, pts, rad, mat, cyclic=False):
        cu = bpy.data.curves.new("organ_tube", "CURVE"); cu.dimensions = "3D"
        cu.bevel_depth = rad; cu.bevel_resolution = 4; cu.resolution_u = 8
        sp = cu.splines.new("NURBS" if cyclic else "BEZIER") if False else cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            v = to_local(bone, q); p.co = (v.x, v.y, v.z, 1)
        sp.use_cyclic_u = cyclic; sp.order_u = 4; sp.use_smooth = True
        ob = bpy.data.objects.new("organ_tube", cu); bpy.context.collection.objects.link(ob)
        cu.splines[0].type = "NURBS"; cu.splines[0].use_endpoint_u = not cyclic
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = bone; ob.data.materials.append(mat)
        return ob

    A = {k: anchor_pos(arm, k) for k in ANCHORS}
    V = mathutils.Vector
    gullet = _glow_mat("organ_throat", (1.0, 0.45, 0.35), 2.4)
    stom = _glow_mat("organ_stomach", (1.0, 0.62, 0.2), 2.4)
    gut = _glow_mat("organ_gut", (1.0, 0.4, 0.55), 2.2)
    lung = _glow_mat("organ_lung", (1.0, 0.5, 0.6), 1.6)
    heart = _glow_mat("organ_heart", (1.0, 0.1, 0.12), 3.0)
    # oesophagus: mouth → throat → down behind the lungs to the stomach (hosted on the neck/upper spine)
    tube("spine01", [A["mouth"], A["mouth"] + V((0, 0.02, -0.07)), A["throat"], A["chest"], A["stomach"] + V((-0.03, 0, 0.05))], 0.011, gullet)
    # stomach: J-shaped pouch
    s0 = A["stomach"]
    blob("spine03", s0, (0.6, 0.5, 0.8), stom, r=0.07)
    blob("spine03", s0 + V((-0.025, 0, 0.045)), (0.4, 0.4, 0.5), stom, r=0.05)
    # intestines: zig-zag coil filling the abdomen + colon frame
    g = A["intestines"]; pts = []
    rows = 6
    for i in range(rows):
        z = g.z + 0.06 - i * 0.026
        xs = (-0.075, 0.075) if i % 2 == 0 else (0.075, -0.075)
        pts += [V((g.x + xs[0], g.y, z)), V((g.x + xs[1], g.y, z))]
    tube("spine04", pts, 0.017, gut)
    frame = [V((g.x - 0.1, g.y, g.z - 0.1)), V((g.x - 0.1, g.y, g.z + 0.09)), V((g.x + 0.1, g.y, g.z + 0.09)), V((g.x + 0.1, g.y, g.z - 0.1))]
    tube("spine04", frame, 0.02, _glow_mat("organ_colon", (1.0, 0.3, 0.3), 2.0))
    # lungs + heart (upper chest)
    c = A["chest"]
    for sx in (-1, 1):
        blob("spine01", c + V((sx * 0.075, 0.03, 0.02)), (0.6, 0.45, 1.25), lung, r=0.065)
    blob("spine01", c + V((0.03, -0.01, -0.03)), (0.6, 0.55, 0.75), heart, r=0.05)
    return {k: (host[k], v) for k, v in A.items()}


def track(arm, spec, anchors, f0, f1):
    """Animate a prop along a smooth Catmull-Rom curve through organ anchors; spec = {object, path, start, end}."""
    loc = []
    for k in spec["path"]:
        bone, P = anchors[k]; b = arm.data.bones[bone]; L = (b.tail_local - b.head_local).length
        loc.append((bone, (b.matrix_local @ mathutils.Matrix.Translation((0, L, 0))).inverted() @ P, L))
    sc = bpy.context.scene
    mat = _glow_mat("prop_" + spec["object"], PROPS[spec["object"]]["color"], 6.0)
    ob = PROPS[spec["object"]]["make"](mat)
    n = len(loc); a, b = spec.get("start", 0.0), spec.get("end", 1.0)

    def cr(p0, p1, p2, p3, t):
        return 0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
    for f in range(f0, f1 + 1):
        sc.frame_set(f)  # anchors follow the posed bones, so the prop stays inside the body when it leans
        pts = [arm.matrix_world @ arm.pose.bones[bn].matrix @ mathutils.Matrix.Translation((0, L, 0)) @ v for bn, v, L in loc]
        u = (f - f0) / max(1, f1 - f0)
        u = min(1.0, max(0.0, (u - a) / max(1e-6, b - a)))
        u = u * u * (3 - 2 * u)  # ease in/out
        x = u * (n - 1); i = min(n - 2, int(x)); t = x - i
        P = [pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]]
        ob.location = cr(*P, t)
        ob.keyframe_insert("location", frame=f)
        sq = 1.0 + 0.12 * math.sin(f * 0.5)  # gentle squish
        ob.scale = (sq, 1 / sq, sq); ob.keyframe_insert("scale", frame=f)
    for fc in ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, "fcurves") else []:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"
    return ob


def _gum(mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, segments=24, ring_count=12)
    o = bpy.context.object; o.scale = (1.1, 0.9, 0.8); o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o


PROPS = {"gum": {"color": (1.0, 0.1, 0.7), "make": _gum}}  # add more props here: name → {color, make(mat) → object}
