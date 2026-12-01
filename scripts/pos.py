import bpy
from mathutils import Vector
for rig in ("det_rig","wife_rig","victim_rig"):
    o=bpy.data.objects[rig]; pb=o.pose.bones.get("head")
    print(rig,"head",[round(x,3) for x in (o.matrix_world @ pb.matrix.translation)])
w=bpy.data.objects["wife_rig"]
for b in ("foot.L","toe1-1.L","foot.R"):
    pb=w.pose.bones.get(b)
    if pb: print("wife",b,[round(x,3) for x in (w.matrix_world @ pb.matrix.translation)])
d=bpy.data.objects["det_rig"]
for b in ("head","wrist.R","wrist.L"):
    pb=d.pose.bones.get(b)
    if pb: print("det",b,[round(x,3) for x in (d.matrix_world @ pb.matrix.translation)])
