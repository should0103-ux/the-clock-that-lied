"""From-scratch Blender asset library: geometry, materials, lights, cameras, render setup.
Everything is generated procedurally - no imported assets."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler

# ----------------------------------------------------------------------------- scene
def wipe():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in (bpy.data.meshes, bpy.data.materials, bpy.data.objects, bpy.data.armatures,
              bpy.data.cameras, bpy.data.lights, bpy.data.images):
        for b in list(c):
            try: c.remove(b)
            except Exception: pass

def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c

def link(obj, c=None):
    (c or bpy.context.scene.collection).objects.link(obj)
    return obj

def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    return obj

def shade(obj, smooth=True, auto=None):
    activate(obj)
    if smooth: bpy.ops.object.shade_smooth()
    if auto:
        try:
            bpy.ops.object.shade_auto_smooth(angle=math.radians(auto))
        except Exception:
            pass
    return obj

def apply_mods(obj):
    activate(obj)
    for m in list(obj.modifiers):
        try: bpy.ops.object.modifier_apply(modifier=m.name)
        except Exception: obj.modifiers.remove(m)
    return obj

# ----------------------------------------------------------------------------- materials
def _principled(m):
    return m.node_tree.nodes.get("Principled BSDF")

def mat(name, color, rough=0.5, metal=0.0, bump=0.0, bump_scale=90.0, noise_scale=6.0,
        sss=0.0, sss_radius=(0.02, 0.01, 0.008), spec=0.5, sheen=0.0, coat=0.0,
        emit=None, emit_strength=0.0, aniso=0.0, detail=2.0, distortion=0.0, rough_var=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = _principled(m)
    def setin(k, v):
        if k in b.inputs: b.inputs[k].default_value = v
    setin("Base Color", (*color, 1.0))
    setin("Roughness", rough); setin("Metallic", metal)
    setin("Specular IOR Level", spec); setin("IOR", 1.45)
    if sss: setin("Subsurface Weight", sss); setin("Subsurface Radius", sss_radius)
    if sheen: setin("Sheen Weight", sheen)
    if coat: setin("Coat Weight", coat)
    if aniso: setin("Anisotropic", aniso)
    if emit is not None:
        setin("Emission Color", (*emit, 1.0)); setin("Emission Strength", emit_strength)
    # procedural micro detail: noise -> bump, and optional roughness variation
    if bump > 0 or rough_var > 0:
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = detail; tex.inputs["Distortion"].default_value = distortion
        tex.location = (-700, 100)
        if bump > 0:
            bp = nt.nodes.new("ShaderNodeBump"); bp.location = (-350, -150)
            bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.02
            bp.inputs["Height"].default_value = 1.0
            nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        if rough_var > 0:
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-350, 220)
            mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 1.0
            mr.inputs["To Min"].default_value = max(0.0, rough - rough_var)
            mr.inputs["To Max"].default_value = min(1.0, rough + rough_var)
            nt.links.new(tex.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m

def mat_emit(name, color, strength=3.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0); em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m

def mat_image(name, img, emit_strength=1.0, rough=0.35):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = _principled(m)
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.location = (-500, 0)
    t.interpolation = "Cubic"
    coord = nt.nodes.new("ShaderNodeTexCoord"); coord.location = (-800, 0)
    nt.links.new(coord.outputs["Generated"], t.inputs["Vector"])
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if "Emission Color" in b.inputs:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit_strength
    b.inputs["Roughness"].default_value = rough
    return m

def mat_wood(name, light=(0.16, 0.09, 0.05), dark=(0.07, 0.035, 0.02), rough=0.42, scale=3.0):
    """Plank wood: bands along one axis with grain noise."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = _principled(m); b.inputs["Roughness"].default_value = rough
    coord = nt.nodes.new("ShaderNodeTexCoord"); coord.location = (-1100, 0)
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.location = (-850, 120)
    wave.wave_type = "BANDS"; wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Distortion"].default_value = 6.0; wave.inputs["Detail"].default_value = 3.0
    nt.links.new(coord.outputs["Object"], wave.inputs["Vector"])
    grain = nt.nodes.new("ShaderNodeTexNoise"); grain.location = (-850, -160)
    grain.inputs["Scale"].default_value = 45.0; grain.inputs["Detail"].default_value = 6.0
    nt.links.new(coord.outputs["Object"], grain.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.location = (-500, 60); mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.45
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-680, 120)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.75
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs[6])
    nt.links.new(grain.outputs["Fac"], mix.inputs[7])
    mix.inputs[6].default_value = (*dark, 1); mix.inputs[7].default_value = (*light, 1)
    # rewire: use wave->factor to blend dark/light
    nt.links.new(ramp.outputs["Color"], mix.inputs["Factor"])
    mix.inputs["Factor"].default_value = 0.5
    col = nt.nodes.new("ShaderNodeValToRGB"); col.location = (-330, 60)
    col.color_ramp.elements[0].color = (*dark, 1); col.color_ramp.elements[1].color = (*light, 1)
    nt.links.new(wave.outputs["Fac"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.location = (-300, -260)
    bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.01
    nt.links.new(grain.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

# ----------------------------------------------------------------------------- geometry
def rounded_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.02, segs=3, m=None, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    activate(o); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        b = o.modifiers.new("Bevel", "BEVEL"); b.width = bevel; b.segments = segs
        b.limit_method = "ANGLE"; b.angle_limit = math.radians(40)
        b.harden_normals = True
    o.rotation_euler = rot
    if m: o.data.materials.append(m)
    if parent: o.parent = parent
    shade(o, True, 30)
    return o

def cyl(name, r=0.1, depth=1.0, loc=(0, 0, 0), rot=(0, 0, 0), verts=32, m=None, cap=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if m: o.data.materials.append(m)
    shade(o, True, 30)
    return o

def sphere(name, r=0.1, loc=(0, 0, 0), segs=32, rings=16, m=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=segs, ring_count=rings, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    activate(o); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if m: o.data.materials.append(m)
    shade(o, True)
    return o

def skin_chain(name, pts, subdiv=2, m=None, smooth_shade=True, res=1):
    """pts: list of (x,y,z,radius). Builds an organic skinned tube along the chain.
    Supports branching: pass dict {index: [ (x,y,z,r), ... ]} via 'pts' entries with parent index."""
    verts = []; edges = []
    for p in pts:
        verts.append((p[0], p[1], p[2]))
    for i in range(1, len(pts)):
        edges.append((i - 1, i))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, edges, [])
    o = bpy.data.objects.new(name, me); link(o)
    sk = o.modifiers.new("Skin", "SKIN")
    sk.use_smooth_shade = True
    sk.branch_smoothing = 0.3
    for i, p in enumerate(pts):
        d = me.skin_vertices[0].data[i]
        r = p[3] if len(p) > 3 else 0.05
        d.radius = (r, r)
        d.use_root = (i == 0)
    if subdiv:
        s = o.modifiers.new("Sub", "SUBSURF"); s.levels = subdiv; s.render_levels = subdiv
    if m: me.materials.append(m)
    if smooth_shade: shade(o, True)
    return o

def skin_tree(name, nodes, m=None, subdiv=2):
    """nodes: list of dicts {p:(x,y,z), r:radius, parent:index or None}. Builds a branching organic mesh."""
    verts = []; edges = []
    for n in nodes: verts.append(tuple(n["p"]))
    for i, n in enumerate(nodes):
        if n.get("parent") is not None: edges.append((n["parent"], i))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, edges, [])
    o = bpy.data.objects.new(name, me); link(o)
    sk = o.modifiers.new("Skin", "SKIN"); sk.use_smooth_shade = True; sk.branch_smoothing = 0.25
    for i, n in enumerate(nodes):
        d = me.skin_vertices[0].data[i]; d.radius = (n["r"], n["r"]); d.use_root = (i == 0)
    s = o.modifiers.new("Sub", "SUBSURF"); s.levels = subdiv; s.render_levels = subdiv
    if m: me.materials.append(m)
    shade(o, True)
    return o

def lathe(name, profile, segments=48, m=None, loc=(0, 0, 0)):
    """profile: list of (radius, z) from bottom to top. Revolves into a solid."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        ring = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    bm.verts.ensure_lookup_table()
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((A[i], A[j], B[j], B[i]))
    # caps
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; link(o)
    if m: me.materials.append(m)
    shade(o, True, 40)
    return o

def solidify(obj, thickness=0.01, offset=-1):
    s = obj.modifiers.new("Sol", "SOLIDIFY"); s.thickness = thickness; s.offset = offset
    return obj

def bevel_mod(obj, width=0.01, segs=2):
    b = obj.modifiers.new("Bev", "BEVEL"); b.width = width; b.segments = segs
    b.limit_method = "ANGLE"; b.angle_limit = math.radians(35); b.harden_normals = True
    return obj

def subsurf(obj, levels=2):
    s = obj.modifiers.new("Sub", "SUBSURF"); s.levels = levels; s.render_levels = levels
    return obj

def text3d(name, body, size=0.2, m=None, extrude=0.0, loc=(0, 0, 0), rot=(0, 0, 0), align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body
    cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = "CENTER"
    o = bpy.data.objects.new(name, cu); o.location = loc; o.rotation_euler = rot; link(o)
    if m: cu.materials.append(m)
    return o

# ----------------------------------------------------------------------------- lights
def area(name, loc, rot, size=1.0, energy=100, color=(1, 1, 1), shape="SQUARE", size_y=None, spread=None):
    d = bpy.data.lights.new(name, "AREA"); d.energy = energy; d.color = color
    d.shape = shape; d.size = size
    if size_y: d.size_y = size_y
    if spread: d.spread = math.radians(spread)
    o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = rot; link(o)
    return o

def point(name, loc, energy=20, radius=0.05, color=(1, 1, 1), shadow_soft=0.1):
    d = bpy.data.lights.new(name, "POINT"); d.energy = energy; d.color = color
    d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); o.location = loc; link(o)
    return o

def sun(name, rot, energy=2.0, color=(1, 1, 1), angle=1.0):
    d = bpy.data.lights.new(name, "SUN"); d.energy = energy; d.color = color
    d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d); o.rotation_euler = rot; link(o)
    return o

def spot(name, loc, rot, energy=200, size=30, radius=0.2, color=(1, 1, 1), blend=0.3):
    d = bpy.data.lights.new(name, "SPOT"); d.energy = energy; d.color = color
    d.spot_size = math.radians(size); d.spot_blend = blend; d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = rot; link(o)
    return o

# ----------------------------------------------------------------------------- world
def night_world(strength=0.25, top=(0.010, 0.016, 0.035), horizon=(0.030, 0.040, 0.070)):
    w = bpy.data.worlds.new("Night"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (*horizon, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w

def add_fog(density=0.01, color=(0.7, 0.8, 1.0)):
    w = bpy.context.scene.world
    if not w or not w.use_nodes: return
    nt = w.node_tree
    out = [n for n in nt.nodes if n.type == "OUTPUT_WORLD"][0]
    src = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].links else None
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = density
    vol.inputs["Color"].default_value = (*color, 1)
    vol.inputs["Anisotropy"].default_value = 0.4
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

# ----------------------------------------------------------------------------- camera
def camera(name, loc, look_at, lens=50, sensor=36, dof=None, fstop=2.8, shift=(0, 0)):
    d = bpy.data.cameras.new(name); d.lens = lens; d.sensor_width = sensor
    d.shift_x, d.shift_y = shift
    o = bpy.data.objects.new(name, d); o.location = loc; link(o)
    if dof:
        d.dof.use_dof = True; d.dof.focus_distance = dof; d.dof.aperture_fstop = fstop
        d.dof.aperture_blades = 7
    look(o, look_at)
    return o

def look(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

def cam_dof(cam, dist, fstop=2.8):
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = dist
    cam.data.dof.aperture_fstop = fstop; cam.data.dof.aperture_blades = 7

# ----------------------------------------------------------------------------- render
def setup_render(res=(1080, 1920), samples=96, engine="CYCLES", motion_blur=True, fps=30):
    s = bpy.context.scene
    s.render.engine = engine
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.fps = fps
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.compression = 15
    s.render.film_transparent = False
    if engine == "CYCLES":
        s.cycles.samples = samples
        s.cycles.use_denoising = True
        try: s.cycles.denoiser = "OPENIMAGEDENOISE"
        except Exception: pass
        s.cycles.max_bounces = 8
        s.cycles.diffuse_bounces = 4
        s.cycles.glossy_bounces = 4
        s.cycles.transmission_bounces = 6
        s.cycles.transparent_max_bounces = 8
        s.cycles.use_fast_gi = False
        s.cycles.caustics_reflective = False
        s.cycles.caustics_refractive = False
        s.cycles.blur_glossy = 1.0
        s.cycles.sample_clamp_indirect = 6.0
        try: s.cycles.use_light_tree = True
        except Exception: pass
    if motion_blur:
        s.render.use_motion_blur = True
        s.render.motion_blur_shutter = 0.45
    vs = s.view_settings
    try:
        vs.view_transform = "AgX"
        vs.look = "AgX - Punchy"
        vs.exposure = 0.45
    except Exception:
        pass
    vs.exposure = 0.0
    s.render.use_persistent_data = True
    return s

def add_noise_tex(obj, scale=8.0, strength=0.1):
    """displacement-free surface imperfection via bump on existing material"""
    m = obj.data.materials[0]
    nt = m.node_tree; b = _principled(m)
    t = nt.nodes.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale
    t.inputs["Detail"].default_value = 8.0
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
    nt.links.new(t.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

# ----------------------------------------------------------------------------- lofting
def loft(name, rings, seg=28, m=None, close_start=True, close_end=True, smooth=True, superness=2.0):
    """rings: list of dicts {c:(x,y,z), rx, rz, axis:'Y'|'X'|'Z'} - builds a tube through them.
    Cross sections are superellipses (superness 2 = ellipse)."""
    import bmesh
    bm = bmesh.new()
    loops = []
    for r in rings:
        c = Vector(r["c"]); rx = r["rx"]; rz = r["rz"]; ax = r.get("axis", "Y")
        loop = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ca, sa = math.cos(a), math.sin(a)
            if superness != 2.0:
                ca = math.copysign(abs(ca) ** (2.0 / superness), ca)
                sa = math.copysign(abs(sa) ** (2.0 / superness), sa)
            if ax == "Y":   off = Vector((rx * ca, 0, rz * sa))
            elif ax == "X": off = Vector((0, rx * ca, rz * sa))
            else:           off = Vector((rx * ca, rz * sa, 0))
            loop.append(bm.verts.new(c + off))
        loops.append(loop)
    bm.verts.ensure_lookup_table()
    for k in range(len(loops) - 1):
        A, B = loops[k], loops[k + 1]
        for i in range(seg):
            j = (i + 1) % seg
            try: bm.faces.new((A[i], A[j], B[j], B[i]))
            except ValueError: pass
    if close_start: bm.faces.new(list(reversed(loops[0])))
    if close_end: bm.faces.new(loops[-1])
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    if m: me.materials.append(m)
    s = o.modifiers.new("Sub", "SUBSURF"); s.levels = 2; s.render_levels = 2
    if smooth: shade(o, True)
    return o

def tube(name, pts, m=None, seg=20, subsurf_levels=1):
    """pts: list of (x,y,z,radius). Tapered tube along a polyline (for legs, tails, cords)."""
    rings = []
    for i, p in enumerate(pts):
        r = p[3]
        if i == 0:
            d = Vector(pts[1][:3]) - Vector(p[:3])
        elif i == len(pts) - 1:
            d = Vector(p[:3]) - Vector(pts[i - 1][:3])
        else:
            d = Vector(pts[i + 1][:3]) - Vector(pts[i - 1][:3])
        rings.append({"c": p[:3], "rx": r, "rz": r, "axis": "Y"})
    o = loft(name, rings, seg=seg, m=m, superness=2.0)
    if subsurf_levels != 2:
        for md in list(o.modifiers):
            if md.type == "SUBSURF": md.levels = subsurf_levels; md.render_levels = subsurf_levels
    return o
