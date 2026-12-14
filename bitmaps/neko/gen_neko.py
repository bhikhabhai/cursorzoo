#!/usr/bin/env python3
"""Draw the cat sprites for Cursor Zoo and write neko.include (poses in ../quadruped.py).

A black cat: white eyes and nose. The cursor is a mouse.
Usage: gen_neko.py [preview.png]      (needs Pillow; run from anywhere)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from spritegen import ellipse, build, FG, BG
from quadruped import pet, tube

# 16x16 cursor: a mouse, side on, with a long tail
MOUSE = [(FG, ellipse(8, 10, 5, 3.5)), (FG, ellipse(12.5, 9, 2.8, 2.3)), (FG, ellipse(11, 6, 1.6, 1.6)),
         (FG, tube([(3.5, 10.5), (1.5, 9), (1, 6), (2.5, 3.5)], 1.2, 1)),
         (BG, ellipse(11, 6.2, 0.8, 0.8)), (BG, ellipse(13.4, 8.4, 0.6, 0.6))]

if __name__ == "__main__":
    build("neko", pet("cat"), "mouse_cursor", MOUSE, {FG: (20, 20, 20), BG: (240, 240, 240)}, __file__)
