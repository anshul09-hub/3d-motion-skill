# The normal version: same idea, same 5 seconds, no direction. One glossy material setting, one overhead light, everything
# evenly spaced, everything moving together, a camera that circles at one speed.
import bpy, math, sys, os, colorsys
a = sys.argv[sys.argv.index("--")+1:]; out = os.path.abspath(a[0]); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 24; NF = 120
def mat(name, c, r=.25, e=0):
    m = bpy.data.materials.new(name); nt = m.node_tree or (setattr(m, "use_nodes", True) or m.node_tree); b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r
    if e: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = e
    return m
P = [mat(f"m{i}", colorsys.hsv_to_rgb(.55+.35*i/7, .75, .9)) for i in range(8)]; stem = mat("stem", (.75, .75, .8))
N = 24; ease = lambda p: p*p*(3-2*p); cl = lambda x: min(1, max(0, x))
for i in range(N):
    e = bpy.data.objects.new(f"h{i}", None); sc.collection.objects.link(e)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.32, segments=32, ring_count=16); o = bpy.context.object; o.scale = (.7, 1, 1.25); bpy.ops.object.shade_smooth(); o.data.materials.append(P[i*8//N]); o.parent = e
    bpy.ops.mesh.primitive_cylinder_add(radius=.08, depth=1.4, location=(0, 0, -.9)); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(stem); o.parent = e
    ang = 2*math.pi*i/N
    for f in range(0, NF+1):
        t = f/24; k = ease(cl((t-2.6)/1.6)); x0, y0, z0 = (i-(N-1)/2)*.62, 0, .5+.45*math.sin(t*4+i*.5)*(1-k); x1, z1 = 2.1*math.cos(ang), 2.1*math.sin(ang)+.4
        e.location = (x0+(x1-x0)*k, 0, z0+(z1-z0)*k); e.rotation_euler = (0, k*(math.pi/2-ang), 0); e.keyframe_insert("location", frame=f+1); e.keyframe_insert("rotation_euler", frame=f+1)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.55, segments=48, ring_count=24); s = bpy.context.object; bpy.ops.object.shade_smooth(); s.data.materials.append(mat("c", (1, .75, .1))); s.location = (0, 0, .4)
for f, v in ((1, 0), (63, 0), (101, 1)): s.scale = (v,)*3; s.keyframe_insert("scale", frame=f)
import random; r = random.Random(1)
for i in range(18):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r.uniform(.06, .18), location=(r.uniform(-8, 8), r.uniform(1, 5), r.uniform(-2, 5))); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(P[i % 8]); z = o.location.z
    for f in (1, 60, 120): o.location.z = z+(.4 if f == 60 else 0); o.keyframe_insert("location", frame=f)
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -2.4)); bpy.context.object.data.materials.append(mat("floor", (.10, .07, .20), .3))
w = bpy.data.worlds.new("w"); sc.world = w; nt = w.node_tree or (setattr(w, "use_nodes", True) or w.node_tree); next(n for n in nt.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.055, .035, .13, 1)
for loc, e, sz in (((5, -7, 8), 900, 4), ((-7, -5, 4), 350, 4)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = sz; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (-__import__("mathutils").Vector(loc)).to_track_quat("-Z", "Y").to_euler()
c = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", c); sc.collection.objects.link(cam); sc.camera = cam; c.lens = 35; V = __import__("mathutils").Vector
for f in range(0, NF+1):
    q = math.radians(-22+44*f/NF); p = V((11.5*math.sin(q), -11.5*math.cos(q), 2.6)); cam.location = p; cam.rotation_euler = (V((0, 0, .4))-p).to_track_quat("-Z", "Y").to_euler(); cam.keyframe_insert("location", frame=f+1); cam.keyframe_insert("rotation_euler", frame=f+1)
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.image_settings.file_format = "PNG"; os.makedirs(out, exist_ok=True)
fr = range(0, NF) if a[1] == "all" else map(int, a[1].split(","))
for f in fr: sc.frame_set(f+1); sc.render.filepath = f"{out}/{f:04d}.png"; bpy.ops.render.render(write_still=True)
