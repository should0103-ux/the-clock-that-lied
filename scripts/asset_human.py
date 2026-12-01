"""From-scratch human character: modeled body, face, hands, clothing, hair, armature rig,
automatic skinning with a distance-weight fallback, and a small posing API."""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler
from lib import (mat, skin_tree, sphere, rounded_box, cyl, lathe, shade, activate, link,
                 apply_mods, subsurf, solidify, bevel_mod, coll, skin_chain)

D = math.radians

# ---------------------------------------------------------------- skeleton definition
def skeleton(H=1.80):
    """Returns dict of bone: (head, tail, parent). Scaled to height H."""
    s = H / 1.80
    def v(x, y, z): return (x * s, y * s, z * s)
    B = {}
    B["root"]       = (v(0, 0, 0), v(0, 0, 0.10), None)
    B["hips"]       = (v(0, 0, 0.94), v(0, 0, 1.06), "root")
    B["spine"]      = (v(0, 0, 1.06), v(0, 0, 1.22), "hips")
    B["chest"]      = (v(0, 0, 1.22), v(0, 0, 1.44), "spine")
    B["neck"]       = (v(0, 0, 1.44), v(0, 0, 1.54), "chest")
    B["head"]       = (v(0, 0, 1.54), v(0, 0, 1.75), "neck")
    for sd, sx in (("L", 1), ("R", -1)):
        B[f"shoulder.{sd}"]  = (v(0.02 * sx, 0, 1.40), v(0.19 * sx, 0, 1.40), "chest")
        B[f"upper_arm.{sd}"] = (v(0.19 * sx, 0, 1.40), v(0.20 * sx, 0, 1.11), f"shoulder.{sd}")
        B[f"forearm.{sd}"]   = (v(0.20 * sx, 0, 1.11), v(0.21 * sx, 0, 0.86), f"upper_arm.{sd}")
        B[f"hand.{sd}"]      = (v(0.21 * sx, 0, 0.86), v(0.21 * sx, 0, 0.76), f"forearm.{sd}")
        B[f"thigh.{sd}"]     = (v(0.10 * sx, 0, 0.92), v(0.11 * sx, 0, 0.50), "hips")
        B[f"shin.{sd}"]      = (v(0.11 * sx, 0, 0.50), v(0.11 * sx, 0, 0.09), f"thigh.{sd}")
        B[f"foot.{sd}"]      = (v(0.11 * sx, 0, 0.09), v(0.11 * sx, 0.15, 0.03), f"shin.{sd}")
    return B, s

def make_armature(name, H=1.80):
    B, s = skeleton(H)
    arm = bpy.data.armatures.new(name + "_arm")
    ob = bpy.data.objects.new(name + "_rig", arm); link(ob)
    activate(ob); bpy.ops.object.mode_set(mode="EDIT")
    made = {}
    for bn, (h, t, p) in B.items():
        b = arm.edit_bones.new(bn); b.head = h; b.tail = t
        if (Vector(t) - Vector(h)).length < 1e-4: b.tail = (h[0], h[1] + 0.02, h[2])
        made[bn] = b
    for bn, (h, t, p) in B.items():
        if p: made[bn].parent = made[p]; made[bn].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob, s

# ---------------------------------------------------------------- body
def build_body(name, H=1.80, bulk=1.0, skin_col=(0.62, 0.42, 0.32), female=False, M=None):
    s = H / 1.80
    def v(x, y, z): return (x * s, y * s, z * s)
    b = bulk
    nodes = []
    def add(p, r, parent=None):
        nodes.append({"p": p, "r": r * s * b, "parent": parent}); return len(nodes) - 1
    hip = add(v(0, 0, 0.94), 0.115)
    sp = add(v(0, 0, 1.06), 0.108, hip)
    ch = add(v(0, 0, 1.24), 0.125 if not female else 0.105, sp)
    sh = add(v(0, 0, 1.40), 0.105, ch)
    nk = add(v(0, 0, 1.48), 0.052, sh)
    hd = add(v(0, 0.005, 1.56), 0.055, nk)
    for sd, sx in (("L", 1), ("R", -1)):
        sho = add(v(0.15 * sx, 0, 1.41), 0.058, sh)
        ua = add(v(0.20 * sx, 0, 1.28), 0.050, sho)
        el = add(v(0.21 * sx, 0.01, 1.11), 0.042, ua)
        fa = add(v(0.215 * sx, 0.005, 0.99), 0.038, el)
        wr = add(v(0.215 * sx, 0, 0.87), 0.030, fa)
        hp = add(v(0.095 * sx, 0, 0.90), 0.075, hip)
        th = add(v(0.105 * sx, 0.005, 0.72), 0.068, hp)
        kn = add(v(0.108 * sx, 0.008, 0.50), 0.052, th)
        cf = add(v(0.108 * sx, 0.0, 0.30), 0.048, kn)
        an = add(v(0.108 * sx, 0.005, 0.10), 0.032, cf)
    m = M or mat(name + "_skin", skin_col, rough=0.52, sss=0.14,
                 sss_radius=(0.9, 0.35, 0.2), bump=0.06, noise_scale=140)
    o = skin_tree(name + "_body", nodes, m=m, subdiv=2)
    o["nodes"] = 1
    return o, s

def build_hands(name, H, s, M):
    objs = []
    for sd, sx in (("L", 1), ("R", -1)):
        palm = rounded_box(f"{name}_palm.{sd}", (0.075 * s, 0.10 * s, 0.035 * s),
                           loc=(0.215 * sx * s, 0.005 * s, 0.815 * s), bevel=0.014, m=M)
        objs.append(palm)
        for i in range(4):
            x = (0.215 + (i - 1.5) * 0.019) * sx * s
            f = rounded_box(f"{name}_f{i}.{sd}", (0.017 * s, 0.075 * s, 0.019 * s),
                            loc=(x, 0.045 * s, 0.775 * s), bevel=0.007, m=M)
            f.rotation_euler = (D(-8), 0, 0); objs.append(f)
        th = rounded_box(f"{name}_thumb.{sd}", (0.022 * s, 0.055 * s, 0.022 * s),
                         loc=(0.185 * sx * s, 0.025 * s, 0.80 * s), bevel=0.008, m=M)
        th.rotation_euler = (D(25), D(-20 * sx), 0); objs.append(th)
    return objs

# ---------------------------------------------------------------- head
def build_head(name, H, s, skin_col, M=None, female=False, beard=None):
    cz = 1.615 * s
    o = sphere(f"{name}_head", r=0.098 * s, loc=(0, 0.004 * s, cz), segs=48, rings=32, m=M,
               scale=(0.92, 1.06, 1.16))
    me = o.data
    for v in me.vertices:
        z = v.co.z
        # jaw taper
        if z < 0:
            t = min(1.0, -z / (0.11 * s))
            v.co.x *= 1 - 0.30 * t * t
            v.co.y = v.co.y * (1 - 0.12 * t * t) - 0.012 * s * t * t
        # forehead / crown flatten slightly
        if z > 0.05 * s:
            v.co.y *= 0.98
        # cheekbone
        if -0.02 * s < z < 0.03 * s:
            v.co.x *= 1.03
    # brow ridge
    for v in me.vertices:
        if 0.028 * s < v.co.z < 0.048 * s and v.co.y > 0.04 * s:
            v.co.y += 0.006 * s
    o.data.update()
    parts = [o]
    # nose
    nose = rounded_box(f"{name}_nose", (0.026 * s, 0.045 * s, 0.05 * s),
                       loc=(0, 0.098 * s, cz - 0.012 * s), bevel=0.012, segs=4, m=M)
    nose.rotation_euler = (D(-14), 0, 0); parts.append(nose)
    # eyes
    white = mat(name + "_sclera", (0.86, 0.84, 0.83), rough=0.12, spec=0.7)
    iris = mat(name + "_iris", (0.20, 0.13, 0.07), rough=0.10, spec=0.9)
    pup = mat(name + "_pupil", (0.01, 0.01, 0.01), rough=0.08)
    for sx in (1, -1):
        ex = 0.036 * sx * s
        ey = 0.076 * s
        ez = cz + 0.014 * s
        e = sphere(f"{name}_eye.{sx}", r=0.0145 * s, loc=(ex, ey, ez), segs=24, rings=16, m=white)
        parts.append(e)
        ir = sphere(f"{name}_iris.{sx}", r=0.0072 * s, loc=(ex, ey + 0.0095 * s, ez), segs=20, rings=12, m=iris)
        parts.append(ir)
        pp = sphere(f"{name}_pupil.{sx}", r=0.0036 * s, loc=(ex, ey + 0.0125 * s, ez), segs=16, rings=10, m=pup)
        parts.append(pp)
        # lid
        lid = sphere(f"{name}_lid.{sx}", r=0.0165 * s, loc=(ex, ey - 0.001 * s, ez + 0.0035 * s),
                     segs=24, rings=16, m=M, scale=(1.0, 1.0, 0.72))
        parts.append(lid)
        # brow
        br = rounded_box(f"{name}_brow.{sx}", (0.042 * s, 0.012 * s, 0.010 * s),
                         loc=(0.038 * sx * s, 0.086 * s, cz + 0.041 * s), bevel=0.004,
                         m=mat(name + "_hairdark", (0.045, 0.030, 0.022), rough=0.75))
        br.rotation_euler = (D(8), D(6 * sx), 0); parts.append(br)
        # ear
        ear = sphere(f"{name}_ear.{sx}", r=0.026 * s, loc=(0.088 * sx * s, 0.004 * s, cz - 0.004 * s),
                     segs=24, rings=16, m=M, scale=(0.32, 0.72, 1.1))
        parts.append(ear)
    # lips
    lipm = mat(name + "_lip", (0.42, 0.22, 0.19), rough=0.35, sss=0.2)
    up = rounded_box(f"{name}_lipU", (0.046 * s, 0.020 * s, 0.011 * s),
                     loc=(0, 0.088 * s, cz - 0.048 * s), bevel=0.005, m=lipm)
    lo = rounded_box(f"{name}_lipL", (0.040 * s, 0.020 * s, 0.013 * s),
                     loc=(0, 0.086 * s, cz - 0.062 * s), bevel=0.006, m=lipm)
    parts += [up, lo]
    # chin
    parts.append(sphere(f"{name}_chin", r=0.028 * s, loc=(0, 0.072 * s, cz - 0.082 * s),
                        segs=20, rings=14, m=M, scale=(1.15, 0.9, 0.8)))
    if beard:
        bm = mat(name + "_beard", beard, rough=0.85, bump=0.5, noise_scale=220)
        b = sphere(f"{name}_beard", r=0.093 * s, loc=(0, 0.012 * s, cz - 0.048 * s),
                   segs=40, rings=24, m=bm, scale=(0.94, 1.02, 0.92))
        for v in b.data.vertices:
            if v.co.z > 0.012 * s: v.co.z *= 0.4
        b.data.update(); parts.append(b)
    return parts, cz

def build_hair(name, H, s, cz, color=(0.035, 0.025, 0.020), style="short", female=False):
    hm = mat(name + "_hair", color, rough=0.62, bump=0.35, noise_scale=180, sheen=0.3)
    parts = []
    cap = sphere(f"{name}_haircap", r=0.101 * s, loc=(0, 0.002 * s, cz + 0.012 * s),
                 segs=40, rings=28, m=hm, scale=(0.96, 1.06, 1.02))
    for v in cap.data.vertices:
        if v.co.z < -0.01 * s: v.co.z = -0.01 * s + (v.co.z + 0.01 * s) * 0.15
        if v.co.y > 0.03 * s and v.co.z < 0.03 * s: v.co.z -= 0.012 * s
    cap.data.update(); parts.append(cap)
    if female or style == "long":
        for sx in (1, -1):
            h = sphere(f"{name}_hairside.{sx}", r=0.075 * s,
                       loc=(0.062 * sx * s, -0.02 * s, cz - 0.10 * s),
                       segs=28, rings=20, m=hm, scale=(0.7, 0.95, 2.0))
            parts.append(h)
        back = sphere(f"{name}_hairback", r=0.085 * s, loc=(0, -0.055 * s, cz - 0.12 * s),
                      segs=32, rings=24, m=hm, scale=(0.95, 0.55, 2.1))
        parts.append(back)
    return parts

# ---------------------------------------------------------------- clothing
def build_shirt(name, H, s, color=(0.72, 0.73, 0.74)):
    m = mat(name + "_shirt", color, rough=0.72, sheen=0.25, bump=0.18, noise_scale=260)
    nodes = []
    def add(p, r, parent=None):
        nodes.append({"p": p, "r": r * s, "parent": parent}); return len(nodes) - 1
    sp = add((0, 0, 1.02), 0.118)
    ch = add((0, 0, 1.22), 0.135, sp)
    sh = add((0, 0, 1.40), 0.115, ch)
    nk = add((0, 0, 1.46), 0.062, sh)
    for sd, sx in (("L", 1), ("R", -1)):
        sho = add((0.16 * sx, 0, 1.41), 0.066, sh)
        ua = add((0.205 * sx, 0, 1.26), 0.056, sho)
        el = add((0.212 * sx, 0.01, 1.10), 0.048, ua)
        fa = add((0.216 * sx, 0.005, 0.96), 0.042, el)
        wr = add((0.216 * sx, 0, 0.865), 0.036, fa)
    o = skin_tree(name + "_shirt", nodes, m=m, subdiv=2)
    return o

def build_trousers(name, H, s, color=(0.10, 0.11, 0.14)):
    m = mat(name + "_trous", color, rough=0.78, sheen=0.15, bump=0.22, noise_scale=200)
    nodes = []
    def add(p, r, parent=None):
        nodes.append({"p": p, "r": r * s, "parent": parent}); return len(nodes) - 1
    hp = add((0, 0, 1.00), 0.125)
    for sd, sx in (("L", 1), ("R", -1)):
        h2 = add((0.095 * sx, 0, 0.90), 0.086, hp)
        th = add((0.105 * sx, 0.005, 0.72), 0.078, h2)
        kn = add((0.108 * sx, 0.008, 0.50), 0.062, th)
        cf = add((0.108 * sx, 0.0, 0.30), 0.056, kn)
        an = add((0.108 * sx, 0.005, 0.10), 0.048, cf)
    o = skin_tree(name + "_trousers", nodes, m=m, subdiv=2)
    return o

def build_coat(name, H, s, color=(0.11, 0.10, 0.10), long=True):
    m = mat(name + "_coat", color, rough=0.62, sheen=0.35, bump=0.14, noise_scale=120)
    nodes = []
    def add(p, r, parent=None):
        nodes.append({"p": p, "r": r * s, "parent": parent}); return len(nodes) - 1
    hem = add((0, 0, 0.60 if long else 0.86), 0.175)
    sp = add((0, 0, 1.00), 0.165, hem)
    ch = add((0, 0, 1.24), 0.172, sp)
    sh = add((0, 0, 1.41), 0.150, ch)
    nk = add((0, 0, 1.47), 0.085, sh)
    for sd, sx in (("L", 1), ("R", -1)):
        sho = add((0.165 * sx, 0, 1.42), 0.080, sh)
        ua = add((0.212 * sx, 0, 1.26), 0.068, sho)
        el = add((0.220 * sx, 0.01, 1.09), 0.060, ua)
        fa = add((0.224 * sx, 0.005, 0.95), 0.052, el)
        wr = add((0.224 * sx, 0, 0.855), 0.046, fa)
    o = skin_tree(name + "_coat", nodes, m=m, subdiv=2)
    # open the front: delete faces facing +Y below chest to suggest an open trench
    return o

def build_shoes(name, H, s, color=(0.05, 0.045, 0.04)):
    m = mat(name + "_shoe", color, rough=0.35, bump=0.1, noise_scale=300, coat=0.3)
    out = []
    for sd, sx in (("L", 1), ("R", -1)):
        sh = rounded_box(f"{name}_shoe.{sd}", (0.088 * s, 0.26 * s, 0.072 * s),
                         loc=(0.108 * sx * s, 0.035 * s, 0.042 * s), bevel=0.028, segs=4, m=m)
        for v in sh.data.vertices:
            if v.co.y > 0.09 * s: v.co.z *= 0.62
        sh.data.update()
        sole = rounded_box(f"{name}_sole.{sd}", (0.092 * s, 0.265 * s, 0.022 * s),
                           loc=(0.108 * sx * s, 0.035 * s, 0.012 * s), bevel=0.008,
                           m=mat(name + "_sole", (0.02, 0.02, 0.02), rough=0.85))
        out += [sh, sole]
    return out

# ---------------------------------------------------------------- rigging
def bone_segments(arm):
    segs = []
    for b in arm.data.bones:
        if b.name == "root": continue
        segs.append((b.name, arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local))
    return segs

def _dist_pt_seg(p, a, b):
    ab = b - a; t = 0.0
    L2 = ab.length_squared
    if L2 > 1e-9: t = max(0.0, min(1.0, (p - a).dot(ab) / L2))
    return (p - (a + ab * t)).length, t

def skin_object(obj, arm, falloff=1.8, max_infl=4):
    """Distance-based smooth skinning: robust in background mode."""
    segs = bone_segments(arm)
    for vg in list(obj.vertex_groups): obj.vertex_groups.remove(vg)
    groups = {}
    for name, _, _ in segs:
        groups[name] = obj.vertex_groups.new(name=name)
    mw = obj.matrix_world
    for v in obj.data.vertices:
        p = mw @ v.co
        ds = []
        for name, a, b in segs:
            d, t = _dist_pt_seg(p, a, b)
            ds.append((d, name))
        ds.sort()
        ds = ds[:max_infl]
        ws = [(1.0 / (d + 1e-4) ** falloff, name) for d, name in ds]
        tot = sum(w for w, _ in ws)
        for w, name in ws:
            groups[name].add([v.index], w / tot, "REPLACE")
    md = obj.modifiers.new("Armature", "ARMATURE"); md.object = arm
    obj.parent = arm
    obj.matrix_parent_inverse = arm.matrix_world.inverted()
    return obj

def rig_all(objs, arm, falloff=1.8):
    for o in objs:
        if o.type == "MESH": skin_object(o, arm, falloff)
    return arm

# ---------------------------------------------------------------- posing
def pose(arm, rots=None, loc=None, scale=None, frame=None, key=False):
    """rots: {bone: (rx,ry,rz) degrees}. Applies local euler rotation."""
    if loc is not None:
        arm.location = loc
        if key: arm.keyframe_insert("location", frame=frame)
    for bn, r in (rots or {}).items():
        pb = arm.pose.bones.get(bn)
        if not pb: continue
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((D(r[0]), D(r[1]), D(r[2])), "XYZ")
        if key: pb.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        arm.scale = scale
        if key: arm.keyframe_insert("scale", frame=frame)

def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"; pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0); pb.scale = (1, 1, 1)

# ---------------------------------------------------------------- full character
def build_character(name, H=1.80, female=False, skin=(0.60, 0.40, 0.30),
                    coat=None, shirt=(0.74, 0.75, 0.76), trousers=(0.10, 0.11, 0.14),
                    hair=(0.035, 0.025, 0.020), hair_style="short", beard=None,
                    shoes=(0.05, 0.045, 0.04), bulk=1.0, loc=(0, 0, 0), rot_z=0.0):
    c = coll(name)
    body, s = build_body(name, H, bulk=bulk, skin_col=skin, female=female)
    hands = build_hands(name, H, s, body.data.materials[0])
    import head as HEAD
    head_parts, cz, P = HEAD.build(name, s, skin, female=female, M=body.data.materials[0])
    hair_parts = HEAD.build_hair(name, s, cz, P, color=hair, style=hair_style, female=female)
    if beard: head_parts += HEAD.build_beard(name, s, cz, P, color=beard)
    cloth = []
    if shirt: cloth.append(build_shirt(name, H, s, shirt))
    if trousers: cloth.append(build_trousers(name, H, s, trousers))
    if coat: cloth.append(build_coat(name, H, s, coat))
    cloth += build_shoes(name, H, s, shoes)
    meshes = [body] + hands + head_parts + hair_parts + cloth
    for o in meshes:
        if o.name not in c.objects: 
            for cc in list(o.users_collection): cc.objects.unlink(o)
            c.objects.link(o)
    arm, s = make_armature(name, H)
    for cc in list(arm.users_collection): cc.objects.unlink(arm)
    c.objects.link(arm)
    rig_all(meshes, arm)
    arm.location = loc; arm.rotation_euler = (0, 0, D(rot_z))
    arm["height"] = H
    return {"rig": arm, "meshes": meshes, "body": body, "head_z": cz, "s": s, "coll": c}
