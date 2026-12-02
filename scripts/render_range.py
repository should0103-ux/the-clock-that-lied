import bpy, sys, os
a=sys.argv[sys.argv.index("--")+1:]
out=os.path.abspath(a[0]); f0=int(a[1]); f1=int(a[2])
W=int(os.environ.get("W","720")); H=int(os.environ.get("H","1280")); S=int(os.environ.get("SAMPLES","40"))
sc=bpy.context.scene
sc.render.engine="CYCLES"
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
sc.cycles.samples=S; sc.cycles.use_denoising=True
sc.render.image_settings.file_format="PNG"
os.makedirs(out,exist_ok=True)
for f in range(f0,f1+1):
    p=os.path.join(out,f"f{f:05d}.png")
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath=p
    bpy.ops.render.render(write_still=True)
    print("FRAME",f,flush=True)
