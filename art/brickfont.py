"""Makes site/fonts/bricks.woff: every letter built from studded bricks, in the colour of the text.    python art/brickfont.py (needs fonttools)
One brick is 100 units and the em is 7 bricks, so a font size of 7, 14, 21 or 28 pixels gives whole-pixel bricks."""
import math, pathlib, unicodedata
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from letters import FONT

B, TEXT = 100, 0xFFFF  # 0xFFFF: the text's own colour
SHADE, LIGHT = 0, 1


def box(pen, x0, y0, x1, y1):
    pen.moveTo((x0, y0)); pen.lineTo((x0, y1)); pen.lineTo((x1, y1)); pen.lineTo((x1, y0)); pen.closePath()


def disc(pen, x, y, r):
    k = r / math.cos(math.pi / 8)
    pts = [(round(x + q * math.cos(-a * math.pi / 8)), round(y + q * math.sin(-a * math.pi / 8))) for a in range(16) for q in [k if a % 2 else r]]
    pen.moveTo(pts[0])
    for a in range(1, 16, 2): pen.qCurveTo(pts[a], pts[(a + 1) % 16])
    pen.closePath()


LAYERS = [  # bottom to top: the shadow it casts, the brick, its lit and shaded edges, the stud's shadow, the stud, the light on it
    (SHADE, lambda p, x, y: box(p, x + 14, y - 14, x + B + 14, y + B - 14)),
    (TEXT, lambda p, x, y: box(p, x, y, x + B, y + B)),
    (LIGHT, lambda p, x, y: (box(p, x, y + B - 8, x + B, y + B), box(p, x, y, x + 8, y + B - 8))),
    (SHADE, lambda p, x, y: (box(p, x + 8, y, x + B, y + 9), box(p, x + B - 9, y + 9, x + B, y + B - 8))),
    (SHADE, lambda p, x, y: disc(p, x + 56, y + 44, 30)),
    (TEXT, lambda p, x, y: disc(p, x + 48, y + 52, 29)),
    (LIGHT, lambda p, x, y: disc(p, x + 43, y + 57, 17)),
]
glyphs, widths, colours, cmap = {}, {}, {}, {}


def add(name, rows, paint=None):
    pen = TTGlyphPen(None)
    for r, dots in enumerate(rows):
        for c, dot in enumerate(dots):
            if dot == "#": (paint or LAYERS[1][1])(pen, c * B, (4 - r) * B)
    glyphs[name], widths[name] = pen.glyph(), ((len(rows[0]) + 1) * B, 0)


add(".notdef", ["###", "#.#", "#.#", "#.#", "###"])
for ch, rows in FONT.items():
    name = f"uni{ord(ch):04X}"
    add(name, rows); cmap[ord(ch)] = cmap[ord(ch.lower())] = name
    if ch == " ": continue
    colours[name] = []
    for n, (colour, paint) in enumerate(LAYERS):
        add(f"{name}.{n}", rows, paint); colours[name].append((f"{name}.{n}", colour))
for like, chars in {"'": "‘’", '"': "“”", "-": "–—‑", " ": "\u00a0"}.items():
    for c in chars: cmap[ord(c)] = cmap[ord(like)]
for cp in range(0xC0, 0x180):  # É is built as E
    base = unicodedata.normalize("NFD", chr(cp))[0].upper()
    if cp not in cmap and base in FONT: cmap[cp] = cmap[ord(base)]

fb = FontBuilder(7 * B, isTTF=True)
fb.setupGlyphOrder(list(glyphs)); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs); fb.setupHorizontalMetrics(widths)
fb.setupHorizontalHeader(ascent=6 * B, descent=-B); fb.setupOS2(sTypoAscender=6 * B, sTypoDescender=-B, usWinAscent=6 * B, usWinDescent=B, sCapHeight=5 * B, sxHeight=5 * B)
fb.setupNameTable({"familyName": "Brix Bricks", "styleName": "Regular"}); fb.setupPost(underlinePosition=-150, underlineThickness=50)
fb.setupCPAL([[(0, 0, 0, .38), (1, 1, 1, .3)]]); fb.setupCOLR(colours)
to = pathlib.Path(__file__).parent.parent / "site/fonts/bricks.woff"
fb.font.flavor = "woff"; fb.save(to); print(to.name, to.stat().st_size // 1024, "KB,", len(cmap), "characters")
