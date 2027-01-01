"""Bausteine für die Blender-Szenen: Materialien, Meshes, Licht, Kamera, Easing."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

_MATS = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()


def rgb(hexstr):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = hexstr.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


def mat(color, rough=0.5, metal=0.0, emit=0.0, alpha=1.0, noise=0.0, noise_scale=8.0, bump=0.0):
    key = (color, rough, metal, emit, alpha, noise, noise_scale, bump)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(f"m{len(_MATS)}")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    base = rgb(color)
    p.inputs["Base Color"].default_value = base
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = base
        p.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        p.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    if noise or bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 6
        nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
        if noise:
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            e = ramp.color_ramp.elements
            e[0].position, e[1].position = 0.3, 0.7
            e[0].color = tuple(c * (1 - noise) for c in base[:3]) + (1,)
            e[1].color = tuple(min(1, c * (1 + noise)) for c in base[:3]) + (1,)
            nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
        if bump:
            b = nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = bump
            b.inputs["Distance"].default_value = 0.05
            nt.links.new(tex.outputs["Fac"], b.inputs["Height"])
            nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    _MATS[key] = m
    return m


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def empty(name="grp", loc=(0, 0, 0), parent=None):
    o = link(bpy.data.objects.new(name, None), parent)
    o.location = loc
    return o


def mesh_obj(name, verts, faces, material=None, parent=None, smooth=True, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.shade_smooth()
    if material:
        me.materials.append(material)
    o = link(bpy.data.objects.new(name, me), parent)
    o.location = loc
    return o


def _from_bm(bm, material, parent, loc, rot, scale, smooth, bevel=0.0):
    me = bpy.data.meshes.new("p")
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_auto_smooth() if hasattr(me, "shade_auto_smooth") else me.shade_smooth()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(35))
    if material:
        me.materials.append(material)
    o = link(bpy.data.objects.new("p", me), parent)
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, 3, "ANGLE"
    return o


def cube(size, material, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, bevel=0.02):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    return _from_bm(bm, material, parent, loc, rot, (1, 1, 1), False, bevel)


def cyl(radius, depth, material, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, radius2=None, segments=48, bevel=0.01):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                          radius2=radius if radius2 is None else radius2, depth=depth)
    return _from_bm(bm, material, parent, loc, rot, (1, 1, 1), True, bevel)


def sphere(radius, material, loc=(0, 0, 0), scale=(1, 1, 1), parent=None, sub=4, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=radius)
    return _from_bm(bm, material, parent, loc, rot, scale, True)


def tube(points, radius, material, parent=None):
    cu = bpy.data.curves.new("c", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radius, 6, True
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (*p, 1)
    cu.materials.append(material)
    return link(bpy.data.objects.new("c", cu), parent)


def torus(R, r, material, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    pts_u, pts_v = 64, 16
    verts, faces = [], []
    for i in range(pts_u):
        a = i / pts_u * math.tau
        for j in range(pts_v):
            b = j / pts_v * math.tau
            verts.append(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
    for i in range(pts_u):
        for j in range(pts_v):
            a, b = i * pts_v + j, ((i + 1) % pts_u) * pts_v + j
            c, d = ((i + 1) % pts_u) * pts_v + (j + 1) % pts_v, i * pts_v + (j + 1) % pts_v
            faces.append((a, b, c, d))
    o = mesh_obj("torus", verts, faces, material, parent, loc=loc)
    o.rotation_euler = rot
    return o


def lathe(profile, material, segments=96, parent=None, rib=None):
    """Rotationskörper aus (radius, z)-Profil."""
    verts, faces = [], []
    for r, z in profile:
        for i in range(segments):
            a = i / segments * math.tau
            k = 1 + (rib(a, z) if rib else 0)
            verts.append((r * k * math.cos(a), r * k * math.sin(a), z))
    for j in range(len(profile) - 1):
        for i in range(segments):
            n = (i + 1) % segments
            faces.append((j * segments + i, j * segments + n, (j + 1) * segments + n, (j + 1) * segments + i))
    o = mesh_obj("lathe", verts, faces, material, parent)
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def grass(material, count, radius, height=0.16, seed=1, keep=None):
    """Ein einziges Mesh aus vielen Halmen: billig zu rendern."""
    rnd = random.Random(seed)
    verts, faces = [], []
    for _ in range(count):
        x, y = rnd.uniform(-radius, radius), rnd.uniform(-radius, radius)
        if keep and not keep(x, y):
            continue
        h, w = height * rnd.uniform(0.5, 1.4), 0.012
        a = rnd.uniform(0, math.tau)
        dx, dy = math.cos(a) * w, math.sin(a) * w
        lx, ly = rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06)
        n = len(verts)
        verts += [(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + lx, y + ly, h)]
        faces.append((n, n + 1, n + 2))
    return mesh_obj("grass", verts, faces, material, smooth=False)


def blob(material, loc, radius, seed=0, rough=0.25, parent=None):
    """Unregelmässige Kugel für Büsche und Steine."""
    o = sphere(radius, material, loc=loc, sub=4, parent=parent)
    rnd = random.Random(seed)
    waves = [(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized(),
              rnd.uniform(3, 9), rnd.uniform(0, 6)) for _ in range(6)]
    for v in o.data.vertices:
        d = v.co.normalized()
        k = sum(math.sin(d.dot(a) * f / 1 + p) for a, f, p in waves) / 6
        v.co *= 1 + rough * k * 2
    return o


def foliage(material, center, radius, count, seed=0, leaf=0.09):
    rnd = random.Random(seed)
    verts, faces = [], []
    for _ in range(count):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * radius * rnd.uniform(0.7, 1.05)
        p = Vector(center) + d
        rot = Matrix.Rotation(rnd.uniform(0, 6.3), 3, "Z") @ Matrix.Rotation(rnd.uniform(-1, 1), 3, "X")
        n = len(verts)
        for q in ((-leaf, 0, 0), (0, leaf * 0.5, 0.02), (leaf, 0, 0), (0, -leaf * 0.5, 0.02)):
            verts.append(tuple(p + rot @ Vector(q)))
        faces.append((n, n + 1, n + 2, n + 3))
    return mesh_obj("foliage", verts, faces, material, smooth=False)


def world(top, horizon, strength=1.0):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[1].position = 0.0, 0.5
    e[0].color, e[1].color = rgb(horizon), rgb(top)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength


def sun(direction, energy, color="#fff0d8", angle=3.0):
    li = bpy.data.lights.new("sun", "SUN")
    li.energy, li.color, li.angle = energy, rgb(color)[:3], math.radians(angle)
    o = link(bpy.data.objects.new("sun", li))
    o.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()
    return o


def area(loc, target, energy, size=2.0, color="#ffffff"):
    li = bpy.data.lights.new("area", "AREA")
    li.energy, li.size, li.color = energy, size, rgb(color)[:3]
    o = link(bpy.data.objects.new("area", li))
    o.location = loc
    o.rotation_euler = (Vector(loc) - Vector(target)).to_track_quat("Z", "Y").to_euler()
    return o


def camera(lens=45, fstop=2.8):
    cam = bpy.data.cameras.new("cam")
    cam.lens = lens
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    cam.dof.use_dof = fstop is not None
    if fstop:
        cam.dof.aperture_fstop = fstop
    o = link(bpy.data.objects.new("cam", cam))
    bpy.context.scene.camera = o
    return o


def aim(cam, pos, target, roll=0.0):
    pos, target = Vector(pos), Vector(target)
    cam.location = pos
    q = (pos - target).to_track_quat("Z", "Y")
    cam.rotation_euler = (q.to_matrix() @ Matrix.Rotation(roll, 3, "Z")).to_euler()
    cam.data.dof.focus_distance = (target - pos).length


# ---- Easing ----
def clamp(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def out_back(x, s=2.2):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def lerp(a, b, t):
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t
