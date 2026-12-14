#!/usr/bin/env python3
"""Draw the elephant sprites for Cursor Zoo and write elephant.include.

Side view: body, four column legs, head with a big ear, tusk and a bendy trunk.
It walks (legs alternating), trumpets with its trunk up when playing, sniffs and
pushes at screen edges, and lies down to sleep. Dark grey = foreground, light grey
(ear, tusk, eye, toenails) = background. The cursor is a peanut.
Usage: gen_elephant.py [preview.png]      (needs Pillow; run from anywhere)
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from spritegen import ellipse, build, FG as GREY, BG as LIGHT


def tube(points, w0, w1):
    """A bendy tube (the trunk) through points, w0 wide at the start, w1 at the end."""
    left, right = [], []
    n = len(points)
    for i, (x, y) in enumerate(points):
        ax, ay = points[max(i - 1, 0)]
        bx, by = points[min(i + 1, n - 1)]
        dx, dy = bx - ax, by - ay
        ln = math.hypot(dx, dy) or 1
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        left.append((x - dy / ln * w, y + dx / ln * w))
        right.append((x + dy / ln * w, y - dx / ln * w))
    return left + right[::-1]


TRUNK_DOWN = [(27, 15), (29, 19), (29.5, 23), (29.5, 27), (30.5, 30)]
TRUNK_CURL = [(27, 15), (29, 19), (29.5, 23), (28.5, 26), (26.5, 26.5)]
TRUNK_UP = [(27, 13), (29.5, 10), (30.5, 6), (29.5, 2.5), (27.5, 1.5)]
TRUNK_SNIFF = [(27, 15), (29.5, 17), (31, 20), (31.2, 24), (31.5, 28)]
TRUNK_REACH = [(27, 13), (28.5, 9), (29, 5), (29, 1.5), (29.5, 0.5)]


def elephant(pose):
    """Shapes for one pose of an elephant facing right: list of (colour, polygon)."""
    p = dict(dy=0, body=(13, 18, 9.5, 7, 0), head=(23, 13.5, 5.4), trunk=TRUNK_DOWN,
             legs=((5.5, 0), (10, 0), (15.5, 0), (20, 0)), ear=(20.5, 13.5, 3.6, 5.2, -8),
             ear_open=False, eye=True, lying=False)
    p.update(pose)
    dy = p["dy"]

    def m(poly):
        return [(x, y + dy) for x, y in poly]

    shapes = [(GREY, m([(4, 16), (2, 22), (3, 22.5), (5, 18)]))]           # tail
    bx, by, brx, bry, ba = p["body"]
    if not p["lying"]:
        for i, (lx, swing) in enumerate(p["legs"]):
            top = by + 2
            foot = 31.5
            shapes.append((GREY, m([(lx - 1.7, top), (lx + 1.7, top),
                                    (lx + 1.7 + swing, foot), (lx - 1.7 + swing, foot)])))
            shapes.append((LIGHT, m([(lx - 1.2 + swing, foot - 0.9), (lx + 1.2 + swing, foot - 0.9),
                                     (lx + 1.2 + swing, foot - 0.3), (lx - 1.2 + swing, foot - 0.3)])))
    shapes.append((GREY, m(ellipse(bx, by, brx, bry, ba))))
    hx, hy, hr = p["head"]
    shapes.append((GREY, m(ellipse(hx, hy, hr, hr * 0.95))))
    shapes.append((GREY, m(tube(p["trunk"], 3.4, 1.8))))
    shapes.append((LIGHT, m([(hx + 2.8, hy + 3.2), (hx + 3.8, hy + 3.4),
                             (hx + 6.2, hy + 6.4), (hx + 5.6, hy + 6.8)])))     # tusk
    ex, ey, erx, ery, ea = p["ear"]
    if p["ear_open"]:
        erx, ery, ex = erx * 1.35, ery * 1.15, ex - 1.5
    shapes.append((GREY, m(ellipse(ex, ey, erx, ery, ea))))
    shapes.append((LIGHT, m(ellipse(ex - 0.2, ey + 0.2, erx * 0.6, ery * 0.7, ea))))
    if p["eye"]:
        shapes.append((LIGHT, m(ellipse(hx + 2.4, hy - 1.6, 0.75, 0.75))))
    return shapes


STAND = elephant({})
LOOK = elephant(dict(trunk=TRUNK_CURL))
TRUMPET1 = elephant(dict(trunk=TRUNK_UP, ear_open=True, head=(23, 12.5, 5.4)))
TRUMPET2 = elephant(dict(trunk=[(27, 13), (29.5, 9.5), (31, 5.5), (31, 2), (29.5, 0.5)],
                         ear_open=True, head=(23, 12.5, 5.4)))
SPRAY1 = elephant(dict(trunk=[(27, 13), (27, 9), (24, 6.5), (20, 6.5), (16, 8.5)], eye=False))  # trunk over back
SPRAY2 = elephant(dict(trunk=[(27, 13), (27.5, 8.5), (24.5, 5.5), (20, 5), (15, 6.5)], eye=False))
AWAKE = elephant(dict(trunk=TRUNK_UP, ear_open=True))
SNIFF1 = elephant(dict(trunk=TRUNK_SNIFF))
SNIFF2 = elephant(dict(trunk=[(27, 15), (29, 18.5), (30, 22), (30.5, 26), (30, 30.5)]))
PUSH1 = elephant(dict(head=(24, 14.5, 5.4), trunk=[(28, 16), (30.5, 18), (31.5, 21), (31.5, 25), (31.5, 29)]))
PUSH2 = elephant(dict(head=(24.5, 15, 5.4), trunk=[(28.5, 16.5), (31, 18.5), (31.5, 22), (31.5, 26), (31.5, 30)],
                      legs=((6.5, -1), (11, -1), (15.5, 0), (20, 0))))
REACH = elephant(dict(trunk=TRUNK_REACH, head=(23, 12.5, 5.4)))
LIE = dict(lying=True, body=(14, 24.5, 10.5, 6, 0), head=(24, 23, 5), eye=False,
           trunk=[(28, 25), (30, 27), (30.5, 29.5), (28.5, 31), (26, 31)], ear=(21.5, 23, 3.4, 4.6, -8))
SLEEP1 = elephant(LIE)
SLEEP2 = elephant(dict(LIE, body=(14, 24.2, 10.8, 6.3, 0)))
# Walking: front and back legs swing in turn.
WALK1 = elephant(dict(legs=((5.5, -1.5), (10, 1.5), (15.5, 1.5), (20, -1.5)), trunk=TRUNK_DOWN))
WALK2 = elephant(dict(legs=((5.5, 1.5), (10, -1.5), (15.5, -1.5), (20, 1.5)),
                      trunk=[(27, 15), (29.5, 19), (30.5, 23), (30.5, 27), (31.5, 29.5)], dy=-0.5))
# Seen from the front / back for walking down / up the screen.
FRONT = [(GREY, [(9, 22), (13, 22), (13, 31.5), (9, 31.5)]), (GREY, [(19, 22), (23, 22), (23, 31.5), (19, 31.5)]),
         (GREY, ellipse(16, 19, 9, 7)),
         (GREY, ellipse(7, 12, 5, 6.5)), (GREY, ellipse(25, 12, 5, 6.5)),                  # ears
         (LIGHT, ellipse(7, 12.3, 3.2, 4.6)), (LIGHT, ellipse(25, 12.3, 3.2, 4.6)),
         (GREY, ellipse(16, 12, 5.5, 5.5)),
         (GREY, tube([(16, 14), (16, 20), (16.5, 25), (17.5, 29)], 3.6, 2)),              # trunk
         (LIGHT, [(12.5, 16), (13.5, 16), (12.5, 20), (11.8, 19.5)]), (LIGHT, [(19.5, 16), (18.5, 16), (19.5, 20), (20.2, 19.5)]),
         (LIGHT, ellipse(13.8, 10.5, 0.7, 0.7)), (LIGHT, ellipse(18.2, 10.5, 0.7, 0.7))]
BACK = [(GREY, [(9, 22), (13, 22), (13, 31.5), (9, 31.5)]), (GREY, [(19, 22), (23, 22), (23, 31.5), (19, 31.5)]),
        (GREY, ellipse(16, 19, 9, 7.5)),
        (GREY, ellipse(7, 12, 5, 6.5)), (GREY, ellipse(25, 12, 5, 6.5)),
        (GREY, ellipse(16, 12, 5.5, 5.5)),
        (GREY, [(15.5, 22), (16.5, 22), (16.5, 28), (15.5, 28)])]                          # tail


def step(shapes, dy):
    return [(c, [(x, y + dy) for x, y in poly]) for c, poly in shapes]


POSES = {
    "mati2": (STAND, 0, False), "mati3": (LOOK, 0, False),
    "jare2": (TRUMPET1, 0, False),                                  # playing = trumpeting
    "kaki1": (SPRAY1, 0, False), "kaki2": (SPRAY2, 0, False),       # dusting its back
    "sleep1": (SLEEP1, 0, False), "sleep2": (SLEEP2, 0, False),
    "awake": (AWAKE, 0, False),
    "up1": (BACK, 0, False), "up2": (step(BACK, -1), 0, False),
    "down1": (FRONT, 0, False), "down2": (step(FRONT, -1), 0, False),
    "rtogi1": (PUSH1, 0, False), "rtogi2": (PUSH2, 0, False),      # pushes the edge
    "ltogi1": (PUSH1, 0, True), "ltogi2": (PUSH2, 0, True),
    "utogi1": (REACH, 0, False), "utogi2": (TRUMPET2, 0, False),
    "dtogi1": (SNIFF1, 0, False), "dtogi2": (SNIFF2, 0, False),
}
for name, mirror in [("right", False), ("upright", False), ("dwright", False),
                     ("left", True), ("upleft", True), ("dwleft", True)]:
    POSES[name + "1"] = (WALK1, 0, mirror)
    POSES[name + "2"] = (WALK2, 0, mirror)

# 16x16 cursor: a peanut
PEANUT = [(GREY, ellipse(5, 9, 4, 4.5, 30)), (GREY, ellipse(11, 6, 4, 4.5, 30)),
          (GREY, ellipse(8, 7.5, 2.5, 2.5)),
          (LIGHT, ellipse(4.5, 9.5, 1, 1.2)), (LIGHT, ellipse(11.5, 5.5, 1, 1.2))]

if __name__ == "__main__":
    build("elephant", POSES, "peanut_cursor", PEANUT,
          {GREY: (110, 110, 120), LIGHT: (190, 190, 200)}, __file__)
