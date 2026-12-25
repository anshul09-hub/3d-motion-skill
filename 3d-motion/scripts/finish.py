"""The 2D design layer that sits on top of the 3D and turns a render into motion design.
Worked out by studying good motion design frame by frame. Pictures are float BGR 0..1. Every size is a share of picture height, so it works at any size.
Restraint: dots only in corners, streaks only while something moves fast, the hit only once or twice in a piece."""
import cv2, math, numpy as np
cl = lambda x, a=0., b=1.: min(b, max(a, x))
def bgr(h): return np.array([int(h[i:i+2], 16)/255 for i in (5, 3, 1)], np.float32)
def grid(x): H, W = x.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); return H, W, xx, yy
def screen(x, y): return 1-(1-np.clip(x, 0, 1))*(1-np.clip(y, 0, 1))

def bloom(x, amt=.35, over=.72, tint=(1, 1, 1)):
    """bright parts spill softly: the dreamy, blown-out light"""
    H, W = x.shape[:2]; s = cv2.resize(x, (W//4, H//4), interpolation=cv2.INTER_AREA); l = s.max(2, keepdims=True); s = s*np.clip((l-over)/(1-over), 0, 1)
    g = sum(cv2.GaussianBlur(s, (0, 0), H/4*r)*k for r, k in ((.01, .4), (.04, .4), (.12, .35))); return screen(x, cv2.resize(g, (W, H))*amt*np.array(tint, np.float32))
def leak(x, at, size, color, amt):
    """a soft coloured glow entering from one side"""
    H, W, xx, yy = grid(x); r = np.hypot((xx/W-at[0])*W/H, yy/H-at[1])/size; return screen(x, np.exp(-r*r*2)[..., None]*color*amt)
def dots(x, corners, color, pitch=.0135, angle=22, amt=.8, reach=.55, seed=1):
    """halftone that grows in from the corners. corners = [(cx, cy, strength)] with 0..1 positions"""
    H, W, xx, yy = grid(x); p = pitch*H; a = math.radians(angle); u, v = (xx*math.cos(a)+yy*math.sin(a))/p, (-xx*math.sin(a)+yy*math.cos(a))/p; d = np.hypot(u-np.round(u), v-np.round(v))
    m = np.zeros((H, W), np.float32)
    for cx, cy, s in corners: m = np.maximum(m, s*np.clip(1-np.hypot((xx/W-cx)*W/H*.8, yy/H-cy)/reach, 0, 1))
    r = np.sqrt(m)*.48; k = np.clip((r-d)*p*.9+.5, 0, 1)*(m > .01)*amt; return x*(1-k[..., None])+color*k[..., None]
def streaks(x, power, seed=0, color=(1, 1, 1), center=(.5, .5), count=26):
    """chunky brush-like speed lines coming in from the edges. power 0..1 = how far in they reach"""
    if power <= 0: return x
    H, W = x.shape[:2]; r = np.random.default_rng(seed); m = np.zeros((H, W), np.float32); c = np.array([center[0]*W, center[1]*H]); side = r.uniform(0, 2*math.pi, 3)
    for _ in range(count):
        a = side[r.integers(3)]+r.normal(0, .28); d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]]); far = 1.15*W; near = H*(1.02-power*r.uniform(.15, .62)); w = H*r.uniform(.002, .011); k = 9
        top = [c+d*(near+(far-near)*i/k)+n*w*(i/k)**.6*r.uniform(.75, 1.25)*3 for i in range(k+1)]; low = [c+d*(near+(far-near)*i/k)-n*w*(i/k)**.6*r.uniform(.75, 1.25)*3 for i in range(k+1)][::-1]
        cv2.fillPoly(m, [np.int32(np.array(top+low)*16)], 1., cv2.LINE_AA, 4)
    return x*(1-m[..., None])+np.array(color, np.float32)*m[..., None]
def spikes(H, W, center, inner, outer, seed=0, count=70):
    """the comic burst: jagged spikes thrown out of a point. returns a mask"""
    r = np.random.default_rng(seed); m = np.zeros((H, W), np.float32); c = np.array([center[0]*W, center[1]*H])
    for i in range(count):
        a = 2*math.pi*(i+r.uniform(-.4, .4))/count; d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]]); r0, r1 = H*inner*r.uniform(.7, 1.1), H*outer*r.uniform(.45, 1.15); w = H*r.uniform(.003, .017); k = 6
        up = [c+d*(r0+(r1-r0)*j/k)+n*w*(1-j/k)*r.uniform(.5, 1.3) for j in range(k+1)]; lo = [c+d*(r0+(r1-r0)*j/k)-n*w*(1-j/k)*r.uniform(.5, 1.3) for j in range(k+1)][::-1]
        cv2.fillPoly(m, [np.int32(np.array(up+lo)*16)], 1., cv2.LINE_AA, 4)
    return m
def ramp(x, stops, gain=1.6):
    """repaint the whole picture with a colour ramp by brightness (dark to light)"""
    g = cv2.cvtColor(np.clip(x, 0, 1).astype(np.float32), cv2.COLOR_BGR2GRAY); lo, hi = np.percentile(g, 3), np.percentile(g, 92); g = np.clip(((g-lo)/(hi-lo+1e-4)-.5)*gain+.5, 0, 1)*(len(stops)-1)
    i = np.minimum(g.astype(int), len(stops)-2); f = (g-i)[..., None]; s = np.array(stops, np.float32); return s[i]*(1-f)+s[i+1]*f
def subject(x, back, soft=.12):
    """mask of the things in front of a light background. Reads how much darker the green channel is than the room, so soft
    shadows on the wall stay out of it (they are much paler than the objects)"""
    d = back[1]-cv2.GaussianBlur(x, (0, 0), x.shape[0]*.002)[..., 1]; return np.clip((d-.20)/soft, 0, 1)
def hit(x, step, pal, center=(.5, .5), seed=3, back=None, mask=None):
    """the 3-step hit. step 0: whole frame in two loud colours + dots; 1: spikes on white, subject kept; 2: spikes gone pale.
    mask = a real cut-out from a second render with the wall hidden; guessing it from colour eats pale objects"""
    H, W = x.shape[:2]
    if step == 0: y = ramp(x, [pal["cool"], pal["deep"], pal["loud"], pal["loud"], np.ones(3, np.float32)], 1.5); y = dots(y, [(center[0], center[1], .55), (1, 0, .5)], np.ones(3, np.float32), reach=1.5, amt=.55); return streaks(y, .75, seed, center=center)
    back = np.median(x.reshape(-1, 3)[::97], 0) if back is None else back; m = (subject(x, back) if mask is None else mask)[..., None]; s = spikes(H, W, center, .10, .95 if step == 1 else 1.1, seed)[..., None]
    b = np.ones_like(x)*np.array((1., .985, .99), np.float32); b = b*(1-s)+(pal["loud"] if step == 1 else pal["pale"])*s; y = np.clip((x-.5)*(1.25 if step == 1 else 1.08)+.5, 0, 1); return b*(1-m)+y*m
def flecks(x, t, seed=5, count=90, color=(1, 1, 1), amt=.8):
    """tiny floating specks, drifting"""
    H, W = x.shape[:2]; r = np.random.default_rng(seed); m = np.zeros((H, W), np.float32)
    for _ in range(count):
        px, py, vx, vy, s = r.uniform(0, 1), r.uniform(0, 1), r.normal(0, .02), r.normal(-.015, .015), H*r.uniform(.0006, .0021); cv2.circle(m, (int(((px+vx*t) % 1)*W*16), int(((py+vy*t) % 1)*H*16)), int(s*16), float(r.uniform(.3, 1)), -1, cv2.LINE_AA, 4)
    return x*(1-m[..., None]*amt)+np.array(color, np.float32)*m[..., None]*amt
def rush(x, amt, center=(.5, .5), n=12):
    """the picture smears outward from a point (or inward, amt < 0)"""
    if abs(amt) < .004: return x
    H, W = x.shape[:2]; a = np.zeros_like(x)
    for i in range(n): s = 1+amt*(i/(n-1)-.5); a += cv2.warpAffine(x, np.float32([[s, 0, center[0]*W*(1-s)], [0, s, center[1]*H*(1-s)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return a/n
def split(x, px):
    """red and blue part slightly at the edges"""
    if px < .2: return x
    H, W = x.shape[:2]; o = x.copy()
    for c, k in ((0, -1), (2, 1)): s = 1+k*px*2/W; o[..., c] = cv2.warpAffine(x[..., c], np.float32([[s, 0, W/2*(1-s)], [0, s, H/2*(1-s)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return o
def grain(x, n, amt=.014):
    H, W = x.shape[:2]; g = np.random.default_rng(n).normal(0, 1, (H//2, W//2)).astype(np.float32); return x+cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)[..., None]*amt
def sweep(x, f, colors, line, start, cover=3.2, hold=.5, gap=1.0, dome=.55, sub=18, shutter=.38, marks=3):
    """a giant rounded shape rises through the lens and hides a change. f = frame number (may be fractional), colors = first to last.
    dome = how round the nose is; marks = lines on the nose, so it reads as the hero object and not as a plain wipe. Swap the outline for your subject."""
    H, W, xx, yy = grid(x); u = (xx/W-.5)*W/H; y = yy/H; acc = np.zeros_like(x); ez = lambda p: (lambda q: q*q*(3-2*q))(cl(p))
    for s in range(sub):
        o = x.copy(); t = f+(s/sub-.5)*shutter
        for i, c in enumerate(colors):
            a = ez((t-start-i*gap)/cover); b = ez((t-start-i*gap-hold-cover*.55)/cover); top = 1.05-(1.05+dome*1.1)*a-.1*a; low = 1.05-(1.05+dome*1.1)*b; skew = .10*u*(1 if i % 2 else -1)
            e = dome*np.abs(u)**1.9+skew; m = np.clip((y-top-e)*H/2+.5, 0, 1)*np.clip((low+e-y)*H/2+.5, 0, 1) if b > 0 else np.clip((y-top-e)*H/2+.5, 0, 1); m = m[..., None]
            sh = 1+.10*np.clip(1-(y-top-e)/.10, 0, 1)[..., None]; o = o*(1-m)+np.clip(c*sh, 0, 1)*m
            if i == len(colors)-1:
                for k in range(marks): d = np.abs(u-(k-(marks-1)/2)*.17-.05*(y-top)); g = np.clip((.011-d)*H/2+.5, 0, 1)*np.clip((y-top-e-.03)*H/8, 0, 1)*np.clip((top+e+.34-y)*H/8, 0, 1); o = o*(1-(g[..., None]*m))+line*(g[..., None]*m)
        acc += o
    return acc/sub
