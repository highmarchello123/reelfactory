"""Feinere Modelle: weiche Körper aus verschmolzenen Kugelketten, Autos mit Profil."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import lib as L

SKIN, DARK = "#eab99a", "#15171a"


def organic(chains, material, parent=None, voxel=0.01, smooth=6, loc=(0, 0, 0)):
    """chains: [[(punkt, radius), ...], ...] -> ein nahtloses, geglättetes Netz."""
    bm = bmesh.new()
    for chain in chains:
        pairs = list(zip(chain, chain[1:])) or [(chain[0], chain[0])]
        for (p0, r0), (p1, r1) in pairs:
            a, b = Vector(p0), Vector(p1)
            n = max(1, math.ceil((b - a).length / (min(r0, r1) * 0.3)))
            for i in range(n + 1):
                k = i / n
                bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r0 + (r1 - r0) * k,
                                           matrix=Matrix.Translation(a.lerp(b, k)))
    me = bpy.data.meshes.new("o")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    o = L.link(bpy.data.objects.new("o", me), parent)
    o.location = loc
    md = o.modifiers.new("remesh", "REMESH")
    md.mode, md.voxel_size, md.use_smooth_shade = "VOXEL", voxel, True
    s = o.modifiers.new("smooth", "SMOOTH")
    s.factor, s.iterations = 0.6, smooth
    return o


def skin():
    return L.mat(SKIN, 0.48, noise=0.05, noise_scale=14)


def hand(parent, side):
    """Eigene Hand mit Unterarm, an der Kamera befestigt (lokal: -Z vorne, Y oben)."""
    g = L.empty("hand", (side * 0.2, -0.45, -1.0), parent)
    chains = [[((0, -0.085, 0), 0.043), ((0, -0.02, 0), 0.05), ((x, 0.045, 0), 0.026)] for x in (-0.045, 0, 0.045)]
    for i, length in enumerate((0.9, 1.05, 1.0, 0.8)):
        x = (i - 1.5) * 0.037
        chains.append([((x, 0.04, 0), 0.021), ((x * 1.08, 0.04 + 0.055 * length, -0.006), 0.018),
                       ((x * 1.1, 0.04 + 0.095 * length, -0.022), 0.016),
                       ((x * 1.1, 0.04 + 0.12 * length, -0.045), 0.014)])
    chains.append([((-side * 0.04, -0.05, 0), 0.032), ((-side * 0.088, 0.002, -0.012), 0.022),
                   ((-side * 0.102, 0.045, -0.03), 0.018), ((-side * 0.098, 0.075, -0.048), 0.015)])
    organic(chains, skin(), g, voxel=0.006, smooth=4)
    nail = L.mat("#f3cdbd", 0.22)
    for i, length in enumerate((0.9, 1.05, 1.0, 0.8)):
        x = (i - 1.5) * 0.037
        L.sphere(0.009, nail, (x * 1.1, 0.04 + 0.108 * length, -0.019), (1, 1.5, 0.45), g, sub=3)
    sleeve = L.mat("#39475c", 0.9, noise=0.2, noise_scale=40, bump=0.25)
    end = (side * 0.22, -0.6, 0.16)
    organic([[((0, -0.12, 0), 0.056), ((side * 0.07, -0.27, 0.045), 0.07), (end, 0.095)]], sleeve, g, voxel=0.009)
    L.torus(0.052, 0.012, sleeve, (0, -0.105, 0), (math.pi / 2 - 0.15, 0, side * 0.25), g)
    return g


def _hair(material, head, long_hair):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=0.292)
    low = -0.17 if long_hair else -0.04
    cut = [v for v in bm.verts if (v.co.y < -0.08 and v.co.z < 0.15 - 0.6 * max(0, abs(v.co.x) - 0.17)) or v.co.z < low]
    bmesh.ops.delete(bm, geom=cut, context="VERTS")
    me = bpy.data.meshes.new("hair")
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(material)
    o = L.link(bpy.data.objects.new("hair", me), head)
    o.location = (0, 0.012, 0.012)
    s = o.modifiers.new("solid", "SOLIDIFY")
    s.thickness, s.offset = 0.03, 1
    # Pony in Strähnen
    for i in range(6):
        x = -0.16 + i * 0.064
        organic([[((x * 0.5, -0.13, 0.29), 0.045), ((x, -0.245, 0.19), 0.034), ((x * 1.25, -0.262, 0.12 + abs(x) * 0.15), 0.012)]],
                material, head, voxel=0.01, smooth=3)
    if long_hair:
        tie = L.mat("#e0527a", 0.35)
        for s in (-1, 1):
            organic([[((s * 0.27, 0.06, 0.02), 0.06), ((s * 0.37, 0.07, -0.08), 0.095), ((s * 0.38, 0.06, -0.24), 0.07),
                      ((s * 0.34, 0.04, -0.36), 0.02)]], material, head, voxel=0.012)
            L.torus(0.06, 0.018, tie, (s * 0.292, 0.063, -0.002), (0, s * math.pi / 4, 0), head)


def person(shirt, hair, scale=1.0, long_hair=False):
    """Figur, Füsse bei z=0, Blick nach -Y."""
    g = L.empty("person")
    g.scale = (scale,) * 3
    cloth = L.mat(shirt, 0.88, noise=0.1, noise_scale=30, bump=0.2)
    jeans = L.mat("#34486b", 0.85, noise=0.25, noise_scale=25, bump=0.2)
    shoe = L.mat("#c8402f", 0.35)
    for s in (-1, 1):
        organic([[((s * 0.09, 0, 0.7), 0.1), ((s * 0.115, -0.01, 0.4), 0.072), ((s * 0.12, 0, 0.11), 0.06)]], jeans, g)
        organic([[((s * 0.12, 0.02, 0.07), 0.075), ((s * 0.13, -0.11, 0.06), 0.068)]], shoe, g, voxel=0.008)
        L.cube((0.14, 0.27, 0.035), L.mat("#f2efe8", 0.5), (s * 0.127, -0.05, 0.018), parent=g, bevel=0.016)
    organic([[((0, 0, 0.72), 0.17), ((0, 0, 0.9), 0.175), ((0, 0, 1.08), 0.2), ((0, 0, 1.2), 0.15)],
             [((-0.17, 0, 1.17), 0.09), ((0.17, 0, 1.17), 0.09)]], cloth, g, voxel=0.012, smooth=10)
    L.torus(0.09, 0.022, cloth, (0, 0, 1.3), parent=g)
    L.cyl(0.075, 0.13, skin(), (0, 0, 1.33), parent=g)
    arms = []
    for s in (-1, 1):
        a = L.empty("arm", (s * 0.22, 0, 1.18), g)
        organic([[((0, 0, 0), 0.082), ((s * 0.08, 0.01, -0.24), 0.06), ((s * 0.1, -0.02, -0.45), 0.048)]], cloth, a)
        organic([[((s * 0.1, -0.025, -0.49), 0.044), ((s * 0.105, -0.035, -0.565), 0.04)],
                 [((s * 0.08, -0.06, -0.5), 0.024), ((s * 0.065, -0.085, -0.54), 0.018)]], skin(), a, voxel=0.007)
        arms.append(a)
    head = L.empty("head", (0, 0, 1.58), g)
    organic([[((0, 0, 0.02), 0.262)], [((0, -0.07, -0.09), 0.17)],
             [((-0.11, -0.13, -0.065), 0.105)], [((0.11, -0.13, -0.065), 0.105)],
             [((0, -0.255, -0.035), 0.036), ((0, -0.275, -0.05), 0.033)],
             [((-0.265, 0.01, -0.02), 0.052)], [((0.265, 0.01, -0.02), 0.052)]], skin(), head, voxel=0.012, smooth=8)
    eyes, brows = [], []
    for s in (-1, 1):
        eye = L.empty("eye", (s * 0.098, -0.238, 0.035), head)
        L.sphere(0.064, L.mat("#fbfbfb", 0.08), scale=(1, 0.62, 1.12), parent=eye)
        L.sphere(0.035, L.mat("#4a7a52" if long_hair else "#4a3020", 0.08), (0, -0.031, -0.004), (1, 0.5, 1), eye)
        L.sphere(0.019, L.mat("#050505", 0.05), (0, -0.046, -0.004), (1, 0.4, 1), eye, sub=3)
        L.sphere(0.009, L.mat("#ffffff", 0.1, emit=3), (0.013, -0.056, 0.015), parent=eye, sub=2)
        lid = [((-0.062, -0.028, 0.045), 0.009), ((0, -0.047, 0.07), 0.01), ((0.062, -0.028, 0.045), 0.009)]
        organic([lid], skin(), eye, voxel=0.005, smooth=3)
        eyes.append(eye)
        brow = L.empty("brow", (s * 0.1, -0.262, 0.145), head)
        organic([[((-0.052, 0.012, -0.006), 0.012), ((0, -0.006, 0.008), 0.014), ((0.052, 0.014, -0.004), 0.009)]],
                L.mat(hair, 0.7), brow, voxel=0.006, smooth=2)
        brows.append(brow)
        L.sphere(0.04, L.mat("#e8897a", 0.6, alpha=0.3), (s * 0.145, -0.214, -0.062), (1, 0.25, 0.7), head, sub=3)
    mouth = L.sphere(0.045, L.mat("#7a2a30", 0.35), (0, -0.244, -0.115), (1.3, 0.35, 0.35), head)
    _hair(L.mat(hair, 0.42, noise=0.25, noise_scale=18), head, long_hair)
    return {"root": g, "head": head, "eyes": eyes, "brows": brows, "mouth": mouth, "arms": arms}


def teddy(loc, parent=None):
    g = L.empty("bear", loc, parent)
    fur = L.mat("#a9733e", 0.97, noise=0.2, noise_scale=60, bump=0.7)
    pale = L.mat("#dcb98a", 0.95, bump=0.4, noise_scale=60)
    organic([[((0, 0, -0.02), 0.09), ((0, 0, 0.04), 0.075)], [((0, -0.005, 0.15), 0.082)],
             [((-0.06, 0, 0.215), 0.034)], [((0.06, 0, 0.215), 0.034)],
             [((-0.065, -0.02, 0.05), 0.033), ((-0.12, -0.05, 0.0), 0.028)],
             [((0.065, -0.02, 0.05), 0.033), ((0.12, -0.05, 0.0), 0.028)],
             [((-0.045, -0.03, -0.08), 0.038), ((-0.07, -0.1, -0.1), 0.036)],
             [((0.045, -0.03, -0.08), 0.038), ((0.07, -0.1, -0.1), 0.036)]], fur, g, voxel=0.007, smooth=3)
    L.sphere(0.036, pale, (0, -0.072, 0.135), (1.1, 0.8, 0.85), g, sub=3)
    L.sphere(0.055, pale, (0, -0.072, 0.005), (1, 0.4, 1.1), g, sub=3)
    for s in (-1, 1):
        L.sphere(0.012, L.mat(DARK, 0.05), (s * 0.03, -0.074, 0.175), parent=g, sub=3)
    L.sphere(0.012, L.mat(DARK, 0.2), (0, -0.104, 0.148), parent=g, sub=3)
    return g


def prism(points, width, material, parent, bevel):
    """Seitenprofil (y, z) in die Breite ziehen und Kanten runden."""
    bm = bmesh.new()
    a = [bm.verts.new((-width / 2, y, z)) for y, z in points]
    b = [bm.verts.new((width / 2, y, z)) for y, z in points]
    n = len(points)
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(n):
        bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("prism")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    me.shade_smooth()
    o = L.link(bpy.data.objects.new("prism", me), parent)
    md = o.modifiers.new("bevel", "BEVEL")
    md.width, md.segments, md.limit_method = bevel, 5, "ANGLE"
    md.harden_normals = True
    return o


def car(color, loc, rot=0.0):
    g = L.empty("car", loc)
    g.rotation_euler.z = rot
    paint = L.mat(color, 0.16, 0.55)
    glass = L.mat("#122438", 0.03, 0.85)
    black = L.mat(DARK, 0.55)
    chrome = L.mat("#d7dbe0", 0.12, 1.0)
    prism([(-1.82, 0.42), (-1.86, 0.88), (-1.6, 1.0), (-0.9, 1.04), (0.85, 1.0), (1.55, 0.88), (1.86, 0.72),
           (1.84, 0.4), (1.5, 0.32), (-1.5, 0.32)], 1.76, paint, g, 0.16)
    prism([(-1.22, 0.98), (-0.82, 1.5), (-0.45, 1.6), (0.25, 1.58), (0.95, 0.98)], 1.5, paint, g, 0.12)
    prism([(-1.08, 1.04), (-0.74, 1.46), (-0.16, 1.5), (-0.16, 1.04)], 1.54, glass, g, 0.04)
    prism([(-0.06, 1.04), (-0.06, 1.5), (0.22, 1.48), (0.8, 1.04)], 1.54, glass, g, 0.04)
    for s in (-1, 1):  # Scheiben hinten und vorne
        prism([(-1.19, 1.06), (-0.84, 1.5), (-0.8, 1.47), (-1.14, 1.05)] if s < 0 else
              [(0.9, 1.05), (0.28, 1.55), (0.24, 1.52), (0.85, 1.04)], 1.3, glass, g, 0.01)
    for sx in (-1, 1):
        for y in (-1.18, 1.18):
            L.cyl(0.43, 0.06, black, (sx * 0.875, y, 0.38), (0, math.pi / 2, 0), g, bevel=0.02)
            L.cyl(0.36, 0.26, L.mat("#0d0e10", 0.8), (sx * 0.84, y, 0.36), (0, math.pi / 2, 0), g, bevel=0.09)
            L.cyl(0.22, 0.03, chrome, (sx * 0.975, y, 0.36), (0, math.pi / 2, 0), g, bevel=0.012)
            for k in range(5):
                a = k / 5 * math.tau
                L.cube((0.03, 0.06, 0.17), black, (sx * 0.992, y + math.sin(a) * 0.11, 0.36 + math.cos(a) * 0.11),
                       (-a, 0, 0), g, bevel=0.012)
            L.cyl(0.055, 0.05, chrome, (sx * 0.995, y, 0.36), (0, math.pi / 2, 0), g)
        L.cube((0.2, 0.12, 0.13), paint, (sx * 0.96, 0.7, 1.08), parent=g, bevel=0.045)
        L.cube((0.04, 0.2, 0.04), chrome, (sx * 0.89, -0.35, 0.86), parent=g, bevel=0.015)
        L.cube((0.42, 0.07, 0.14), L.mat("#ff2a1c", 0.2, emit=4), (sx * 0.56, -1.87, 0.76), parent=g, bevel=0.03)
        L.cube((0.38, 0.07, 0.13), L.mat("#fff3c8", 0.2, emit=5), (sx * 0.55, 1.86, 0.62), parent=g, bevel=0.04)
    L.cube((0.52, 0.03, 0.13), L.mat("#eef1f4", 0.4), (0, -1.89, 0.66), parent=g, bevel=0.01)
    L.cube((1.7, 0.12, 0.17), black, (0, -1.83, 0.42), parent=g, bevel=0.05)
    L.cube((1.7, 0.12, 0.17), black, (0, 1.82, 0.4), parent=g, bevel=0.05)
    return g
