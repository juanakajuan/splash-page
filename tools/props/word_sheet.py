"""python3 word_sheet.py OUT.png   all words on street grey."""
import sys

from PIL import Image

from contract import WORDS, WORDS_DIR

sheet = Image.new("RGB", (4 * 460, 3 * 288), "#7d819c")
for i, n in enumerate(WORDS):
    im = Image.open(WORDS_DIR / f"{n}.png").convert("RGBA").resize((450, 281), Image.Resampling.LANCZOS)
    sheet.paste(im, (i % 4 * 460 + 5, i // 4 * 288 + 3), im)
sheet.save(sys.argv[1])
