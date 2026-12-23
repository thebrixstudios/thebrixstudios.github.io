"""The four social logos and the Coming soon mark as 16x16 brick mosaics: a colour for every brick, None where there is none."""
WHITE = "f2f2f2"


def rows(text, key): return [[key.get(c) for c in line] for line in text.split()]


FACEBOOK = rows("""
.....BBBBBB.....
...BBBBBBBBBB...
..BBBBBBBBBBBB..
.BBBBBBBWWWWBBB.
.BBBBBBWWWWWBBB.
BBBBBBBWWWBBBBBB
BBBBBBBWWWBBBBBB
BBBBBWWWWWWWBBBB
BBBBBWWWWWWWBBBB
BBBBBBBWWWBBBBBB
BBBBBBBWWWBBBBBB
.BBBBBBWWWBBBBB.
.BBBBBBWWWBBBBB.
..BBBBBWWWBBBB..
...BBBBWWWBBB...
.....BBWWWB.....""", {"B": "0866ff", "W": WHITE})

YOUTUBE = rows("""
................
................
.RRRRRRRRRRRRRR.
RRRRRRRRRRRRRRRR
RRRRRRRRRRRRRRRR
RRRRRRWWRRRRRRRR
RRRRRRWWWWRRRRRR
RRRRRRWWWWWWRRRR
RRRRRRWWWWWWRRRR
RRRRRRWWWWRRRRRR
RRRRRRWWRRRRRRRR
RRRRRRRRRRRRRRRR
RRRRRRRRRRRRRRRR
.RRRRRRRRRRRRRR.
................
................""", {"R": "ff0033", "W": WHITE})

INSTAGRAM = rows("""
..############..
.##############.
################
####WWWWWWWW####
###W########W###
###W######W#W###
###W###WW###W###
###W##W##W##W###
###W##W##W##W###
###W###WW###W###
###W########W###
###W########W###
####WWWWWWWW####
################
.##############.
..############..""", {"#": "#", "W": WHITE})
for y, line in enumerate(INSTAGRAM):  # yellow at the bottom left, through orange and pink, to purple at the top
    for x, c in enumerate(line):
        if c == "#":
            far = ((x - 4) ** 2 + (y - 16) ** 2) ** .5 / 17
            line[x] = ("ffc93c", "ff9a1f", "ff5a2a", "f5264f", "e01f8a", "b52bc4", "7a3be0")[min(6, int(far * 6.3))]

NOTE = """
................
................
................
........WW......
........WWW.....
........WWWW....
........WWWW....
.....WW.WW......
....WWW.WW......
....WW..WW......
....WW..WW......
....WWWWWW......
.....WWWW.......
................
................
................""".split()
TIKTOK = rows("""
..KKKKKKKKKKKK..
.KKKKKKKKKKKKKK.
""" + "KKKKKKKKKKKKKKKK\n" * 12 + """
.KKKKKKKKKKKKKK.
..KKKKKKKKKKKK..""", {"K": "141414"})
for shift, colour in ((-1, "25f4ee"), (1, "fe2c55"), (0, WHITE)):  # the note, with its blue and red edges
    for y, line in enumerate(NOTE):
        for x, c in enumerate(line):
            if c == "W": TIKTOK[y + shift][x + shift] = colour

SOON = rows("""
....YYYYYYYY....
...YYYYYYYYYY...
..YYYYYYYYYYYY..
..YYYY....YYYY..
..YYYY....YYYY..
..........YYYY..
.........YYYYY..
.......YYYYYY...
......YYYYYY....
......YYYY......
......YYYY......
................
................
......YYYY......
......YYYY......
......YYYY......""", {"Y": "f6c23b"})  # the question mark on the Coming soon card

LOGOS = {"soon": SOON, "youtube": YOUTUBE, "instagram": INSTAGRAM, "tiktok": TIKTOK, "facebook": FACEBOOK}
for name, grid in LOGOS.items(): assert len(grid) == 16 and all(len(r) == 16 for r in grid), name
