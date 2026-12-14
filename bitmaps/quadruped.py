"""The cat and the dog: one four-legged pet drawn from simple shapes (see spritegen.py).

pet(kind) gives all 32 poses. The cat is solid (body in the foreground colour,
eyes and a thin outline in the background colour); the dog is light with a dark
outline, dark ears, nose and a spot. Sitting, washing, scratching, yawning and waking are
seen from the front, walking up the screen from the back, the rest from the side
(drawn facing right, mirrored for left).
"""
import math
from spritegen import ellipse, FG, BG


def tube(points, w0, w1):
    """A bendy tube through points (a tail or a raised leg), w0 wide at the start, w1 at the end."""
    left, right, n = [], [], len(points)
    for i, (x, y) in enumerate(points):
        ax, ay = points[max(i - 1, 0)]
        bx, by = points[min(i + 1, n - 1)]
        ln = math.hypot(bx - ax, by - ay) or 1
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        left.append((x - (by - ay) / ln * w, y + (bx - ax) / ln * w))
        right.append((x + (by - ay) / ln * w, y - (bx - ax) / ln * w))
    return left + right[::-1]


def grow(poly, d):
    """The polygon pushed out by d from its centre (outlines for the dog)."""
    cx = sum(x for x, _ in poly) / len(poly)
    cy = sum(y for _, y in poly) / len(poly)
    out = []
    for x, y in poly:
        ln = math.hypot(x - cx, y - cy) or 1
        out.append((x + (x - cx) / ln * d, y + (y - cy) / ln * d))
    return out


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def moved(shapes, dx=0, dy=0):
    return [(c, [(x + dx, y + dy) for x, y in p]) for c, p in shapes]


class Look:
    """Colours for one kind: body parts, details on them, and an outline or not."""
    def __init__(self, kind):
        self.dog = kind == "dog"
        self.body, self.detail = (BG, FG) if self.dog else (FG, BG)

    def paint(self, body, details, over=()):
        """body: polygons in the body colour, outlined together; over: body-coloured
        parts lying on top (a raised paw), each with its own rim; details: polygons
        in the other colour."""
        shapes = [(self.body, p) for p in body]    # the outline round it all: in render
        for p in over:
            shapes += [(self.detail, grow(p, 0.9)), (self.body, p)]
        shapes += [(self.detail, p) for p in details]
        return shapes


# ---------------------------------------------------------------- from the side
def side(look, legs=(0, 0, 0, 0), dy=0, tail_up=1.0, head_dy=0):
    """Standing or walking, facing right. legs: how far each foot swings forward."""
    body = [ellipse(14, 20 + dy, 8.5, 5)]
    for x, swing in zip((8, 11, 17.5, 20.5), legs):
        body.append([(x - 1.1, 21 + dy), (x + 1.1, 21 + dy), (x + 1.1 + swing, 31), (x - 1.1 + swing, 31)])
    hy = 13.5 + dy + head_dy
    body.append([(19, 17 + dy), (22, 11 + hy - 13.5), (26, 14 + hy - 13.5), (22.5, 21 + dy)])   # neck
    details = []
    if look.dog:
        body.append(ellipse(23.5, hy - 0.5, 4.5, 4.2))
        body.append([(26, hy - 1.5), (31, hy - 0.5), (31, hy + 3), (26, hy + 3.5)])          # snout
        body.append(tube([(6.5, 17 + dy), (4.5, 14.5 + dy - tail_up), (4, 12 + dy - tail_up)], 2.4, 1.6))
        details += [[(20.5, hy - 3.5), (23, hy - 4), (22.5, hy + 4), (20.2, hy + 3)],          # floppy ear
                    ellipse(25.3, hy - 1.5, 0.8, 0.9), ellipse(30.6, hy - 0.2, 1.1, 1),         # eye, nose
                    ellipse(12, 18.5 + dy, 3, 2.2)]                                            # spot
    else:
        body.append(ellipse(24, hy, 5, 4.5))
        body.append([(20.6, hy - 2.5), (21.3, hy - 8.5), (24, hy - 3.5)])                    # ears
        body.append([(24.5, hy - 3.8), (27, hy - 8.5), (27.8, hy - 2.2)])
        body.append(tube([(6, 18 + dy), (3, 16.5 + dy), (2, 13 + dy - tail_up), (3.5, 10.5 + dy - tail_up)], 2.2, 1.6))
        details.append(ellipse(26.3, hy - 0.6, 1.1, 1.2))                                     # eye
    return look.paint(body, details)


def stand_up(look, paws):
    """On its hind legs against the right edge, front paws up on it (paws: their two heights)."""
    body = [ellipse(17, 18, 5, 8.5, 15),
            [(13, 24), (15.5, 24), (15, 31), (12, 31)], [(17, 24), (19.5, 24), (19.5, 31), (16.5, 31)]]
    details, over = [], [tube([(18.5, 12), (x, y + 3), (30, y)], 2.2, 2.2) for x, y in zip((21.5, 23.5), paws)]
    if look.dog:
        body += [ellipse(23, 7.5, 4.3, 4), [(25, 6), (30.5, 6.5), (30.5, 10), (25, 10.5)]]
        body.append(tube([(13.5, 26), (10, 25), (8, 22)], 2.4, 1.6))
        details += [[(20, 4), (22.5, 3.5), (22, 11), (19.5, 10)], ellipse(24.8, 6.5, 0.8, 0.9),
                    ellipse(30.2, 7.3, 1.1, 1)]
    else:
        body += [ellipse(23.5, 8, 4.8, 4.3), [(20.3, 5.5), (21, 0.5), (23.5, 4.5)],
                 [(24, 4.2), (26.5, 0.5), (27.3, 6)]]
        body.append(tube([(13.5, 27), (9, 28), (5, 26), (3.5, 22)], 2.2, 1.6))
        details.append(ellipse(25.8, 7.4, 1.1, 1.2))
    return look.paint(body, details, over)


# ---------------------------------------------------------------- from the front
def face(look, cx, cy, eyes="open", mouth=False):
    """Head seen from the front: (body polygons, detail polygons)."""
    body, details = [ellipse(cx, cy, 6.5, 5.8)], []
    if look.dog:
        details += [[(cx - 6.5, cy - 3), (cx - 3.5, cy - 5.5), (cx - 4, cy + 4), (cx - 7.5, cy + 3)],
                    [(cx + 6.5, cy - 3), (cx + 3.5, cy - 5.5), (cx + 4, cy + 4), (cx + 7.5, cy + 3)],
                    ellipse(cx, cy + 2.2, 1.6, 1.1)]
    else:
        body += [[(cx - 6, cy - 2.5), (cx - 6, cy - 9.5), (cx - 1.8, cy - 5)],
                 [(cx + 6, cy - 2.5), (cx + 6, cy - 9.5), (cx + 1.8, cy - 5)]]
        details.append([(cx - 0.9, cy + 1.6), (cx + 0.9, cy + 1.6), (cx, cy + 2.6)])            # nose
    for side_ in (-1, 1):
        ex = cx + side_ * 2.6
        if eyes == "open":
            details.append(ellipse(ex, cy - 0.5, 1.1, 1.3))
        elif eyes == "wide":
            details.append(ellipse(ex, cy - 0.7, 1.6, 1.8))
        else:  # shut: a thin line
            details.append(rect(ex - 1.4, cy - 0.3, ex + 1.4, cy + 0.4))
    if mouth:
        details.append(ellipse(cx, cy + 3.6, 1.6, 1.5))
    return body, details


def sit(look, eyes="open", mouth=False, paw=None, leg=None, tilt=0, dy=0):
    """Sitting, from the front. paw: a front paw raised to the mouth; leg: a hind leg
    scratching behind the ear (its foot height)."""
    body = [ellipse(16, 24 + dy, 7, 6.5),
            rect(12, 22 + dy, 14.5, 31), rect(17.5, 22 + dy, 20, 31)]
    tail = tube([(22, 29), (26, 30), (29, 28), (29.5, 24)], 2.2, 1.6)
    body.append(tail)
    b, d = face(look, 16 + tilt, 12.5 + dy, eyes, mouth)
    body += b
    over = []
    if paw:
        over.append(tube([(14, 24 + dy), (12, 19 + dy), (14.5, 16 + dy)], 2.6, 2.4))
    if leg is not None:
        over.append(tube([(21, 27), (25, 22), (23.5, leg)], 2.8, 2.4))
    if look.dog:
        d.append(ellipse(19, 25 + dy, 2.2, 1.8))                                               # spot
    return look.paint(body, d, over)


def walk_front(look, step):
    """Coming down the screen, from the front."""
    body = [ellipse(16, 22, 6.5, 6),
            rect(12, 22, 14.5, 31 - step), rect(17.5, 22, 20, 31 - 1 + step)]
    b, d = face(look, 16, 12.5)
    return look.paint(body + b, d)


def back(look, step=0, paws=None):
    """Going up the screen, from the back. paws: both front paws reaching up the top edge."""
    body = [ellipse(16, 21, 6.5, 6.5), rect(12, 22, 14.5, 31 - step), rect(17.5, 22, 20, 30 + step)]
    details = []
    if look.dog:
        body.append(ellipse(16, 11, 6, 5.5))
        tail = tube([(16, 24), (16.5, 20), (16, 17.5)], 2.4, 1.6)
        details += [[(9.5, 8), (12.5, 5.5), (12, 14), (9, 13)], [(22.5, 8), (19.5, 5.5), (20, 14), (23, 13)]]
    else:
        body += [ellipse(16, 11, 6.5, 5.8), [(10, 8.5), (10, 1.5), (14.2, 6)], [(22, 8.5), (22, 1.5), (17.8, 6)]]
        tail = tube([(16, 26), (17.5, 22), (16.5, 18.5), (18, 16)], 2.2, 1.6)
    over = [tail] + [tube([(x + (2 if x < 16 else -2), 18), (x, 10), (x, y)], 2.4, 2.4)
                     for x, y in zip((10.5, 21.5), paws or ())]
    return look.paint(body, details, over)


def curled(look, breath):
    """Asleep, curled up."""
    body = [ellipse(17, 25, 10, 6 + breath), tube([(26, 28), (22, 31), (12, 31), (7, 29.5)], 2.4, 1.8)]
    b, d = face(look, 9, 24, eyes="shut")
    return look.paint(body, d, b)


def scratch_floor(look, a, b):
    """Scratching the bottom edge, from the front, paws down in turn."""
    body = [ellipse(16, 20, 7, 6), rect(11.5, 22, 14, 31 - a), rect(18, 22, 20.5, 31 - b)]
    bb, d = face(look, 16, 12, eyes="shut")
    return look.paint(body + bb, d)


def pet(kind):
    """All 32 poses: {name: (shapes, turn, mirror)}."""
    L = Look(kind)
    walk1 = side(L, legs=(-1.5, 1.5, 1.5, -1.5))
    walk2 = side(L, legs=(1.5, -1.5, -1.5, 1.5), dy=-0.5, tail_up=1.5)
    poses = {
        "mati2": sit(L), "mati3": sit(L, eyes="shut", mouth=True),                  # stand, yawn
        "jare2": sit(L, eyes="shut", paw=True),                                     # washes its face
        "kaki1": sit(L, eyes="shut", leg=14, tilt=-1), "kaki2": sit(L, eyes="shut", leg=12.5, tilt=-1.5),
        "sleep1": curled(L, 0), "sleep2": curled(L, 0.4),
        "awake": sit(L, eyes="wide", dy=-1),
        "up1": back(L, 1), "up2": back(L, 0),
        "down1": walk_front(L, 1), "down2": walk_front(L, 0),
        "utogi1": back(L, paws=(1, 3)), "utogi2": back(L, paws=(3, 1)),
        "dtogi1": scratch_floor(L, 1.5, 0), "dtogi2": scratch_floor(L, 0, 1.5),
    }
    rim = L.detail
    poses = {k: (v, 0, False, rim) for k, v in poses.items()}
    for name, mirror in (("r", False), ("l", True)):
        poses[name + "togi1"] = (stand_up(L, (4, 9)), 0, mirror, rim)
        poses[name + "togi2"] = (stand_up(L, (9, 4)), 0, mirror, rim)
    for name, mirror in (("right", False), ("upright", False), ("dwright", False),
                         ("left", True), ("upleft", True), ("dwleft", True)):
        poses[name + "1"] = (walk1, 0, mirror, rim)
        poses[name + "2"] = (walk2, 0, mirror, rim)
    return poses
