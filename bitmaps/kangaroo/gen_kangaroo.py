#!/usr/bin/env python3
"""Draw the kangaroo sprites for Cursor Zoo and write kangaroo.include.

Side view built from tail, haunch, big foot, body, head, snout and ears. It moves
by hopping (crouched / stretched mid-air), boxes when playing, and punches the
screen edge. Brown = foreground, tan = background. The cursor is a boomerang.
Usage: gen_kangaroo.py [preview.png]      (needs Pillow; run from anywhere)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from spritegen import ellipse, build, FG as BROWN, BG as TAN


def roo(pose):
    """Shapes for one pose of a kangaroo facing right: list of (colour, polygon)."""
    p = dict(dy=0, body=(15, 20, 5.2, 8, -72), head=(19.5, 9.5), head_tilt=0,
             tail=[(10, 23), (1, 30.5), (2.5, 31.5), (13, 27)],
             haunch=(13.5, 25, 4.6, 3.6, -20), foot=[(11, 29), (22, 29.5), (22, 31.5), (11, 31.5)],
             arm=[(18.5, 16), (20, 15.5), (22.5, 20), (21, 20.5)], arm2=None,
             ears="up", eye=True, curled=False)
    p.update(pose)
    dy = p["dy"]

    def m(poly):                       # move a polygon down by dy
        return [(x, y + dy) for x, y in poly]

    shapes = [(BROWN, m(p["tail"]))]
    if p["arm2"]:                      # far arm, behind the body
        shapes.append((BROWN, m(p["arm2"])))
    shapes.append((BROWN, m(ellipse(*p["haunch"]))))
    shapes.append((BROWN, m(p["foot"])))
    bx, by, brx, bry, ba = p["body"]
    shapes.append((BROWN, m(ellipse(bx, by, brx, bry, ba))))
    shapes.append((TAN, m(ellipse(bx + 1.8, by + 0.8, brx * 0.55, bry * 0.75, ba))))   # belly
    hx, hy = p["head"]
    t = p["head_tilt"]
    shapes.append((BROWN, m([(bx + 1, by - 5), (hx - 2, hy + 1), (hx + 1, hy + 2), (bx + 4, by - 3)])))  # neck
    if p["ears"] == "up":
        shapes += [(BROWN, m(ellipse(hx - 1.6, hy - 4.5, 1.3, 3.4, -12 + t))),
                   (BROWN, m(ellipse(hx + 0.4, hy - 4.8, 1.3, 3.4, 8 + t))),
                   (TAN, m(ellipse(hx + 0.5, hy - 4.8, 0.5, 2.2, 8 + t)))]
    else:                              # ears laid back (sleeping)
        shapes += [(BROWN, m(ellipse(hx - 3.5, hy - 2.2, 3.4, 1.2, 20))),
                   (BROWN, m(ellipse(hx - 3, hy - 1.2, 3.4, 1.2, 10)))]
    shapes.append((BROWN, m(ellipse(hx, hy, 3.4, 2.9, t))))
    shapes.append((BROWN, m(ellipse(hx + 2.8, hy + 0.9, 2.6, 1.6, t + 10))))          # snout
    shapes.append((TAN, m(ellipse(hx + 3.0, hy + 1.6, 1.8, 0.7, t + 10))))            # muzzle
    if p["eye"]:
        shapes.append((TAN, m(ellipse(hx + 0.6, hy - 0.6, 0.7, 0.7))))
    shapes.append((BROWN, m(p["arm"])))
    return shapes


STAND = roo({})
LOOK = roo(dict(head_tilt=-15, head=(19.5, 9)))
BOX1 = roo(dict(arm=[(18.5, 15), (20, 14.5), (27, 14.5), (27, 16.5)],              # jab
                arm2=[(18, 16.5), (19.5, 16), (22, 18), (21, 19)]))
BOX2 = roo(dict(arm=[(18.5, 16), (20, 15.5), (22, 18.5), (21, 19)],
                arm2=[(18, 15), (19.5, 14.5), (27, 14.5), (27, 16.5)]))
SCRATCH1 = roo(dict(arm=[(18.5, 16), (20, 15.5), (17.5, 22.5), (16, 22)], head_tilt=20, eye=False))
SCRATCH2 = roo(dict(arm=[(18.5, 16), (20, 15.5), (18.5, 24.5), (17, 24)], head_tilt=25, eye=False))
REACH = roo(dict(arm=[(18.5, 15.5), (20, 15.5), (22, 6), (20.5, 5.5)], head_tilt=-20, head=(19.5, 9)))
TALL = roo(dict(body=(15, 19, 5.2, 8.6, -80), head=(18.5, 8), arm=[(18, 14.5), (19.5, 14), (22, 17), (21, 18)]))
SLEEP = dict(body=(15, 25, 8.5, 5.5, -5), head=(22, 25.5), head_tilt=40, ears="back", eye=False,
             haunch=(11.5, 26, 4.6, 3.6, 0), foot=[(8, 29.5), (20, 29.5), (20, 31.5), (8, 31.5)],
             tail=[(8, 27), (1, 30), (2, 31.5), (10, 30)], arm=[(19, 27), (21, 27), (22, 29), (20, 29)])
SLEEP1 = roo(SLEEP)
SLEEP2 = roo(dict(SLEEP, body=(15, 24.8, 8.8, 5.8, -5)))

# Hopping: crouched on the ground, then stretched out in the air.
CROUCH = dict(body=(14, 22, 5.2, 7.6, -40), head=(21.5, 14.5), head_tilt=15,
              haunch=(12, 26, 4.8, 3.6, -10), foot=[(9, 29), (21, 29.5), (21, 31.5), (9, 31.5)],
              tail=[(9, 24), (0.5, 26), (1, 28), (11, 27)], arm=[(18, 20), (19.5, 19.5), (21.5, 23), (20, 23.5)])
AIR = dict(dy=-4, body=(15, 20, 5, 8, -25), head=(23.5, 15), head_tilt=25,
           haunch=(10.5, 23, 4.6, 3.4, 15), foot=[(9, 25), (2, 30), (3.5, 31), (11.5, 27)],
           tail=[(9, 21), (0.5, 17), (0.5, 19.5), (9, 24)], arm=[(19, 19), (20.5, 18.5), (23, 22), (21.5, 22.5)])
H1, H2 = roo(CROUCH), roo(AIR)
# Seen from the front / back for hopping down / up the screen.
FRONT = [(BROWN, ellipse(10, 29.5, 3.5, 1.8)), (BROWN, ellipse(22, 29.5, 3.5, 1.8)),       # feet
         (BROWN, ellipse(16, 21, 7, 8.5)), (TAN, ellipse(16, 22.5, 4.2, 6.5)),             # body, belly
         (BROWN, ellipse(13, 5, 1.4, 3.6, -15)), (BROWN, ellipse(19, 5, 1.4, 3.6, 15)),     # ears
         (TAN, ellipse(13, 5, 0.6, 2.3, -15)), (TAN, ellipse(19, 5, 0.6, 2.3, 15)),
         (BROWN, ellipse(16, 10.5, 4, 3.6)), (TAN, ellipse(16, 12.3, 1.8, 1.4)),            # head, muzzle
         (TAN, ellipse(14.4, 9.6, 0.7, 0.7)), (TAN, ellipse(17.6, 9.6, 0.7, 0.7)),          # eyes
         (BROWN, [(11, 16), (12.5, 15.5), (13, 21), (11.5, 21)]),                           # arms
         (BROWN, [(21, 16), (19.5, 15.5), (19, 21), (20.5, 21)])]
BACK = [(BROWN, ellipse(10, 29.5, 3.5, 1.8)), (BROWN, ellipse(22, 29.5, 3.5, 1.8)),
        (BROWN, [(14, 24), (18, 24), (17, 31.5), (15, 31.5)]),                              # tail
        (BROWN, ellipse(16, 21, 7, 8.5)),
        (BROWN, ellipse(13, 5, 1.4, 3.6, -15)), (BROWN, ellipse(19, 5, 1.4, 3.6, 15)),
        (BROWN, ellipse(16, 10.5, 4, 3.6))]


def lift(shapes, dy):
    return [(c, [(x, y + dy) for x, y in poly]) for c, poly in shapes]


POSES = {
    "mati2": (STAND, 0, False), "mati3": (LOOK, 0, False),
    "jare2": (BOX1, 0, False),                                    # playing = boxing
    "kaki1": (SCRATCH1, 0, False), "kaki2": (SCRATCH2, 0, False),
    "sleep1": (SLEEP1, 0, False), "sleep2": (SLEEP2, 0, False),
    "awake": (TALL, 0, False),
    "up1": (BACK, 0, False), "up2": (lift(BACK, -3), 0, False),
    "down1": (FRONT, 0, False), "down2": (lift(FRONT, -3), 0, False),
    "rtogi1": (BOX1, 0, False), "rtogi2": (BOX2, 0, False),      # punches the edge
    "ltogi1": (BOX1, 0, True), "ltogi2": (BOX2, 0, True),
    "utogi1": (REACH, 0, False), "utogi2": (TALL, 0, False),
    "dtogi1": (SCRATCH1, 0, False), "dtogi2": (SCRATCH2, 0, False),
}
for name, mirror in [("right", False), ("upright", False), ("dwright", False),
                     ("left", True), ("upleft", True), ("dwleft", True)]:
    POSES[name + "1"] = (H1, 0, mirror)
    POSES[name + "2"] = (H2, 0, mirror)

# 16x16 cursor: a boomerang
BOOMERANG = [(BROWN, [(1, 3), (4, 1), (9, 6), (15, 4), (15, 7), (8, 10), (5, 9)]),
             (TAN, [(3, 3), (4, 2.5), (8.5, 7), (8, 8)])]

if __name__ == "__main__":
    build("kangaroo", POSES, "boomerang_cursor", BOOMERANG,
          {BROWN: (139, 90, 43), TAN: (233, 200, 150)}, __file__)
