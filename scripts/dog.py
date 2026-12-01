"""From-scratch German Shepherd: modelled body, head, ears, legs, tail, eyes, fur material,
plus an armature so it can sit, stand, look and wag."""
import bpy, math
from mathutils import Vector
from lib import mat, skin_tree, sphere, shade, activate, link, coll, rounded_box, cyl
from asset_human import skin_object

D = math.radians

def build(name, loc=(0, 0, 0), rot_z=0.0, scale=1.0,
          fur=(0.115, 0.068, 0.036), fur_dark=(0.030, 0.022, 0.016)):
    c = coll(name)
    mf = mat(name + "_fur", fur, rough=0.66, bump=0.85, noise_scale=210, sheen=0.55, coat=0.08, detail=8.0, rough_var=0.10)
    md = mat(name + "_furdark", fur_dark, rough=0.70, bump=0.9, noise_scale=230, sheen=0.55, detail=8.0)
    from lib import loft, tube
    # ---- body + neck + head as one continuous lofted form
    SP = [(-0.44, 0.615, 0.118, 0.130), (-0.36, 0.625, 0.140, 0.150),
          (-0.26, 0.638, 0.152, 0.162), (-0.14, 0.648, 0.158, 0.170),
          (0.00, 0.650, 0.160, 0.176), (0.12, 0.645, 0.156, 0.178),
          (0.22, 0.632, 0.146, 0.172), (0.30, 0.640, 0.126, 0.150),
          (0.37, 0.668, 0.108, 0.126), (0.44, 0.706, 0.096, 0.108),
          (0.50, 0.752, 0.090, 0.098), (0.555, 0.792, 0.088, 0.094),
          (0.610, 0.818, 0.086, 0.090), (0.665, 0.826, 0.078, 0.082),
          (0.712, 0.818, 0.062, 0.066), (0.760, 0.806, 0.049, 0.052),
          (0.796, 0.799, 0.038, 0.040), (0.818, 0.796, 0.026, 0.028)]
    rings = [{"c": (0, y, z), "rx": rx, "rz": rz, "axis": "Y"} for (y, z, rx, rz) in SP]
    body = loft(name + "_body", rings, seg=32, m=mf, superness=2.2)
    parts = [body]
    # ---- legs (tapered tubes, overlapping the body)
    for sd, sx in (("L", 1), ("R", -1)):
        parts.append(tube(name + f"_fl{sd}", [
            (0.098 * sx, 0.225, 0.545, 0.085), (0.106 * sx, 0.230, 0.430, 0.072),
            (0.112 * sx, 0.222, 0.310, 0.058), (0.115 * sx, 0.208, 0.185, 0.047),
            (0.117 * sx, 0.212, 0.085, 0.042), (0.118 * sx, 0.245, 0.034, 0.044)], m=mf, seg=18))
        parts.append(tube(name + f"_hl{sd}", [
            (0.105 * sx, -0.380, 0.540, 0.098), (0.114 * sx, -0.418, 0.430, 0.084),
            (0.120 * sx, -0.400, 0.315, 0.068), (0.122 * sx, -0.348, 0.195, 0.052),
            (0.123 * sx, -0.312, 0.085, 0.033), (0.123 * sx, -0.295, 0.034, 0.044)], m=mf, seg=18))
    # ---- tail
    parts.append(tube(name + "_tail", [
        (0, -0.455, 0.638, 0.048), (0, -0.545, 0.565, 0.038),
        (0, -0.625, 0.460, 0.030), (0, -0.680, 0.340, 0.023),
        (0, -0.712, 0.225, 0.017)], m=mf, seg=16))
    # ---- ears (pointed, upright)
    ear_m = mat(name + "_ear", (0.16, 0.10, 0.055), rough=0.6, bump=0.5, noise_scale=120)
    for sx in (1, -1):
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.045, radius2=0.004, depth=0.13,
                                        location=(0.052 * sx, 0.615, 0.930))
        e = bpy.context.active_object; e.name = f"{name}_ear{sx}"
        e.rotation_euler = (D(-12), D(14 * sx), 0); e.scale = (1, 0.55, 1)
        e.data.materials.append(ear_m); shade(e, True); parts.append(e)
    # ---- eyes
    eyew = mat(name + "_sclera", (0.30, 0.22, 0.14), rough=0.18)
    iris = mat(name + "_iris", (0.24, 0.13, 0.045), rough=0.12)
    pup = mat(name + "_pupil", (0.005, 0.005, 0.005), rough=0.08)
    for sx in (1, -1):
        ec = (0.055 * sx, 0.688, 0.852)
        parts.append(sphere(f"{name}_eye{sx}", r=0.0175, loc=ec, segs=24, rings=16, m=eyew))
        parts.append(sphere(f"{name}_iris{sx}", r=0.0105, loc=(ec[0], ec[1] + 0.0105, ec[2]),
                            segs=20, rings=12, m=iris))
        parts.append(sphere(f"{name}_pup{sx}", r=0.0052, loc=(ec[0], ec[1] + 0.0155, ec[2]),
                            segs=16, rings=10, m=pup))
        # dark muzzle mask
    mask = sphere(name + "_mask", r=0.046, loc=(0, 0.790, 0.804), segs=28, rings=20, m=md,
                  scale=(1.15, 1.15, 0.95))
    parts.append(mask)
    noseball = sphere(name + "_nose", r=0.024, loc=(0, 0.826, 0.797), segs=24, rings=16,
                      m=mat(name + "_nosem", (0.02, 0.02, 0.02), rough=0.25), scale=(1.1, 0.9, 0.9))
    parts.append(noseball)
    # saddle marking on the back

    # ---- rig
    arm_data = bpy.data.armatures.new(name + "_arm")
    rig = bpy.data.objects.new(name + "_rig", arm_data); c.objects.link(rig)
    activate(rig); bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    def bone(bn, h, t, parent=None):
        b = eb.new(bn); b.head = h; b.tail = t
        if parent: b.parent = eb[parent]; b.use_connect = False
        return b
    bone("root", (0, 0, 0), (0, 0, 0.15))
    bone("spine", (0, -0.38, 0.63), (0, 0.20, 0.65), "root")
    bone("chest", (0, 0.16, 0.66), (0, 0.34, 0.685), "spine")
    bone("neck", (0, 0.36, 0.66), (0, 0.555, 0.792), "chest")
    bone("head", (0, 0.555, 0.792), (0, 0.76, 0.806), "neck")
    bone("tail1", (0, -0.455, 0.638), (0, -0.625, 0.460), "spine")
    bone("tail2", (0, -0.625, 0.460), (0, -0.680, 0.340), "tail1")
    bone("tail3", (0, -0.680, 0.340), (0, -0.712, 0.225), "tail2")
    for sd, sx in (("L", 1), ("R", -1)):
        bone(f"frontleg.{sd}", (0.100 * sx, 0.225, 0.545), (0.116 * sx, 0.208, 0.185), "chest")
        bone(f"frontpaw.{sd}", (0.116 * sx, 0.208, 0.185), (0.118 * sx, 0.245, 0.03), f"frontleg.{sd}")
        bone(f"backleg.{sd}", (0.108 * sx, -0.385, 0.540), (0.122 * sx, -0.348, 0.195), "spine")
        bone(f"backpaw.{sd}", (0.122 * sx, -0.348, 0.195), (0.123 * sx, -0.295, 0.03), f"backleg.{sd}")
        bone(f"ear.{sd}", (0.052 * sx, 0.615, 0.880), (0.070 * sx, 0.615, 1.0), "head")
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in parts:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o)
        skin_object(o, rig, falloff=2.2)
    rig.location = loc; rig.rotation_euler = (0, 0, D(rot_z)); rig.scale = (scale, scale, scale)
    return {"rig": rig, "parts": parts, "coll": c}

def pose(rig, d):
    for bn, r in d.items():
        pb = rig.pose.bones.get(bn)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (D(r[0]), D(r[1]), D(r[2]))

def sit(rig):
    pose(rig, {"backleg.L": (34, 0, 0), "backleg.R": (34, 0, 0),
               "backpaw.L": (-40, 0, 0), "backpaw.R": (-40, 0, 0),
               "frontleg.L": (-6, 0, 0), "frontleg.R": (-6, 0, 0),
               "spine": (-14, 0, 0), "neck": (16, 0, 0), "head": (-6, 0, 0)})
    rig.location.z -= 0.16
