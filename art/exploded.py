"""The DESIGN picture: the newest build's real 3D parts, pulled apart and put together.
blender -b path/to/MODEL_check.blend --python art/exploded.py -- OUT.png [percent]      (README.md, "Change the featured video", says how to make that .blend)"""
import bpy, math, sys
from mathutils import Vector
OUT, *PCT = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene; sc.frame_set(sc.frame_end)
parts = [o for o in sc.objects if o.type == "MESH" and ".dat" in o.name]
at = {o: o.matrix_world.copy() for o in parts}
for o in list(sc.objects):
    if o not in at: bpy.data.objects.remove(o)
box = [at[o] @ Vector(c) for o in parts for c in o.bound_box]
lo, hi = (Vector([f(v[i] for v in box) for i in range(3)]) for f in (min, max)); mid, tall = (lo + hi) / 2, hi.z - lo.z
for o in parts:
    o.animation_data_clear(); o.constraints.clear(); o.matrix_world = at[o]; o.hide_render = False
    c = o.copy(); sc.collection.objects.link(c); m = at[o].copy(); m.translation.x += 1.32 * tall; c.matrix_world = m  # the finished one, to the right
    p = m.translation = at[o].translation.copy()
    m.translation = Vector((mid.x + (p.x - mid.x) * 1.45, mid.y + (p.y - mid.y) * 1.45, lo.z + (p.z - lo.z) * 1.62)); o.matrix_world = m
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy, sun.data.angle = 2.3, .12; sun.rotation_euler = (math.radians(48), 0, math.radians(-38)); sc.collection.objects.link(sun)
w = sc.world = bpy.data.worlds.new("w"); w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.52, .56, .64, 1)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", 2.4 * tall, 10; sc.collection.objects.link(cam); sc.camera = cam
d = Vector((.35, -1, .42)).normalized(); cam.location = Vector((mid.x + .54 * tall, mid.y, lo.z + .8 * tall)) + d * 2; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
r = sc.render; r.resolution_x = r.resolution_y = 1080; r.resolution_percentage = int(PCT[0]) if PCT else 100; r.film_transparent = True; r.use_motion_blur = r.use_border = r.use_compositing = r.use_sequencer = False
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = 0
r.filepath = OUT; bpy.ops.render.render(write_still=True)
