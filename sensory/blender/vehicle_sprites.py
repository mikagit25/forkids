"""Render a Kenney CC0 vehicle (GLB) as a transparent sprite loop for the 2D sensory renderer.
blender -b -noaudio --python vehicle_sprites.py -- <model.glb> <out_dir> [frames=12] [size=1024] [view=side|three4]
Wheels (mesh names containing 'wheel') spin; frames are one wheel turn. Colours: Standard view transform (toddler-bright)."""
import bpy, sys, math, mathutils, os
a = sys.argv[sys.argv.index("--")+1:]
glb, out = a[0], a[1]; N = int(a[2]) if len(a) > 2 else 12; S = int(a[3]) if len(a) > 3 else 1024; view = a[4] if len(a) > 4 else "three4"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
meshes = [o for o in sc.objects if o.type == "MESH"]
mn = mathutils.Vector((1e9,)*3); mx = -mn
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ mathutils.Vector(c); mn = mathutils.Vector(map(min, mn, w)); mx = mathutils.Vector(map(max, mx, w))
ctr = (mn+mx)/2; size = max(mx-mn)
wheels = [o for o in sc.objects if "wheel" in o.name.lower()]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = size*1.15
d = size*3
# Kenney cars face +Z/-Z in glTF -> after import forward is along Y; side view looks along X
if view == "side": cam.location = (ctr.x+d, ctr.y, ctr.z+d*0.12)
else: cam.location = (ctr.x+d*0.85, ctr.y-d*0.5, ctr.z+d*0.35)
cam.rotation_euler = (ctr-cam.location).to_track_quat('-Z','Y').to_euler()
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun","SUN")); sun.data.energy = 4.0
sun.rotation_euler = (math.radians(40), math.radians(10), math.radians(60)); sc.collection.objects.link(sun)
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill","SUN")); fill.data.energy = 1.2
fill.rotation_euler = (math.radians(70), 0, math.radians(-120)); sc.collection.objects.link(fill)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (1,1,1,1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 16; sc.eevee.use_gtao = True
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.resolution_x = S; sc.render.resolution_y = S
os.makedirs(out, exist_ok=True)
base = {o.name: o.rotation_euler.copy() for o in wheels}
for f in range(N):
    for o in wheels:
        r = base[o.name].copy(); r.x += 2*math.pi*f/N; o.rotation_euler = r
    sc.render.filepath = os.path.join(out, f"f{f:02d}.png"); bpy.ops.render.render(write_still=True)
print("wheels", [o.name for o in wheels])
