"""Turn a move into pictures to draw over: 24 a second, clear background, front, side and three-quarter.

In Blender 4.2 or later: open the Scripting tab, load this file, change the two lines below, press Run.
Or: blender -b --python draw_over.py -- move.glb output_folder
"""
import bpy, math, sys
from mathutils import Vector

MOVE = "your-move.glb"        # a GLB with body
OUTPUT = "//pictures"         # // means next to the Blender file
ANGLES = {"front": 0, "three-quarter": 40, "side": 90}

if "--" in sys.argv:
    MOVE, OUTPUT = sys.argv[sys.argv.index("--") + 1:][:2]

# A scene of its own, so that nothing in your file is touched. Delete the scene when you are done.
old = set(bpy.data.actions)
scene = bpy.data.scenes.new("Pictures to draw over")
bpy.context.window.scene = scene
scene.render.fps, scene.render.fps_base = 24, 1      # set first, so the move comes in at 24 a second
bpy.ops.import_scene.gltf(filepath=MOVE)
last = max(a.frame_range[1] for a in set(bpy.data.actions) - old)
scene.frame_start, scene.frame_end = 1, max(1, int(last))

# Find the space the move needs, then a flat camera that holds all of it.
bodies = [o for o in scene.objects if o.type == "MESH" and o.vertex_groups]
points = []
for frame in range(scene.frame_start, scene.frame_end + 1, 2):
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    for body in bodies:
        shape = body.evaluated_get(graph)
        points += [shape.matrix_world @ Vector(c) for c in shape.bound_box]
low = Vector(min(p[i] for p in points) for i in range(3))
high = Vector(max(p[i] for p in points) for i in range(3))
middle, size = (low + high) / 2, high - low
camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = "ORTHO"
render = scene.render
render.resolution_x, render.resolution_y = 1920, 1080
camera.data.ortho_scale = 1.08 * max(math.hypot(size.x, size.y), size.z * render.resolution_x / render.resolution_y)
render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light, scene.display.shading.color_type = "STUDIO", "MATERIAL"
scene.display.shading.show_object_outline = True
render.film_transparent = True
render.image_settings.file_format, render.image_settings.color_mode = "PNG", "RGBA"
for name, angle in ANGLES.items():
    a = math.radians(angle)
    camera.location = middle + Vector((math.sin(a), -math.cos(a), 0)) * 30
    camera.rotation_euler = (math.pi / 2, 0, a)
    render.filepath = f"{OUTPUT}/{name}/{name}-"
    bpy.ops.render.render(animation=True)
