"""Anatomically-shaped procedural head built from a UV sphere plus smooth local
deformations, with modelled nose, lips, eyelids, ears, brows and hair.
All geometry is generated in code."""
import bpy, bmesh, math
from mathutils import Vector
from lib import mat, sphere, rounded_box, shade, activate, link, coll

D = math.radians

# ---------------------------------------------------------------- deformation helpers
def _falloff(d, r, kind="smooth"):
    if d >= r: return 0.0
    t = 1.0 - d / r
    if kind == "smooth": return t * t * (3 - 2 * t)
    if kind == "linear": return t
    if kind == "sharp": return t ** 3
    return t

def push(obj, center, radius, offset, kind="smooth", axis_mask=(1, 1, 1)):
    """Move vertices inside a sphere of influence by offset with smooth falloff."""
    c = Vector(center); off = Vector(offset)
    for v in obj.data.vertices:
        d = (v.co - c).length
        w = _falloff(d, radius, kind)
        if w > 0:
            v.co.x += off.x * w * axis_mask[0]
            v.co.y += off.y * w * axis_mask[1]
            v.co.z += off.z * w * axis_mask[2]
    obj.data.update()

def scale_region(obj, center, radius, factor, kind="smooth"):
    c = Vector(center); f = Vector(factor)
    for v in obj.data.vertices:
        d = (v.co - c).length
        w = _falloff(d, radius, kind)
        if w > 0:
            for i in range(3):
                target = c[i] + (v.co[i] - c[i]) * f[i]
                v.co[i] = v.co[i] * (1 - w) + target * w
    obj.data.update()

def flatten_below(obj, z, y_shift=0.0):
    for v in obj.data.vertices:
        if v.co.z < z:
            v.co.z = z + (v.co.z - z) * 0.35
            v.co.y += y_shift
    obj.data.update()

def cut(obj, axis, value, keep_above=True, close=True):
    """Delete faces on one side of a plane."""
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    ax = {"x": 0, "y": 1, "z": 2}[axis]
    doomed = []
    for f in bm.faces:
        c = f.calc_center_median()
        if (c[ax] < value) if keep_above else (c[ax] > value):
            doomed.append(f)
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    if close:
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bm.to_mesh(me); bm.free(); me.update()
    return obj

# ---------------------------------------------------------------- head
def build(name, s, skin, female=False, M=None):
    """Returns (parts, head_center_z). Units: metres, s = height scale."""
    H = 0.100 * s                     # skull half-height
    cz = 1.615 * s                    # head centre height
    skinM = M or mat(name + "_skin", skin, rough=0.5, sss=0.16,
                     sss_radius=(0.9, 0.36, 0.2), bump=0.05, noise_scale=260)
    skull = sphere(f"{name}_skull", r=1.0, loc=(0, 0, 0), segs=64, rings=44, m=skinM)
    # work in unit space then scale
    # ---- cranium shaping
    scale_region(skull, (0, 0, 0.55), 0.95, (0.94, 0.97, 1.0))          # slight crown taper
    push(skull, (0, -0.95, 0.0), 0.85, (0, 0.16, 0))                     # flatten occiput
    push(skull, (0, -0.55, -0.75), 0.75, (0, 0.10, 0.10))                # nape in
    # ---- face mass
    push(skull, (0, 0.95, 0.05), 0.62, (0, 0.05, 0))                     # brow/forehead forward
    push(skull, (0, 0.98, 0.30), 0.50, (0, 0.02, 0.0))
    # eye sockets: carve in and slightly up
    for sx in (1, -1):
        push(skull, (0.36 * sx, 0.80, 0.18), 0.34, (0, -0.085, 0.0), "smooth")
        # brow ridge above socket
        push(skull, (0.36 * sx, 0.86, 0.34), 0.30, (0, 0.055, 0.012), "smooth")
        # cheekbone
        push(skull, (0.55 * sx, 0.66, -0.02), 0.42, (0.045 * sx, 0.035, 0.01), "smooth")
        # cheek hollow
        push(skull, (0.46 * sx, 0.72, -0.32), 0.34, (-0.02 * sx, -0.03, 0), "smooth")
        # temple
        push(skull, (0.66 * sx, 0.42, 0.42), 0.40, (-0.03 * sx, 0, 0), "smooth")
    # ---- jaw + chin
    for v in skull.data.vertices:
        if v.co.z < -0.10:
            t = min(1.0, (-0.10 - v.co.z) / 0.95)
            v.co.x *= 1.0 - 0.34 * t * t
            if v.co.y > 0:
                v.co.y *= 1.0 - 0.10 * t * t
    skull.data.update()
    push(skull, (0, 0.80, -0.72), 0.36, (0, 0.055, 0.0))                 # chin forward
    push(skull, (0, 0.62, -0.55), 0.30, (0, 0.02, -0.02))                # under-lip
    # mouth region slight indent
    push(skull, (0, 0.92, -0.34), 0.24, (0, -0.035, 0))
    # philtrum / upper lip mass
    push(skull, (0, 0.94, -0.26), 0.16, (0, 0.012, 0))
    # neck stub
    push(skull, (0, -0.05, -1.05), 0.55, (0, 0, -0.55))
    # scale to real size
    skull.scale = (0.092 * s, 0.101 * s, H)
    activate(skull); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    skull.location = (0, 0.004 * s, cz)
    activate(skull); bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
    shade(skull, True)

    parts = [skull]
    def P(x, y, z):  # unit-space -> world for this head
        return (x * 0.092 * s, y * 0.101 * s + 0.004 * s, z * H + cz)

    # ---- nose (bridge + tip + alae + nostrils)
    bridge = sphere(f"{name}_nosebridge", r=0.016 * s, loc=P(0, 0.90, 0.02), segs=24, rings=18,
                    m=skinM, scale=(0.85, 1.5, 2.6))
    parts.append(bridge)
    tip = sphere(f"{name}_nosetip", r=0.0175 * s, loc=P(0, 1.00, -0.19), segs=28, rings=20,
                 m=skinM, scale=(1.15, 1.25, 1.0))
    parts.append(tip)
    for sx in (1, -1):
        ala = sphere(f"{name}_ala.{sx}", r=0.0135 * s, loc=P(0.20 * sx, 0.93, -0.23),
                     segs=22, rings=16, m=skinM, scale=(1.0, 1.15, 0.9))
        parts.append(ala)
        nostril = sphere(f"{name}_nostril.{sx}", r=0.0055 * s, loc=P(0.115 * sx, 0.975, -0.275),
                         segs=16, rings=12,
                         m=mat(name + "_nostril", (0.045, 0.022, 0.018), rough=0.7))
        parts.append(nostril)
        # eye + iris + pupil
        white = mat(name + "_sclera", (0.80, 0.78, 0.77), rough=0.10, spec=0.8)
        iris = mat(name + "_iris", (0.16, 0.11, 0.065), rough=0.08, spec=1.0)
        pup = mat(name + "_pupil", (0.006, 0.006, 0.006), rough=0.06)
        ec = P(0.355 * sx, 0.80, 0.175)
        parts.append(sphere(f"{name}_eye.{sx}", r=0.0125 * s, loc=ec, segs=32, rings=20, m=white))
        parts.append(sphere(f"{name}_iris.{sx}", r=0.0068 * s,
                            loc=(ec[0], ec[1] + 0.0085 * s, ec[2]), segs=26, rings=16, m=iris))
        parts.append(sphere(f"{name}_pupil.{sx}", r=0.0032 * s,
                            loc=(ec[0], ec[1] + 0.0112 * s, ec[2]), segs=20, rings=12, m=pup))
        # upper + lower eyelid shells
        for tag, dz, sz in (("up", 0.0042, 0.62), ("lo", -0.0048, 0.55)):
            lid = sphere(f"{name}_lid{tag}.{sx}", r=0.0140 * s,
                         loc=(ec[0], ec[1] - 0.0012 * s, ec[2] + dz * s), segs=32, rings=20,
                         m=skinM, scale=(1.0, 1.0, sz))
            if tag == "up":
                cut(lid, "z", ec[2] + dz * s + 0.0002 * s, keep_above=True)
            else:
                cut(lid, "z", ec[2] + dz * s - 0.0002 * s, keep_above=False)
            parts.append(lid)
        # eyebrow
        browm = mat(name + "_brow", (0.030, 0.020, 0.014), rough=0.85, bump=0.7, noise_scale=400)
        br = sphere(f"{name}_brow.{sx}", r=0.010 * s, loc=P(0.355 * sx, 0.855, 0.335),
                    segs=24, rings=14, m=browm, scale=(3.0, 1.0, 0.55))
        br.rotation_euler = (D(-8), D(9 * sx), D(-4 * sx))
        parts.append(br)
        # ear
        ear = sphere(f"{name}_ear.{sx}", r=0.030 * s, loc=P(0.94 * sx, -0.02, -0.02),
                     segs=28, rings=20, m=skinM, scale=(0.28, 0.62, 1.05))
        for v in ear.data.vertices:
            if v.co.y > 0: v.co.y -= 0.004 * s
        ear.data.update()
        parts.append(ear)
        helix = sphere(f"{name}_helix.{sx}", r=0.020 * s, loc=P(0.95 * sx, -0.05, 0.03),
                       segs=20, rings=14, m=skinM, scale=(0.22, 0.5, 1.0))
        parts.append(helix)
    # ---- lips
    lipm = mat(name + "_lip", (0.46, 0.24, 0.22), rough=0.30, sss=0.25,
               sss_radius=(0.6, 0.25, 0.15))
    up = sphere(f"{name}_lipU", r=0.020 * s, loc=P(0, 0.945, -0.335), segs=32, rings=18,
                m=lipm, scale=(2.05, 0.62, 0.52))
    parts.append(up)
    lo = sphere(f"{name}_lipL", r=0.020 * s, loc=P(0, 0.945, -0.405), segs=32, rings=18,
                m=lipm, scale=(1.85, 0.66, 0.66))
    parts.append(lo)
    # mouth line (dark crease)
    line = sphere(f"{name}_mouthline", r=0.020 * s, loc=P(0, 0.955, -0.372), segs=32, rings=12,
                  m=mat(name + "_mouthdark", (0.10, 0.045, 0.04), rough=0.6),
                  scale=(1.95, 0.5, 0.10))
    parts.append(line)
    return parts, cz, P

# ---------------------------------------------------------------- hair
def build_hair(name, s, cz, P, color=(0.030, 0.021, 0.016), style="short", female=False):
    hm = mat(name + "_hair", color, rough=0.48, bump=0.55, noise_scale=320, sheen=0.45, coat=0.15)
    parts = []
    cap = sphere(f"{name}_haircap", r=1.0, loc=(0, 0, 0), segs=56, rings=40, m=hm)
    cap.scale = (0.098 * s, 0.107 * s, 0.106 * s)
    activate(cap); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # hairline: higher at forehead, lower at sides/back
    for v in cap.data.vertices:
        fwd = v.co.y / (0.107 * s)
        side = abs(v.co.x) / (0.098 * s)
        cut_z = (-0.02 + 0.30 * max(0.0, fwd) + 0.22 * max(0.0, -fwd)) * 0.106 * s
        if v.co.z < cut_z:
            v.co.z = cut_z + (v.co.z - cut_z) * 0.02
    cap.data.update()
    cap.location = (0, 0.004 * s, cz + 0.004 * s)
    parts.append(cap)
    if female or style in ("long", "bob"):
        for sx in (1, -1):
            h = sphere(f"{name}_hairside.{sx}", r=0.072 * s,
                       loc=(0.070 * sx * s, -0.012 * s, cz - 0.085 * s),
                       segs=30, rings=22, m=hm, scale=(0.55, 0.95, 1.9))
            parts.append(h)
        back = sphere(f"{name}_hairback", r=0.090 * s, loc=(0, -0.052 * s, cz - 0.115 * s),
                      segs=34, rings=26, m=hm, scale=(0.98, 0.62, 1.95))
        parts.append(back)
    return parts

# ---------------------------------------------------------------- facial hair
def build_beard(name, s, cz, P, color=(0.045, 0.033, 0.026), full=False):
    bm = mat(name + "_beard", color, rough=0.88, bump=0.9, noise_scale=520)
    parts = []
    b = sphere(f"{name}_beard", r=1.0, loc=(0, 0, 0), segs=48, rings=34, m=bm)
    b.scale = (0.094 * s, 0.103 * s, 0.101 * s)
    activate(b); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for v in b.data.vertices:
        # keep only the lower jaw band, in front of the ears
        zt = v.co.z / (0.101 * s); yt = v.co.y / (0.103 * s); xt = abs(v.co.x) / (0.094 * s)
        keep = (zt < -0.10 + 0.42 * max(0.0, -yt)) and (yt > -0.42) and (xt < 0.80)
        if not keep:
            v.co.z = -1.0
    b.data.update()
    # collapse unused verts far below so they don't render
    me = b.data
    bm2 = bmesh.new(); bm2.from_mesh(me)
    doomed = [v for v in bm2.verts if v.co.z < -0.5]
    bmesh.ops.delete(bm2, geom=doomed, context="VERTS")
    bm2.to_mesh(me); bm2.free(); me.update()
    b.location = (0, 0.004 * s, cz + 0.002 * s)
    parts.append(b)
    return parts
