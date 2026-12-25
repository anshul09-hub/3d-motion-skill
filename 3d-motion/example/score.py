# One clock for camera, hammers, bloom and sound.
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from kit import camera_path, cl, smooth, snap, gather, R
from mathutils import Vector
import math
FPS, DUR, P = 24, 5.0, .0135
X = lambda n: n*P
E4, TOP = 43, 79; h = X(E4); CHORD_T = 3.46
C = Vector((h+.47, .10, .46)); LOOK = Vector((.10, .26, .96)).normalized()     # where the flower opens, and the way the camera looks at it
FAR = C-LOOK*.50
KEYS = [
 (0.00, dict(x=h-.060, y=.086, z=-.018, tx=h+.002, ty=.000, tz=-.0270, roll=-5, lens=48, blur=.040, focus=-.006)),
 (0.72, dict(x=h-.062, y=.080, z=-.020, tx=h+.004, ty=.000, tz=-.0260, roll=-4, lens=46, blur=.040, focus=-.006)),
 (1.06, dict(x=h-.050, y=.080, z=-.030, tx=h+.040, ty=.000, tz=-.0270, roll=3,  lens=32, blur=.024, focus=.000)),
 (1.60, dict(x=h+.095, y=.092, z=-.042, tx=h+.200, ty=-.004, tz=-.0240, roll=11, lens=23, blur=.014, focus=.000)),
 (2.35, dict(x=h+.330, y=.094, z=-.044, tx=h+.440, ty=-.004, tz=-.0180, roll=8,  lens=22, blur=.014, focus=.000)),
 (2.62, dict(x=h+.400, y=.082, z=-.042, tx=h+.470, ty=.040, tz=.0600,  roll=-10, lens=22, blur=.010, focus=.020)),
 (2.90, dict(x=FAR.x+LOOK.x*.02, y=FAR.y+.004, z=FAR.z-.02, tx=C.x, ty=C.y, tz=C.z, roll=-62, lens=24, blur=.007, focus=-.08)),
 (3.38, dict(x=FAR.x+LOOK.x*.02, y=FAR.y+LOOK.y*.02, z=FAR.z+LOOK.z*.02, tx=C.x, ty=C.y, tz=C.z, roll=-102, lens=26, blur=.014, focus=-.02)),
 (5.00, dict(x=FAR.x+LOOK.x*.055, y=FAR.y+LOOK.y*.055, z=FAR.z+LOOK.z*.055, tx=C.x, ty=C.y, tz=C.z, roll=-136, lens=27, blur=.026, focus=-.02)),
]
path = camera_path(KEYS); WHITE = lambda n: (21+n) % 12 in (0, 2, 4, 5, 7, 9, 11)
def when(n):
    t = .86
    while t < 2.9 and path(t)["x"]+.085 < X(n): t += .002
    return t
HITS = {E4: [(.40, .75)]}
for n in range(E4+1, TOP+1):
    if WHITE(n): HITS.setdefault(n, []).append((when(n), .45+.35*cl((when(n)-1)/2)))
# the flower: 88 hammers, 4 rings. Low notes sit in the heart, high notes on the rim.
RINGS = [(10, .031), (18, .069), (26, .104), (34, .139)]; RT = [CHORD_T+d for d in (0, .115, .23, .345)]   # each ring opens on its own note
CHORD = [[8, 20, 27], [32, 36], [39, 43, 48], [51, 55, 60]]
SEAT = {}; k = 0
for r, (c, rad) in enumerate(RINGS):
    for i in range(c): SEAT[k] = (r, 2*math.pi*(i+(.5 if r % 2 else 0))/c, rad, i/c); k += 1
