"""Shrinks what bricks.py rendered into site/media.    python art/pack.py OUTDIR"""
import pathlib, sys
from PIL import Image

for f in sorted(pathlib.Path(sys.argv[1]).glob("*-*.png")):
    im = Image.open(f)
    if f.stem.startswith("plate-"): im = im.convert("RGB").resize((288, 288), Image.LANCZOS)  # 36 pixels a stud: 12 on the sharpest phones
    if f.stem.startswith("block-"):  # 6x6 studs to 4x4: without the cells where the tile's shadow starts, the edges repeat cleanly
        full, im = im.convert("RGB"), Image.new("RGB", (256, 256))
        for x, a in enumerate((0, 2, 3, 5)):
            for y, b in enumerate((0, 2, 3, 5)): im.paste(full.crop((a * 64, b * 64, a * 64 + 64, b * 64 + 64)), (x * 64, y * 64))
    to = pathlib.Path(__file__).parent.parent / "site/media" / f"{f.stem}.avif"
    im.save(to, quality=62)
    print(to.name, im.size, to.stat().st_size // 1024, "KB")
