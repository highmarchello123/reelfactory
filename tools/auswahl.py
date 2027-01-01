"""Vorschaubilder der Vorschläge: blender -b --factory-startup -P auswahl.py -- ausgabeordner [KÜRZEL ...]"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import bibliothek as B  # noqa: E402
import lib as L  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
out, kuerzel = args[0], args[1:] or list(B.AUSWAHL)
for key in kuerzel:
    name, art, werte = B.AUSWAHL[key]
    L.reset()
    L.world("#8fa6c8", "#e9e3da", 0.75)
    root = B.baue(art, **werte)
    root.rotation_euler.z = {"auto": math.radians(-130), "haus": math.radians(22), "figur": math.radians(14)}[art]
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in [root, *root.children_recursive]:
        if o.type in ("MESH", "CURVE"):
            e = o.evaluated_get(deps)
            pts += [e.matrix_world @ Vector(c) for c in e.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    mitte, gross = (lo + hi) / 2, max(hi.x - lo.x, hi.z - lo.z)
    L.mesh_obj("boden", [(-60, -60, lo.z), (60, -60, lo.z), (60, 60, lo.z), (-60, 60, lo.z)], [(0, 1, 2, 3)],
               L.mat("#b9b4ac", 0.9), smooth=False)
    L.sun((-0.5, -0.8, 0.7), 2.4, "#fff0dc", 6)
    L.area((gross, -gross, gross), mitte, 12 * gross ** 2, gross, "#cfe0ff")
    cam = L.camera(85, None)
    abstand = gross * 85 / 36 * 1.22 + (hi.y - lo.y) / 2
    hoehe = {"auto": 0.28, "haus": 0.16, "figur": 0.07}[art]
    L.aim(cam, (mitte.x, mitte.y - abstand, mitte.z + abstand * hoehe), mitte)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x = sc.render.resolution_y = 700
    sc.eevee.taa_render_samples = 48
    sc.eevee.use_raytracing = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.filepath = os.path.join(out, key + ".png")
    bpy.ops.render.render(write_still=True)
    print("FERTIG", key)
