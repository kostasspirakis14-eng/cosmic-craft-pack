"""Blender: renders the scene of spoiler_scene.py, one transparent PNG per layer (<out>_<layer>.png).
blender -b --factory-startup -P spoiler_render.py -- <scene.json> <out prefix>

View units (1/16 block) -> Blender: x right, z away -> Y, y up -> Z; the camera stands at -Y.
"""
import json
import math
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
data = json.load(open(args[0], encoding="utf-8"))
prefix = args[1]
V = 0.05  # one view unit in Blender units

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.film_transparent = True
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.09, 0.06, 0.18, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.75


def material(name, glow):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Col"
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.75
    if glow:
        nt.links.new(col.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.4
    return m


PLAIN, GLOW = material("plain", False), material("glow", True)
objects = []
for o in data["objects"]:
    verts, faces, colours, mats = [], [], [], []
    for q in o["quads"]:
        base = len(verts)
        for x, y, z in q["v"]:
            verts.append((x * V, z * V, y * V))
        faces.append((base, base + 1, base + 2, base + 3))
        colours.extend([q["c"][0] ** 2.2, q["c"][1] ** 2.2, q["c"][2] ** 2.2, 1.0] * 4)  # linear, one per corner
        mats.append(1 if q["e"] else 0)
    mesh = bpy.data.meshes.new(o["name"])
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(PLAIN)
    mesh.materials.append(GLOW)
    mesh.polygons.foreach_set("material_index", mats)
    mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", colours)
    obj = bpy.data.objects.new(o["name"], mesh)
    sc.collection.objects.link(obj)
    objects.append((obj, o["layer"]))

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
cam.location = (0, -8.8, 2.9)
cam.rotation_euler = (math.radians(78.5), 0, 0)
cam.data.lens = 42
sc.camera = cam


def light(kind, loc, energy, colour, rot=(0, 0, 0), size=3):
    d = bpy.data.lights.new(kind, kind)
    d.energy = energy
    d.color = colour
    if kind == "AREA":
        d.size = size
    obj = bpy.data.objects.new(kind, d)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(r) for r in rot)
    sc.collection.objects.link(obj)


light("SUN", (0, 0, 5), 4.0, (1, 0.96, 0.9), rot=(42, -18, -25))
light("AREA", (-4.5, -2.5, 2.8), 420, (0.66, 0.33, 0.97), rot=(70, 0, -60), size=4)   # purple from the left
light("AREA", (4.5, 2.0, 2.8), 520, (0.13, 0.83, 0.93), rot=(-60, 0, 120), size=4)    # cyan rim from behind right
light("POINT", (0, -0.9, 0.9), 55, (0.45, 0.95, 1.0))                                  # the egg's glow on the pets near it

for layer in sorted({l for _, l in objects}):
    for obj, l in objects:
        obj.hide_render = l != layer
    sc.render.filepath = f"{prefix}_{layer}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", sc.render.filepath)
