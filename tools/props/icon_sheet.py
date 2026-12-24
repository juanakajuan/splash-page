"""python3 icon_sheet.py OUT.png [names...]   128 px and 44 px on both UI backgrounds."""
import sys

from PIL import Image, ImageDraw

from contract import ICONS, ICONS_DIR

names = sys.argv[2:] or ICONS
cols = 11
rows = -(-len(names) // cols)
big, small = 132, 52
sheet = Image.new("RGB", (cols * big, rows * big * 2 + rows * small * 2))
d = ImageDraw.Draw(sheet)
y = 0
for size, cell in ((128, big), (44, small)):
    for bg in ("#14121f", "#f4ead2"):
        d.rectangle((0, y, sheet.width, y + rows * cell), bg)
        for i, n in enumerate(names):
            im = Image.open(ICONS_DIR / f"{n}.png").convert("RGBA")
            if size != 128:
                im = im.resize((size, size), Image.Resampling.LANCZOS)
            x = (i % cols) * cell + 2
            sheet.paste(im, (x, y + (i // cols) * cell + 2), im)
        y += rows * cell
sheet.save(sys.argv[1])
