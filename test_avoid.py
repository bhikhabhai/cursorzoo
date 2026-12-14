#!/usr/bin/env python3
"""Check that two pets never overlap when one's path runs straight through the other.

Both pets chase a fixed xclock window (-toname), so the mouse doesn't matter.
Pet A rests on it; pet B starts at the screen centre (where a pet started without a spot appears)
aiming 80 px past A, so the straight line goes through A.
Usage: test_avoid.py [pet binary]   (~30 s)
"""
import math, re, subprocess, sys, time

BIN = sys.argv[1] if len(sys.argv) > 1 else "./cursorzoo-pet"
SIZE = 32


def pets():
    out = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True).stdout
    return {m[1]: (int(m[2]), int(m[3]))
            for m in re.finditer(r'"(pet[AB])": \(\)\s+32x32\+(-?\d+)\+(-?\d+)', out)}


def screen():
    out = subprocess.run(["xwininfo", "-root"], capture_output=True, text=True).stdout
    return int(re.search(r"Width: (\d+)", out)[1]), int(re.search(r"Height: (\d+)", out)[1])


procs = []
try:
    procs.append(subprocess.Popen(["xclock", "-title", "petTarget", "-geometry", "120x120+1300+250"]))
    time.sleep(1.5)
    procs.append(subprocess.Popen([BIN, "-neko", "-name", "petA", "-toname", "petTarget"]))
    last, still = None, 0
    for _ in range(300):  # wait until A has settled (unchanged for 2 s), max 30 s
        time.sleep(0.1)
        now = pets().get("petA")
        still = still + 1 if now == last else 0
        last = now
        if now and still >= 20:
            break
    assert still >= 20, "pet A never settled"
    ax, ay = last
    w, h = screen()
    cx, cy = (w - SIZE // 2) // 2, (h - SIZE // 2) // 2  # the default start position
    d = math.hypot(ax - cx, ay - cy)
    ox, oy = round(80 * (ax - cx) / d), round(80 * (ay - cy) / d)
    procs.append(subprocess.Popen([BIN, "-dog", "-name", "petB", "-toname", "petTarget", "-position", f"{ox:+d}{oy:+d}"]))

    closest, overlaps, samples = 1e9, 0, 0
    end = time.time() + 18
    while time.time() < end:
        p = pets()
        if len(p) == 2:
            dx, dy = abs(p["petA"][0] - p["petB"][0]), abs(p["petA"][1] - p["petB"][1])
            samples += 1
            closest = min(closest, max(dx, dy))
            overlaps += dx < SIZE and dy < SIZE
        time.sleep(0.1)
    end_pos = pets()
    b = end_pos["petB"]
    assert end_pos["petA"] == (ax, ay), f"pet A moved from {(ax, ay)} to {end_pos['petA']}"
    print(f"{BIN}: {samples} samples, closest gap {closest}px, overlapping in {overlaps}")
    print(f"  B ended at {b}, wanted near {(ax + ox, ay + oy)}")
    arrived = math.hypot(b[0] - ax - ox, b[1] - ay - oy) < 2 * SIZE
    print(f"  B {'reached' if arrived else 'did NOT reach'} its spot")
    sys.exit(1 if overlaps or not arrived else 0)
finally:
    for pr in procs:
        pr.terminate()
