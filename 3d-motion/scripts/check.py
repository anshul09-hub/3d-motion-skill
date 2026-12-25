"""python check.py sheet <frames dir> <out.jpg> [cols] [from] [to] [step]    every frame on one sheet, numbered
python check.py speed <camera.json> <out.png> [hit times, comma separated]   how fast the picture moves, with the hits marked
python check.py feel <frames dir>                                            numbers: brightness, clipped, flat, jumps between frames"""
import sys, os, json, glob, cv2, numpy as np
def frames(d, a=0, b=10**6, s=1): return [f for f in sorted(glob.glob(d+"/*.png")+glob.glob(d+"/*.jpg")) if a <= int(os.path.splitext(os.path.basename(f))[0]) < b][::s]
def sheet(d, out, cols=6, a=0, b=10**6, s=1):
    f = frames(d, int(a), int(b), int(s)); cols = int(cols); w = min(960, 2580//cols); T = []
    for p in f:
        x = cv2.imread(p); x = cv2.resize(x, (w, round(x.shape[0]*w/x.shape[1])), interpolation=cv2.INTER_AREA); cv2.putText(x, os.path.basename(p)[:4], (6, 18), 0, .5, (0, 0, 0), 3); cv2.putText(x, os.path.basename(p)[:4], (6, 18), 0, .5, (255, 255, 255), 1); T.append(x)
    while len(T) % cols: T.append(np.zeros_like(T[0]))
    cv2.imwrite(out, np.vstack([np.hstack(T[i:i+cols]) for i in range(0, len(T), cols)]), [1, 88]); print(out, len(f), "frames")
def speed(j, out, hits=""):
    J = json.load(open(j)); t, v = np.array(J["speed"]).T; H, W = 420, 1200; im = np.full((H, W, 3), 24, np.uint8); px = lambda a: int(40+a/t.max()*(W-60)); py = lambda b: int(H-30-min(b, 40)/40*(H-60))
    for h in [float(x) for x in hits.split(",") if x]: cv2.line(im, (px(h), 20), (px(h), H-30), (60, 60, 200), 1)
    cv2.polylines(im, [np.int32([[px(a), py(b)] for a, b in zip(t, v)])], False, (120, 220, 255), 2, cv2.LINE_AA); cv2.imwrite(out, im)
    slow = float(np.mean(v < 1.0)); jerk = np.abs(np.diff(v, 2)); print(f"slowest {v.min():.1f}%  fastest {v.max():.1f}% of the picture per frame, ratio {v.max()/max(.05, np.percentile(v, 10)):.0f}x"); print(f"still {slow*100:.0f}% of the time; roughest frame {t[int(jerk.argmax())+1]:.2f}s ({jerk.max():.1f})")
    print("VERDICT:", "one constant speed: this is the default-3D feel" if v.max()/max(.05, np.percentile(v, 10)) < 4 else "has slow and fast in it")
def feel(d):
    P = None
    for p in frames(d):
        x = cv2.imread(p); g = cv2.cvtColor(cv2.resize(x, (480, 270), interpolation=cv2.INTER_AREA), 6).astype(np.float32); j = 0 if P is None else np.abs(g-P).mean(); P = g
        print(os.path.basename(p)[:4], f"mean {g.mean():5.0f} black {100*(g < 8).mean():4.0f}% white {100*(g > 250).mean():4.1f}% contrast {g.std():4.0f} change {j:4.1f}")
if __name__ == "__main__": globals()[sys.argv[1]](*sys.argv[2:])
