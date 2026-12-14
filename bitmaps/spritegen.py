"""Shared helpers for the generated Cursor Zoo pets (gen_kingfisher.py, gen_kangaroo.py).

A pet is drawn from simple shapes (polygons, ellipses) at 8x size and shrunk to
32x32. Two colours only, like every pet: FG pixels become 1 bits (foreground
colour), BG pixels 0 bits inside the mask (background colour).
"""
import math, os, sys
from PIL import Image, ImageDraw

S = 8                      # supersampling
N = 32                     # sprite size
EMPTY, FG, BG = 0, 1, 2

POSE_NAMES = ("mati2 jare2 kaki1 kaki2 mati3 sleep1 sleep2 awake up1 up2 down1 down2 "
              "left1 left2 right1 right2 upleft1 upleft2 upright1 upright2 dwleft1 dwleft2 "
              "dwright1 dwright2 utogi1 utogi2 dtogi1 dtogi2 ltogi1 ltogi2 rtogi1 rtogi2").split()


def ellipse(cx, cy, rx, ry, angle=0, n=48):
    a = math.radians(angle)
    return [(cx + rx * math.cos(t) * math.cos(a) - ry * math.sin(t) * math.sin(a),
             cy + rx * math.cos(t) * math.sin(a) + ry * math.sin(t) * math.cos(a))
            for t in (2 * math.pi * i / n for i in range(n))]


def render(shapes, turn=0, mirror=False, size=N, outline=None):
    """Rasterise [(colour, polygon)] into a size x size grid of EMPTY/FG/BG.
    turn rotates (degrees) and mirror flips around the centre; outline (a colour)
    rings the drawing with a 1 px line."""
    img = Image.new("L", (size * S, size * S), EMPTY)
    d = ImageDraw.Draw(img)
    a, c = math.radians(turn), size / 2
    for colour, poly in shapes:
        pts = []
        for x, y in poly:
            x, y = x - c, y - c
            x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
            if mirror:
                x = -x
            pts.append(((x + c) * S, (y + c) * S))
        d.polygon(pts, fill=colour)
    px = img.load()
    grid = []
    for gy in range(size):
        row = []
        for gx in range(size):
            counts = [0, 0, 0]
            for sy in range(S):
                for sx in range(S):
                    counts[px[gx * S + sx, gy * S + sy]] += 1
            if counts[EMPTY] > S * S // 2:
                row.append(EMPTY)
            else:
                row.append(FG if counts[FG] >= counts[BG] else BG)
        grid.append(row)
    if outline:
        grid = [[outline if c == EMPTY and any(
                    0 <= y + dy < size and 0 <= x + dx < size and grid[y + dy][x + dx] not in (EMPTY, outline)
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) else c
                 for x, c in enumerate(row)] for y, row in enumerate(grid)]
    return grid


def xbm(name, grid, pick):
    w = len(grid[0])
    data = []
    for row in grid:
        for byte in range(0, w, 8):
            data.append(sum(1 << i for i in range(8) if pick(row[byte + i])))
    body = ",\n".join("   " + ", ".join(f"0x{b:02x}" for b in data[i:i + 12])
                      for i in range(0, len(data), 12))
    return (f"#define {name}_width {w}\n#define {name}_height {len(grid)}\n"
            f"static unsigned char {name}_bits[] = {{\n{body}}};\n")


def sprites(animal, poses):
    """C source for one animal's poses: (text, {pose: grid})."""
    missing = set(POSE_NAMES) - set(poses)
    assert not missing, f"{animal}: poses missing: {sorted(missing)}"
    out, grids = [], {}
    for name in POSE_NAMES:
        shapes, turn, mirror, *outline = poses[name]
        g = grids[name] = render(shapes, turn, mirror, outline=outline[0] if outline else None)
        out.append(xbm(f"{name}_{animal}", g, lambda c: c == FG))
        out.append(xbm(f"{name}_{animal}_mask", g, lambda c: c != EMPTY))
    return "\n".join(out), grids


def cursor_text(cursor, shapes):
    """16x16 cursor, hot spot in its centre."""
    f = render(shapes, size=16)
    return "\n".join([xbm(cursor, f, lambda c: c == FG), xbm(f"{cursor}_mask", f, lambda c: c != EMPTY),
                      f"#define {cursor}_x_hot 8\n#define {cursor}_y_hot 8\n"])


def preview(grids, palette, path):
    """Preview sheet, 8 per row, scaled 6x."""
    names = list(grids)
    cols, z, pad = 8, 6, 4
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (N * z + pad), rows * (N * z + pad)), (60, 60, 60))
    for i, n in enumerate(names):
        ox, oy = (i % cols) * (N * z + pad), (i // cols) * (N * z + pad)
        for y, row in enumerate(grids[n]):
            for x, c in enumerate(row):
                if c:
                    sheet.paste(palette[c], (ox + x * z, oy + y * z, ox + x * z + z, oy + y * z + z))
        ImageDraw.Draw(sheet).text((ox + 2, oy + 2), n, fill=(255, 255, 255))
    sheet.save(path)
    print("preview:", path)


def build(animal, poses, cursor, cursor_shapes, palette, generator):
    """Write <animal>.include next to the generator; argv[1] = optional preview PNG.
    poses: {pose name: (shapes, turn, mirror[, outline colour])} covering POSE_NAMES.
    palette: preview colours {FG: rgb, BG: rgb}."""
    here = os.path.dirname(os.path.abspath(generator))
    text, grids = sprites(animal, poses)
    with open(os.path.join(here, f"{animal}.include"), "w") as fh:
        fh.write(f"/* Generated by {os.path.basename(generator)}, do not edit by hand. */\n\n"
                 + text + "\n" + cursor_text(cursor, cursor_shapes))
    print(f"wrote {len(grids)} poses + cursor")
    if len(sys.argv) > 1:
        preview(grids, palette, sys.argv[1])
