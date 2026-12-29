import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1 :]
draft = "draft" in args
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.unit_settings.system = "METRIC"
s.view_settings.view_transform = "AgX"
s.cycles.samples = 6 if draft else 32
s.cycles.use_denoising = True
s.cycles.max_bounces = 6
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    if "metal" in args and any(d.use for d in prefs.devices):
        s.cycles.device = "GPU"
except TypeError:
    pass
s.world = bpy.data.worlds.new("Studio")
s.world.color = (0.38, 0.39, 0.42)
s.view_settings.look = "AgX - Medium High Contrast"
s.render.resolution_percentage = 40 if draft else 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_depth = "8"


def material(name, color, rough=0.4, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    return m


def finish(m, layer=False):
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    tex = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9
    link(tex.outputs["Object"], noise.inputs["Vector"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.016 if layer else 0.004
    link(noise.outputs["Fac"], bump.inputs["Height"])
    if layer:
        wave = n.new("ShaderNodeTexWave")
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = 10.47
        link(tex.outputs["Object"], wave.inputs["Vector"])
        rib = n.new("ShaderNodeBump")
        rib.inputs["Distance"].default_value = 0.007
        link(wave.outputs["Fac"], rib.inputs["Height"])
        link(bump.outputs["Normal"], rib.inputs["Normal"])
        bump = rib
    link(bump.outputs["Normal"], n.get("Principled BSDF").inputs["Normal"])


case = material("Graphite", (0.034, 0.044, 0.055), 0.47)
finish(case, True)
steel = material("Nickel", (0.56, 0.57, 0.59), 0.28, 0.92)
finish(steel)
gold = material("ENIG", (0.86, 0.49, 0.115), 0.29, 0.86)
black = material("Moulding", (0.014, 0.016, 0.019), 0.46)
green = material("Mask", (0.009, 0.118, 0.068), 0.32)
p = green.node_tree.nodes.get("Principled BSDF")
p.inputs["Alpha"].default_value = 0.85
ink = material("Legend", (0.91, 0.91, 0.85))
parts = []


def register(o, group):
    parts.append((o, group, o.matrix_world.copy()))


def bevel(o, width):
    mod = o.modifiers.new("Edge highlights", "BEVEL")
    mod.width = width
    mod.segments = 3
    mod.harden_normals = True


for part in ("Top", "Base"):
    bpy.ops.wm.stl_import(filepath=f".cache/{part}.stl")
    o = bpy.context.object
    o.data.materials.append(case)
    bevel(o, 0.09)
    register(o, part)
bpy.ops.import_scene.gltf(filepath=".cache/board.glb")
s.unit_settings.scale_length = 0.001
palette = {
    0: steel,
    3: black,
    4: steel,
    7: steel,
    10: gold,
    12: black,
    13: black,
    15: material("Tracks", (0.045, 0.17, 0.087), 0.36),
    16: gold,
    17: ink,
    18: ink,
    19: green,
    20: green,
    21: material("Laminate", (0.043, 0.075, 0.041)),
}
for o in list(s.objects):
    if o.type != "MESH" or o.data.materials[0] == case:
        continue
    world = Matrix.Scale(1000, 4) @ o.matrix_world
    o.parent = None
    o.matrix_world = world
    for i, m in enumerate(o.data.materials):
        if m.name.startswith("mat_"):
            o.data.materials[i] = palette.get(int(m.name[4:]), m)
    register(o, "Board")
# TS-1187A visual stand-in
for z, w, h, t, m in [
    (2.25, 5.1, 5.1, 1.32, black),
    (3, 5, 5, 0.2, steel),
    (3.65, 3, 3, 1.1, black),
]:
    pos = (114.2875, -100.175, z)
    if w == 3:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=64, radius=w / 2, depth=t, location=pos
        )
    else:
        bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
        bpy.context.object.dimensions = (w, h, t)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o = bpy.context.object
    o.data.materials.append(m)
    bevel(o, 0.08)
    register(o, "Board")
for o, g, m in parts:
    o.hide_render = True
    o.hide_viewport = True
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, -3.51))
floor = bpy.context.object
floor.data.materials.append(material("Paper", (0.72, 0.705, 0.675), 0.76))


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(pos, w, h, power, tint):
    bpy.ops.object.light_add(type="AREA", location=pos)
    o = bpy.context.object
    o.data.shape = "RECTANGLE"
    o.data.size = w
    o.data.size_y = h
    o.data.energy = power
    o.data.color = tint
    aim(o, (0, 0, 0))


light((-70, -60, 145), 125, 95, 310000, (1, 0.95, 0.88))
light((55, 85, 85), 130, 32, 245000, (0.85, 0.93, 1))
light((120, -70, 45), 32, 105, 90000, (1, 1, 1))
bpy.ops.object.camera_add()
cam = s.camera = bpy.context.object
cam.data.lens = 75
cam.data.clip_end = 3000
T = Matrix.Translation


def unit(x, y, angle, levels, flip=False):
    transform = T((x, y, 0)) @ Matrix.Rotation(math.radians(angle), 4, "Z")
    if flip:
        transform = transform @ Matrix.Rotation(math.pi, 4, "X")
    for o, g, m in parts:
        if g not in levels:
            continue
        clone = o.copy()
        clone.hide_render = False
        clone.hide_viewport = False
        s.collection.objects.link(clone)
        clone.matrix_world = transform @ T((-123.25, 85, levels[g])) @ m
        clones.append(clone)


def shot(name, width, height, span, elev, target):
    s.render.resolution_x = width
    s.render.resolution_y = height
    a = math.radians(elev)
    cam.location = Vector((0, 0, target)) + Vector((0, -math.cos(a), math.sin(a))) * (
        span * cam.data.lens / 36
    )
    aim(cam, (0, 0, target))
    cam.data.dof.use_dof = name in ("detail", "open", "desk")
    cam.data.dof.focus_distance = (cam.location - Vector((0, 0, target))).length
    cam.data.dof.aperture_fstop = 0.014 if name in ("desk", "open") else 7.1
    if name == "desk":
        cam.data.dof.focus_distance -= 10
    s.render.filepath = str(
        Path(".cache" if draft else "../Images", name + ".png").resolve()
    )
    if "save" in args:
        bpy.ops.wm.save_as_mainfile(
            filepath=str(Path(".cache", name + ".blend").resolve()), copy=True
        )
    if "scene-only" not in args:
        bpy.ops.render.render(write_still=True)
    for o in clones:
        bpy.data.objects.remove(o, do_unlink=True)
    clones.clear()


clones = []
if "assembly" in args:
    unit(0, 0, -32, {"Base": 0, "Board": 31, "Top": 56})
    shot("assembly", 1600, 1800, 134, 29, 35)
if "detail" in args:
    unit(13, 6, 17, {"Board": 0})
    shot("detail", 2000, 1250, 60, 34, 3)
if "jumpers" in args:
    unit(-5.6, -9.8, 90, {"Board": -12}, True)
    shot("jumpers", 1800, 900, 44, 90, 12)


def screw(y, rotation, alloy):
    # Revolved profile, 7 mm head, 4 mm tall, 3 mm hex across flats.
    n = 192
    verts = []
    faces = []
    for j, (r, z) in enumerate(
        [
            (1.94, -2.4),
            (1.94, 1.59),
            (3.32, 1.59),
            (3.5, 1.76),
            (3.5, 1.95),
            (3.5, 5.18),
            (3.46, 5.35),
            (3.22, 5.59),
            (1.64, 5.59),
            (1.5, 5.45),
            (1.5, 3.5),
        ]
    ):
        for i in range(n):
            a = 2 * math.pi * i / n
            radius = r
            if j in (4, 5) and i % 2:
                radius -= 0.058
            if j >= 8:
                radius /= math.cos(a % (math.pi / 3) - math.pi / 6)
            verts.append((radius * math.cos(a), radius * math.sin(a), z))
            if j:
                k = (j - 1) * n + i
                nxt = (j - 1) * n + (i + 1) % n
                faces.append((k, nxt, nxt + n, k + n))
    faces.append(tuple(range(10 * n, 11 * n)))
    faces.append(tuple(reversed(range(n))))
    mesh = bpy.data.meshes.new("Socket cap")
    mesh.from_pydata(verts, [], faces)
    o = bpy.data.objects.new("M4 socket cap", mesh)
    s.collection.objects.link(o)
    o.location = (90, y, 0)
    o.rotation_euler.z = rotation
    mesh.materials.append(alloy)
    s.view_layers[0].update()
    register(o, "Screws")
    o.hide_render = o.hide_viewport = True


def patina(m, scale, low, high):
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 5
    link(nodes.new("ShaderNodeTexCoord").outputs["Generated"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = low
    ramp.inputs["To Max"].default_value = high
    link(noise.outputs["Fac"], ramp.inputs["Value"])
    link(ramp.outputs[0], nodes.get("Principled BSDF").inputs["Roughness"])


def electronics():
    # Bounds in the KiCad coordinate system, in mm. Visual details only.
    marking = material("Laser etch", (0.29, 0.285, 0.25), 0.64)
    recess = material("Dark recess", (0.009, 0.012, 0.015), 0.51)
    brushed = material("Stamped nickel", (0.54, 0.56, 0.58), 0.35, 1)
    patina(brushed, 35, 0.27, 0.43)
    patina(marking, 12, 0.42, 0.72)
    patina(recess, 11, 0.32, 0.52)

    def add(o, m):
        o.data.materials.append(m)
        bpy.context.view_layer.update()
        register(o, "Board")
        o.hide_render = o.hide_viewport = True

    def strip(pos, size, m, angle=0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
        o = bpy.context.object
        o.dimensions = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.rotation_euler.y = angle
        bevel(o, min(0.055, min(size) * 0.25))
        add(o, m)

    for y in (-75, -95):
        for pin in range(8):
            strip(
                (158.35, y + (pin - 3.5) * 1.016, 4.22), (6.3, 0.39, 0.25), gold, 0.36
            )
        # Recessed plastic liner and stamped retaining fingers.
        for side in (-1, 1):
            strip((158.7, y + side * 5.97, 6.44), (6.2, 0.14, 6.88), recess)
            strip((158.8, y + side * 5.81, 6.59), (5, 0.21, 1.32), brushed)
            strip((153.7, y + side * 4.85, 14.703), (6.05, 1.6, 0.025), recess)
            strip((153.79, y + side * 4.85, 14.752), (5.87, 1.43, 0.11), brushed)
            strip((159.95, y + side * 4.85, 14.715), (0.19, 2.98, 0.046), brushed)
        strip((158.65, y, 3.02), (6.3, 11.88, 0.15), recess)
    for pos, label, size in [
        ((105.362, -85.2, 3.101), "STM32\nG431C8T6", 0.92),
        ((124.257, -71.948, 9.32), "B0505S-1WR3", 1.13),
        ((139.235, -84.75, 3.351), "TJA1051", 0.64),
    ]:
        bpy.ops.object.text_add(location=pos)
        o = bpy.context.object
        o.data.body = label
        o.data.align_x = o.data.align_y = "CENTER"
        o.data.size = size
        o.data.space_line = 1.23
        o.data.extrude = 0.003
        add(o, marking)

    for o, g, _ in parts:
        if g != "Board" or o.type != "MESH":
            continue
        if o.data.name.startswith("Body"):
            bevel(o, 0.00009)
            # Differentiate the dark socket liner from the outer metal shell.
            o.data.materials.append(recess)
            for f in o.data.polygons:
                if (
                    f.material_index == 0
                    and abs(f.center.y) < 0.0059
                    and abs(f.center.x) < 0.0079
                    and 0.0015 < f.center.z < 0.011
                ):
                    f.material_index = len(o.data.materials) - 1


def lab_lights():
    # One large side window, rear strip and a reflected fill card.
    for o in list(s.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
    light((-117, 35, 112), 82, 115, 365000, (0.94, 0.965, 1))
    light((80, 94, 55), 115, 19, 77000, (1, 0.94, 0.855))
    light((38, -118, 80), 125, 93, 76000, (1, 0.97, 0.93))
    for m in (steel, gold):
        m.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = 1
    for m in bpy.data.materials:
        if (
            m.node_tree
            and len(m.node_tree.nodes) == 2
            and m.node_tree.nodes.get("Principled BSDF")
        ):
            patina(m, 24, 0.32, 0.48)
    for node in steel.node_tree.nodes:
        if node.type == "BUMP":
            node.inputs["Distance"].default_value = 0.001
    patina(gold, 34, 0.21, 0.36)
    patina(ink, 28, 0.38, 0.58)
    for m in (case, black, green):
        n = m.node_tree.nodes
        link = m.node_tree.links.new
        bs = n.get("Principled BSDF")
        ao = n.new("ShaderNodeAmbientOcclusion")
        ao.samples = 3
        ao.inputs["Distance"].default_value = 1.15
        shade = n.new("ShaderNodeMixRGB")
        shade.blend_type = "MULTIPLY"
        shade.inputs[0].default_value = 0.32
        shade.inputs[1].default_value = bs.inputs["Base Color"].default_value
        link(ao.outputs["AO"], shade.inputs[2])
        link(shade.outputs[0], bs.inputs["Base Color"])
    # Give the split lid and base the rounded perimeter of deposited filament.
    tree = case.node_tree
    nodes = tree.nodes
    link = tree.links.new
    bs = nodes.get("Principled BSDF")
    normal = bs.inputs["Normal"]
    edge = nodes.new("ShaderNodeBevel")
    edge.samples = 4
    edge.inputs["Radius"].default_value = 0.22
    link(normal.links[0].from_socket, edge.inputs["Normal"])
    link(edge.outputs[0], normal)
    wave = next(n for n in nodes if n.type == "TEX_WAVE" and n.bands_direction == "Z")
    wave.inputs["Scale"].default_value = 7.48
    wave.inputs["Distortion"].default_value = 0.07
    # 0.28 mm coarse print layers, lit more strongly along their upper edge.
    for n in nodes:
        if (
            n.type == "BUMP"
            and n.inputs["Height"].is_linked
            and n.inputs["Height"].links[0].from_node == wave
        ):
            n.inputs["Distance"].default_value = 0.021
    tint = nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 0.22
    colour = bs.inputs["Base Color"]
    link(colour.links[0].from_socket, tint.inputs[1])
    link(wave.outputs["Fac"], tint.inputs[2])
    link(tint.outputs[0], colour)
    # Separate the two print surfaces in reflected light.
    for o, group, _ in parts:
        if group == "Top":
            lid = case.copy()
            lid.name = "Graphite lid"
            base = lid.node_tree.nodes.get("Principled BSDF").inputs["Base Color"]
            mix = lid.node_tree.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1
            mix.inputs[2].default_value = (1.16, 1.16, 1.16, 1)
            lid.node_tree.links.new(base.links[0].from_socket, mix.inputs[1])
            lid.node_tree.links.new(mix.outputs[0], base)
            o.data.materials[0] = lid
    # Keep the first board sharp and soften the far end of the mat.
    cam.data.lens = 85
    cam.data.dof.aperture_blades = 7
    s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    s.cycles.samples = 8 if draft else 48
    s.cycles.adaptive_threshold = 0.025
    s.view_settings.exposure = 0.35


def desktop(alloy):
    s.world.use_nodes = True
    tree = s.world.node_tree
    env = tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(
        str(
            Path(
                bpy.utils.system_resource("DATAFILES"),
                "studiolights/world/interior.exr",
            )
        )
    )
    env.image.pack()
    rot = tree.nodes.new("ShaderNodeMapping")
    rot.inputs["Rotation"].default_value.z = 1.9
    tree.links.new(
        tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"], rot.inputs[0]
    )
    tree.links.new(rot.outputs[0], env.inputs[0])
    bg = tree.nodes.get("Background")
    bg.inputs["Strength"].default_value = 0.19
    tree.links.new(env.outputs[0], bg.inputs[0])
    for o in s.objects:
        if o.type == "LIGHT":
            o.data.energy *= 0.9
    mat = material("ESD rubber", (0.19, 0.29, 0.335), 0.68)
    floor.data.materials[0] = mat
    finish(mat)
    printed = material("Printed grid", (0.255, 0.37, 0.41), 0.72)
    # Screen-printed 10 mm grid, slightly oblique to the camera.
    angle = math.radians(-11)
    for axis in range(2):
        for i in range(-16, 17):
            a = angle + axis * math.pi / 2
            pos = (-10 * i * math.sin(a), 10 * i * math.cos(a), -3.504 + axis * 0.001)
            bpy.ops.mesh.primitive_plane_add(size=1, location=pos, rotation=(0, 0, a))
            line = bpy.context.object
            line.scale = (360, 0.19 if i % 5 == 0 else 0.105, 1)
            line.data.materials.append(printed)
    # Ground snap on the rear left of the bench.
    for radius, z, h, m in [
        (7.1, -3.19, 0.62, black),
        (6.4, -2.75, 0.65, steel),
        (3.3, -2.26, 0.56, steel),
        (2.62, -1.32, 1.8, steel),
        (2.82, -0.35, 0.86, steel),
        (1.86, 0.085, 0.04, black),
    ]:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=96, radius=radius, depth=h, location=(-80, 62, z)
        )
        stud = bpy.context.object
        stud.data.materials.append(m)
        bevel(stud, min(h * 0.32, 0.25))
    # Ground symbol printed beside the snap.
    mark = material("Ground ink", (0.045, 0.085, 0.10))
    for dx, dy, w, h in [
        (0, 1.5, 0.45, 3),
        (0, 0, 6, 0.45),
        (0, -1.35, 4, 0.45),
        (0, -2.7, 2, 0.45),
    ]:
        bpy.ops.mesh.primitive_plane_add(
            size=1,
            location=(
                -68 + dx * math.cos(angle) - dy * math.sin(angle),
                60 + dy * math.cos(angle) + dx * math.sin(angle),
                -3.501,
            ),
            rotation=(0, 0, angle),
        )
        bar = bpy.context.object
        bar.scale = (w, h, 1)
        bar.data.materials.append(mark)
    for m, scale, low, high in [
        (case, 23, 0.34, 0.61),
        (steel, 26, 0.22, 0.36),
        (green, 45, 0.23, 0.42),
        (alloy, 10, 0.22, 0.45),
        (black, 55, 0.24, 0.63),
    ]:
        patina(m, scale, low, high)
    # Diagonal extrusion paths on the flat printed faces.
    tree = case.node_tree
    nodes = tree.nodes
    link = tree.links.new
    wave = nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 4.9
    wave.inputs["Distortion"].default_value = 0.16
    link(nodes.new("ShaderNodeTexCoord").outputs["Object"], wave.inputs[0])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.009
    normal = nodes.get("Principled BSDF").inputs["Normal"]
    link(normal.links[0].from_socket, bump.inputs["Normal"])
    link(wave.outputs[0], bump.inputs["Height"])
    split = nodes.new("ShaderNodeSeparateXYZ")
    link(nodes.new("ShaderNodeNewGeometry").outputs["Normal"], split.inputs[0])
    link(split.outputs["Z"], bump.inputs["Strength"])
    link(bump.outputs[0], normal)


if any(view in args for view in ("hero", "desk", "open")):
    alloy = material("Machined stainless", (0.39, 0.38, 0.36), 0.35, 0.93)
    finish(alloy)
    screw(-65, 0.17, alloy)
    screw(-105, 0.73, alloy)
if "hero" in args:
    unit(-39, -11, -38, {"Board": 0, "Base": 0, "Screws": 0})
    unit(39, 13, -38, {"Board": 0, "Base": 0, "Top": 0})
    shot("hero", 2200, 1300, 202, 39, 7)
if "desk" in args or "open" in args:
    desktop(alloy)
    electronics()
    lab_lights()
if "desk" in args:
    unit(-39, -11, -38, {"Board": 0, "Base": 0, "Screws": 0})
    unit(39, 13, -27, {"Board": 0, "Base": 0, "Top": 0})
    shot("desk", 2200, 1300, 202, 39, 7)
if "open" in args:
    unit(0, 0, 26, {"Board": 0, "Base": 0, "Screws": 0})
    shot("open", 2000, 1300, 122, 42, 5)
