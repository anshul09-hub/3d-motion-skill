"""3d-motion kit: the parts every shot needs, so the thinking goes into the shot.
Use inside a Blender script:   import sys; sys.path.insert(0, "<this skill>/scripts"); from kit import *
Tested on Blender 5.2.3. Real-world metres everywhere, or lens blur and light falloff are wrong.
"""
import bpy, math, json, os, random, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
D = bpy.data
R = math.radians

# ---------------------------------------------------------------- curves
cl = lambda x, a=0., b=1.: min(b, max(a, x))
snap = lambda p: 1. if p >= 1 else (1-2**(-9*cl(p)))/(1-2**-9)      # fast in, soft stop
smooth = lambda p: (lambda q: q*q*q*(q*(6*q-15)+10))(cl(p))          # slow, fast, slow
gather = lambda p: cl(p)**3                                          # starts from nothing, leaves fast

def flow(keys):
    """keys [(t, value)] -> f(t). One unbroken curve through every key: never stops at a key, never overshoots.
    This is what makes a camera feel like one move and not five."""
    t = np.array([k[0] for k in keys], float); y = np.array([k[1] for k in keys], float)
    h = np.diff(t); d = np.diff(y)/h; m = np.zeros(len(t))
    for i in range(1, len(t)-1):
        if d[i-1]*d[i] > 0:
            a, b = 2*h[i]+h[i-1], h[i]+2*h[i-1]; m[i] = (a+b)/(a/d[i-1]+b/d[i])
    if len(t) > 1: m[0], m[-1] = d[0], d[-1]*.35                      # already moving on frame 1, still drifting on the last
    def f(x):
        if x <= t[0]: return float(y[0])
        if x >= t[-1]: return float(y[-1])
        i = int(np.searchsorted(t, x)-1); q = (x-t[i])/h[i]
        return float((2*q**3-3*q*q+1)*y[i]+(q**3-2*q*q+q)*h[i]*m[i]+(3*q*q-2*q**3)*y[i+1]+(q**3-q*q)*h[i]*m[i+1])
    return f

# ---------------------------------------------------------------- scene
def fresh(fps=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc = bpy.context.scene; sc.render.fps = fps
    sc.world = D.worlds.new("w"); return sc
def add(ob, col=None):
    (col or bpy.context.scene.collection).objects.link(ob); return ob
def mesh(name, v, f, mat=None, smooth_=True, bevel=0., seg=2):
    me = D.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.validate(); me.update()
    if smooth_: me.shade_smooth()
    ob = add(D.objects.new(name, me))
    if mat: me.materials.append(mat)
    if bevel:
        b = ob.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"; b.angle_limit = R(35); b.harden_normals = True
    return ob
def box(name, lo, hi, mat=None, bevel=.0006, seg=2):
    x, y, z = zip(lo, hi); v = [(a, b, c) for a in x for b in y for c in z]
    return mesh(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, True, bevel, seg)
def prism(name, outline, width, mat=None, bevel=.0004, seg=3):
    """outline = [(y, z)...] pushed out along x"""
    n = len(outline); v = [(s*width/2, y, z) for s in (-1, 1) for y, z in outline]
    f = [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    return mesh(name, v, f, mat, True, bevel, seg)
def tube(pts, r, sides=8, base=0):
    """returns verts, faces of a round tube along pts (r = number or list)"""
    v, f = [], []; pts = [Vector(p) for p in pts]; n = len(pts)
    for i, p in enumerate(pts):
        d = (pts[min(i+1, n-1)]-pts[max(i-1, 0)]).normalized(); a = d.orthogonal().normalized() if i == 0 else (a-d*a.dot(d)).normalized(); b = d.cross(a)
        rr = r[i] if hasattr(r, "__len__") else r
        v += [p+(a*math.cos(2*math.pi*k/sides)+b*math.sin(2*math.pi*k/sides))*rr for k in range(sides)]
    for i in range(n-1):
        for k in range(sides): q = (k+1) % sides; f.append((base+i*sides+k, base+i*sides+q, base+(i+1)*sides+q, base+(i+1)*sides+k))
    f += [tuple(base+k for k in range(sides))[::-1], tuple(base+(n-1)*sides+k for k in range(sides))]
    return v, f
def freeze(ob):
    """bake modifiers into the mesh: many copies then share one light mesh"""
    dg = bpy.context.evaluated_depsgraph_get(); me = D.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me; return ob
def fuzz(name, ob, count, length, radius, mat, seed=1, lean=.8, where=None):
    """real fibres on a surface (felt, cloth, skin of a peach). One fuzz is shared by every copy of the object."""
    rng = np.random.default_rng(seed); me = ob.data; me.calc_loop_triangles()
    co = np.array([v.co for v in me.vertices]); tr = np.array([t.vertices for t in me.loop_triangles]); a, b, c = co[tr[:, 0]], co[tr[:, 1]], co[tr[:, 2]]
    nrm = np.cross(b-a, c-a); ar = np.linalg.norm(nrm, axis=1)+1e-18; nrm = nrm/ar[:, None]
    if where is not None: ar = ar*np.array([1. if where(p) else 0. for p in (a+b+c)/3])
    i = rng.choice(len(tr), count, p=ar/ar.sum()); u, v = rng.random((2, count)); s = u+v > 1; u[s], v[s] = 1-u[s], 1-v[s]
    p = a[i]+(b-a)[i]*u[:, None]+(c-a)[i]*v[:, None]; w = rng.normal(0, 1, (count, 3)); L = length*rng.uniform(.35, 1.25, count)[:, None]
    d1 = nrm[i]+w*lean*.5; d1 /= np.linalg.norm(d1, axis=1)[:, None]; d2 = d1+rng.normal(0, 1, (count, 3))*lean; d2 /= np.linalg.norm(d2, axis=1)[:, None]
    q = np.stack([p, p+d1*L*.5, p+d1*L*.5+d2*L*.5], 1).reshape(-1, 3)
    h = D.hair_curves.new(name); h.add_curves([3]*count); h.points.foreach_set("position", q.astype(np.float32).ravel())
    at = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); at.data.foreach_set("value", np.tile([radius, radius*.8, radius*.3], count).astype(np.float32))
    h.materials.append(mat); return h

# ---------------------------------------------------------------- materials: nothing has ONE roughness
def mat(name, color, rough=.4, metal=0., vary=.10, scale=60., bump=.0, bump_scale=400., sheen=0., sss=0., coat=0., tint=.12, stretch=(1, 1, 1), aniso=0., each=.0, spec=.5, obj=False):
    """vary = how far shine drifts across the surface; tint = how far colour drifts; each = colour change per copy;
    obj = take the colour from each object (o.color), so one material carries a whole palette;
    bump = height of the fine surface in metres; stretch = pulls the pattern along an axis (wood, brushed metal)."""
    m = D.materials.new(name); nt = m.node_tree if m.node_tree else (setattr(m, "use_nodes", True) or m.node_tree); N, L = nt.nodes, nt.links
    b = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        b = N.new("ShaderNodeBsdfPrincipled"); o = next((n for n in N if n.type == "OUTPUT_MATERIAL"), None) or N.new("ShaderNodeOutputMaterial"); L.new(b.outputs[0], o.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; L.new(tc.outputs["Object"], mp.inputs[0])
    oi = N.new("ShaderNodeObjectInfo"); sh = N.new("ShaderNodeVectorMath"); sh.operation = "ADD"; cm = N.new("ShaderNodeVectorMath"); cm.operation = "SCALE"; cm.inputs[0].default_value = (3.1, 1.7, 2.3); L.new(oi.outputs["Random"], cm.inputs["Scale"]); L.new(mp.outputs[0], sh.inputs[0]); L.new(cm.outputs[0], sh.inputs[1])
    def noise(s, det, rg=.55):
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = s; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rg; L.new(sh.outputs[0], n.inputs["Vector"]); return n.outputs[0]
    big, small = noise(scale, 3), noise(scale*7, 4, .65)
    def rng_(src, lo, hi, a=.3, z=.7):
        r = N.new("ShaderNodeMapRange"); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = a, z, lo, hi; L.new(src, r.inputs[0]); return r.outputs[0]
    mx = N.new("ShaderNodeMath"); mx.operation = "ADD"; L.new(rng_(big, rough-vary, rough+vary), mx.inputs[0]); L.new(rng_(small, -vary*.5, vary*.5), mx.inputs[1]); L.new(mx.outputs[0], b.inputs["Roughness"])
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Color"].default_value = (*color, 1); va = N.new("ShaderNodeMath"); va.operation = "ADD"; L.new(rng_(small, 1-tint, 1+tint), va.inputs[0]); L.new(rng_(oi.outputs["Random"], -each, each, 0, 1), va.inputs[1]); L.new(va.outputs[0], hs.inputs["Value"]); L.new(hs.outputs[0], b.inputs["Base Color"])
    if obj: L.new(oi.outputs["Color"], hs.inputs["Color"])
    b.inputs["Metallic"].default_value = metal; b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .06; b.inputs["Anisotropic"].default_value = aniso; b.inputs["Specular IOR Level"].default_value = spec
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.0012, .0008, .0005); b.inputs["Subsurface Scale"].default_value = 1
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1; bp.inputs["Distance"].default_value = bump; L.new(noise(bump_scale, 5, .7), bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    m["bsdf"] = b.name; return m
def glow(name, color, strength):
    m = D.materials.new(name); nt = m.node_tree if m.node_tree else (setattr(m, "use_nodes", True) or m.node_tree); nt.nodes.clear(); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength; o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0]); return m

# ---------------------------------------------------------------- light: shape first, brightness second
def soft(name, loc, at, size, power, color=(1, 1, 1), seen=False, spread=180):
    """an area light = a softbox. size = (w, h) in metres. Bigger and closer = softer."""
    l = D.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = color; l.spread = R(spread)
    o = add(D.objects.new(name, l)); o.location = loc; o.rotation_euler = (Vector(at)-Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = seen; return o
def air(color=(.01, .012, .02), strength=1.):
    w = bpy.context.scene.world; nt = w.node_tree if w.node_tree else (setattr(w, "use_nodes", True) or w.node_tree); b = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if b is None: b = nt.nodes.new("ShaderNodeBackground"); o = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None) or nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(b.outputs[0], o.inputs[0])
    b.inputs[0].default_value = (*color, 1); b.inputs[1].default_value = strength

# ---------------------------------------------------------------- camera
CH = ("x", "y", "z", "tx", "ty", "tz", "roll", "lens", "blur", "focus")
def camera_path(keys):
    """keys = [(t, {x,y,z, tx,ty,tz, roll, lens, blur, focus})]; a key may leave channels out.
    blur = size of a far-away light point as a share of picture width (.02 crisp, .06 dreamy, .12 macro);
    focus = metres past the look point (0 = sharp on it). Returns f(t) -> dict."""
    fs = {}
    for c in CH:
        ks = [(t, k[c]) for t, k in keys if c in k]
        fs[c] = flow(ks) if len(ks) > 1 else (lambda t, v=(ks[0][1] if ks else {"lens": 50, "blur": .03}.get(c, 0.)): v)
    return lambda t: {c: fs[c](t) for c in CH}
def bake_camera(path, dur, fps=24, start=1, report=None, shake=None):
    sc = bpy.context.scene; c = D.cameras.new("cam"); o = add(D.objects.new("cam", c)); sc.camera = o; c.dof.use_dof = True; c.sensor_width = 36; c.clip_start = .001; c.clip_end = 100; o.rotation_mode = "QUATERNION"
    n = round(dur*fps); prev = None; rows = []; last = None
    for i in range(-1, n+1):
        t = i/fps; k = path(t); p = Vector((k["x"], k["y"], k["z"])); a = Vector((k["tx"], k["ty"], k["tz"])); d = a-p
        if shake: s = shake(t); p = p+Vector(s[:3]); a = a+Vector(s[:3]); k["roll"] += s[3]
        q = d.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), R(k["roll"]))
        if last is not None and last.dot(q) < 0: q.negate()
        dist = max(.004, d.length+k["focus"]); N = (k["lens"]/1000)**2/(max(1e-5, k["blur"]*.036)*max(.002, dist-k["lens"]/1000)) if dist > k["lens"]/1000*1.05 else (k["lens"]/1000)/(max(1e-5, k["blur"]*.036)*dist/(k["lens"]/1000))
        o.location, o.rotation_quaternion, c.lens, c.dof.focus_distance, c.dof.aperture_fstop = p, q, k["lens"], dist, max(.5, N); f = start+i
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f); c.keyframe_insert("lens", frame=f); c.dof.keyframe_insert("focus_distance", frame=f); c.dof.keyframe_insert("aperture_fstop", frame=f)
        if prev is not None:                                          # how far the picture slides per frame, in % of its width
            turn = 2*math.acos(cl(abs(last.dot(q)), 0, 1)); view = 2*math.atan(18/k["lens"]); go = (p-prev).length/dist
            rows.append((round(t, 3), round(100*(turn/view+go/(36/k["lens"])), 2)))
        prev, last = p, q
    if report: json.dump({"fps": fps, "speed": rows}, open(report, "w"))
    return o

# ---------------------------------------------------------------- render
def pick_device():
    """the fastest thing this computer has: NVIDIA, AMD, Apple, Intel, or the processor"""
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try: p.compute_device_type = kind; p.get_devices()
        except TypeError: continue                                    # this build of Blender doesn't know that kind
        if any(d.type == kind for d in p.devices):
            for d in p.devices: d.use = d.type == kind
            print("rendering on", kind, flush=True); return kind
    print("rendering on the processor: slow, keep drafts small", flush=True); return "CPU"
def setup(w=1920, h=1080, pct=100, spp=64, blur=.5, look="AgX - Medium High Contrast", exposure=0., bounces=6, view="AgX"):
    sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; dev = pick_device()
    c = sc.cycles; c.device = "GPU" if dev != "CPU" else "CPU"; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = "OPTIX" if dev == "OPTIX" else "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces = bounces; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 6; c.transparent_max_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 12; c.blur_glossy = .3
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, pct; r.use_persistent_data = True; r.use_motion_blur = blur > 0; r.motion_blur_shutter = blur or .5
    sc.view_settings.view_transform = view; sc.view_settings.look = look; sc.view_settings.exposure = exposure
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "8"
def grey():
    """every surface the same clay: only shape, light, camera and timing are left to judge"""
    bpy.context.view_layer.material_override = mat("clay", (.42, .42, .42), .7, 0, 0, tint=0)
def shoot(out, frames, start=1):
    out = os.path.abspath(out).replace("\\", "/")                     # Blender reads a short path from the drive root, not from here
    os.makedirs(out, exist_ok=True); sc = bpy.context.scene; t0 = time.time(); done = 0
    for n in frames:
        fp = f"{out}/{n:04d}.png"
        if os.path.exists(fp) and os.path.getsize(fp) > 1000: continue
        t = time.time(); sc.frame_set(start+n); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); done += 1; print("F", n, round(time.time()-t, 1), "s", flush=True)
    print("ALLDONE", done, "frames", round(time.time()-t0), "s", flush=True)
