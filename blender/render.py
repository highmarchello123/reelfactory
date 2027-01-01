"""Aufruf: blender -b --factory-startup -P render.py -- plan.json ausgabeordner [--scale 1.0] [--stills]

Vorhandene Frames werden übersprungen, ein abgebrochener Render läuft also weiter.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402

import generic  # noqa: E402
import lib as L  # noqa: E402
import shots  # noqa: E402


def settings(scale, samples):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = int(scale * 100)
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    sc.eevee.use_raytracing = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.compression = 25
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    try:  # Leuchtschein um Lichter
        sc.use_nodes = True
        nt = sc.node_tree
        nt.nodes.clear()
        src, glare, out = (nt.nodes.new(n) for n in ("CompositorNodeRLayers", "CompositorNodeGlare", "CompositorNodeComposite"))
        glare.glare_type = "BLOOM"
        glare.inputs["Threshold"].default_value = 1.1
        glare.inputs["Strength"].default_value = 0.45
        nt.links.new(src.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], out.inputs["Image"])
    except Exception as e:
        print("WARN ohne Leuchteffekt:", e, flush=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    plan = json.load(open(args[0], encoding="utf-8"))
    out = args[1]
    scale = float(args[args.index("--scale") + 1]) if "--scale" in args else 1.0
    stills = "--stills" in args
    fps = plan["fps"]
    total = sum(s["frames"] for s in plan["scenes"])
    done = 0
    for i, scene in enumerate(plan["scenes"]):
        folder = os.path.join(out, f"s{i:02d}")
        os.makedirs(folder, exist_ok=True)
        n = scene["frames"]
        frames = [int(n * k) for k in (0.08, 0.5, 0.92)] if stills else range(n)
        todo = [f for f in frames if not os.path.exists(os.path.join(folder, f"{f:05d}.png"))]
        done += len(frames) - len(todo)
        if not todo:
            continue
        L.reset()
        cues, dur = scene["cues"], n / fps
        if scene.get("shot") in shots.SHOTS:
            update = shots.SHOTS[scene["shot"]](cues, dur)
        else:
            update = generic.build(scene, cues, dur)
        settings(scale, plan.get("samples", 32))
        for f in todo:
            t0 = time.time()
            update(f / fps)
            tmp = os.path.join(folder, f"tmp_{f:05d}.png")
            bpy.context.scene.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            os.replace(tmp, os.path.join(folder, f"{f:05d}.png"))
            done += 1
            print(f"PROGRESS {done} {total if not stills else len(plan['scenes']) * 3} {time.time() - t0:.2f}", flush=True)
    print("RENDER_OK", flush=True)


main()
