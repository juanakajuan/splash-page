"""Correctly named and sized stand-ins: `python3 placeholders.py` for images, `blender -b -P placeholders.py` for GLBs.
Never overwrites a file that already exists."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import contract as c

try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

if IN_BLENDER:
    from kit import Model, export
    COLS = ["#e5322d", "#2f4fd0", "#ffd12e", "#19b5e0", "#e8317a", "#f0802a", "#5fa35a", "#f4ead2"]
    for i, (name, p) in enumerate(c.PROPS.items()):
        out = c.PROPS_DIR / f"{name}.glb"
        if out.exists():
            continue
        w, h, d = (r[0] * 0.8 + r[1] * 0.2 for r in (p.x, p.y, p.z))
        m = Model(name)
        y = 0 if p.origin == "ground" else -h / 2
        body = h * 0.8 if "lid" in p.nodes or p.glow else h
        m.box(0, y, 0, w, body, d, COLS[i % 8])
        if "lid" in p.nodes:
            lid = Model("lid")
            lid.box(0, body, 0, w, h - body, d, "#f4ead2")
            m.children.append((lid, (0, body, -d / 2)))
        elif p.glow:
            m.box(0, y + body, 0, w * 0.5, h - body, d * 0.5, "#ffd12e", glow=True)
        export(m, out)
else:
    from PIL import Image, ImageDraw, ImageFont
    def card(size: tuple[int, int], text: str, out: Path) -> None:
        if out.exists():
            return
        im = Image.new("RGBA", size)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((3, 3, size[0] - 4, size[1] - 4), 24, "#ffd12e", "#14121f", 6)
        f = ImageFont.truetype(str(c.FONT), min(size[1] // 2, int(size[0] * 1.7 / max(len(text), 2))))
        d.text((size[0] / 2, size[1] / 2), text.upper(), "#14121f", f, "mm")
        im.save(out)
    for n in c.ICONS:
        card(c.ICON_SIZE, n, c.ICONS_DIR / f"{n}.png")
    for n in c.WORDS:
        card(c.WORD_SIZE, n, c.WORDS_DIR / f"{n}.png")
