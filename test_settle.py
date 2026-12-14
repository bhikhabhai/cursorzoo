#!/usr/bin/env python3
"""Many pets, pointer jumps around: after each jump every pet must come to rest
(no pet left wandering back and forth), near the pointer, none on top of another.
PETS=n pets (default 12), WAIT=s seconds per jump (default 40). Runs in its own X server:
  docker run --rm -v $PWD:/w -w /w cursorzoo-test python3 test_settle.py
(needs Xvfb, xdotool, x11-utils; uses ./cursorzoo-pet and packaging/cursorzoo)."""
import os, re, shutil, subprocess as sp, sys, time

N = int(os.environ.get("PETS", 12))
os.environ["DISPLAY"] = ":9"
sp.Popen(["Xvfb", ":9", "-screen", "0", "1280x800x24"], stderr=sp.DEVNULL); time.sleep(1)
shutil.copy("cursorzoo-pet", "/usr/bin/cursorzoo-pet"); shutil.copy("packaging/cursorzoo", "/usr/bin/cursorzoo")
sh = lambda *a: sp.run(a, capture_output=True, text=True).stdout

def pets():
    return {m[0]: (int(m[1]), int(m[2])) for m in
            re.findall(r'(0x[0-9a-f]+) "[^"]*cursorzoo-pet".*?\+(-?\d+)\+(-?\d+)\s*$', sh("xwininfo", "-root", "-tree"), re.M)}

sh("xdotool", "mousemove", "640", "400")
kinds = os.environ.get("KINDS", "cat dog bird roo elephant bird bird bird bird bird bird bird").split()
for k in (kinds[i % len(kinds)] for i in range(N)):     # the pets keep running: don't wait on their output
    sp.run(["cursorzoo", k], stdout=sp.DEVNULL)
time.sleep(2)
fails = 0
for x, y in [(640, 400), (200, 150), (1000, 650), (300, 600), (640, 400)]:
    sh("xdotool", "mousemove", str(x), str(y))
    time.sleep(1); sh("xdotool", "mousemove", str(x + 10), str(y))   # wake everyone (moves under 6 px are ignored)
    time.sleep(int(os.environ.get("WAIT", 40)))
    a = pets(); time.sleep(3); b = pets()
    moving = [w for w in a if w in b and a[w] != b[w]]
    reach = 40 * (int((N / 3.14) ** 0.5) + 3)   # rings of spots, 40 px apart; +1 for screen edges
    far = [w for w in b if abs(b[w][0] - x) > reach or abs(b[w][1] - y) > reach]
    p = list(b.values())
    overlap = sum(abs(p[i][0] - p[j][0]) < 32 and abs(p[i][1] - p[j][1]) < 32
                  for i in range(len(p)) for j in range(i))
    print(f"pointer {x},{y}: {len(b)} pets, still moving {len(moving)}, far from pointer {len(far)}, overlapping pairs {overlap}")
    fails += len(moving) + len(far) + overlap + (len(b) != N)
    sys.stdout.flush()
if os.environ.get("SHOT"): os.system(f"xwd -root -silent | convert xwd:- {os.environ['SHOT']}")
sh("cursorzoo", "stop")
print("PASS" if fails == 0 else "FAIL")
sys.exit(fails != 0)
