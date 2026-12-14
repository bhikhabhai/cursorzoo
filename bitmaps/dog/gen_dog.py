#!/usr/bin/env python3
"""Draw the dog sprites for Cursor Zoo and write dog.include (poses in ../quadruped.py).

A white dog with a dark outline, floppy dark ears, nose and a spot. The cursor is a bone.
Usage: gen_dog.py [preview.png]      (needs Pillow; run from anywhere)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from spritegen import ellipse, build, FG, BG
from quadruped import grow

# 16x16 cursor: a bone, white with a dark outline
BONE = [ellipse(3, 5, 2.2, 2.2), ellipse(5, 3, 2.2, 2.2), ellipse(11, 13, 2.2, 2.2), ellipse(13, 11, 2.2, 2.2),
        [(4, 6.5), (6.5, 4), (12, 9.5), (9.5, 12)]]
BONE = [(FG, grow(p, 1)) for p in BONE] + [(BG, p) for p in BONE]

if __name__ == "__main__":
    from quadruped import pet
    build("dog", pet("dog"), "bone_cursor", BONE, {FG: (20, 20, 20), BG: (240, 240, 240)}, __file__)
