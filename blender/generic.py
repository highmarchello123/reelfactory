"""Deklarative Einstellung für neue Themen: Das Sprachmodell liefert nur Daten, nie Code.

scene["objects"] = [{"shape": "cube|cylinder|cone|sphere|torus", "size": [x,y,z], "pos": [x,y,z],
                     "rot": [grad,grad,grad], "color": "#rrggbb", "metal": 0..1, "rough": 0..1,
                     "anim": "none|pop|spin|bob|drop", "cue": Zeilennummer}]
"""
import math

import lib as L
import sets as S

SHAPES = ("cube", "cylinder", "cone", "sphere", "torus")
ANIMS = ("none", "pop", "spin", "bob", "drop")
CAMERAS = ("orbit", "push", "pull", "static")


def _studio():
    L.world("#2b3350", "#11131c", 0.8)
    L.sun((-0.5, -0.7, 0.7), 2.2)
    L.area((3, -3, 3), (0, 0, 1), 220, 2.5, "#ffe4c4")
    L.area((-3, -1, 2), (0, 0, 1), 90, 2.0, "#8fb4ff")
    L.area((0, 2.5, 3), (0, 0, 1), 160, 1.5, "#ff8fd0")
    L.mesh_obj("floor", [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)],
               L.mat("#262b3a", 0.35, 0.2))


def _make(o):
    m = L.mat(o.get("color", "#cccccc"), float(o.get("rough", 0.45)), float(o.get("metal", 0.0)))
    sx, sy, sz = (max(0.02, min(4.0, float(v))) for v in o.get("size", [0.5, 0.5, 0.5]))
    g = L.empty()
    shape = o.get("shape", "cube")
    if shape == "cube":
        L.cube((sx, sy, sz), m, parent=g, bevel=min(sx, sy, sz) * 0.12)
    elif shape in ("cylinder", "cone"):
        c = L.cyl(sx / 2, sz, m, parent=g, radius2=0.0 if shape == "cone" else None, bevel=0.02)
        c.scale.y = sy / sx
    elif shape == "sphere":
        L.sphere(0.5, m, scale=(sx, sy, sz), parent=g)
    else:
        L.torus(sx / 2, sz / 2, m, parent=g)
    return g


def build(scene, cues, dur):
    setting = scene.get("set", "studio")
    water = None
    if setting == "garden":
        S.garden()
    elif setting == "underwater":
        water = S.underwater()
    elif setting == "pond":
        water = S.pond()
    else:
        _studio()
    items = []
    for o in scene.get("objects", [])[:40]:
        g = _make(o)
        pos = [max(-4.0, min(4.0, float(v))) for v in o.get("pos", [0, 0, 0.5])]
        rot = [math.radians(float(v)) for v in o.get("rot", [0, 0, 0])]
        cue = int(o.get("cue", 0))
        items.append((g, pos, rot, o.get("anim", "none"), cues[min(max(cue, 0), len(cues) - 1)]))
    cam = L.camera(45, 2.8)
    move = scene.get("camera_move", "orbit")

    def update(t):
        if water:
            water(t)
        for g, pos, rot, anim, start in items:
            g.location, g.rotation_euler, s = pos, rot, 1.0
            if anim in ("pop", "drop"):
                k = (t - start) / 0.4
                if k <= 0:
                    s = 0.0
                elif anim == "pop":
                    s = L.out_back(k)
                else:
                    g.location.z = pos[2] + (1 - L.clamp(k) ** 2) * 2.5
            elif anim == "spin":
                g.rotation_euler = (rot[0], rot[1], rot[2] + t * 2.5)
            elif anim == "bob":
                g.location.z = pos[2] + math.sin(t * 2.2 + pos[0]) * 0.12
            g.scale = (s, s, s)
        k = L.smooth(t / dur)
        ang, dist, z = 0.0, 6.0, 2.0
        if move == "orbit":
            ang = L.lerp(-0.6, 0.6, k)
        elif move == "push":
            dist = L.lerp(7.5, 4.6, k)
        elif move == "pull":
            dist = L.lerp(4.6, 7.5, k)
        L.aim(cam, (math.sin(ang) * dist, -math.cos(ang) * dist, z), (0, 0, 1.0))

    return update
