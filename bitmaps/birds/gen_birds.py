#!/usr/bin/env python3
"""Draw the extra birds for Cursor Zoo (the kingfisher has its own generator) and
write birds.include: the seed cursor and every bird's 32 poses. Two colours per
bird, FG and BG. Prints the ANIMAL() lines for the animal table in cursorzoo.c.
Usage: gen_birds.py [preview-dir]      (needs Pillow; one PNG per bird)
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from spritegen import ellipse, sprites, cursor_text, preview, POSE_NAMES, FG, BG


def thick(points, w):
    """A polyline as a polygon of half-width w (for necks and legs)."""
    left, right = [], []
    for i, (x, y) in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n * w, dx / n * w
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return left + right[::-1]


# ---- a generic bird, side view, facing right ---------------------------------

BASE = dict(body=(14.5, 21.5, 5.8, 8.5, -55), head=(18.5, 11.5, 5),
            beak=6, beak_tilt=0, beak_w=1.9, hook=False, beak_col=FG,
            tail=[(10, 25), (6, 31), (9, 31), (13, 27)], tail_col=FG, tail_spots=(),
            wings=None, legs=(31.5, 1.2), belly=None, cheek=None, nape=None,
            crest=None, crest_col=FG, eye=BG, eye_r=0.8, under=(), over=())


def bird(sp, **pose):
    p = dict(BASE)
    p.update(sp.get("look", {}))
    p.update(pose)
    bx, by, brx, bry, ba = p["body"]
    hx, hy, hr = p["head"]
    shapes = list(p["under"])
    shapes.append((p["tail_col"], p["tail"]))
    for x, y, r in p["tail_spots"]:
        shapes.append((FG, ellipse(x, y, r, r * 0.8)))
    for wing in p["wings"] or []:
        shapes.append((FG, wing))
    shapes.append((FG, ellipse(bx, by, brx, bry, ba)))
    if p["belly"] is not None:
        shapes.append((p["belly"], ellipse(bx + 1.6, by + 1.2, brx * 0.62, bry * 0.78, ba)))
    if p["nape"] is not None:
        shapes.append((p["nape"], ellipse(hx - 1, hy + hr * 0.9, hr * 0.85, hr * 0.75)))
    if p["crest"]:
        shapes.append((p["crest_col"], [(hx + dx, hy + dy) for dx, dy in p["crest"]]))
    shapes.append((FG, ellipse(hx, hy, hr, hr * 0.92)))
    if p["cheek"] is not None:
        shapes.append((p["cheek"], ellipse(hx + 1.0, hy + 1.0, hr * 0.6, hr * 0.45)))
    if p["beak"]:
        t = math.radians(p["beak_tilt"])
        root = (hx + hr * 0.8 * math.cos(t), hy + 0.4 + hr * 0.5 * math.sin(t))
        tip = (root[0] + p["beak"] * math.cos(t), root[1] + p["beak"] * math.sin(t))
        nx, ny = -math.sin(t) * p["beak_w"], math.cos(t) * p["beak_w"]
        if p["hook"]:   # parrot: bulges up, tip curls down
            k = p["beak"]
            pts = [(root[0] - nx, root[1] - ny),
                   (root[0] + k * 0.6 * math.cos(t) - nx * 1.4, root[1] + k * 0.6 * math.sin(t) - ny * 1.4),
                   (tip[0] - nx * 0.2 + math.sin(t) * 0, tip[1] + 1.6),
                   (root[0] + k * 0.5 * math.cos(t), root[1] + k * 0.5 * math.sin(t) + 0.8),
                   (root[0] + nx, root[1] + ny)]
        else:
            pts = [(root[0] - nx, root[1] - ny), tip, (root[0] + nx, root[1] + ny)]
        shapes.append((p["beak_col"], pts))
    if p["eye"] is not None:
        shapes.append((p["eye"], ellipse(hx + hr * 0.35, hy - 0.2, p["eye_r"], p["eye_r"])))
    if p["legs"]:
        bottom, w = p["legs"]
        for lx in (bx - 0.5, bx + 2.0):
            shapes.append((FG, [(lx, by + bry * 0.55), (lx + w, by + bry * 0.55),
                                (lx + w, bottom), (lx, bottom)]))
    shapes.extend(p["over"])
    return shapes


def flight(sp, up):
    f = dict(body=(12.5, 17.5, 4.2, 8.0, -90), head=(20.5, 15.5, 4.2), beak_tilt=8,
             tail=[(7, 16), (1, 15), (1, 19), (7, 19)], legs=None, belly=None)
    f.update(sp.get("fly", {}))
    if up:
        f["wings"] = [[(10, 16), (16, 16), (13, 2), (8, 4)]]
    else:
        f["wings"] = [[(10, 18), (16, 18), (12, 30), (7, 28)]]
    f.update(sp.get("fly_up" if up else "fly_down", {}))
    return bird(sp, **f)


def generic_poses(sp):
    sit = sp.get("sit", {})
    s = lambda **kw: bird(sp, **{**sit, **kw})
    hx, hy, hr = {**BASE, **sp.get("look", {}), **sit}["head"]
    poses = {
        "mati2": (s(), 0, False),
        "mati3": (s(beak_tilt=-14), 0, False),
        "jare2": (s(head=(hx - 0.8, hy + 0.6, hr), beak_tilt=12), 0, False),
        "kaki1": (s(head=(hx - 1.5, hy + 2, hr), beak_tilt=115, eye=None), 0, False),
        "kaki2": (s(head=(hx - 1.2, hy + 2.5, hr), beak_tilt=130, eye=None), 0, False),
        "awake": (s(wings=[[(12, 16), (17, 15), (11, 1), (6, 5)],
                           [(14, 15), (19, 15), (25, 2), (21, 1)]], beak_tilt=-10), 0, False),
    }
    sl = sp.get("sleep", {})
    poses["sleep1"] = (s(beak_tilt=165, eye=None, **sl), 0, False)
    poses["sleep2"] = (s(beak_tilt=170, eye=None, **{**sl, "head": tuple(
        v + d for v, d in zip(sl.get("head", (hx, hy + 2, hr)), (0, -0.4, 0.2)))}), 0, False)
    f1, f2 = flight(sp, True), flight(sp, False)
    add_moves(poses, f1, f2)
    p1, p2 = s(beak_tilt=25), s(head=(hx + 1, hy + 1.5, hr), beak_tilt=40)
    add_togi(poses, p1, p2)
    return poses


def add_moves(poses, f1, f2, turns=(("right", 0, False), ("left", 0, True), ("upright", -40, False),
                                    ("upleft", -40, True), ("dwright", 40, False), ("dwleft", 40, True),
                                    ("up", -80, False), ("down", 80, False))):
    for name, turn, mirror in turns:
        poses[name + "1"] = (f1, turn, mirror)
        poses[name + "2"] = (f2, turn, mirror)


def add_togi(poses, p1, p2):
    """p1, p2: shapes, or (shapes, turn, mirror)."""
    (s1, t1, _), (s2, t2, _) = [p if isinstance(p, tuple) else (p, 0, False) for p in (p1, p2)]
    poses.update({"rtogi1": (s1, t1, False), "rtogi2": (s2, t2, False),
                  "ltogi1": (s1, -t1, True), "ltogi2": (s2, -t2, True),
                  "utogi1": poses["awake"], "utogi2": poses["mati3"],
                  "dtogi1": poses["kaki1"], "dtogi2": poses["kaki2"]})


# ---- birds that need their own drawing ---------------------------------------

def owl_poses(sp):
    def front(eyes=True, tilt=0, wing=False, blink=False):
        sh = []
        if wing:
            sh.append((FG, [(9, 16), (3, 8), (1, 14), (8, 22)]))
            sh.append((FG, [(23, 16), (29, 8), (31, 14), (24, 22)]))
        sh += [(FG, ellipse(16, 21, 8, 10)), (BG, ellipse(16, 23.5, 5.2, 7))]
        for i in range(3):                      # breast flecks
            sh.append((FG, ellipse(14 + 2 * i, 21 + (i % 2) * 3, 0.7, 0.9)))
        sh += [(FG, [(10, 7), (8.5, 0.5), (13, 4.5)]), (FG, [(22, 7), (23.5, 0.5), (19, 4.5)]),
               (FG, ellipse(16, 10, 7.5, 6.5))]
        for ex in (12.8, 19.2):
            sh.append((BG, ellipse(ex, 10, 3.1, 3.1)))
            if blink:
                sh.append((FG, [(ex - 2, 9.6), (ex + 2, 9.6), (ex + 2, 10.6), (ex - 2, 10.6)]))
            elif eyes:
                sh.append((FG, ellipse(ex, 10, 1.4, 1.4)))
        sh.append((BG, [(15, 12.5), (17, 12.5), (16, 15.5)]))
        sh += [(BG, ellipse(13.5, 31, 2, 1)), (BG, ellipse(18.5, 31, 2, 1))]
        return (sh, tilt, False)
    def sleeping(dy):
        sh = [(FG, ellipse(16, 22 + dy, 8.5, 9.5)), (BG, ellipse(16, 24 + dy, 5.5, 6.5)),
              (FG, ellipse(16, 12 + dy, 7.5, 6.2)),
              (FG, [(10, 9 + dy), (9, 4 + dy), (13, 7 + dy)]), (FG, [(22, 9 + dy), (23, 4 + dy), (19, 7 + dy)])]
        for ex in (12.8, 19.2):
            sh.append((BG, [(ex - 2.2, 12 + dy), (ex + 2.2, 12 + dy), (ex + 2.2, 13 + dy), (ex - 2.2, 13 + dy)]))
        return (sh, 0, False)
    poses = {"mati2": front(), "mati3": front(blink=True), "jare2": front(tilt=-15),
             "kaki1": front(tilt=12), "kaki2": front(tilt=20, blink=True),
             "sleep1": sleeping(0), "sleep2": sleeping(-0.6), "awake": front(wing=True)}
    f1, f2 = flight(sp, True), flight(sp, False)
    add_moves(poses, f1, f2)
    add_togi(poses, front(tilt=-8), front(tilt=8))
    return poses


def penguin_poses(sp):
    def stand(view="side", flip=0, lift=0, closed=False, arms_up=False):
        sh = [(FG, ellipse(16, 19, 7.5, 11.5))]
        if view == "side":
            sh += [(BG, ellipse(18, 21, 4.6, 9)), (BG, ellipse(19, 9.5, 2.4, 2))]
            if not closed:
                sh.append((FG, ellipse(19.3, 9.3, 0.8, 0.8)))
            sh.append((FG, [(21, 9), (25, 10.5), (21, 11.5)]))
            a = 25 + flip
            sh.append((FG, thick([(13, 15), (13 - 6 * math.sin(math.radians(a)), 15 + 9 * math.cos(math.radians(a)))], 1.6)))
        elif view == "front":
            sh += [(BG, ellipse(16, 21, 5.5, 9)), (BG, ellipse(13.8, 9.5, 2, 1.8)), (BG, ellipse(18.2, 9.5, 2, 1.8))]
            if not closed:
                sh += [(FG, ellipse(14, 9.5, 0.8, 0.8)), (FG, ellipse(18, 9.5, 0.8, 0.8))]
            sh.append((FG, [(15, 11.5), (17, 11.5), (16, 14)]))
            for side in (-1, 1):
                end = (16 + side * (12 if arms_up else 10), 7 if arms_up else 26)
                sh.append((FG, thick([(16 + side * 6, 15), end], 1.5)))
        else:                                    # back: all black
            for side in (-1, 1):
                sh.append((FG, thick([(16 + side * 6, 15), (16 + side * 9, 26)], 1.5)))
        sh += [(BG, ellipse(13, 31 - lift, 2.6, 0.9)), (BG, ellipse(19, 31 + lift - 0.2, 2.6, 0.9))]
        return sh
    lying = lambda dy: [(FG, ellipse(16, 24 + dy, 12, 5.5)), (BG, ellipse(17, 26.5 + dy, 9, 2.8)),
                        (FG, ellipse(26, 21.5 + dy, 4, 3.6)), (BG, ellipse(27.5, 21.5 + dy, 1.8, 1.4)),
                        (FG, [(29.5, 21 + dy), (31.5, 22.5 + dy), (29.5, 23 + dy)])]
    poses = {"mati2": (stand("front"), 0, False), "mati3": (stand("front", closed=True), 0, False),
             "jare2": (stand("side"), -8, False), "kaki1": (stand("side", flip=-40), 0, False),
             "kaki2": (stand("side", flip=-60), 0, False),
             "sleep1": (lying(0), 0, False), "sleep2": (lying(-0.5), 0, False),
             "awake": (stand("front", arms_up=True), 0, False)}
    w1, w2 = stand("side", flip=-20, lift=1.5), stand("side", flip=20, lift=-1.5)
    for name, mirror in (("right", False), ("left", True), ("upright", False), ("upleft", True),
                         ("dwright", False), ("dwleft", True)):
        poses[name + "1"] = (w1, -6, mirror)
        poses[name + "2"] = (w2, 6, mirror)
    poses["up1"], poses["up2"] = (stand("back", lift=1.5), -5, False), (stand("back", lift=-1.5), 5, False)
    poses["down1"], poses["down2"] = (stand("front", lift=1.5), -5, False), (stand("front", lift=-1.5), 5, False)
    add_togi(poses, stand("side", flip=-50), stand("side", flip=-70))
    return poses


def flamingo_poses(sp):
    def stand(neck=None, beak_down=True, closed=False, wings=False, one_leg=True, dy=0):
        sh = []
        if wings:
            sh += [(FG, [(8, 12), (14, 12), (6, 0), (2, 3)]), (BG, [(2, 3), (6, 0), (5, 3.5), (3, 5)]),
                   (FG, [(12, 12), (17, 12), (24, 1), (20, 0)])]
        neck = neck or [(17.5, 12), (20.5, 8.5), (19, 5), (21, 3)]
        hx, hy = neck[-1]
        sh += [(FG, ellipse(12.5, 13 + dy, 7, 4.5, -10)), (BG, ellipse(6.5, 12.5 + dy, 2.6, 1.8, -10)),
               (FG, thick(neck, 1.3)), (FG, ellipse(hx + 0.5, hy, 2.4, 2.1))]
        bx = hx + 2
        if beak_down:
            sh.append((BG, [(bx, hy - 1), (bx + 3.5, hy), (bx + 3, hy + 3.2), (bx + 2.2, hy + 2.6), (bx + 2, hy + 1), (bx, hy + 0.9)]))
        else:
            sh.append((BG, [(bx, hy - 1), (bx + 4.5, hy - 0.2), (bx, hy + 0.9)]))
        if not closed:
            sh.append((BG, ellipse(hx + 0.8, hy - 0.5, 0.6, 0.6)))
        sh.append((FG, thick([(12, 16 + dy), (12, 31.5)], 0.6)))
        if one_leg:
            sh.append((FG, thick([(13.5, 16 + dy), (16, 21.5), (12, 22.5)], 0.6)))
        else:
            sh.append((FG, thick([(15.5, 16 + dy), (16, 31.5)], 0.6)))
        return sh
    def fly(up):
        sh = [(FG, thick([(2, 16), (8, 16)], 0.55)), (FG, thick([(2, 17.3), (8, 17)], 0.55)),
              (FG, ellipse(12.5, 16, 5.5, 3)), (FG, thick([(16, 15.5), (26, 15)], 1.1)),
              (FG, ellipse(27, 15, 2.2, 1.9)), (BG, [(28.6, 14), (31.5, 15.2), (31, 18), (29.5, 16.4)])]
        if up:
            sh += [(FG, [(10, 15), (16, 15), (13, 3), (8, 5)]), (BG, [(13, 3), (8, 5), (9, 7.5), (12.5, 6)])]
        else:
            sh += [(FG, [(10, 17), (16, 17), (12, 29), (7, 27)]), (BG, [(12, 29), (7, 27), (8, 25), (11.5, 26)])]
        return sh
    poses = {"mati2": (stand(), 0, False), "mati3": (stand(closed=True), 0, False),
             "jare2": (stand(neck=[(17.5, 12), (21, 9), (21, 6), (23, 5)], beak_down=False), 0, False),
             "kaki1": (stand(neck=[(17.5, 12), (21, 8), (15, 6), (12, 9)], closed=True), 0, False),
             "kaki2": (stand(neck=[(17.5, 12), (20, 7), (14, 5), (10, 8)], closed=True), 0, False),
             "sleep1": (stand(neck=[(17.5, 12), (16, 9), (12, 9.5)], closed=True), 0, False),
             "sleep2": (stand(neck=[(17.5, 12), (16, 9.4), (12, 9.9)], closed=True, dy=0.4), 0, False),
             "awake": (stand(wings=True, one_leg=False, beak_down=False), 0, False)}
    add_moves(poses, fly(True), fly(False))
    add_togi(poses, stand(neck=[(17.5, 12), (21, 13), (23, 18), (24, 23)]),
             stand(neck=[(17.5, 12), (21, 14), (23, 20), (24, 26)]))
    return poses


# ---- the birds ---------------------------------------------------------------
# speed: px per tick, the same real-speed scale as cursorzoo.c (cat ~48 km/h = 13),
# capped at the kangaroo's 19 so pets never step through each other.

BIRDS = [
    dict(name="sparrow", fg="#7b4a22", bg="#e6d3b0", speed=11, cursor="seed",   # ~40 km/h
         look=dict(body=(14, 22.5, 6, 7.5, -35), head=(19, 15, 4.6), beak=3.5, beak_w=1.7,
                   tail=[(10, 24), (3, 27), (4, 29), (11, 27)], belly=BG, cheek=BG, legs=(31.5, 1.0)),
         fly=dict(head=(20.5, 16, 3.9), beak=3.2),
         sleep=dict(body=(15, 24, 7.5, 6.8, 0), head=(19, 17.5, 4.6))),
    dict(name="parrot", fg="#21a03c", bg="#e02828", speed=19, cursor="seed",    # ~70 km/h, capped
         look=dict(body=(14, 18.5, 5, 8.5, -70), head=(17.5, 9.5, 4.8), beak=4.5, hook=True, beak_col=BG,
                   beak_w=2.0, tail=[(11, 23), (8.5, 32), (11, 32), (14.5, 25)], legs=(29, 1.2),
                   nape=None, eye=BG),
         fly=dict(tail=[(7, 16), (0, 15.5), (0, 18.5), (7, 19)], beak=4, beak_tilt=0),
         sleep=dict(body=(14.5, 20, 6.5, 8, -80), head=(17, 12.5, 4.8))),
    dict(name="crow", fg="#1e1e24", bg="#8c8c96", speed=13, cursor="seed",      # ~50 km/h
         look=dict(body=(14, 21.5, 6.5, 9, -45), head=(19.5, 11.5, 5), beak=7, beak_w=2.1,
                   nape=BG, legs=(31.5, 1.2), tail=[(10, 25), (5, 31), (8.5, 31.5), (13, 27)]),
         fly=dict(beak=6),
         sleep=dict(body=(15, 23, 8, 7.5, 0), head=(19.5, 16, 5))),
    dict(name="pigeon", fg="#6c7490", bg="#4fb08a", speed=19, cursor="seed",    # ~80 km/h, capped
         look=dict(body=(14, 21.5, 7, 8, -25), head=(20.5, 12, 3.8), beak=3, beak_w=1.3,
                   nape=BG, legs=(31.5, 1.2), tail=[(9, 23), (3, 26), (4, 28.5), (10, 26)],
                   over=[(BG, ellipse(12, 20, 3.2, 0.8, -20))]),
         fly=dict(head=(21, 15.5, 3.6), beak=3, nape=None, over=()),
         sleep=dict(body=(15, 23, 8.5, 7.5, 0), head=(20, 16.5, 4))),
    dict(name="owl", fg="#6b4524", bg="#f0dcb0", speed=17, cursor="mouse",      # ~65 km/h
         poses=owl_poses,
         fly=dict(body=(12.5, 17.5, 5, 8, -90), head=(20.5, 15.5, 5.4), beak=2.5, hook=True,
                  beak_col=BG, eye_r=1.6, tail=[(7, 16), (3, 15.5), (3, 19), (7, 19)])),
    dict(name="peacock", fg="#1450c8", bg="#2fa84f", speed=5, cursor="seed",    # ~16 km/h
         look=dict(body=(17.5, 18, 4.8, 7, -75), head=(20, 8, 3.4), beak=3, beak_w=1.2,
                   tail=[(14, 21), (0, 27.5), (0, 31.5), (16, 25)], tail_col=BG,
                   tail_spots=[(2.5, 29.5, 1.2), (6.5, 28.3, 1.2), (10.5, 27, 1.1), (4.5, 26.6, 0.9)],
                   crest=[(-0.5, -3), (-1.5, -7), (-0.5, -7.5), (0.4, -3.2), (0.8, -7.5), (1.8, -7), (1, -3)],
                   crest_col=FG, legs=(31.5, 1.0), cheek=BG),
         fly=dict(head=(21, 15, 3.4), tail=[(7, 15), (0, 13), (0, 20), (7, 19)], tail_col=BG,
                  tail_spots=[(2, 16.5, 1.2)], crest=None, cheek=None),
         sleep=dict(head=(18, 11, 3.4))),
    dict(name="woodpecker", fg="#1c1c1c", bg="#d42020", speed=7, cursor="seed",  # ~25 km/h
         look=dict(body=(15, 20, 5, 9, -80), head=(18, 10, 4.6), beak=7, beak_w=1.4,
                   tail=[(12, 25), (10, 32), (12.5, 32), (15, 26)],
                   crest=[(-4, -1), (-3.5, -4.5), (0, -5.5), (2, -4), (0, -2)], crest_col=BG,
                   cheek=None, legs=(28, 1.1),
                   over=[(BG, ellipse(14.5, 18, 1.3, 1.3)), (BG, ellipse(13.5, 22, 1.1, 1.1))]),
         fly=dict(head=(20.5, 15.5, 4.2), beak=6, over=(),
                  crest=[(-4, -1), (-3.5, -4.5), (0, -5.5), (2, -4), (0, -2)]),
         sleep=dict(head=(17, 12, 4.6))),
    dict(name="flamingo", fg="#f07898", bg="#2a2a2a", speed=15, cursor="fish",  # ~55 km/h
         poses=flamingo_poses),
    dict(name="penguin", fg="#1e1e2a", bg="#f6f6f6", speed=4, cursor="fish",    # waddles/slides ~15 km/h
         poses=penguin_poses),
]
ORDER = ["kingfisher"] + [b["name"] for b in BIRDS]      # Meta+Alt+B cycles in this order

SEED = [(FG, ellipse(8, 8, 3.2, 5.2, 30)), (BG, ellipse(7.2, 7, 1.2, 2.6, 30))]

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = [f"/* Generated by {os.path.basename(__file__)}, do not edit by hand. */\n",
           cursor_text("seed_cursor", SEED)]
    for b in BIRDS:
        text, grids = sprites(b["name"], (b.get("poses") or generic_poses)(b))
        out.append(text)
        if len(sys.argv) > 1:
            rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
            preview(grids, {FG: rgb(b["fg"]), BG: rgb(b["bg"])}, os.path.join(sys.argv[1], b["name"] + ".png"))
    with open(os.path.join(here, "birds.include"), "w") as fh:
        fh.write("\n".join(out))
    # the animal table lines for cursorzoo.c, printed for copying
    for b in BIRDS:
        print(f'    ANIMAL({b["name"]}, {b["speed"]}, {b["cursor"]}, "{b["fg"]}", "{b["bg"]}"),')
