import bpy, math
from bpy_extras.object_utils import world_to_camera_view as W
from mathutils import Vector
sc=bpy.context.scene
def head(rig, bone="head"):
    o=bpy.data.objects.get(rig)
    if not o: return None
    pb=o.pose.bones.get(bone) or (o.pose.bones[0] if len(o.pose.bones) else None)
    if not pb: return None
    return o.matrix_world @ pb.matrix.translation
def obj(name):
    o=bpy.data.objects.get(name); return o.matrix_world.translation.copy() if o else None
pts={}
for rig,nm in (("det_rig","det_head"),("wife_rig","wife_head"),("victim_rig","victim_head")):
    p=head(rig)
    if p: pts[nm]=p
# dog head bone
dg=bpy.data.objects.get("gsd_rig")
if dg and dg.pose.bones.get("head"):
    pts["dog_head"]=dg.matrix_world @ dg.pose.bones["head"].matrix.translation
for nm in ("clock","phoneF","phoneD"):
    p=obj(nm)
    if p: pts[nm]=p
# plug: clock group + offset
cl=obj("clock")
if cl: pts["plug"]=cl+Vector((0.50,0.36,-1.95+0.017))
pts["window"]=Vector((-2.64,0.15,1.72))
pts["doorway"]=Vector((1.2,2.14,1.2))
order=sorted(sc.timeline_markers,key=lambda m:m.frame)
for i,m in enumerate(order):
    f0=m.frame; f1=order[i+1].frame if i+1<len(order) else sc.frame_end
    sc.frame_set((f0+f1)//2); sc.camera=m.camera
    print(f"--- {m.name}")
    for nm,p in pts.items():
        v=W(sc,m.camera,p)
        ok = 0.06<=v.x<=0.94 and 0.06<=v.y<=0.94 and v.z>0
        print(f"   {nm:12s} x{v.x:6.2f} y{v.y:6.2f} d{v.z:5.2f} {'IN ' if ok else '   '}")
