"""zoom.py out.png scale name:row:frame ... : enlarged cells side by side for close critique."""
import sys
from PIL import Image
from contract import *
ims = []
for a in sys.argv[3:]:
    n, r, f = a.split(":"); c = ATLAS[n][0]; r, f = int(r), int(f); at = Image.open(f"{SPRITES}/{n}.png").crop((*(q := corner(n, r, f)), q[0] + c, q[1] + c)); ims.append(at)
h = max(i.height for i in ims); W = Image.new("RGBA", (sum(i.width for i in ims), h), "#5b6078"); x = 0
for i in ims: W.alpha_composite(i, (x, h - i.height)); x += i.width
s = float(sys.argv[2]); W.convert("RGB").resize((int(W.width*s), int(W.height*s)), Image.LANCZOS).save(sys.argv[1])
