"""Contact sheet: python3 sheet.py out.png zoom name[:rows] ... (frames=0,2,4,6)"""
import sys
from PIL import Image
from contract import *
def sheet(out, zoom, items, frames):
    ims = []
    for a in items:
        n, _, rr = a.partition(":"); cell, rows = ATLAS[n]; at = Image.open(f"{SPRITES}/{n}.png")
        for r in ([int(c) for c in rr] if rr else range(len(rows))):
            st = Image.new("RGBA", (cell * len(frames), cell))
            for i, f in enumerate(frames): st.paste(at.crop((f * cell, r * cell, (f + 1) * cell, (r + 1) * cell)), (i * cell, 0))
            ims.append(st)
    w = max(i.width for i in ims); h = sum(i.height for i in ims); bg = Image.new("RGBA", (w, h), "#5b6078"); y = 0
    for i in ims: bg.alpha_composite(i, (0, y)); y += i.height
    bg.convert("RGB").resize((int(w * zoom), int(h * zoom)), Image.LANCZOS).save(out)
if __name__ == "__main__":
    a = [x for x in sys.argv[3:] if "=" not in x]; fr = next((x[7:] for x in sys.argv if x.startswith("frames=")), "0,1,2,3,4,5,6,7")
    sheet(sys.argv[1], float(sys.argv[2]), a, [int(x) for x in fr.split(",")])
