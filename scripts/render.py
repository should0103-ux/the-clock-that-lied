import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]
out = os.path.abspath(argv[0]); samples = int(argv[1]); w = int(argv[2]); h = int(argv[3])
f0 = int(argv[4]); f1 = int(argv[5]); step = int(argv[6]) if len(argv) > 6 else 1
sc = bpy.context.scene
sc.render.resolution_x = w; sc.render.resolution_y = h
sc.render.resolution_percentage = 100
sc.cycles.samples = samples
os.makedirs(out, exist_ok=True)
for f in range(f0, f1 + 1, step):
    p = os.path.join(out, f"f{f:05d}.png")
    if os.path.exists(p): continue
    sc.frame_set(f)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, flush=True)
