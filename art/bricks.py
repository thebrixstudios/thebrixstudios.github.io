"""Renders every brick on the page, at real measurements (1 unit = 1 mm), seen from above.
blender -b --factory-startup --python art/bricks.py -- OUTDIR [name ...]      then: python art/pack.py OUTDIR"""
import bpy, math, random, sys
OUT, *ONLY = sys.argv[sys.argv.index("--") + 1:]
COLOURS = {"yellow": "f6c23b", "blue": "1d49bd", "navy": "1a2b47", "black": "141414", "white": "e6e6e2", "grey": "6c6e68"}
# The headings, one brick a dot. A new heading: add it here, render it by name, and put its words in the page's alt text.
WORDS = {
    "h1": ("black", ["BRICK BUILDS THAT COME", "ALIVE WHEN THE", "LAST PIECE IS ON"]),
    "h1-phone": ("black", ["BRICK BUILDS", "THAT COME", "ALIVE WHEN", "THE LAST", "PIECE IS ON"]),
    "follow": ("black", ["FOLLOW FOR", "THE NEXT BUILD"]),
    "newest": ("white", ["NEWEST BUILDS"]),
    "latest": ("white", ["55 PIECES,", "ONE LIGHTHOUSE,", "AND THE LIGHT", "COMES ON AT NIGHT"]),
    "latest-phone": ("white", ["55 PIECES,", "ONE", "LIGHTHOUSE,", "AND THE LIGHT", "COMES ON", "AT NIGHT"]),
    "about": ("black", ["HOW THE BUILDS", "ARE MADE"]),
}
FONT = {k: v.split() for k, v in {
    "A": ".##. #..# #### #..# #..#", "B": "###. #..# ###. #..# ###.", "C": ".### #... #... #... .###", "D": "###. #..# #..# #..# ###.",
    "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..", "G": ".### #... #.## #..# .###", "H": "#..# #..# #### #..# #..#",
    "I": "# # # # #", "K": "#..# #.#. ##.. #.#. #..#", "L": "#.. #.. #.. #.. ###", "M": "#...# ##.## #.#.# #...# #...#",
    "N": "#..# ##.# #.## #..# #..#", "O": ".##. #..# #..# #..# .##.", "P": "###. #..# ###. #... #...", "R": "###. #..# ###. #.#. #..#",
    "S": ".### #... .##. ...# ###.", "T": "### .#. .#. .#. .#.", "U": "#..# #..# #..# #..# .##.", "V": "#...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #.#.# ##.## #...#", "X": "#...# .#.#. ..#.. .#.#. #...#", "J": "..## ...# ...# #..# .##.", "Q": ".##. #..# #..# #.#. .#.#", "Y": "#...# .#.#. ..#.. ..#.. ..#..", "Z": "#### ...# .##. #... ####",
    "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "##. ..# .#. #.. ###", "3": "##. ..# .#. ..# ##.", "4": "#.# #.# ### ..# ..#",
    "5": "### #.. ##. ..# ##.", "6": ".## #.. ### #.# ###", "7": "### ..# .#. .#. .#.", "8": "### #.# ### #.# ###", "9": "### #.# ### ..# ##.",
    ",": ". . . . # #", ".": ". . . . #", "!": "# # # . #", "?": "##. ..# .#. ... .#.", "'": "# # . . .", "-": "... ... ### ... ...", " ": ".. .."}.items()}
sc = bpy.context.scene
for o in list(sc.objects): bpy.data.objects.remove(o)


def linear(h): return [((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))]


mat = bpy.data.materials.new("ABS"); mat.use_nodes = True
nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); bsdf.inputs["Roughness"].default_value = .28
info = nt.nodes.new("ShaderNodeObjectInfo"); nt.links.new(info.outputs["Color"], bsdf.inputs["Base Color"])


def part(size, bevel, flat=False):  # a box, its top at 0; or a stud, standing on 0
    if size: bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -size[2] / 2)); bpy.context.object.scale = size
    else: bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.4, depth=1.8, location=(0, 0, .9))
    bpy.ops.object.transform_apply(location=True, scale=True); o = bpy.context.object
    b = o.modifiers.new("edge", "BEVEL"); b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
    bpy.ops.object.modifier_apply(modifier="edge")
    if not flat: bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    me = o.data; me.materials.append(mat); bpy.data.objects.remove(o); return me


STUD, BRICK, ONE = part(None, .16), part((31.8, 15.8, 9.6), .22), part((7.8, 7.8, 3.2), .3)
PLATE, TILE = part((48, 48, 3.2), .3, True), part((32.4, 32.4, 3.2), .2, True)  # the tile's edge lies in the frame, so its middle is flat and can stretch
parts = []


def put(me, x, y, z, colour, shade=1, turn=0):
    o = bpy.data.objects.new("p", me); sc.collection.objects.link(o); parts.append(o)
    o.location, o.rotation_euler.z, o.color = (x, y, z), turn, (*[min(1, c * shade) for c in linear(COLOURS[colour])], 1)


def floor(z, colour):
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, z)); o = bpy.context.object
    o.data.materials.append(mat); o.color = (*linear(COLOURS[colour]), 1); parts.append(o); return o


sun = bpy.data.lights.new("sun", "SUN"); sun.energy, sun.angle = 2.6, math.radians(7)
so = bpy.data.objects.new("sun", sun); so.rotation_euler = (math.radians(-38), math.radians(-34), 0); sc.collection.objects.link(so)  # from the top left, as on the cover
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), .45
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "CYCLES"; sc.cycles.samples, sc.cycles.use_denoising = 64, True
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = d.type == "OPTIX"
sc.cycles.device = "GPU"; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.color_mode = "RGBA"


def shoot(name, x, y, wide, high, px, clear=False):
    co.location, cam.ortho_scale = (x + wide / 2, y + high / 2, 100), max(wide, high)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.film_transparent = round(wide * px), round(high * px), clear
    sc.render.filepath = f"{OUT}/{name}.png"; bpy.ops.render.render(write_still=True)
    for o in parts: bpy.data.objects.remove(o)
    parts.clear()


def wanted(name): return not ONLY or name in ONLY


for colour in ("yellow", "blue", "navy", "black"):  # walls of 2x4 bricks; the tile repeats without a seam
    if not wanted(f"bricks-{colour}"): continue
    R = random.Random(4); floor(-9.7, colour)
    for row in range(4):
        for n in range(2):  # each brick a hair out of line and a shade apart, as real ones are
            dx, dy, turn, shade = R.uniform(-.05, .05), R.uniform(-.05, .05), math.radians(R.uniform(-.15, .15)), R.uniform(.95, 1.04)
            for tx in (-1, 0, 1):
                for ty in (-1, 0, 1):  # the same brick in the tiles around, so light and edges match across the seam
                    x, y = n * 32 + (row % 2) * 16 + tx * 64 + dx, row * 16 + 8 + ty * 64 + dy
                    put(BRICK, x, y, 0, colour, shade, turn)
                    for a in (-12, -4, 4, 12):
                        for b in (-4, 4): put(STUD, x + a * math.cos(turn) - b * math.sin(turn), y + a * math.sin(turn) + b * math.cos(turn), 0, colour, shade)
    shoot(f"bricks-{colour}", 0, 0, 64, 64, 12)
if wanted("bricks-plate"):  # an empty baseplate
    floor(0, "grey")
    for x in range(-2, 10):
        for y in range(-2, 10): put(STUD, x * 8 + 4, y * 8 + 4, 0, "grey")
    shoot("bricks-plate", 0, 0, 64, 64, 12)
for colour in ("yellow", "blue", "navy", "black", "white"):  # a 6x6 plate with a smooth middle: panels, cards and buttons, cut in nine by the CSS (pack.py drops the cells where the shadow starts)
    if not wanted(f"block-{colour}"): continue
    floor(-3.3, colour); put(PLATE, 24, 24, 0, colour); put(TILE, 24, 24, 3.2, colour)
    for x in range(6):
        for y in range(6):
            if x in (0, 5) or y in (0, 5): put(STUD, x * 8 + 4, y * 8 + 4, 0, colour)
    shoot(f"block-{colour}", 0, 0, 48, 48, 8)
for name, (colour, lines) in WORDS.items():
    if not wanted(f"word-{name}"): continue
    wide, R = 0, random.Random(7)
    for n, line in enumerate(lines):
        x = 0
        for ch in line:
            rows = FONT[ch]
            for r, dots in enumerate(rows):
                for c, dot in enumerate(dots):
                    if dot == "#":
                        s = R.uniform(.94, 1.05); X, Y = (x + c) * 8 + 4, -(n * 8 + r) * 8 - 4
                        put(ONE, X, Y, 3.2, colour, s, math.radians(R.uniform(-.6, .6))); put(STUD, X, Y, 3.2, colour, s)
            x += len(rows[0]) + 1
        wide = max(wide, x - 1)
    floor(0, colour).is_shadow_catcher = True
    high = len(lines) * 8 - 3 + (lines[-1][-1] == ",")
    shoot(f"word-{name}", 0, -(high + .75) * 8, (wide + .75) * 8, (high + .75) * 8, 2, True)
