import bpy, sys, math
from bpy_extras.object_utils import world_to_camera_view as W
from mathutils import Vector
sc = bpy.context.scene
# key world points
def bb(objs):
    pts=[]
    for o in objs:
        if o.type!="MESH": continue
        for c in o.bound_box: pts.append(o.matrix_world @ Vector(c))
    return pts
def centroid(name):
    o=bpy.data.objects.get(name)
    if not o: return None
    return o.matrix_world.translation.copy()
targets={}
for nm in ("clock","phoneF","phoneD","gsd_rig","det_rig","wife_rig","victim_rig","win"):
    o=bpy.data.objects.get(nm)
    if o: targets[nm]=o.matrix_world.translation.copy()
# victim + dog bbox centre
for nm in ("victim_rig","gsd_rig"):
    o=bpy.data.objects.get(nm)
    if o:
        ps=bb([c for c in o.children_recursive if c.type=="MESH"])
        if ps: targets[nm+"_bb"]=sum(ps,Vector())/len(ps)
        if ps:
            zs=[p.z for p in ps]; print(nm,"zmin %.3f zmax %.3f"%(min(zs),max(zs)))
marks={}
for m in sc.timeline_markers:
    marks[m.name]=m.camera
order=sorted(sc.timeline_markers, key=lambda m:m.frame)
for i,m in enumerate(order):
    f0=m.frame; f1=order[i+1].frame if i+1<len(order) else sc.frame_end
    sc.frame_set((f0+f1)//2); sc.camera=m.camera
    print(f"--- {m.name} cam={m.camera.name} f={(f0+f1)//2}")
    for nm,p in targets.items():
        v=W(sc, m.camera, p)
        inside = 0<=v.x<=1 and 0<=v.y<=1 and v.z>0
        print(f"   {nm:12s} x{v.x:6.2f} y{v.y:6.2f} d{v.z:5.2f} {'IN' if inside else 'out'}")
