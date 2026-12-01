"""From-scratch sets and props for the detective film: study, hallway, exterior,
clock, desk, chair, bookshelf, window with rain, lamp, phone, door, rug."""
import bpy, bmesh, math, random
from mathutils import Vector
from lib import (mat, mat_wood, rounded_box, cyl, sphere, lathe, skin_tree, skin_chain,
                 shade, activate, link, coll, solidify, bevel_mod, subsurf, area, point,
                 text3d, mat_emit)
D = math.radians

# ---------------------------------------------------------------- room shell
def room(name, w=5.0, d=4.2, h=2.7, wall=(0.42, 0.40, 0.37), floor_light=(0.20, 0.115, 0.06),
         floor_dark=(0.09, 0.05, 0.025), trim=(0.55, 0.54, 0.50), wall_bump=0.12,
         win_w=1.45, win_h=1.55, win_sill=0.95):
    c = coll(name)
    mw = mat(name + "_wall", wall, rough=0.92, bump=wall_bump, noise_scale=22, rough_var=0.05)
    mf = mat_wood(name + "_floor", light=floor_light, dark=floor_dark, rough=0.34, scale=2.2)
    mt = mat(name + "_trim", trim, rough=0.55, bump=0.05, noise_scale=90)
    objs = []
    t = 0.12
    objs.append(rounded_box(name + "_floor", (w, d, 0.10), loc=(0, 0, -0.05), bevel=0.004, m=mf))
    objs.append(rounded_box(name + "_ceil", (w, d, 0.10), loc=(0, 0, h + 0.05), bevel=0.004,
                            m=mat(name + "_ceil", (0.52, 0.51, 0.48), rough=0.95, bump=0.06)))
    # back wall (-Y) solid, clock wall
    objs.append(rounded_box(name + "_wallB", (w, t, h), loc=(0, -d / 2, h / 2), bevel=0.006, m=mw))
    # right wall (+X) solid
    objs.append(rounded_box(name + "_wallR", (t, d, h), loc=(w / 2, 0, h / 2), bevel=0.006, m=mw))
    # LEFT wall (-X) with window opening
    wy0 = 0.15          # window centre along Y
    hw = win_w / 2.0
    segs_y = [(-d / 2, wy0 - hw), (wy0 + hw, d / 2)]
    for i, (y0, y1) in enumerate(segs_y):
        L = y1 - y0
        if L > 0.01:
            objs.append(rounded_box(f"{name}_wallL{i}", (t, L, h),
                                    loc=(-w / 2, y0 + L / 2, h / 2), bevel=0.006, m=mw))
    # above and below the opening
    objs.append(rounded_box(name + "_wallLb", (t, win_w, win_sill),
                            loc=(-w / 2, wy0, win_sill / 2), bevel=0.006, m=mw))
    objs.append(rounded_box(name + "_wallLt", (t, win_w, h - win_sill - win_h),
                            loc=(-w / 2, wy0, win_sill + win_h + (h - win_sill - win_h) / 2),
                            bevel=0.006, m=mw))
    # front wall (+Y) with doorway at x=+1.2
    dw, dh2 = 1.02, 2.10
    x0 = 1.2
    left_w = (x0 - dw / 2) - (-w / 2)
    objs.append(rounded_box(name + "_wallF1", (left_w, t, h),
                            loc=(-w / 2 + left_w / 2, d / 2, h / 2), bevel=0.006, m=mw))
    right_w = (w / 2) - (x0 + dw / 2)
    objs.append(rounded_box(name + "_wallF2", (right_w, t, h),
                            loc=(x0 + dw / 2 + right_w / 2, d / 2, h / 2), bevel=0.006, m=mw))
    objs.append(rounded_box(name + "_wallF3", (dw, t, h - dh2),
                            loc=(x0, d / 2, dh2 + (h - dh2) / 2), bevel=0.006, m=mw))
    # skirting + picture rail on solid walls
    for tag, (px, py, sx, sy) in {
        "B": (0, -d / 2 + t / 2, w, 0.05),
        "R": (w / 2 - t / 2, 0, 0.05, d)}.items():
        objs.append(rounded_box(f"{name}_skirt{tag}", (sx, sy, 0.16), loc=(px, py, 0.08),
                                bevel=0.008, m=mt))
        objs.append(rounded_box(f"{name}_rail{tag}", (sx, sy, 0.05), loc=(px, py, 1.05),
                                bevel=0.006, m=mt))
    for i, (y0, y1) in enumerate(segs_y):
        L = y1 - y0
        if L > 0.01:
            objs.append(rounded_box(f"{name}_skirtL{i}", (0.05, L, 0.16),
                                    loc=(-w / 2 + t / 2, y0 + L / 2, 0.08), bevel=0.008, m=mt))
    # door frame
    for sx in (-1, 1):
        objs.append(rounded_box(f"{name}_jamb{sx}", (0.07, t + 0.03, dh2 + 0.05),
                                loc=(x0 + sx * (dw / 2 + 0.02), d / 2, (dh2 + 0.05) / 2),
                                bevel=0.008, m=mt))
    objs.append(rounded_box(name + "_lintel", (dw + 0.16, t + 0.03, 0.07),
                            loc=(x0, d / 2, dh2 + 0.06), bevel=0.008, m=mt))
    for o in objs:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o)
    return {"coll": c, "w": w, "d": d, "h": h, "door_x": x0, "door_h": dh2,
            "objs": objs, "win_y": wy0, "win_w": win_w, "win_h": win_h, "win_sill": win_sill}

# ---------------------------------------------------------------- window + rain
def window(name, room, thickness=0.12):
    """Window in the left wall of a room dict (opening already built)."""
    c = coll(name)
    W, H, sill = room["win_w"], room["win_h"], room["win_sill"]
    wy, wx = room["win_y"], -room["w"] / 2
    frame = mat(name + "_frame", (0.26, 0.25, 0.23), rough=0.5, bump=0.05)
    glass = bpy.data.materials.new(name + "_glass"); glass.use_nodes = True
    nt = glass.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.62, 0.70, 0.80, 1)
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.45
    objs = []
    objs.append(rounded_box(name + "_g", (0.010, W, H), loc=(wx, wy, sill + H / 2),
                            bevel=0.002, m=glass))
    # frame bars
    for (sy, sz, py, pz) in [(W + 0.10, 0.07, wy, sill + H + 0.02),
                             (W + 0.10, 0.07, wy, sill - 0.02),
                             (0.07, 0.07, wy - W / 2, sill + H / 2),
                             (0.07, 0.07, wy + W / 2, sill + H / 2),
                             (0.045, H, wy, sill + H / 2),
                             (W, 0.05, wy, sill + H / 2)]:
        objs.append(rounded_box(f"{name}_fr", (0.06, sy, sz if sz > 0.06 else 0.07),
                                loc=(wx + 0.02, py, pz), bevel=0.006, m=frame))
    objs.append(rounded_box(name + "_sill", (0.26, W + 0.22, 0.05),
                            loc=(wx + 0.12, wy, sill - 0.05), bevel=0.008,
                            m=mat(name + "_sill", (0.58, 0.56, 0.52), rough=0.5)))
    for o in objs:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o)
    rain_sys(name, wx, wy, W, H, sill)
    return {"coll": c, "objs": objs, "sill": sill, "x": wx, "y": wy, "W": W, "H": H}

def rain_sys(name, wx, wy, W, H, sill, count=1200, depth=5.0, top=5.0):
    c = coll(name + "_rain")
    m = mat(name + "_rainmat", (0.68, 0.78, 0.92), rough=0.18,
            emit=(0.42, 0.54, 0.72), emit_strength=0.9)
    verts = []; faces = []
    random.seed(7)
    for i in range(count):
        y = wy + random.uniform(-W * 0.9, W * 0.9)
        z = random.uniform(0, top)
        x = wx - random.uniform(0.15, depth)
        L = random.uniform(0.10, 0.30)
        vi = len(verts)
        verts += [(x, y, z), (x, y, z + L), (x - 0.006, y, z + L), (x - 0.006, y, z)]
        faces.append((vi, vi + 1, vi + 2, vi + 3))
    me = bpy.data.meshes.new(name + "_rain"); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name + "_rain", me); c.objects.link(o)
    me.materials.append(m)
    act = bpy.data.actions.new(name + "_rainact"); o.animation_data_create()
    o.animation_data.action = act
    o.location = (0, 0, 0); o.keyframe_insert("location", frame=1)
    o.location = (0, 0, -5.0); o.keyframe_insert("location", frame=21)
    for fc in all_fcurves(act):
        for k in fc.keyframe_points: k.interpolation = "LINEAR"
    mod = o.modifiers.new("Loop", "ARRAY"); mod.use_relative_offset = False
    mod.use_constant_offset = True; mod.constant_offset_displace = (0, 0, 5.0); mod.count = 2
    return o

def all_fcurves(act):
    if hasattr(act, "fcurves"): return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags: out.extend(cb.fcurves)
    return out

# ---------------------------------------------------------------- clock
def wall_clock(name, loc, rot_z=0.0, face_tex=None, stopped=True):
    """Electric wall clock with round face, bezel, hands and a power cord."""
    c = coll(name)
    R = 0.21
    body = lathe(name + "_body", [(0.0, -0.055), (R, -0.055), (R, 0.0), (R * 0.98, 0.02),
                                  (0.0, 0.02)], segments=64, m=mat(name + "_case",
                                  (0.09, 0.06, 0.045), rough=0.35, bump=0.08))
    bezel = lathe(name + "_bezel", [(R * 0.86, 0.018), (R, 0.012), (R, 0.028), (R * 0.86, 0.034)],
                  segments=64, m=mat(name + "_bezelm", (0.62, 0.52, 0.24), rough=0.28, metal=1.0))
    face = lathe(name + "_face", [(0.0, 0.02), (R * 0.86, 0.02), (R * 0.86, 0.024), (0.0, 0.024)],
                 segments=64, m=mat(name + "_facem", (0.86, 0.84, 0.79), rough=0.40))
    parts = [body, bezel, face]
    # hour marks
    mk = mat(name + "_mark", (0.06, 0.05, 0.05), rough=0.6)
    for i in range(12):
        a = math.radians(i * 30)
        r = R * 0.72
        m = rounded_box(f"{name}_mk{i}", (0.012, 0.014, 0.045 if i % 3 == 0 else 0.03),
                        loc=(r * math.sin(a), r * math.cos(a), 0.028), bevel=0.002, m=mk)
        m.rotation_euler = (0, 0, -a); parts.append(m)
    # hands at 3:07
    def hand(tag, length, width, angle_deg, zoff):
        h = rounded_box(f"{name}_hand{tag}", (width, length, 0.006),
                        loc=(0, 0, zoff), bevel=0.002, m=mat(name + "_handm",
                        (0.004, 0.004, 0.004), rough=0.55))
        a = math.radians(angle_deg)
        # the clock group is tipped -90deg about X, so local +Y ends up pointing down;
        # compensate so 12 o'clock reads as up on the wall
        h.location = (length / 2 * math.sin(a), -length / 2 * math.cos(a), zoff)
        h.rotation_euler = (0, 0, math.pi + a)
        return h
    # 3:07 -> minute hand at 7 min (42deg), hour at 3 + 7/60 h
    mh = hand("M", R * 0.78, 0.028, 7 * 6, 0.036)
    hh = hand("H", R * 0.50, 0.036, (3 + 7 / 60) * 30, 0.032)
    parts += [mh, hh]
    ctr = sphere(name + "_pin", r=0.012, loc=(0, 0, 0.036), segs=20, rings=12,
                 m=mat(name + "_pinm", (0.7, 0.6, 0.3), metal=1.0, rough=0.3))
    parts.append(ctr)
    # cord, plug and socket live in WORLD space (the clock group is rotated, so they
    # must not be parented to it)
    cord_m = mat(name + "_cord", (0.025, 0.025, 0.028), rough=0.72)
    lx, ly, lz = loc[0], loc[1], loc[2]
    wall_y = ly + 0.02
    floor_z = 0.012
    pts = [
        (lx - 0.02, wall_y, lz - R * 0.92),
        (lx - 0.03, wall_y, lz - R - 0.16),
        (lx - 0.02, wall_y + 0.03, 0.34),
        (lx + 0.02, wall_y + 0.06, 0.10),
        (lx + 0.16, wall_y + 0.30, floor_z + 0.012),
        (lx + 0.34, wall_y + 0.52, floor_z + 0.010),
        (lx + 0.50, wall_y + 0.62, floor_z + 0.010),
    ]
    cord = skin_chain(name + "_cord", [(p[0], p[1], p[2], 0.0075) for p in pts],
                      subdiv=1, m=cord_m)
    plug = rounded_box(name + "_plug", (0.052, 0.040, 0.024),
                       loc=(lx + 0.545, wall_y + 0.655, floor_z + 0.012),
                       bevel=0.007, m=cord_m)
    sock = rounded_box(name + "_socket", (0.085, 0.022, 0.115),
                       loc=(lx + 0.03, wall_y + 0.005, 0.30), bevel=0.006,
                       m=mat(name + "_socketm", (0.50, 0.48, 0.44), rough=0.55))
    world_parts = [cord, plug, sock]
    for o in world_parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o)
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc; grp.rotation_euler = (D(-90), 0, D(rot_z))
    grp["hands"] = 1
    return {"grp": grp, "parts": parts + world_parts, "minute": mh, "hour": hh,
            "plug": plug, "socket": sock, "R": R}

# ---------------------------------------------------------------- furniture
def desk(name, loc, rot_z=0.0, w=1.7, d=0.85, h=0.76, wood=(0.13, 0.075, 0.04)):
    c = coll(name)
    m = mat_wood(name + "_wood", light=wood, dark=(wood[0] * 0.55, wood[1] * 0.55, wood[2] * 0.55),
                 rough=0.30, scale=6.0)
    parts = [rounded_box(name + "_top", (w, d, 0.05), loc=(0, 0, h - 0.025), bevel=0.008, m=m)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(rounded_box(f"{name}_leg{sx}{sy}", (0.07, 0.07, h - 0.05),
                                     loc=(sx * (w / 2 - 0.10), sy * (d / 2 - 0.09), (h - 0.05) / 2),
                                     bevel=0.008, m=m))
    # drawer apron
    parts.append(rounded_box(name + "_apron", (w - 0.22, 0.04, 0.16),
                             loc=(0, d / 2 - 0.06, h - 0.14), bevel=0.006, m=m))
    for i, dx in enumerate((-0.45, -0.15, 0.15)):
        parts.append(rounded_box(f"{name}_drawer{i}", (0.26, 0.02, 0.12),
                                 loc=(dx, d / 2 - 0.04, h - 0.14), bevel=0.004, m=m))
        parts.append(sphere(f"{name}_knob{i}", r=0.014, loc=(dx, d / 2 - 0.028, h - 0.14),
                            segs=16, rings=10, m=mat(name + "_brass", (0.6, 0.5, 0.24), metal=1.0, rough=0.3)))
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc; grp.rotation_euler = (0, 0, D(rot_z))
    return grp

def chair(name, loc, rot_z=0.0, wood=(0.16, 0.09, 0.05)):
    c = coll(name)
    m = mat_wood(name + "_w", light=wood, dark=(0.06, 0.033, 0.02), rough=0.36, scale=8.0)
    leather = mat(name + "_leather", (0.10, 0.045, 0.035), rough=0.42, bump=0.15, noise_scale=160, sheen=0.2)
    parts = [rounded_box(name + "_seat", (0.46, 0.44, 0.07), loc=(0, 0, 0.45), bevel=0.02, m=leather)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(rounded_box(f"{name}_leg{sx}{sy}", (0.045, 0.045, 0.44),
                                     loc=(sx * 0.19, sy * 0.18, 0.22), bevel=0.006, m=m))
    parts.append(rounded_box(name + "_back", (0.44, 0.06, 0.42), loc=(0, -0.19, 0.70), bevel=0.02, m=leather))
    parts.append(rounded_box(name + "_rail", (0.44, 0.05, 0.05), loc=(0, -0.19, 0.94), bevel=0.01, m=m))
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc; grp.rotation_euler = (0, 0, D(rot_z))
    return grp

def bookshelf(name, loc, rot_z=0.0, w=1.8, h=2.1, d=0.32, books=True):
    c = coll(name)
    m = mat_wood(name + "_w", light=(0.12, 0.07, 0.04), dark=(0.05, 0.03, 0.018), rough=0.40, scale=5.0)
    parts = []
    parts.append(rounded_box(name + "_back", (w, 0.03, h), loc=(0, -d / 2, h / 2), bevel=0.004, m=m))
    for sx in (-1, 1):
        parts.append(rounded_box(f"{name}_side{sx}", (0.04, d, h), loc=(sx * w / 2, 0, h / 2), bevel=0.005, m=m))
    shelves = 5
    for i in range(shelves + 1):
        z = i * (h / shelves)
        parts.append(rounded_box(f"{name}_sh{i}", (w, d, 0.035), loc=(0, 0, z), bevel=0.004, m=m))
    if books:
        random.seed(3)
        cols = [(0.35, 0.10, 0.09), (0.10, 0.16, 0.28), (0.10, 0.22, 0.14),
                (0.42, 0.32, 0.12), (0.22, 0.12, 0.24), (0.55, 0.50, 0.42), (0.09, 0.09, 0.10)]
        for i in range(shelves):
            z = i * (h / shelves) + 0.035
            x = -w / 2 + 0.10
            while x < w / 2 - 0.14:
                bw = random.uniform(0.035, 0.075)
                bh = random.uniform(0.18, 0.30)
                if random.random() < 0.12:
                    x += random.uniform(0.05, 0.12); continue
                bm = mat(f"{name}_bk{random.randint(0,40)}", random.choice(cols),
                         rough=0.62, bump=0.1, noise_scale=300)
                parts.append(rounded_box(f"{name}_b{i}_{round(x,3)}", (bw, d * 0.72, bh),
                                         loc=(x + bw / 2, 0.01, z + bh / 2), bevel=0.003, m=bm))
                x += bw + random.uniform(0.002, 0.008)
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc; grp.rotation_euler = (0, 0, D(rot_z))
    return grp

def rug(name, loc, w=2.6, d=1.9, color=(0.24, 0.10, 0.09)):
    c = coll(name)
    m = mat(name + "_m", color, rough=0.95, bump=0.5, noise_scale=180, sheen=0.5)
    border = mat(name + "_b", (0.42, 0.32, 0.18), rough=0.92, bump=0.4, noise_scale=150)
    parts = [rounded_box(name + "_main", (w, d, 0.014), loc=(0, 0, 0.007), bevel=0.004, m=m)]
    for (sx, sy, px, py) in [(w, 0.09, 0, -d / 2 + 0.045), (w, 0.09, 0, d / 2 - 0.045),
                             (0.09, d, -w / 2 + 0.045, 0), (0.09, d, w / 2 - 0.045, 0)]:
        parts.append(rounded_box(f"{name}_bd", (sx, sy, 0.016), loc=(px, py, 0.008), bevel=0.003, m=border))
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc
    return grp

def table_lamp(name, loc, on=True, warm=(1.0, 0.72, 0.42), power=45):
    c = coll(name)
    base = lathe(name + "_base", [(0.0, 0), (0.075, 0), (0.075, 0.012), (0.03, 0.05),
                                  (0.018, 0.20), (0.0, 0.21)], segments=40,
                 m=mat(name + "_brass", (0.45, 0.33, 0.14), metal=1.0, rough=0.35))
    shade = lathe(name + "_shade", [(0.075, 0.0), (0.115, 0.115), (0.118, 0.125), (0.078, 0.012)],
                  segments=48, m=mat(name + "_shadem", (0.85, 0.78, 0.62), rough=0.9,
                                     emit=(1.0, 0.86, 0.62), emit_strength=1.4 if on else 0.0))
    shade.location = (0, 0, 0.20)
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in (base, shade):
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc
    L = point(name + "_light", loc=(loc[0], loc[1], loc[2] + 0.22), energy=power,
              radius=0.06, color=warm)
    return {"grp": grp, "light": L, "shade": shade}

def phone_prop(name, loc, rot=(0, 0, 0), screen_mat=None):
    """Smartphone with emissive screen."""
    c = coll(name)
    body = rounded_box(name + "_body", (0.075, 0.155, 0.009), bevel=0.006, segs=3,
                       m=mat(name + "_al", (0.06, 0.06, 0.07), metal=0.9, rough=0.22))
    scr = rounded_box(name + "_scr", (0.068, 0.145, 0.0012), loc=(0, 0, 0.0052), bevel=0.002,
                      m=screen_mat or mat_emit(name + "_scrm", (0.10, 0.13, 0.20), 2.0))
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in (body, scr):
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc; grp.rotation_euler = rot
    return {"grp": grp, "screen": scr}

def door(name, loc, rot_z=0.0, open_angle=0.0, w=1.0, h=2.05):
    c = coll(name)
    m = mat_wood(name + "_w", light=(0.14, 0.085, 0.05), dark=(0.06, 0.035, 0.02), rough=0.38, scale=4.0)
    panel = rounded_box(name + "_panel", (w, 0.045, h), loc=(0, 0, h / 2), bevel=0.006, m=m)
    parts = [panel]
    for i, (pz, ph) in enumerate(((h * 0.72, h * 0.34), (h * 0.30, h * 0.30))):
        parts.append(rounded_box(f"{name}_ins{i}", (w * 0.66, 0.012, ph),
                                 loc=(0, 0.028, pz), bevel=0.004, m=m))
    knob = sphere(name + "_knob", r=0.028, loc=(w * 0.38, 0.055, h * 0.46), segs=20, rings=14,
                  m=mat(name + "_brass", (0.55, 0.44, 0.18), metal=1.0, rough=0.28))
    parts.append(knob)
    lock = rounded_box(name + "_lock", (0.05, 0.012, 0.09), loc=(w * 0.38, 0.05, h * 0.46 - 0.075),
                       bevel=0.004, m=mat(name + "_lockm", (0.35, 0.33, 0.28), metal=1.0, rough=0.3))
    parts.append(lock)
    hinge = bpy.data.objects.new(name, None); c.objects.link(hinge)
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o)
        o.location.x += w / 2
        o.parent = hinge
    hinge.location = loc; hinge.rotation_euler = (0, 0, D(rot_z + open_angle))
    return {"hinge": hinge, "parts": parts}

def key(name, loc, rot=(0, 0, 0)):
    c = coll(name)
    m = mat(name + "_brass", (0.62, 0.50, 0.20), metal=1.0, rough=0.25)
    bow = lathe(name + "_bow", [(0.012, 0), (0.020, 0), (0.020, 0.004), (0.012, 0.004)],
                segments=24, m=m)
    bow.location = (0, 0.05, 0)
    shaft = cyl(name + "_shaft", r=0.0045, depth=0.075, loc=(0, 0.01, 0), rot=(D(90), 0, 0), m=m)
    teeth = []
    for i, (dy, dh) in enumerate(((0.005, 0.014), (-0.006, 0.010), (-0.016, 0.012))):
        t = rounded_box(f"{name}_t{i}", (0.004, 0.008, dh), loc=(0, dy - 0.022, -dh / 2), bevel=0.001, m=m)
        teeth.append(t)
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in [bow, shaft] + teeth:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc; grp.rotation_euler = rot
    return grp

def picture_frame(name, loc, rot_z=0.0, w=0.5, h=0.65, art=(0.20, 0.24, 0.28)):
    c = coll(name)
    fr = mat(name + "_fr", (0.36, 0.26, 0.12), rough=0.35, metal=0.6)
    parts = [rounded_box(name + "_f", (w, 0.035, h), bevel=0.006, m=fr)]
    parts.append(rounded_box(name + "_art", (w * 0.84, 0.02, h * 0.86), loc=(0, 0.012, 0),
                             bevel=0.002, m=mat(name + "_artm", art, rough=0.55, bump=0.15, noise_scale=40)))
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc; grp.rotation_euler = (0, 0, D(rot_z))
    return grp

def body_figure(name, loc, rot_z=0.0, clothed=True, coat=(0.16, 0.15, 0.16)):
    """Placeholder mass for a person lying face down: torso, legs, arms, head."""
    c = coll(name)
    m = mat(name + "_cloth", coat, rough=0.75, bump=0.18, noise_scale=120)
    skin = mat(name + "_skin", (0.52, 0.36, 0.28), rough=0.5, sss=0.12)
    parts = []
    torso = skin_tree(name + "_torso", [
        {"p": (0, 0.28, 0.12), "r": 0.15, "parent": None},
        {"p": (0, 0.10, 0.13), "r": 0.17, "parent": 0},
        {"p": (0, -0.08, 0.14), "r": 0.17, "parent": 1},
        {"p": (0, -0.26, 0.13), "r": 0.15, "parent": 2},
    ], m=m, subdiv=2)
    parts.append(torso)
    head = sphere(name + "_head", r=0.098, loc=(0.03, 0.42, 0.13), segs=32, rings=24, m=skin,
                  scale=(0.92, 1.05, 0.95))
    parts.append(head)
    for sx in (-1, 1):
        arm = skin_chain(name + f"_arm{sx}", [
            (sx * 0.18, 0.22, 0.14, 0.055), (sx * 0.30, 0.10, 0.10, 0.048),
            (sx * 0.36, -0.02, 0.07, 0.042), (sx * 0.34, -0.12, 0.05, 0.036)], subdiv=2, m=m)
        parts.append(arm)
        leg = skin_chain(name + f"_leg{sx}", [
            (sx * 0.09, -0.28, 0.13, 0.075), (sx * 0.10, -0.52, 0.10, 0.065),
            (sx * 0.11, -0.78, 0.08, 0.055), (sx * 0.11, -1.00, 0.06, 0.045)], subdiv=2, m=m)
        parts.append(leg)
        shoe = rounded_box(f"{name}_shoe{sx}", (0.09, 0.24, 0.075),
                           loc=(sx * 0.11, -1.10, 0.045), bevel=0.02,
                           m=mat(name + "_shoe", (0.05, 0.045, 0.04), rough=0.4))
        parts.append(shoe)
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc; grp.rotation_euler = (0, 0, D(rot_z))
    return grp

# ---------------------------------------------------------------- exterior
def exterior_house(name, loc=(0, 0, 0)):
    c = coll(name)
    brick = mat(name + "_brick", (0.28, 0.22, 0.20), rough=0.9, bump=0.35, noise_scale=60)
    roof = mat(name + "_roof", (0.10, 0.10, 0.12), rough=0.8, bump=0.3, noise_scale=40)
    parts = [rounded_box(name + "_body", (9, 7, 6), loc=(0, 0, 3), bevel=0.03, m=brick)]
    # roof
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=6.6, depth=2.6, location=(0, 0, 7.3))
    r = bpy.context.active_object; r.name = name + "_roof"; r.rotation_euler = (0, 0, D(45))
    r.scale = (1.0, 0.78, 1.0); r.data.materials.append(roof); parts.append(r)
    grp = bpy.data.objects.new(name, None); c.objects.link(grp)
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.parent = grp
    grp.location = loc
    return grp
