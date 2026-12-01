import bpy, sys, os
argv=sys.argv[sys.argv.index("--")+1:]
out=os.path.abspath(argv[0]); f0=int(argv[1]); f1=int(argv[2])
sc=bpy.context.scene
sc.render.resolution_x=720; sc.render.resolution_y=1280; sc.render.resolution_percentage=100
sc.cycles.samples=20; sc.cycles.use_denoising=True
sc.render.image_settings.file_format="PNG"
os.makedirs(out,exist_ok=True)
for f in range(f0,f1+1):
    p=os.path.join(out,f"f{f:05d}.png")
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath=p
    bpy.ops.render.render(write_still=True)
    print("FRAME",f,flush=True)
