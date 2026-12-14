#!/usr/bin/env python3
"""Draw the kingfisher sprites for Cursor Zoo and write kingfisher.include.

Body, head, beak, wings and tail; the diagonal/up/down flights are the side
flight turned. Blue = foreground, orange = background.
Usage: gen_kingfisher.py [preview.png]      (needs Pillow; run from anywhere)
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from spritegen import ellipse, build, FG as BLUE, BG as ORANGE


def bird(pose):
    """Shapes for one pose of a bird facing right: list of (colour, polygon)."""
    p = dict(body=(14.5, 21.5, 5.8, 8.5, -55), head=(18.5, 11.5, 5), beak=9, beak_tilt=0,
             tail=[(10, 25), (6, 31), (9, 31), (13, 27)], wings=None, legs=True,
             eye=True, cheek=True)
    p.update(pose)
    shapes = []
    bx, by, brx, bry, ba = p["body"]
    hx, hy, hr = p["head"]
    shapes.append((BLUE, p["tail"]))
    for wing in p["wings"] or []:
        shapes.append((BLUE, wing))
    shapes.append((BLUE, ellipse(bx, by, brx, bry, ba)))
    # orange belly: the front/lower part of the body
    shapes.append((ORANGE, ellipse(bx + 1.6, by + 1.2, brx * 0.62, bry * 0.78, ba)))
    shapes.append((BLUE, ellipse(hx, hy, hr, hr * 0.92)))
    if p["cheek"]:
        shapes.append((ORANGE, ellipse(hx + 1.0, hy + 1.0, hr * 0.66, hr * 0.5)))
    t = math.radians(p["beak_tilt"])
    root = (hx + hr * 0.75, hy + 0.6)
    tip = (root[0] + p["beak"] * math.cos(t), root[1] + p["beak"] * math.sin(t))
    nx, ny = -math.sin(t) * 1.9, math.cos(t) * 1.9
    shapes.append((BLUE, [(root[0] - nx, root[1] - ny), tip, (root[0] + nx, root[1] + ny)]))
    if p["eye"]:
        shapes.append((BLUE, ellipse(hx + 1.7, hy + 0.6, 0.75, 0.75)))   # eye, in the cheek
    if p["legs"]:
        for lx in (bx - 0.5, bx + 2.0):
            shapes.append((ORANGE, [(lx, by + 5), (lx + 1.2, by + 5),
                                    (lx + 1.2, 31.5), (lx, 31.5)]))
    return shapes


def flight(wing_up):
    """Side view flying right; wings up or down."""
    if wing_up:
        wings = [[(12, 16), (18, 16), (13, 2), (9, 5)]]
    else:
        wings = [[(12, 18), (18, 18), (12, 30), (8, 27)]]
    return dict(body=(12.5, 17.5, 4.2, 8.0, -90), head=(20.5, 15.5, 4.2), beak=8, beak_tilt=8,
                tail=[(7, 16), (1, 15), (1, 19), (7, 19)], wings=wings, legs=False)


PERCH = {}
POSES = {
    "mati2":  (bird(PERCH), 0, False),
    "mati3":  (bird(dict(beak_tilt=-12)), 0, False),                    # looks up a bit
    "jare2":  (bird(dict(head=(17.5, 12, 5), beak_tilt=10)), 0, False),
    "kaki1":  (bird(dict(head=(17, 13.5, 5), beak_tilt=110, eye=False)), 0, False),   # preening
    "kaki2":  (bird(dict(head=(17.5, 14, 5), beak_tilt=125, eye=False)), 0, False),
    "sleep1": (bird(dict(body=(15, 23, 8, 7, 0), head=(19, 16, 4.6), beak=4, beak_tilt=170,
                         eye=False, cheek=False, tail=[(8, 25), (3, 29), (6, 30), (10, 27)])), 0, False),
    "sleep2": (bird(dict(body=(15, 22.6, 8.4, 7.4, 0), head=(19, 15.6, 4.8), beak=4, beak_tilt=170,
                         eye=False, cheek=False, tail=[(8, 25), (3, 29), (6, 30), (10, 27)])), 0, False),
    "awake":  (bird(dict(wings=[[(12, 16), (17, 15), (11, 1), (6, 5)],
                                [(14, 15), (19, 15), (25, 2), (21, 1)]], beak_tilt=-8)), 0, False),
}
F1, F2 = bird(flight(True)), bird(flight(False))
for name, turn, mirror in [("right", 0, False), ("left", 0, True),
                           ("upright", -40, False), ("upleft", -40, True),
                           ("dwright", 40, False), ("dwleft", 40, True),
                           ("up", -80, False), ("down", 80, False)]:
    POSES[name + "1"] = (F1, turn, mirror)
    POSES[name + "2"] = (F2, turn, mirror)
PECK1 = bird(dict(beak_tilt=20))
PECK2 = bird(dict(head=(19.5, 13, 5), beak_tilt=35))
POSES.update({
    "rtogi1": (PECK1, 0, False), "rtogi2": (PECK2, 0, False),
    "ltogi1": (PECK1, 0, True),  "ltogi2": (PECK2, 0, True),
    "utogi1": POSES["awake"],    "utogi2": POSES["mati3"],
    "dtogi1": POSES["kaki1"],    "dtogi2": POSES["kaki2"],
})


# 16x16 cursor: a little fish (what else would a kingfisher chase)
FISH = [(BLUE, [(3, 8), (0, 4), (0, 12)]),
        (BLUE, ellipse(8.5, 8, 6, 3.6)),
        (ORANGE, ellipse(9.5, 9.2, 4, 1.6)),
        (ORANGE, ellipse(12, 7, 0.8, 0.8))]

if __name__ == "__main__":
    build("kingfisher", POSES, "fish_cursor", FISH,
          {BLUE: (30, 110, 210), ORANGE: (240, 140, 40)}, __file__)
