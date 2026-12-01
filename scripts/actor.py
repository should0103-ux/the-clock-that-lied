"""Actors built inside Blender with the bundled MPFB generator: body, skin, eyes, teeth,
hair, clothes, shoes, rig and face units. No downloaded models."""
import bpy, math, os, addon_utils
from mathutils import Vector
addon_utils.enable("bl_ext.blender_org.mpfb", default_set=True)
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.faceservice import FaceService
D = math.radians

def sym(**kw):
    out = {}
    for k, v in kw.items():
        if k.endswith("_"):
            out[k[:-1] + "Left"] = v; out[k[:-1] + "Right"] = v
        else: out[k] = v
    return out

EXPR = {
 "neutral": {},
 "stern":  sym(browDown_=0.55, mouthPress_=0.3, eyeSquint_=0.18),
 "suspicious": sym(browDown_=0.4, browInnerUp=0.35, eyeSquint_=0.3, mouthPress_=0.2, mouthSmile_=0.05),
 "shock":  sym(eyeWide_=0.9, browInnerUp=0.9, browOuterUp_=0.8, jawOpen=0.5),
 "sad":    sym(browInnerUp=0.85, mouthFrown_=0.55, mouthPress_=0.2, eyeLookDown_=0.3),
 "guilty": sym(browInnerUp=0.7, mouthFrown_=0.5, mouthPress_=0.45, eyeLookDown_=0.6),
 "cold":   sym(browDown_=0.25, mouthPress_=0.5, eyeSquint_=0.25, mouthSmile_=0.0),
 "fear":   sym(eyeWide_=0.75, browInnerUp=1.0, mouthStretch_=0.55, jawOpen=0.18, mouthLowerDown_=0.35),
}

def T(n, v): return {"target": n, "value": v}

def build(name, pheno=None, targets=None, hair="short01", brows="eyebrow001",
          clothes=("male_elegantsuit01",), shoes="shoes01", skin="young_caucasian_male",
          eyes="high-poly/high-poly.mhclo", scale=0.1, location=(0, 0, 0)):
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update(pheno or {})
    info["targets"] = targets or []
    info["rig"] = "default"
    info["eyes"] = eyes
    info["eyebrows"] = f"{brows}/{brows}.mhclo"
    info["eyelashes"] = "eyelashes01/eyelashes01.mhclo"
    info["teeth"] = "teeth_base/teeth_base.mhclo"
    info["tongue"] = "tongue01/tongue01.mhclo"
    info["hair"] = f"{hair}/{hair}.mhclo"
    cl = []
    for c in clothes: cl.append(f"{c}/{c}.mhclo")
    if shoes: cl.append(f"{shoes}/{shoes}.mhclo")
    info["clothes"] = cl
    info["skin_mhmat"] = f"{skin}/{skin}.mhmat"
    info["skin_material_type"] = "ENHANCED_SSS"
    st = HumanService.get_default_deserialization_settings()
    st["scale"] = scale
    before = set(bpy.data.objects)
    body = HumanService.deserialize_from_dict(info, st)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    arm.name = name + "_rig"
    body.name = name + "_body"
    for o in new:
        if o.parent is None and o is not body and o.type == "MESH":
            pass
    root = bpy.data.objects.new(name + "_root", None)
    bpy.context.scene.collection.objects.link(root)
    arm.parent = root
    root.location = location
    meshes = [o for o in new if o.type == "MESH"]
    return {"rig": arm, "body": body, "meshes": meshes, "root": root, "all": new}

def face(rig, expr="neutral", amount=1.0, frame=None, key=False):
    props = EXPR.get(expr, {})
    for k, v in props.items():
        try:
            FaceService.set_faceunit_values(rig, {k: v * amount})
        except Exception:
            pass
    if key:
        for k, v in props.items():
            try: rig.keyframe_insert(f'["{k}"]', frame=frame)
            except Exception: pass

def bone_rot(rig, name, xyz):
    pb = rig.pose.bones.get(name)
    if not pb: return None
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = (D(xyz[0]), D(xyz[1]), D(xyz[2]))
    return pb

def key_bone(rig, name, xyz, frame):
    pb = bone_rot(rig, name, xyz)
    if pb: pb.keyframe_insert("rotation_euler", frame=frame)

def key_loc(rig, name, xyz, frame):
    pb = rig.pose.bones.get(name)
    if pb: pb.location = xyz; pb.keyframe_insert("location", frame=frame)

def bones(rig):
    return [b.name for b in rig.pose.bones]
