"""crowd.py out.png: 300 enemies plus heroes at 1x on a 1600x900 street, the real readability test."""
import sys, random
from PIL import Image
from contract import *
random.seed(4); W = Image.new("RGBA", (1600, 900), "#5b6078"); L = []
for i in range(300):
    n = random.choice(["goon"] * 4 + ["ninja"] * 3 + ["robot", "robot", "jetgoon", "slime", "slime", "slime", "fuse", "fuse", "blank", "blank", "brute"]); a = random.random() * 6.28; r = 170 + 780 * random.random() ** .7
    import math; L.append((450 + r * .62 * math.sin(a), 800 + r * math.cos(a) * 1.0, n, random.randrange(2)))
L += [(450, 800, "halftone", 6), (500, 640, "ampere", 14), (560, 900, "moth", 38), (420, 990, "granite", 0), (540, 720, "sidekick", 0), (380, 620, "civilian", 0)]
for y, x, n, r in sorted(L):
    c = ATLAS[n][0]; f = random.randrange(8); im = Image.open(f"{SPRITES}/{n}.png").crop((*(q := corner(n, r, f)), q[0] + c, q[1] + c)); im = im.transpose(Image.FLIP_LEFT_RIGHT) if x > 800 and n not in STICKER else im; W.alpha_composite(im, (max(0, min(1600 - c, int(x - c / 2))), max(0, min(900 - c, int(y - c + 16)))))
W.convert("RGB").save(sys.argv[1])
