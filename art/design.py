"""python art/design.py EXPLODED.png : puts the render of art/exploded.py on a blue drawing grid, square, and for phones the pulled-apart build alone (needs Pillow)"""
import sys
from PIL import Image, ImageDraw
art = Image.open(sys.argv[1]).convert("RGBA"); N = 1080

def grid(w):
    bg = Image.new("RGBA", (w, N), "#2647ad"); lines = Image.new("RGBA", bg.size); d = ImageDraw.Draw(lines)
    for i in range(0, N + 1, 54):
        c = (255, 255, 255, 52 if i % 270 == 0 else 22)
        d.line((i, 0, i, N), c, 2); d.line((0, i, w, i), c, 2)
    bg.alpha_composite(lines); return bg

a = grid(N); a.alpha_composite(art); a.convert("RGB").resize((960, 960), Image.LANCZOS).save("site/media/made-design.avif", quality=62)
one = art.crop((0, 0, 600, N)); l, _, r, _ = one.getchannel("A").getbbox()
b = grid(756); b.alpha_composite(one, ((756 - l - r) // 2, 0)); b.convert("RGB").resize((504, 720), Image.LANCZOS).save("site/media/made-design-phone.avif", quality=62)
