#!/usr/bin/env python3
"""Check that a clicked pet runs away and comes back, and that a dragged pet stays where dropped.

The pet chases a fixed xclock window (-toname), so the mouse doesn't matter;
the click is sent straight to the pet's window by ./sendclick.
Usage: test_click.py [pet binary]   (~30 s)
"""
import math, re, subprocess, sys, time

BIN = sys.argv[1] if len(sys.argv) > 1 else "./cursorzoo-pet"
subprocess.run(["cc", "sendclick.c", "-lX11", "-o", "sendclick"], check=True)


def pet():
    out = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True).stdout
    m = re.search(r'(0x[0-9a-f]+) "petC": \(\)\s+32x32\+(-?\d+)\+(-?\d+)', out)
    return (m[1], int(m[2]), int(m[3])) if m else None


def settle(timeout=30):
    last, still = None, 0
    for _ in range(timeout * 10):
        time.sleep(0.1)
        now = pet()
        still = still + 1 if now == last else 0
        last = now
        if now and still >= 20:
            return now
    sys.exit("pet never settled")


procs = []
try:
    procs.append(subprocess.Popen(["xclock", "-title", "petTarget", "-geometry", "120x120+1300+250"]))
    time.sleep(1.5)
    procs.append(subprocess.Popen([BIN, "-neko", "-name", "petC", "-toname", "petTarget"]))
    win, x0, y0 = settle()
    subprocess.run(["./sendclick", win], check=True)
    far = 0
    for _ in range(40):  # watch 4 s
        time.sleep(0.1)
        _, x, y = pet()
        far = max(far, math.hypot(x - x0, y - y0))
    _, xb, yb = settle()
    back = math.hypot(xb - x0, yb - y0)
    print(f"{BIN}: ran {far:.0f}px away after the click, settled {back:.0f}px from its spot")
    ok = far > 100 and back < 32

    # Drag it 300px left, 200px down: it should stay there (parked)...
    subprocess.run(["./sendclick", win, "-300", "200"], check=True)
    time.sleep(6)
    _, xd, yd = pet()
    off = math.hypot(xd - (xb - 300), yd - (yb + 200))
    print(f"  dragged: ended {off:.0f}px from the drop point after 6 s")
    ok = ok and off < 8
    # ...until clicked: then it runs off and goes back to following.
    subprocess.run(["./sendclick", win], check=True)
    _, xr, yr = settle()
    home = math.hypot(xr - x0, yr - y0)
    print(f"  clicked after the drop: back {home:.0f}px from its spot")
    sys.exit(0 if ok and home < 32 else 1)
finally:
    for p in procs:
        p.terminate()
