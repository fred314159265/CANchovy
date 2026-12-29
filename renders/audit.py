"""Inspect the active Blender scene in the saved lab views."""

import bpy
from mathutils import Vector

scene = bpy.context.scene
meshes = [o for o in scene.objects if not o.hide_render and o.type == "MESH"]
print("Visible mesh faces before modifiers", sum(len(o.data.polygons) for o in meshes))
lights = [o.data for o in scene.objects if o.type == "LIGHT" and not o.hide_render]
flat = [
    m.name for m in bpy.data.materials if m.node_tree and len(m.node_tree.nodes) <= 2
]
sharp = [o.name for o in meshes if len(o.data.polygons) == 6 and not o.modifiers]
print("Simple materials", flat, "unbevelled boxes", sharp)
gaps = []
for o in meshes:
    if o.name.startswith("Base"):
        p = min((o.matrix_world @ v.co for v in o.data.vertices), key=lambda v: v.z)
        hit, loc, *_ = scene.ray_cast(
            bpy.context.evaluated_depsgraph_get(), p - Vector((0, 0, 0.001)), (0, 0, -1)
        )
        gaps.append(round(p.z - loc.z, 4) if hit else float("inf"))
print("Base clearances (mm)", gaps)
checks = {
    "contact": bool(gaps) and all(0 <= g <= 0.02 for g in gaps),
    "area lights": bool(lights)
    and all(l.type == "AREA" and l.size > 0 for l in lights),
    "camera": scene.camera.data.dof.use_dof
    and scene.view_settings.view_transform == "AgX",
    "box bevels": not sharp,
    "material variation": not flat,
}
print(checks)
if not all(checks.values()):
    raise RuntimeError("Lab view needs review")
