import bpy, sys, math
argv = sys.argv[sys.argv.index("--")+1:]
glb, out, engine = argv[0], argv[1], argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
objs=[o for o in bpy.context.scene.objects if o.type=="MESH"]
# frame bounds
import mathutils
mn=mathutils.Vector((1e9,)*3); mx=-mn
for o in objs:
    for c in o.bound_box:
        w=o.matrix_world@mathutils.Vector(c); mn=mathutils.Vector(map(min,mn,w)); mx=mathutils.Vector(map(max,mx,w))
ctr=(mn+mx)/2; size=max(mx-mn)
sc=bpy.context.scene
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=50
d=size*2.6
cam.location=(ctr.x+d*0.75, ctr.y-d*0.75, ctr.z+d*0.45)
dirv=ctr-cam.location; cam.rotation_euler=dirv.to_track_quat('-Z','Y').to_euler()
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun","SUN")); sun.data.energy=3.5; sun.rotation_euler=(math.radians(50),0,math.radians(30)); sc.collection.objects.link(sun)
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.55,0.75,0.95,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.8
bpy.ops.mesh.primitive_plane_add(size=size*20, location=(ctr.x,ctr.y,mn.z))
pl=bpy.context.object; m=bpy.data.materials.new("g"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(0.45,0.75,0.35,1); pl.data.materials.append(m)
sc.render.engine=engine; sc.render.resolution_x=1280; sc.render.resolution_y=720; sc.render.filepath=out
if engine=="CYCLES": sc.cycles.samples=32; sc.cycles.device="CPU"
bpy.ops.render.render(write_still=True)
