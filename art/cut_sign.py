"""Takes the yellow wall off the logo and leaves the logo itself untouched (needs Pillow and numpy).   python art/cut_sign.py LOGO-ON-WALL.webp OUT.webp
The logo on its wall: git show 27b4b88:site/media/logo-sign.webp"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
K = 4  # worked out four times as large, so the edge is smooth
im = Image.open(sys.argv[1]).convert("RGB"); big = im.resize((im.width * K, im.height * K), Image.LANCZOS)
wall = Image.fromarray(((np.asarray(big).max(2) >= 40) * 255).astype("uint8"))
wall = np.pad(np.asarray(wall), 1, constant_values=255); wall = Image.fromarray(wall).copy()  # a frame, so one fill reaches the whole outside
ImageDraw.floodfill(wall, (0, 0), 128); outside = Image.fromarray(((np.asarray(wall)[1:-1, 1:-1] == 128) * 255).astype("uint8")).filter(ImageFilter.MedianFilter(4 * K + 1)).filter(ImageFilter.MaxFilter(3))  # no specks from the wall's shadow
edge = np.asarray(outside.filter(ImageFilter.MaxFilter(2 * K + 1))) > 0  # one pixel of the black panel, where the wall's yellow shines in
rgb = np.asarray(big).copy(); rgb[edge] = (4, 3, 2)
art = Image.fromarray(rgb); art.putalpha(Image.eval(outside, lambda v: 255 - v)); art = art.crop(art.getchannel("A").getbbox())
art.resize((round(art.width / K), round(art.height / K)), Image.BOX).save(sys.argv[2], quality=92, method=6); print(Image.open(sys.argv[2]).size)
