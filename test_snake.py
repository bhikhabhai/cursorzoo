#!/usr/bin/env python3
"""Only one snake: asking for a second one does nothing; other pets still come.
Snake game: each click lays an egg, the snake eats them all (it gets longer and fatter: see the README).
  docker run --rm -v $PWD:/w -w /w cursorzoo-test python3 test_snake.py"""
import os, re, shutil, subprocess as sp, time

os.environ["DISPLAY"] = ":9"
sp.Popen(["Xvfb", ":9", "-screen", "0", "1280x800x24"], stderr=sp.DEVNULL); time.sleep(1)
shutil.copy("cursorzoo-pet", "/usr/bin/cursorzoo-pet"); shutil.copy("packaging/cursorzoo", "/usr/bin/cursorzoo")
sh = lambda *a: sp.run(a, capture_output=True, text=True).stdout
count = lambda k: sh("pgrep", "-a", "-x", "cursorzoo-pet").count(f" -{k} ")
tree = lambda: sh("xwininfo", "-root", "-tree")

for k in "snake snake cat snake".split():
    sp.run(["cursorzoo", k], stdout=sp.DEVNULL)
time.sleep(1)
print("snakes", count("snake"), "cats", count("neko"))
ok = count("snake") == 1 and count("neko") == 1
sp.run(["cursorzoo", "stop"]); sp.run(["cursorzoo", "snake"]); time.sleep(1)
ok = ok and count("snake") == 1                    # after stop a new one may come

for x, y in [(300, 200), (900, 300), (700, 650)]:
    sh("xdotool", "mousemove", str(x), str(y), "click", "1")
time.sleep(0.5)
eggs = lambda: len(re.findall(r"\(has no name\): \(\)\s+16x16", tree()))
print("eggs laid", eggs())
ok = ok and eggs() == 3
for _ in range(90):                                # up to 90 s to eat them
    if eggs() == 0: break
    time.sleep(1)
body = [m for m in re.findall(r"\(has no name\): \(\)\s+(\d+)x(\d+)", tree()) if m != ("16", "16")]
print("eggs left", eggs(), "body windows", body)
ok = ok and eggs() == 0 and len(body) == 1

# An egg under another pet: the snake slides over it instead of going round forever.
# A fast cat sits on the pointer, a slow snake 400 px away; the clicked cat runs
# off and is back on the egg long before the snake gets there.
sp.run(["cursorzoo", "stop"]); sh("xdotool", "mousemove", "400", "400")
pets = [sp.Popen(["cursorzoo-pet", "-snake", "-speed", "2", "-position", "+400+0"]),
        sp.Popen(["cursorzoo-pet", "-neko", "-speed", "20", "-position", "+0+16"])]
time.sleep(12)
sh("xdotool", "click", "1")
time.sleep(0.5); laid = eggs()
for _ in range(40):
    if eggs() == 0: break
    time.sleep(1)
print("egg under the cat: laid", laid, "left", eggs())
ok = ok and laid == 1 and eggs() == 0

# Dropped (parked) snake: a new egg wakes it up.
sp.run(["cursorzoo", "stop"]); sh("xdotool", "mousemove", "200", "200"); sp.run(["cursorzoo", "snake"]); time.sleep(2)
head = re.search(r"cursorzoo-pet\": \(\)\s+32x32\+(\d+)\+(\d+)", tree())
hx, hy = int(head[1]) + 16, int(head[2]) + 16
sh("xdotool", "mousemove", str(hx), str(hy), "mousedown", "1", "mousemove", str(hx + 60), str(hy + 60),
   "mousemove", str(hx + 120), str(hy + 120), "mouseup", "1")
time.sleep(1); sh("xdotool", "mousemove", "900", "600", "click", "1")
for _ in range(30):
    if eggs() == 0: break
    time.sleep(1)
print("after drag and drop: eggs left", eggs())
ok = ok and eggs() == 0

# Eggs on the screen edge (a click in a top panel): still in the snake's reach.
for x, y in [(700, 1), (0, 500), (1279, 799)]:
    sh("xdotool", "mousemove", str(x), str(y), "click", "1"); time.sleep(0.3)
for _ in range(60):
    if eggs() == 0: break
    time.sleep(1)
print("edge eggs left", eggs())
ok = ok and eggs() == 0
sp.run(["cursorzoo", "stop"])
print("PASS" if ok else "FAIL")
