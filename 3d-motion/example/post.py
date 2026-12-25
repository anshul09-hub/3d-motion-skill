# python example/post.py <raw frames> <out frames> [workers]     the 2D layer for this clip
import sys, os, glob; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from finish import *
from multiprocessing import Pool
cv2.setNumThreads(2); FPS = 24
PAL = dict(loud=bgr("#F22BDD"), deep=bgr("#6A1FE8"), cool=bgr("#35C4FF"), pale=bgr("#E6DDF0")); WHITE = np.ones(3, np.float32); VIO = bgr("#7A3BF0"); PINK = bgr("#FF8FC4"); WARM = bgr("#FFD2B8")
CH = 83; sm = lambda a, b, t: (lambda q: q*q*(3-2*q))(cl((t-a)/(b-a)))
def one(j):
    p, dst = j; n = int(os.path.basename(p)[:4]); t = n/FPS; x = cv2.imread(p); x = (x if x.shape[0] >= 1080 or x.shape[0] < 700 else cv2.resize(x, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)).astype(np.float32)/255; H = x.shape[0]; raw = x
    c = (.5, .5); mp = f"qa/mask/{n:04d}.png"; mk = None
    if os.path.exists(mp): mk = cv2.resize(cv2.imread(mp, -1)[..., 3], (x.shape[1], H), interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
    x = np.clip((x-.5)*1.10+.49, 0, 1)
    if t < 2.7: x = leak(x, (1.02, -.05), .75, WARM, .34); x = leak(x, (-.05, 1.05), .6, PINK, .16)
    else: k_ = .10+.20*sm(3.4, 3.8, t); x = leak(x, (.92, .02), .8, WARM, k_); x = np.clip((x-.5)*(1.22-.18*sm(3.4, 3.8, t))+.46, 0, 1)
    x = bloom(x, .42 if t < 2.7 else .34, .70, (1, .96, 1))
    if t < 2.62: x = dots(x, [(0, 1, .6), (1, 1, .4)], VIO, amt=.40, reach=.40); x = dots(x, [(0, 0, .7)], WHITE, amt=.5, reach=.46)
    elif n > CH+2: k = sm(3.55, 3.9, t); x = dots(x, [(0, 1, .8*k), (1, 1, .5*k)], VIO, amt=.40, reach=.46); x = dots(x, [(1, 0, .6*k)], PINK, amt=.40, reach=.42)
    # the strike: a small kick
    if n in (10, 11): x = rush(x, .05 if n == 10 else .02, (.42, .1))
    # out through the strings: the picture is pulled forward
    pw = sm(2.46, 2.68, t)*(1-sm(2.84, 3.02, t))
    if pw > .02: x = rush(x, .16*pw); x = streaks(x, .95*pw, 40+n//2, count=34)
    if 59 <= n <= 71:                                # the swap: a giant hammer nose hides the jump out of the piano
        x = sweep(x, n, [bgr("#A6CFFF"), bgr("#E59BEA"), bgr("#6A2BE0")], bgr("#FF8FE6"), 59.6); 
        if 63 <= n <= 68: x = dots(x, [(0, 1, .8), (1, 0, .6)], bgr("#FF8FE6"), amt=.35, reach=.6)
    pre = sm(3.22, 3.42, t) if n < CH else 0
    if pre: x = streaks(x, .55*pre, 90+n//2, count=16)
    if n == CH: x = hit(raw, 0, PAL, c, 4)
    elif n == CH+1: x = hit(raw, 1, PAL, c, 9, mask=mk)
    elif n in (CH+2, CH+3): y = hit(raw, 2, PAL, c, 9, mask=mk); k = .12 if n == CH+2 else .62; x = y*(1-k)+x*k
    x = flecks(x, t, amt=.75); near = abs(n-CH-1); x = split(x, (.8+3.5*pw+(2.5 if near < 3 else 0))*H/1080); x = grain(x, n)
    cv2.imwrite(f"{dst}/{n:04d}.png", (np.clip(x, 0, 1)*255+.5).astype(np.uint8))
if __name__ == "__main__":
    src, dst = sys.argv[1:3]; os.makedirs(dst, exist_ok=True); f = sorted(glob.glob(src+"/*.png"))
    with Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 5) as p: p.map(one, [(q.replace("\\", "/"), dst) for q in f])
    print("post", len(f))
