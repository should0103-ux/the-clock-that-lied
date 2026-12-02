"""Builds the detective short: sets, actors, props, lighting, cameras and shot animation.
Saves anim.blend ready for rendering."""
import bpy, sys, os, math, json
from mathutils import Vector, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, sets, actor, dog as dogmod
D = math.radians
FPS = 30
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "anim.blend")

lib.wipe()
sc = bpy.context.scene
lib.setup_render(res=(1080, 1920), samples=96, motion_blur=True, fps=FPS)
lib.night_world(0.12, top=(0.006, 0.010, 0.024), horizon=(0.020, 0.030, 0.058))

# ------------------------------------------------------------------ set
R = sets.room("study", w=5.4, d=4.4, h=2.72)
door_x, dh = R["door_x"], R["door_h"]

WIN = sets.window("win", R)

sets.rug("rug", (0.0, 0.15, 0.0), w=3.0, d=2.2, color=(0.19, 0.075, 0.065))
desk = sets.desk("desk", (-1.35, -1.55, 0.0), rot_z=0.0, w=1.75, d=0.85, h=0.77)
chair = sets.chair("chair", (-1.30, -0.95, 0.0), rot_z=178)
shelf = sets.bookshelf("shelf", (2.30, -0.55, 0.0), rot_z=-90, w=2.0, h=2.15)
lamp = sets.table_lamp("lamp", (-1.85, -1.42, 0.77), on=True, power=28)

# wall clock above the desk
clock = sets.wall_clock("clock", (0.05, -2.12, 1.95), rot_z=0.0)

# door (ajar)
dr = sets.door("door", (door_x - 0.51, 2.14, 0.0), rot_z=0, open_angle=26, w=1.02, h=dh)

# picture frames
sets.picture_frame("pic1", (-2.62, 0.30, 1.62), rot_z=90, w=0.42, h=0.56)
sets.picture_frame("pic2", (-2.62, 1.30, 1.58), rot_z=90, w=0.34, h=0.44, art=(0.26, 0.22, 0.18))

# phone lying on the floor beside the body, screen lit with the incoming call
img_call = bpy.data.images.load(os.path.abspath("tex/ui_call.png"))
img_msg = bpy.data.images.load(os.path.abspath("tex/ui_msg.png"))
scr_call = lib.mat_image("scr_call", img_call, emit_strength=4.2, rough=0.18)
scr_msg = lib.mat_image("scr_msg", img_msg, emit_strength=5.0, rough=0.18)
phone_floor = sets.phone_prop("phoneF", (0.62, -0.44, 0.007), rot=(D(90), 0, D(-24)), screen_mat=scr_call)
phone_desk = sets.phone_prop("phoneD", (-1.62, -1.34, 0.786), rot=(0, 0, D(18)), screen_mat=scr_msg)

# keys by the door
sets.key("keys", (door_x + 0.62, 2.02, 0.012), rot=(D(90), 0, D(14)))

# ------------------------------------------------------------------ actors
def face_to(root, frm, to):
    """Rotate a root so the actor (default facing -Y) looks from frm toward to."""
    dx, dy = to[0] - frm[0], to[1] - frm[1]
    root.rotation_euler = (0, 0, math.atan2(dx, -dy))

def ground(root, extra=0.0):
    bpy.context.view_layer.update()
    zmin = 1e9
    for o in root.children_recursive:
        if o.type != "MESH": continue
        for c in o.bound_box:
            wp = o.matrix_world @ Vector(c)
            zmin = min(zmin, wp.z)
    if zmin < 1e8:
        root.location.z -= zmin - extra
    bpy.context.view_layer.update()

det = actor.build("det",
    pheno={"gender": 0.0, "age": 0.60, "muscle": 0.55, "weight": 0.52, "height": 0.55,
           "african": 0.05, "asian": 0.05, "caucasian": 0.90},
    hair="short02", clothes=("male_elegantsuit01", "fedora01"), shoes="shoes02",
    skin="middleage_caucasian_male", location=(-0.55, 0.55, 0.0))
face_to(det["root"], (-0.55, 0.55), (0.12, -0.34))

wife = actor.build("wife",
    pheno={"gender": 1.0, "age": 0.55, "muscle": 0.35, "weight": 0.45, "height": 0.35,
           "african": 0.05, "asian": 0.05, "caucasian": 0.90},
    hair="bob01", clothes=("female_elegantsuit01",), shoes="shoes04",
    skin="middleage_caucasian_female", location=(door_x, 2.30, 0.0))
face_to(wife["root"], (door_x, 2.30), (0.0, -0.40))

victim = actor.build("victim",
    pheno={"gender": 0.0, "age": 0.58, "muscle": 0.50, "weight": 0.55, "height": 0.52,
           "african": 0.05, "asian": 0.05, "caucasian": 0.90},
    hair="short01", clothes=("male_casualsuit04",), shoes="shoes01",
    skin="middleage_caucasian_male", location=(0.10, -0.35, 0.0))
# lie face down on the floor
victim["root"].rotation_euler = (D(90), 0, D(-24))
victim["root"].location = (0.16, -0.30, 0.30)

# dog sitting near the door, watching
gsd = dogmod.build("gsd", loc=(1.55, 1.15, 0.0), rot_z=-150, scale=1.0)
dogmod.pose(gsd["rig"], {"backleg.L": (30, 0, 0), "backleg.R": (30, 0, 0),
                         "backpaw.L": (-34, 0, 0), "backpaw.R": (-34, 0, 0),
                         "spine": (-10, 0, 0), "neck": (12, 0, 0)})
gsd["rig"].location.z = 0.086

for r in (det["root"], wife["root"], victim["root"]):
    ground(r, extra=0.0)
bpy.context.view_layer.update()
print("HEIGHTS", [(o.name, round(o.location.z, 3)) for o in (det["root"], wife["root"], victim["root"])])

# ------------------------------------------------------------------ lighting
# warm lamp key
lamp["light"].data.energy = 34
lamp["light"].data.color = (1.0, 0.70, 0.40)
# cool moonlight through the window
moon = lib.area("moon", (-0.2, -2.05, 1.75), (D(88), 0, 0), size=1.2, size_y=1.4,
                energy=150, color=(0.55, 0.70, 1.0))
lib.look(moon, (0.0, 0.9, 0.9))
# soft fill so faces read
fill = lib.area("fill", (1.6, 1.6, 2.1), (D(60), 0, D(140)), size=2.2, energy=26,
                color=(0.60, 0.72, 0.95))
lib.look(fill, (0.0, 0.0, 1.1))
# bounce from the floor
bounce = lib.area("bounce", (0.2, -0.4, 0.06), (0, 0, 0), size=1.8, energy=10,
                  color=(1.0, 0.86, 0.72))
lib.look(bounce, (0.2, -0.4, 1.0))
# cool rim from the doorway
rim = lib.area("rim", (1.25, 2.05, 1.85), (D(-70), 0, D(8)), size=1.0, energy=34,
               color=(0.50, 0.62, 0.90))
lib.look(rim, (0.4, 0.0, 1.0))
# practical spill on the clock face
cl = lib.point("clocklight", (0.05, -1.56, 1.92), energy=3.0, radius=0.13,
               color=(1.0, 0.90, 0.70))
dl = lib.point("desklight", (-1.28, -1.02, 1.04), energy=26.0, radius=0.13,
               color=(1.0, 0.86, 0.66))
pl = lib.point("pluglight", (0.55, -1.34, 0.26), energy=16.0, radius=0.11,
               color=(0.72, 0.84, 1.0))
shl = lib.point("shoelight", (1.30, 1.66, 0.42), energy=40.0, radius=0.12,
                color=(1.0, 0.90, 0.74))
# cool glow outside the window so the rain reads
outside = lib.area("outside", (-3.6, 0.15, 1.9), (D(90), 0, D(-90)), size=1.8, energy=55,
                   color=(0.50, 0.64, 0.95))
lib.look(outside, (-1.0, 0.15, 1.7))

# haze faked in the grade: volumetrics are ~8x too slow on one core

# ------------------------------------------------------------------ cameras + shots
def cam(name, loc, look_at, lens=45, fstop=2.0, focus=None):
    c = lib.camera(name, loc, look_at, lens=lens)
    d = (Vector(look_at) - Vector(loc)).length
    lib.cam_dof(c, focus if focus else d, fstop)
    return c

SHOTS = []
SCALE = 1179.0 / 2200.0
def shot(name, f0, f1, camA, lookA, camB, lookB, lensA=45, lensB=None, fstopA=2.0,
         fstopB=None, focusA=None, focusB=None):
    f0 = max(1, round(f0 * SCALE)); f1 = max(f0 + 4, round(f1 * SCALE))
    c = cam(name, camA, lookA, lens=lensA, fstop=fstopA, focus=focusA)
    SHOTS.append({"name": name, "f0": f0, "f1": f1, "cam": c,
                  "camA": camA, "lookA": lookA, "camB": camB, "lookB": lookB,
                  "lensA": lensA, "lensB": lensB or lensA,
                  "fstopA": fstopA, "fstopB": fstopB or fstopA,
                  "focusA": focusA, "focusB": focusB})

PHONE = (0.62, -0.44, 0.007)
BODY = (0.16, -0.50, 0.16)
CLOCK = (0.05, -2.12, 1.95)
PLUG = (0.55, -1.76, 0.02)
WIFEC = (door_x, 2.30, 1.45)
WIN = (-2.64, 0.15, 1.72)
DESKP = (-1.62, -1.34, 0.783)

# 1. the phone ringing on the floor - slow push in, very shallow focus
shot("S1_phone_floor", 1, 190,
     (1.02, 0.16, 0.24), (0.62, -0.44, 0.02),
     (0.86, -0.10, 0.16), (0.62, -0.44, 0.015), lensA=42, lensB=58, fstopA=1.6)
# 2. study wide: the body on the floor, detective entering - slow dolly
shot("S2_study_wide", 191, 430,
     (-2.30, 2.05, 1.62), (-0.45, -0.60, 0.85),
     (-1.55, 1.15, 1.44), (-0.45, -0.70, 0.60), lensA=26, lensB=32, fstopA=2.8)
# 3. the body, face down
shot("S3_body", 431, 600,
     (1.62, -0.58, 0.80), (-0.34, -1.28, 0.22),
     (1.24, -0.92, 0.58), (-0.36, -1.36, 0.18), lensA=38, lensB=48, fstopA=1.6)
# 4. the clock on the wall - tilt up to 3:07
shot("S4_clock", 601, 800,
     (0.05, -0.95, 1.62), (0.05, -2.12, 1.90),
     (0.05, -1.42, 1.76), (0.05, -2.12, 1.93), lensA=55, lensB=68, fstopA=1.8)
# 5. the cord and the pulled plug on the floor
shot("S5_plug", 801, 980,
     (0.98, -0.92, 0.30), (0.60, -1.44, 0.02),
     (0.80, -1.10, 0.19), (0.60, -1.45, 0.02), lensA=42, lensB=54, fstopA=1.3)
# 6. the wife in the doorway
shot("S6_wife", 981, 1160,
     (0.42, 0.75, 1.52), (1.18, 2.30, 1.34),
     (0.80, 1.25, 1.48), (1.18, 2.30, 1.36), lensA=50, lensB=60, fstopA=1.8)
# 7. her shoes: dry soles
shot("S7_shoes", 1161, 1320,
     (0.66, 1.52, 0.40), (1.22, 2.18, 0.06),
     (0.82, 1.72, 0.28), (1.22, 2.18, 0.05), lensA=40, lensB=50, fstopA=1.4)
# 8. rain outside the window
shot("S8_rain", 1321, 1470,
     (0.55, 0.15, 1.58), (-2.64, 0.15, 1.70),
     (0.15, 0.15, 1.55), (-2.64, 0.15, 1.72), lensA=46, lensB=55, fstopA=2.0)
# 9. the detective's face
shot("S9_face", 1471, 1640,
     (0.12, 1.28, 1.64), (-0.55, 0.55, 1.60),
     (-0.02, 1.06, 1.61), (-0.55, 0.55, 1.60), lensA=68, lensB=80, fstopA=1.6)
# 10. the dead man's phone on the desk - unsent message
shot("S10_message", 1641, 1840,
     (-1.34, -0.96, 1.24), (-1.62, -1.34, 0.786),
     (-1.46, -1.10, 1.12), (-1.62, -1.34, 0.786), lensA=58, lensB=70, fstopA=1.6)
# 11. back to the clock: she stopped it
shot("S11_reveal", 1841, 2020,
     (0.05, -1.20, 1.70), (0.05, -2.12, 1.92),
     (0.05, -1.60, 1.84), (0.05, -2.12, 1.94), lensA=58, lensB=74, fstopA=1.7)
# 12. final wide: detective and the dog, pull back
shot("S12_final", 2021, 2200,
     (0.55, 1.55, 1.62), (0.15, 0.35, 0.85),
     (1.75, 1.90, 1.74), (0.20, 0.30, 0.72), lensA=34, lensB=26, fstopA=2.4)

# ------------------------------------------------------------------ animation
def key_cam(s, frame, loc, look_at, lens, fstop, focus=None):
    c = s["cam"]
    c.location = loc; lib.look(c, look_at)
    c.data.lens = lens
    c.keyframe_insert("location", frame=frame)
    c.keyframe_insert("rotation_euler", frame=frame)
    c.data.keyframe_insert("lens", frame=frame)
    if focus is not None:
        c.data.dof.focus_distance = focus
        c.data.dof.aperture_fstop = fstop
        c.data.keyframe_insert("dof.focus_distance", frame=frame)
        c.data.dof.keyframe_insert("aperture_fstop", frame=frame)

for s in SHOTS:
    f0, f1 = s["f0"], s["f1"]
    fA = s["focusA"] if s["focusA"] else (Vector(s["lookA"]) - Vector(s["camA"])).length
    fB = s["focusB"] if s["focusB"] else (Vector(s["lookB"]) - Vector(s["camB"])).length
    key_cam(s, f0, s["camA"], s["lookA"], s["lensA"], s["fstopA"], fA)
    key_cam(s, f1, s["camB"], s["lookB"], s["lensB"], s["fstopB"], fB)

# hard cuts between shots: constant interpolation on every fcurve, and only the active
# camera visible per shot via markers
def all_fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    if hasattr(act, "fcurves"): return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags: out.extend(cb.fcurves)
    return out

for s in SHOTS:
    for fc in all_fcurves(s["cam"]):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    for fc in all_fcurves(s["cam"].data):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"

sc.timeline_markers.clear()
for s in SHOTS:
    m = sc.timeline_markers.new(s["name"], frame=s["f0"])
    m.camera = s["cam"]
sc.camera = SHOTS[0]["cam"]

# subtle handheld drift on every camera for life
import random
random.seed(11)
for s in SHOTS:
    c = s["cam"]
    for fc in all_fcurves(c):
        if fc.data_path != "location": continue
        axis = fc.array_index
        for k in fc.keyframe_points:
            pass
    # add noise modifier for organic drift
    for fc in all_fcurves(c):
        if "location" in fc.data_path or "rotation_euler" in fc.data_path:
            n = fc.modifiers.new("NOISE")
            n.strength = 0.012 if "location" in fc.data_path else 0.0016
            n.scale = 26.0
            n.phase = random.uniform(0, 100)

sc.render.fps = 24
sc.cycles.max_bounces = 4
sc.cycles.transparent_max_bounces = 4
# GRADE_EXPOSURE: lift towards the reference brightness
sc.view_settings.exposure = 0.7
sc.view_settings.look = 'AgX - Punchy'
sc.frame_start = 1
sc.frame_end = SHOTS[-1]["f1"]
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("BUILD OK", OUT, "frames", sc.frame_end, "shots", len(SHOTS),
      "objects", len(bpy.data.objects))
