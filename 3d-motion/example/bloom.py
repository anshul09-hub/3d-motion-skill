# blender -b -P example/bloom.py -- <out dir> <pct> <samples> <blur> <grey 0|1> <frames: a:b:step or t@1.2,2.0>
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "scripts")]
from kit import *; from score import *
a = sys.argv[sys.argv.index("--")+1:]; ROOT = os.path.dirname(os.path.abspath(a[0])).replace("\\", "/"); os.makedirs(ROOT+"/qa", exist_ok=True)
sc = fresh(FPS); rnd = random.Random(7); NF = round(DUR*FPS)

# ---------- materials
# PALETTE: one family, violet to orchid pink to sky to warm white (LILAC here = orchid pink). One hot accent, only where a note is alive.
def srgb(hx): return tuple((lambda c: c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4)(int(hx[i:i+2], 16)/255) for i in (1, 3, 5))
DEEP, VIO, LILAC, SKY, PAPER, HOT = map(srgb, ("#5A2BD8", "#9A5CF0", "#DD9BEA", "#A6CFFF", "#FFF6FB", "#FF4A2E"))
mixc = lambda a, b, k: tuple(u+(v-u)*k for u, v in zip(a, b))
def ramp(k, st=(DEEP, VIO, LILAC, mixc(LILAC, SKY, .75), mixc(SKY, PAPER, .55))): k = cl(k)*(len(st)-1); i = min(int(k), len(st)-2); return mixc(st[i], st[i+1], k-i)
hue = lambda n: ramp(.04+.96*(n/87)**.95)
FELT = mat("felt", (1, 1, 1), .85, vary=.05, scale=90, bump=.00025, bump_scale=700, sheen=.6, sss=.12, tint=.07, spec=.25, obj=True)
FIBRE = mat("fibre", (1, 1, 1), .8, vary=.02, tint=.08, spec=.25, obj=True)
CORE = "#C93FB4"; RED = mat("core", srgb(CORE), .55, vary=.06, scale=80, bump=.0001, bump_scale=600, sheen=.3, tint=.06, spec=.4)
MAPLE = mat("stem", mixc(LILAC, PAPER, .25), .30, vary=.05, scale=20, tint=.04, coat=.5)
DARKW = mat("under", mixc(VIO, LILAC, .55), .45, vary=.05, scale=14, tint=.05)
SPRUCE = mat("board", mixc(LILAC, PAPER, .55), .35, vary=.04, scale=18, tint=.04, coat=.3)
STEEL = mat("string", mixc(PAPER, LILAC, .20), .16, 1, vary=.03, scale=14, tint=.03, obj=True); COPPER = STEEL
PIN = BRASS = mat("pin", DEEP, .28, vary=.05, scale=200, tint=.05, coat=.6)
GOLD = mat("frame", mixc(VIO, LILAC, .20), .26, vary=.05, scale=40, tint=.04, coat=.7)
LACQ = mat("damper", DEEP, .18, vary=.04, scale=5, tint=.05, coat=.8)
GRAPH = mat("groove", mixc(DEEP, (0, 0, 0), .3), .6, vary=.05)

# ---------- hammer (one real hammer in three sizes, fibres included)
def egg(hw, top, low, tail, n=16):
    """pear outline of the felt: a tight nose where it meets the string, round shoulders, closing on the wood"""
    r = [(hw*math.sin(p*math.pi/2)**1.0, -top*(1-math.cos(p*math.pi/2))**.80) for p in [i/n for i in range(n+1)]]
    r += [(hw+(tail-hw)*smooth(p), -top-(low-top)*p) for p in [i/n for i in range(1, n+1)]]
    return [(-y, z) for y, z in r[::-1]][:-1]+r
def hammer(k):
    f = freeze(prism(f"felt{k}", egg(.0104*k, .0150*k, .038*k, .0050), .0098, FELT, .0009, 3))
    u = freeze(prism(f"under{k}", [(y, z-.0085*k) for y, z in egg(.0066*k, .0078*k, .031*k, .0047)], .0100, RED, .0003, 2))
    w = freeze(prism(f"wood{k}", [(-.0042, -.066), (.0042, -.066), (.0046, -.045), (.0030, -.0165*k), (0, -.0135*k), (-.0030, -.0165*k), (-.0046, -.045)], .0102, MAPLE, .0004, 2))
    v, q = tube([(0, -.128, -.052), (0, -.070, -.052), (0, .008, -.052)], [.0031, .0027, .0025], 14); s = mesh("shank", v, q, MAPLE)
    gv, gq = [], []
    for x in (-.0032, 0, .0032):                                 # three grooves the strings have pressed into the nose
        tv, tq = tube([(x, (i/10-.5)*.0074, -.0150*k*(1-math.cos(math.asin(min(1, abs(i/10-.5)*.0074/(.0104*k)))))**.80-.00002) for i in range(11)], .00021, 6, len(gv)); gv += tv; gq += tq
    g = mesh("groove", gv, gq, GRAPH)
    hair = fuzz(f"fuzz{k}", f, 42000, .00085, .000010, FIBRE, 3, 1.0); parts = [f.data, u.data, w.data, s.data, g.data, hair]
    for o in (f, u, w, s, g): D.objects.remove(o)
    return parts
SIZES = {k: hammer(k) for k in (1.12, 1.0, .86)}
import mathutils
HAM, HEAD, PARTS, SHANK = {}, {}, {}, {}
for n in range(88):
    piv = add(D.objects.new(f"H{n}", None)); piv.location = (X(n)+rnd.gauss(0, .00016), -.128, -.0525); piv.rotation_euler = (R(-20), 0, R(rnd.gauss(0, .45))); HAM[n] = piv; hd_ = add(D.objects.new(f"T{n}", None)); hd_.rotation_mode = "QUATERNION"; HEAD[n] = hd_
    for d in SIZES[1.12 if n < 34 else 1.0 if n < 62 else .86]:
        o = add(D.objects.new("h", d)); stem = d.name.startswith("shank"); o.parent = piv if stem else hd_; o.location = (0, .128, .052) if stem else (0, 0, 0); o.color = (*hue(n), 1); (SHANK if stem else PARTS).setdefault(n, []).append(o)
    fl = box("flange", (X(n)-.0042, -.150, -.058), (X(n)+.0042, -.118, -.047), MAPLE, .0006); 
    v, q = tube([(X(n), -.140, -.0472), (X(n), -.140, -.0452)], .0024, 12); mesh("screw", v, q, BRASS, bevel=.0003)

# ---------- strings: each note is its own mesh, so it can shake alone
YA, YB = -.105, .52; STR = {}
far = lambda n: YB+.62*(1-n/87)**1.7-.20*(n/87)
for n in range(88):
    bass = n < 27; r = (.0021-.0011*n/27) if bass else .00054-.00012*(n-27)/60; k = 1 if n < 9 else 2 if bass else 3
    v, q = [], []; yb = far(n); lean = -.05*(1-n/30) if bass else 0
    for j in range(k):
        x = X(n)+(j-(k-1)/2)*(.0052 if bass else .0032)
        ys = [-.235-.014*j]+[YA+(yb-YA)*i/36 for i in range(37)]
        tv, tq = tube([(x+max(0, y)*lean*2, y, .0002 if y > YA-.001 else .004) for y in ys], r, 10 if r > .001 else 7, len(v)); v += tv; q += tq
    o = mesh(f"S{n}", v, q, COPPER if bass else STEEL); o.shape_key_add(name="rest"); s = o.shape_key_add(name="ring"); s.slider_min = -1; s.value = 0
    for p in s.data:
        u = (p.co.y-YA)/(yb-YA)
        if 0 < u < 1: p.co.z += math.sin(math.pi*u)+.45*math.sin(3*math.pi*u); 
    STR[n] = (o, s); o.color = (*mixc(PAPER, hue(n), .35), 1)

# ---------- frame, pins, felt strips, soundboard, case
x0, x1 = -.03, X(87)+.03
box("block", (x0, -.42, -.026), (x1, -.150, -.004), GOLD, .002, 3)
box("under", (x0, -.42, -.045), (x1, -.152, -.027), DARKW)
box("rail", (x0, -.170, -.078), (x1, -.112, -.0585), DARKW, .002)
box("bed", (x0, -.45, -.19), (x1, .20, -.150), DARKW)
box("strip", (x0, -.150, -.006), (x1, -.128, .0000), MAPLE, .001)
box("bar", (x0, -.112, .0012), (x1, -.100, .0085), GOLD, .0022, 3)
pin = [tube([(0, 0, -.006), (0, 0, .017)], .0031, 14), tube([(0, 0, .017), (0, 0, .024)], .0024, 4)]
pv = pin[0][0]+pin[1][0]; pq = pin[0][1]+[tuple(i+len(pin[0][0]) for i in f) for f in pin[1][1]]
coil, cq = [], []
for i in range(3): tv, tq = tube([(.0038*math.cos(b), .0038*math.sin(b), .0035+i*.0013+b*.0002) for b in [j*math.pi/8 for j in range(17)]], .00055, 6, len(coil)); coil += tv; cq += tq
PM, CM = mesh("pin", pv, pq, PIN, bevel=.0004).data, mesh("coil", coil, cq, STEEL).data
for n in range(88):
    for j in range(1 if n < 9 else 2 if n < 27 else 3):
        for m_ in (PM, CM): o = add(D.objects.new("pin", m_)); o.location = (X(n)+(j-1)*.0032+.0018, -.250-.030*j-(.012 if n % 2 else 0), .000); o.rotation_euler = (R(-6+rnd.gauss(0, 1)), R(rnd.gauss(0, 1)), rnd.uniform(0, 1.57))
    v, q = tube([(X(n), -.106, -.004), (X(n), -.106, .0012)], .0050, 16); mesh("agraffe", v, q, BRASS, bevel=.0005)
for n in (26.5, 50.5, 68.5): box("strut", (X(n)-.0045, -.16, .010), (X(n)+.0045, 1.25, .030), GOLD, .003, 4)
bv, bq = [], []
for i in range(60):
    n = i/59*87; y = far(n)-.045; bv += [(X(n), y-.014, -.030), (X(n), y+.014, -.030), (X(n), y+.011, -.0007), (X(n), y-.011, -.0007)]
    if i: b = (i-1)*4; bq += [(b+k, b+(k+1) % 4, b+4+(k+1) % 4, b+4+k) for k in range(4)]
mesh("bridge", bv, bq, MAPLE, bevel=.001)
box("board", (x0, .13, -.045), (x1, 1.35, -.034), SPRUCE)
# ---------- dampers (real pianos stop having them near the top)
DAMP = {}
hd = freeze(box("dh", (-.0046, -.017, .0068), (.0046, .017, .0175), LACQ, .0012, 3)); fe = freeze(box("df", (-.0042, -.0165, .0004), (.0042, .0165, .0068), FELT, .0012, 3)); rf = freeze(box("dr", (-.0044, -.0168, .0058), (.0044, .0168, .0072), RED, .0003, 2))
for n in range(68):
    e = add(D.objects.new(f"D{n}", None)); e.location = (X(n), .078, .0004); DAMP[n] = e
    for m_ in (hd, fe, rf): o = add(D.objects.new("d", m_.data)); o.parent = e; o.rotation_euler = (0, 0, R(rnd.gauss(0, .7)))
for o in (hd, fe, rf): D.objects.remove(o)

# ---------- motion
def lift(n, t):
    """0 = resting, 1 = on the string"""
    v = (.50+.05*t)*(1-smooth((t-.10)/.17)) if n == E4 and t < .28 else 0
    for th, s in HITS.get(n, []):
        d = t-th; up = .13 if th < 1 else .24
        if -up < d <= 0: v = max(v, (1+d/up)**2.0)
        elif 0 < d < .9: v = max(v, (.34+.66*math.exp(-d*26))*(1-smooth((d-.30)/.34)))
    return v
def ring(n, t):
    a = 0
    for th, s in HITS.get(n, []):
        d = t-th
        if d > 0: a += (.0030 if n > 26 else .0042)*s*math.exp(-d*(2.6+n*.03))*math.cos(2*math.pi*(9.3+n % 5*.7)*d+.6)
    return a
ped = lambda t: snap((t-2.45)/.30) if t > 2.45 else 0
for n in HITS:
    for i in range(-2, 2*NF+3):
        t = i/2/FPS; o = HAM[n]; o.rotation_euler.x = R(-20*(1-lift(n, t))); o.keyframe_insert("rotation_euler", index=0, frame=1+i/2)
    for i in range(-2, 4*NF+3): STR[n][1].value = ring(n, i/4/FPS); STR[n][1].slider_min = -1; STR[n][1].keyframe_insert("value", frame=1+i/4)
for n, e in DAMP.items():
    z = e.location.z
    for i in range(-2, 2*NF+3):
        t = i/2/FPS; own = max([smooth(cl((t-th+.05)/.06))*(1-smooth((t-th-.30)/.3)) for th, _ in HITS.get(n, [])]+[0]); w = ped(t-.0012*abs(n-60)); e.location.z = z+.0085*max(own, w); e.keyframe_insert("location", index=2, frame=1+i/2)

# ---------- hammer heads: ride the hammer, then leave it
from mathutils import Matrix
FACE = Quaternion(Vector((.5, 1, 0)).normalized(), R(20)) @ LOOK; up = FACE.cross(Vector((1, 0, 0))).normalized(); side = up.cross(FACE).normalized(); view = -FACE      # the flower faces a little past the camera
J = {n: (rnd.gauss(0, .05), rnd.gauss(0, .0035), rnd.gauss(0, 5), rnd.gauss(0, 6), rnd.uniform(.92, 1.08)) for n in range(88)}
def seated(n, t):
    piv = HAM[n]; e = R(-20*(1-lift(n, t))); return Matrix.Translation(piv.location) @ Matrix.Rotation(YAW[n], 4, "Z") @ Matrix.Rotation(e, 4, "X") @ Matrix.Translation((0, .128, .052))
def flower(n, t):
    r, a_, rad, _ = SEAT[n]; T = RT[r]; d = t-T; pop = 1-math.exp(-d*9)*math.cos(d*13)*.55 if d > 0 else .45       # opens past its place, settles
    a2 = a_+(.10 if r % 2 else -.10)*max(0, t-T); out_ = side*math.cos(a2)+up*math.sin(a2); br = 1+.022*math.sin((t-T)*4.2-r*.9)
    a2 += J[n][0]; out_ = side*math.cos(a2)+up*math.sin(a2); tilt = R(78-(20+13*r)*cl(pop, 0, 1.25)+J[n][2]+7*math.sin(a_*2-(t-T)*4.2)*smooth(d/.8)); z = (out_*math.cos(tilt)+view*math.sin(tilt)).normalized(); x = (view*math.cos(tilt)-out_*math.sin(tilt)).normalized(); y = z.cross(x)
    flip = Matrix.Rotation(math.pi*(1-snap(cl((t-T+.10)/.55))), 4, "Z") @ Matrix.Rotation(R(J[n][3]), 4, "Z"); m = Matrix((x, y, z)).transposed().to_4x4() @ flip
    s = J[n][4]*(1.0+.13*r)*(.80+.20*cl(pop, 0, 1.3)); return Matrix.Translation(C+out_*(rad*(.30+.70*pop)*br+.020)+view*(.026-.024*r+J[n][1])) @ m @ Matrix.Scale(s, 4)
YAW = {n: HAM[n].rotation_euler.z for n in HAM}; LEAVE = {n: max(2.30+.40*(1-n/87)**.8+rnd.uniform(0, .05), max([th for th, _ in HITS.get(n, [(0, 0)])])+.05) for n in range(88)}
swirl = {n: Vector((rnd.gauss(0, .05), rnd.gauss(0, .05), rnd.gauss(0, .03))) for n in range(88)}; spin = {n: rnd.uniform(.6, 1.6)*rnd.choice((-1, 1)) for n in range(88)}
for n, o in HEAD.items():
    for i in range(-2, 2*NF+3):
        t = i/2/FPS; r = SEAT[n][0]; A = seated(n, min(t, LEAVE[n])); land = RT[r]
        if t <= LEAVE[n]: M = A; k = 0
        else:
            k = cl((t-LEAVE[n])/(land-LEAVE[n])); e = smooth(k)*.55+(k**1.6)*.45; B = flower(n, t); (la, qa, sa), (lb, qb, sb) = A.decompose(), B.decompose()
            q = qa.slerp(qb, e); arc = math.sin(math.pi*e); w = Quaternion(LOOK, spin[n]*2*math.pi*(1-e)*arc*.6)
            M = Matrix.LocRotScale(la.lerp(lb, e)+swirl[n]*arc+(side*math.sin(e*3+n)*.05+up*math.cos(e*3+n)*.05)*arc, w @ q, sa.lerp(sb, e))
        l, q, s_ = M.decompose()
        cp = path(t); cp = Vector((cp["x"], cp["y"], cp["z"])); away = l-cp                    # nothing may swallow the lens
        if t > LEAVE[n] and away.length < .085: l = cp+away.normalized()*(.085*.55+away.length*.45)
        if i > -2 and PQ.dot(q) < 0: q.negate()
        PQ = q; o.location, o.rotation_quaternion, o.scale = l, q, s_; f = 1+i/2; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f); o.keyframe_insert("scale", frame=f)
# a struck string goes hot, then cools back
for n in HITS:
    o = STR[n][0]; base = o.color[:3]
    for i in range(0, NF+1): t = i/FPS; g_ = max([math.exp(-(t-th)*5) if t >= th else 0 for th, _ in HITS[n]]); o.color = (*mixc(base, HOT, g_), 1); o.keyframe_insert("color", frame=1+i)
# the heart of the flower: one hot bead that pops first
v, q = tube([(0, 0, -.5), (0, 0, .5)], .5, 12); import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=.0265); me = D.meshes.new("heart"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(mat("heart", HOT, .32, vary=.06, scale=60, bump=.00006, bump_scale=500, sss=.15, tint=.05, coat=.5)); heart = add(D.objects.new("heart", me))
for i in range(-1, 2*NF+2):
    t = i/2/FPS; d = t-CHORD_T+.04; s_ = max(.0001, 1-math.exp(-d*10)*math.cos(d*15)) if d > 0 else .0001; heart.location = C+view*.004; heart.scale = (s_,)*3; heart.keyframe_insert("scale", frame=1+i/2)

# ---------- light: a bright studio. Big soft sources, one side clearly brighter, coloured shadow instead of grey
w_ = sc.world; nt = w_.node_tree or (setattr(w_, "use_nodes", True) or w_.node_tree); nt.nodes.clear(); N, L = nt.nodes, nt.links
tc, sp, mr, rp, bg, wo = (N.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeValToRGB", "ShaderNodeBackground", "ShaderNodeOutputWorld"))
L.new(tc.outputs["Generated"], sp.inputs[0]); L.new(sp.outputs["Z"], mr.inputs[0]); mr.inputs[1].default_value, mr.inputs[2].default_value = -.35, 1.; L.new(mr.outputs[0], rp.inputs[0]); L.new(rp.outputs[0], bg.inputs[0]); L.new(bg.outputs[0], wo.inputs[0]); lp = N.new("ShaderNodeLightPath"); ms = N.new("ShaderNodeMapRange"); ms.inputs[3].default_value, ms.inputs[4].default_value = .62, 1.05; L.new(lp.outputs["Is Camera Ray"], ms.inputs[0]); L.new(ms.outputs[0], bg.inputs[1])
rp.color_ramp.elements[0].color = (*mixc(VIO, LILAC, .7), 1); rp.color_ramp.elements[1].color = (*PAPER, 1); e_ = rp.color_ramp.elements.new(.32); e_.color = (*mixc(LILAC, PAPER, .5), 1)
soft("key", (.60, .62, .70), (.85, 0, 0), (.42, .10), 16, (1, .93, .92)); soft("rim", (1.6, .1, .05), (.7, 0, -.03), (.2, .3), 5, SKY); soft("warm", (.3, .5, .1), (.75, .0, -.03), (.3, .2), 2.2, (1, .55, .62))
cam_up = LOOK.cross(Vector((1, 0, 0))).normalized(); cs = cam_up.cross(LOOK).normalized()
sun_at = C-LOOK*.62+cs*.72+cam_up*.62; soft("sun", sun_at, C, (.05, .05), 44, (1, .93, .88)); soft("fill", C-LOOK*.7-cs*.8, C, (.9, .9), 3, mixc(LILAC, PAPER, .3)); soft("back", C-cs*.75+LOOK*.12-cam_up*.4, C, (.2, .6), 7, mixc(VIO, SKY, .5))
wall = mesh("wall", [C+LOOK*.20+cs*sx*2.5+cam_up*sy*2.5 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], mat("wall", mixc(PAPER, LILAC, .05), .8, vary=.02, scale=6, tint=.03), False)
for i in range(34):                                                          # out of frame: leaves the sun has to pass, so the wall is never plain
    p = C-LOOK*.30+cs*(.36+rnd.gauss(0, .20))+cam_up*(.31+rnd.gauss(0, .20)); w1 = rnd.uniform(.016, .034); w2 = w1*rnd.uniform(1.8, 3); an = rnd.uniform(0, 3.14); u1 = cs*math.cos(an)+cam_up*math.sin(an); u2 = u1.cross(LOOK)
    if (p-(C-LOOK*.36)).dot(cs)**2+(p-C).dot(cam_up)**2 < .24**2: continue
    lf = mesh("leaf", [p+u1*w1*math.sin(q)*abs(math.sin(q))**.3+u2*w2*math.cos(q) for q in [k*math.pi/8 for k in range(16)]], [tuple(range(16))], MAPLE, False); lf.visible_camera = False
# loose hammers drifting close to the lens and far behind: depth
for i in range(15):
    near = i < 6; an = 2*math.pi*i/(6 if near else 9)+.5; rr = rnd.uniform(.15, .19) if near else rnd.uniform(.24, .42); p = C-LOOK*(.20+rnd.uniform(-.03, .05))+cs*math.cos(an)*rr*1.25+cam_up*math.sin(an)*rr*.72 if near else C+LOOK*rnd.uniform(.04, .16)+cs*math.cos(an)*rr*1.5+cam_up*math.sin(an)*rr*.8
    e = add(D.objects.new("loose", None)); q0 = Quaternion(Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(0, 6)); ax = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(); e.rotation_mode = "QUATERNION"; out0 = (p-C).normalized()
    for d in SIZES[1.0]:
        if d.name.startswith("shank"): continue
        o = add(D.objects.new("l", d)); o.parent = e; o.color = (*ramp(rnd.uniform(.15, .95)), 1)
    for f in range(0, NF+1, 2):
        t = f/FPS; g_ = snap((t-2.95)/.9); e.location = p-out0*.30*(1-g_)*(-1 if near else 1)+out0*.012*(t-3); e.rotation_quaternion = Quaternion(ax, .5*t+2.5*(1-g_)) @ q0; e.scale = (g_ if t > 2.9 else 0,)*3
        for ch in ("location", "rotation_quaternion", "scale"): e.keyframe_insert(ch, frame=1+f)
import json; json.dump({"hits": {str(k): v for k, v in HITS.items()}, "rings": RT, "chord": CHORD, "leave": 2.6}, open(f"{ROOT}/qa/hits.json", "w"))
bake_camera(path, DUR, FPS, report=f"{ROOT}/qa/camera.json", shake=lambda t: (0, 0, 0, 1.2*math.exp(-(t-CHORD_T)*9)*math.sin((t-CHORD_T)*60) if t > CHORD_T else 0))
out, pct, spp, bl, g = a[0], int(a[1]), int(a[2]), float(a[3]), a[4] == "1"
setup(pct=pct, spp=spp, blur=bl, exposure=0, bounces=6, look="None", view="Khronos PBR Neutral")
if g: grey()
if os.environ.get("MASK"):                     # cut-out of the objects alone, for the burst frames
    wall.hide_render = True; sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"
if "@" in a[5]: fr = [round(float(t)*FPS) for t in a[5].split("@")[1].split(",")]
else: x, y, s = map(int, a[5].split(":")); fr = range(x, y, s)
if len(a) > 6: bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/bloom.blend")
shoot(out, fr)
