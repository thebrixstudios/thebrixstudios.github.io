"""Renders every brick on the page, at real measurements (1 unit = 1 mm), seen from above.
blender -b --factory-startup --python art/bricks.py -- OUTDIR [name ...]      then: python art/pack.py OUTDIR"""
import bpy, math, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from letters import FONT
from logos import LOGOS
OUT, *ONLY = sys.argv[sys.argv.index("--") + 1:]
COLOURS = {"yellow": "f6c23b", "blue": "1d49bd", "navy": "1a2b47", "black": "141414", "white": "e6e6e2", "red": "c91a09"}
# The headings, one brick a dot. A new heading: add it here, render it by name, and put its words in the page's alt text.
WORDS = {
    "h1": ("black", ["BUILD • CREATE • ANIMATE"]),  # the official tagline: never reword it
    "h1-phone": ("black", ["BUILD •", "CREATE •", "ANIMATE"]),
    "follow": ("red", ["FOLLOW FOR", "THE NEXT BUILD"]),
    "follow-phone": ("red", ["FOLLOW FOR", "THE NEXT", "BUILD"]),
    "newest": ("white", ["NEWEST BUILDS"]),
    "newest-phone": ("white", ["NEWEST", "BUILDS"]),
    "latest": ("white", ["14 PAIRS OF", "GEARS, A GATE", "AND A TORTOISE"]),
    "latest-phone": ("white", ["14 PAIRS", "OF GEARS,", "A GATE", "AND A", "TORTOISE"]),
    "soon": ("white", ["COMING", "SOON"]),  # above a new film's teaser, until it is out
    "about": ("black", ["HOW THE BUILDS", "ARE MADE"]),
    "about-wide": ("black", ["HOW THE BUILDS ARE MADE"]),
    "about-phone": ("black", ["HOW THE", "BUILDS", "ARE MADE"]),
}
sc = bpy.context.scene
for o in list(sc.objects): bpy.data.objects.remove(o)


def linear(h): return [((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))]


mat = bpy.data.materials.new("ABS"); mat.use_nodes = True
nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); bsdf.inputs["Roughness"].default_value = .28
info = nt.nodes.new("ShaderNodeObjectInfo"); nt.links.new(info.outputs["Color"], bsdf.inputs["Base Color"])


def part(size, bevel, flat=False, radius=2.4, depth=1.8, z=.9):  # a box, its top at 0; or a stud, standing on 0
    if size: bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -size[2] / 2)); bpy.context.object.scale = size
    else: bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=depth, location=(0, 0, z))
    bpy.ops.object.transform_apply(location=True, scale=True); o = bpy.context.object
    b = o.modifiers.new("edge", "BEVEL"); b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
    bpy.ops.object.modifier_apply(modifier="edge")
    if not flat: bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    me = o.data; me.materials.append(mat); bpy.data.objects.remove(o); return me


STUD, ONE = part(None, .16), part((7.8, 7.8, 3.2), .3)
PLATE, TILE = part((48, 48, 3.2), .3, True), part((32.4, 32.4, 3.2), .2, True)  # the tile's edge lies in the frame, so its middle is flat and can stretch
ROUND = part(None, .3, radius=7.9, depth=3.2, z=-1.6)  # a round 2x2 plate: the dot in the tagline
parts = []


def put(me, x, y, z, colour, shade=1, turn=0):
    o = bpy.data.objects.new("p", me); sc.collection.objects.link(o); parts.append(o)
    o.location, o.rotation_euler.z, o.color = (x, y, z), turn, (*[min(1, c * shade) for c in linear(COLOURS.get(colour, colour))], 1)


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


for colour in ("yellow", "blue", "navy", "black"):  # the baseplate everything stands on; 8x8 studs that repeat without a seam
    if not wanted(f"plate-{colour}"): continue
    floor(0, colour)
    for x in range(-2, 10):
        for y in range(-2, 10): put(STUD, x * 8 + 4, y * 8 + 4, 0, colour)
    shoot(f"plate-{colour}", 0, 0, 64, 64, 12)
for colour in ("yellow", "blue", "white"):  # a 6x6 plate with a smooth middle: the buttons, cut in nine by the CSS (pack.py drops the cells where the shadow starts)
    if not wanted(f"block-{colour}"): continue
    floor(-3.3, colour); put(PLATE, 24, 24, 0, colour); put(TILE, 24, 24, 3.2, colour)
    for x in range(6):
        for y in range(6):
            if x in (0, 5) or y in (0, 5): put(STUD, x * 8 + 4, y * 8 + 4, 0, colour)
    shoot(f"block-{colour}", 0, 0, 48, 48, 8)
if wanted("tile-white"):  # a smooth tile, for pictures and small words
    floor(-3.3, "white"); put(part((8, 8, 3.2), .5), 4, 4, 0, "white"); shoot("tile-white", 0, 0, 8, 8, 16)
for name, grid in LOGOS.items():
    if not wanted(f"logo-{name}"): continue
    R = random.Random(3)
    for y, line in enumerate(grid):
        for x, colour in enumerate(line):
            if colour:
                s = R.uniform(.95, 1.04); X, Y = x * 8 + 4, -y * 8 - 4
                put(ONE, X, Y, 3.2, colour, s, math.radians(R.uniform(-.6, .6))); put(STUD, X, Y, 3.2, colour, s)
    floor(0, "black").is_shadow_catcher = True
    side = (len(grid) + .75) * 8; shoot(f"logo-{name}", 0, -side, side, side, 2, True)
for name, (colour, lines) in WORDS.items():
    if not wanted(f"word-{name}"): continue
    wide, R = 0, random.Random(7)
    for n, line in enumerate(lines):
        x = 0
        for ch in line:
            rows = FONT[ch]
            if ch == "•":
                X, Y = x * 8 + 12, -n * 64 - 20; put(ROUND, X, Y, 3.2, colour)
                for a in (-4, 4):
                    for b in (-4, 4): put(STUD, X + a, Y + b, 3.2, colour)
                x += 4; continue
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
