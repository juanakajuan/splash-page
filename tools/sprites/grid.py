"""grid.py out.png cols cellpx image ...: transparent images on street grey."""
import sys
from PIL import Image
c, px = int(sys.argv[2]), int(sys.argv[3]); f = sys.argv[4:]; W = Image.new("RGBA", (c * px, -(-len(f) // c) * px), "#5b6078")
for i, p in enumerate(f): im = Image.open(p).convert("RGBA"); im.thumbnail((px, px), Image.LANCZOS); W.alpha_composite(im, (i % c * px, i // c * px))
W.convert("RGB").save(sys.argv[1])
