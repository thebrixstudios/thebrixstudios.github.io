"""The BUILD picture when the film shows no building: the newest build's own 3D model, half built, its next piece in the air.
blender -b path/to/MODEL_check.blend --python art/halfbuilt.py -- OUT.png PIECE [percent] [phone]      PIECE: the number, in the instructions, of the one in the air; later ones are left out"""
import bpy, math, sys
from mathutils import Vector
OUT, N, *MORE = sys.argv[sys.argv.index("--") + 1:]; N = int(N); PHONE = "phone" in MORE
sc = bpy.context.scene; sc.frame_set(sc.frame_end); LDU = .0004
parts = [o for o in sc.objects if o.type == "MESH" and ".dat" in o.name]
at = {o: o.matrix_world.copy() for o in parts}
for n, o in enumerate(parts, 1):
    if n > N: bpy.data.objects.remove(o); continue
    o.animation_data_clear(); o.constraints.clear(); o.matrix_world = at[o]; o.hide_render = False
parts = parts[:N]; next_ = parts[-1]; box = [at[o] @ Vector(c) for o in parts for c in o.bound_box]
lo, hi = (Vector([f(v[i] for v in box) for i in range(3)]) for f in (min, max)); mid, tall = (lo + hi) / 2, hi.z - lo.z
m = at[next_]; m.translation += Vector((0, 0, 70 * LDU)); next_.matrix_world = m; bpy.context.view_layer.update()
sc.timeline_markers.clear()  # they switch to the film's own cameras
for name in ("CuttingMat", "Table"):
    if name in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[name])
bpy.ops.mesh.primitive_plane_add(size=20, location=(mid.x, mid.y, lo.z)); ground = bpy.context.object  # a plain, calm floor
m = bpy.data.materials.new("floor"); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.52, .40, .25, 1), .7; ground.data.materials.append(m)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
d = Vector((-.5, -1, .4)).normalized(); cam.data.lens = 70; cam.data.clip_end = 20
look = Vector((mid.x, mid.y, lo.z + .5 * tall)); cam.location = look + d * tall * (3.2 if PHONE else 2.7); cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (next_.matrix_world.translation - cam.location).length; cam.data.dof.aperture_fstop = 11
r = sc.render; r.resolution_x, r.resolution_y = (756, 1080) if PHONE else (1080, 1080); r.resolution_percentage = int(MORE[0]) if MORE else 100
r.film_transparent = r.use_motion_blur = r.use_border = r.use_compositing = r.use_sequencer = False
r.image_settings.file_format = "PNG"; sc.cycles.samples = 128; sc.cycles.use_denoising = True
r.filepath = OUT; bpy.ops.render.render(write_still=True)
