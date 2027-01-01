"""Kulissen und Figuren. Jede Funktion baut Objekte und gibt Animationshilfen zurück."""
import math
import random

import lib as L

WOOD, LEAF, DARK = "#9a6b42", "#4d8a2f", "#1c2226"


def garden():
    L.world("#4d8fd6", "#cfe6f5", 0.75)
    L.sun((-0.55, -0.6, 0.75), 3.6)
    L.area((3, -3, 2.5), (0, 0, 1), 60, 3, "#cfe0ff")
    L.mesh_obj("ground", [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)],
               L.mat("#46702a", 0.95, noise=0.45, noise_scale=1.3, bump=0.6))
    for color, seed in (("#5c9632", 1), ("#7cae3e", 2), ("#467a28", 3)):
        L.grass(L.mat(color, 0.8), 5000, 5.5, seed=seed, keep=lambda x, y: x * x + y * y > 0.75 and y < 2.1)
    # Hauswand aus Brettern, Fenster, Regenrohr
    for i in range(34):
        tone = ("#d9c3a0", "#d2bb97", "#dfcaa9")[i % 3]
        L.cube((0.31, 0.12, 4.6), L.mat(tone, 0.75, noise=0.15, noise_scale=3, bump=0.3),
               (-5.2 + i * 0.32, 2.35, 2.3), bevel=0.018)
    L.cube((1.3, 0.1, 1.2), L.mat("#f4f1ea", 0.5), (-1.75, 2.24, 2.35))
    L.cube((1.1, 0.06, 1.0), L.mat("#3b6a8c", 0.08, 0.6), (-1.75, 2.19, 2.35))
    for dx, sx, sz in ((0, 0.05, 1.0), (0, 1.1, 0.05)):
        L.cube((sx, 0.05, sz), L.mat("#f4f1ea", 0.5), (-1.75 + dx, 2.14, 2.35))
    zinc = L.mat("#8d979c", 0.35, 0.9, noise=0.2, noise_scale=5)
    L.tube([(0.75, 2.2, 4.6), (0.75, 2.2, 2.2), (0.6, 1.5, 1.85), (0.25, 0.3, 1.75), (0.2, 0.22, 1.58)], 0.07, zinc)
    for z in (2.4, 3.6):
        L.torus(0.085, 0.018, zinc, (0.75, 2.2, z))
    rnd = random.Random(7)
    for i, (x, y, r) in enumerate(((-2.2, 1.6, 0.6), (2.0, 1.7, 0.75), (-3.4, 0.8, 0.5), (3.3, 0.6, 0.55), (1.35, 2.0, 0.4))):
        L.blob(L.mat("#2f5a1e", 0.9), (x, y, r * 0.6), r * 0.75, seed=i)
        L.foliage(L.mat(LEAF, 0.6), (x, y, r * 0.65), r, 700, seed=i)
    # Blumen und Steine
    for i in range(46):
        x, y = rnd.uniform(-3, 3), rnd.uniform(-2.5, 1.9)
        if x * x + y * y < 1.0:
            continue
        h = rnd.uniform(0.14, 0.3)
        L.cyl(0.008, h, L.mat("#3f7a26", 0.8), (x, y, h / 2), segments=6, bevel=0)
        col = rnd.choice(("#f2d13c", "#e8506a", "#ffffff", "#8f6ad8"))
        for k in range(6):
            a = k / 6 * math.tau
            L.sphere(0.026, L.mat(col, 0.5), (x + math.cos(a) * 0.028, y + math.sin(a) * 0.028, h), (1, 1, 0.35), sub=2)
        L.sphere(0.018, L.mat("#e0a020", 0.6), (x, y, h + 0.008), sub=2)
    stone = L.mat("#8b8880", 0.9, noise=0.3, noise_scale=7, bump=0.5)
    for i in range(11):
        a = i / 11 * math.tau
        o = L.blob(stone, (math.cos(a) * 0.72, math.sin(a) * 0.72, 0.01), 0.17, seed=20 + i, rough=0.12)
        o.scale = (1, 1, 0.35)


def pond():
    garden_world = ("#4d8fd6", "#cfe6f5")
    L.world(*garden_world, 0.75)
    L.sun((-0.5, -0.5, 0.7), 3.6)
    L.area((3, -3, 2.5), (0, 0, 0.5), 70, 3, "#cfe0ff")
    R = 2.4
    grassm = L.mat("#46702a", 0.95, noise=0.45, noise_scale=1.3, bump=0.6)
    n, verts, faces = 64, [], []
    for i in range(n):
        a = i / n * math.tau
        verts += [(math.cos(a) * R, math.sin(a) * R, 0), (math.cos(a) * 30, math.sin(a) * 30, 0)]
    for i in range(n):
        j = (i + 1) % n
        faces.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    L.mesh_obj("ring", verts, faces, grassm, smooth=False)
    for color, seed in (("#5c9632", 4), ("#7cae3e", 5)):
        L.grass(L.mat(color, 0.8), 6000, 6, seed=seed, keep=lambda x, y: x * x + y * y > (R + 0.2) ** 2)
    stone = L.mat("#8b8880", 0.9, noise=0.3, noise_scale=7, bump=0.5)
    for i in range(30):
        a = i / 30 * math.tau
        o = L.blob(stone, (math.cos(a) * R, math.sin(a) * R, 0.03), 0.28, seed=i, rough=0.14)
        o.scale = (1, 1, 0.55)
    water = L.mesh_obj("water", *_grid(R, 90), L.mat("#1f6f86", 0.04, 0.35, alpha=0.88, bump=0.5, noise_scale=3.0))
    water.location.z = 0.0
    for i, (x, y, r) in enumerate(((-3.4, 2.6, 0.9), (3.0, 3.2, 1.1), (0.2, 4.2, 1.2), (-4.6, 0.4, 0.8), (4.6, 0.6, 0.8))):
        L.blob(L.mat("#2f5a1e", 0.9), (x, y, r * 0.6), r * 0.75, seed=i)
        L.foliage(L.mat(LEAF, 0.6), (x, y, r * 0.65), r, 800, seed=i, leaf=0.11)
    for i, (x, y) in enumerate(((-1.5, -0.6), (1.6, 0.7), (1.3, -1.2), (-1.2, 1.4))):
        L.cyl(0.22, 0.012, L.mat("#3f8a3a", 0.6), (x, y, 0.035), segments=24)
        if i % 2 == 0:
            L.sphere(0.07, L.mat("#f3a6c0", 0.5), (x, y, 0.08), (1, 1, 0.7))
    base = [v.co.copy() for v in water.data.vertices]

    def waves(t, impact=None):
        for v, b in zip(water.data.vertices, base):
            z = 0.012 * math.sin(b.x * 4 + t * 2.4) + 0.010 * math.sin(b.y * 5 - t * 3)
            if impact is not None and t > impact:
                age, d = t - impact, math.hypot(b.x, b.y)
                front = age * 2.2
                z += 0.16 * math.exp(-age * 1.1) * math.exp(-((d - front) ** 2) * 5) * math.cos((d - front) * 11)
            v.co.z = z
        water.data.update()

    return waves


def _grid(R, n):
    verts, faces = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = i / n * 2 - 1, j / n * 2 - 1
            # Quadrat auf Kreisscheibe abbilden
            verts.append((R * u * math.sqrt(1 - v * v / 2), R * v * math.sqrt(1 - u * u / 2), 0))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + 1, a + n + 2, a + n + 1))
    return verts, faces


def underwater():
    L.world("#0f5673", "#041b2b", 1.0)
    L.sun((-0.2, -0.35, 0.9), 2.6, "#bfefff", 8)
    L.area((2.5, -3.0, 2.5), (0, 0, 1.2), 130, 2.5, "#8fd8ff")
    L.area((-3.0, 1.0, 3.0), (0, 0, 1.2), 90, 2.0, "#3fb0c8")
    sand = L.mat("#4f6a62", 0.95, noise=0.35, noise_scale=1.5, bump=0.9)
    L.mesh_obj("sand", [(-30, -30, -1.5), (30, -30, -1.5), (30, 30, -1.5), (-30, 30, -1.5)], [(0, 1, 2, 3)], sand)
    rnd = random.Random(3)
    rock = L.mat("#3d4f55", 0.9, noise=0.4, noise_scale=4, bump=0.8)
    for i in range(26):
        x, y = rnd.uniform(-7, 7), rnd.uniform(0.6, 9)
        L.blob(rock, (x, y + 2, -1.4), rnd.uniform(0.15, 0.7), seed=i, rough=0.18)
    weeds = []
    for i in range(70):
        x, y = rnd.uniform(-6, 6), rnd.uniform(3.0, 9)
        g = L.empty(loc=(x, y, -1.5))
        h = rnd.uniform(0.3, 1.25)
        pts = [(math.sin(k * 0.9 + i) * 0.07, 0, h * k / 7) for k in range(8)]
        L.tube(pts, 0.055, L.mat(rnd.choice(("#1f7a4d", "#2f9a56", "#16603f")), 0.6), g)
        weeds.append((g, rnd.uniform(0, 6)))
    fish = []
    for i in range(16):
        g = L.empty()
        col = rnd.choice(("#ff8a2a", "#ffd23c", "#ff5a7a", "#6ad0ff"))
        L.sphere(0.13, L.mat(col, 0.35, emit=0.15), scale=(1.5, 0.55, 0.9), parent=g)
        tail = L.mesh_obj("tail", [(0, 0, 0), (-0.15, 0, 0.11), (-0.15, 0, -0.11)], [(0, 1, 2)],
                          L.mat(col, 0.4, emit=0.15), g, smooth=False, loc=(-0.17, 0, 0))
        for s in (-1, 1):
            L.sphere(0.028, L.mat("#ffffff", 0.2), (0.11, s * 0.062, 0.03), parent=g, sub=3)
            L.sphere(0.015, L.mat(DARK, 0.1), (0.125, s * 0.083, 0.032), parent=g, sub=2)
        fish.append((g, tail, rnd.uniform(-4, 4), rnd.uniform(0.3, 4.0), rnd.uniform(0.2, 2.8), rnd.uniform(0.25, 0.7), rnd.uniform(0, 6)))
    bub = L.mat("#dff8ff", 0.05, 0.3, emit=0.5, alpha=0.35)
    ambient = [(L.sphere(rnd.uniform(0.012, 0.04), bub, sub=2), rnd.uniform(-3, 3), rnd.uniform(-1, 4),
                rnd.uniform(0, 4), rnd.uniform(0.3, 0.9)) for _ in range(90)]
    ray = L.mat("#7fe6ff", 1.0, emit=0.6, alpha=0.018)
    for i in range(5):
        L.cyl(0.08, 7, ray, (-3 + i * 1.5, 3.5 + (i % 2), 2.4), (0, math.radians(22), 0), radius2=0.5, segments=24, bevel=0)

    def update(t):
        for g, ph in weeds:
            g.rotation_euler = (math.sin(t * 1.3 + ph) * 0.12, math.sin(t * 1.7 + ph) * 0.2, 0)
        for g, tail, x0, y, z, sp, ph in fish:
            g.location = ((x0 + t * sp + 4) % 8 - 4, y, z + math.sin(t * 2 + ph) * 0.08)
            tail.rotation_euler.z = math.sin(t * 11 + ph) * 0.5
        for o, x, y, z, v in ambient:
            o.location = (x + math.sin(t * 2 + z * 5) * 0.04, y, (z + v * t) % 4 - 0.3)

    return update


def barrel():
    """Regentonne, deren Anbauteile zum U-Boot einzeln eingeblendet werden können.

    Tonne steht entlang +Z. Im liegenden Zustand zeigt +Z (Deckel) nach vorn (+X der Szene)
    und die lokale -X-Seite nach oben. Die Kamera schaut von -Y.
    """
    root = L.empty("barrel")
    body = L.empty("body", parent=root)
    green = L.mat("#2e6b45", 0.42, noise=0.18, noise_scale=2.5, bump=0.12)
    black = L.mat("#22272a", 0.5, noise=0.2, noise_scale=12)
    brass = L.mat("#c99b3f", 0.28, 1.0, noise=0.2, noise_scale=20)
    steel = L.mat("#aeb8be", 0.3, 1.0)
    red = L.mat("#c73a2e", 0.4)
    prof = [(0.02, 0.0), (0.46, 0.0), (0.50, 0.04)]
    for i in range(41):
        z = 0.06 + i / 40 * 1.28
        prof.append((0.50 + 0.085 * math.sin(math.pi * i / 40), z))
    prof += [(0.50, 1.38), (0.47, 1.40), (0.02, 1.40)]
    L.lathe(prof, green, parent=body, rib=lambda a, z: 0.006 * max(0, math.cos(a * 16)) ** 6)
    for z, r in ((0.05, 0.512), (0.38, 0.567), (1.02, 0.567), (1.35, 0.514)):
        L.torus(r, 0.028, black, (0, 0, z), parent=body)
    L.cyl(0.47, 0.06, black, (0, 0, 1.42), parent=body, bevel=0.02)
    L.cyl(0.09, 0.05, black, (0, 0, 1.47), parent=body)

    # Zapfhahn (vorne unten, zur Kamera)
    tap = L.empty("tap", (0.0, -0.53, 0.24), body)
    L.cyl(0.075, 0.04, brass, (0, -0.005, 0), (math.pi / 2, 0, 0), tap)
    L.cyl(0.04, 0.16, brass, (0, -0.08, 0), (math.pi / 2, 0, 0), tap)
    L.tube([(0, -0.15, 0), (0, -0.19, -0.02), (0, -0.2, -0.09)], 0.032, brass, tap)
    L.cyl(0.018, 0.09, brass, (0, -0.1, 0.06), parent=tap)
    handle = L.cube((0.15, 0.035, 0.028), red, (0, -0.1, 0.11), parent=tap, bevel=0.012)

    # Bullaugen mit Kapitän-Ente
    port = L.empty("port", (0.0, -0.575, 0.86), body)
    L.torus(0.2, 0.04, brass, rot=(math.pi / 2, 0, 0), parent=port)
    for i in range(8):
        a = i / 8 * math.tau
        L.sphere(0.022, steel, (math.cos(a) * 0.2, -0.04, math.sin(a) * 0.2), parent=port, sub=2)
    L.cyl(0.19, 0.02, L.mat("#0b2430", 0.1, 0.4), (0, 0.0, 0), (math.pi / 2, 0, 0), port, bevel=0)
    duck = L.empty("duck", (0, -0.035, -0.02), port)
    yellow = L.mat("#ffcc1f", 0.35, emit=0.35)
    L.sphere(0.085, yellow, (0, 0, -0.06), (1.25, 0.35, 0.8), duck)
    L.sphere(0.072, yellow, (0.025, -0.005, 0.035), (1, 0.4, 1), duck)
    L.sphere(0.035, L.mat("#ff7a1a", 0.35, emit=0.3), (0.1, -0.02, 0.02), (1.35, 0.5, 0.55), duck)
    L.sphere(0.013, L.mat(DARK, 0.1), (0.045, -0.038, 0.058), parent=duck, sub=2)
    L.cyl(0.062, 0.035, L.mat("#f4f6f8", 0.4), (0.02, -0.005, 0.105), parent=duck)
    L.cyl(0.066, 0.012, L.mat("#16307a", 0.4), (0.025, -0.01, 0.092), parent=duck)
    L.torus(0.19, 0.006, L.mat("#dff6ff", 0.05, emit=0.4), (0, -0.045, 0), (math.pi / 2, 0, 0), port)
    # Anbauten ragen im liegenden Zustand nach oben: lokal -X
    side = (0, -math.pi / 2, 0)
    turret = L.empty("turret", (-0.55, 0, 0.72), body)
    L.cyl(0.24, 0.34, green, (-0.14, 0, 0), side, turret, bevel=0.05)
    L.torus(0.25, 0.028, black, (-0.31, 0, 0), side, turret)
    L.cyl(0.18, 0.05, brass, (-0.34, 0, 0), side, turret, bevel=0.02)
    L.torus(0.07, 0.014, red, (-0.4, 0, 0), side, turret)
    scope = L.empty("scope", (-0.9, 0.0, 0.62), body)
    L.tube([(0.05, 0, 0), (-0.42, 0, 0), (-0.47, 0, 0.04), (-0.47, 0, 0.16)], 0.038, steel, scope)
    L.cyl(0.058, 0.08, brass, (-0.47, 0, 0.19), parent=scope)
    L.cyl(0.04, 0.012, L.mat("#7fe8ff", 0.05, emit=1.2), (-0.47, 0, 0.235), parent=scope)
    prop = L.empty("prop", (0, 0, -0.17), body)
    L.cyl(0.07, 0.3, brass, (0, 0, 0.06), parent=prop)
    L.sphere(0.085, brass, (0, 0, -0.1), (1, 1, 1.3), prop)
    blades = L.empty("blades", (0, 0, -0.06), prop)
    for i in range(4):
        a = i / 4 * math.tau
        b = L.sphere(0.17, brass, (math.cos(a) * 0.19, math.sin(a) * 0.19, 0), (1, 0.48, 0.08), blades, 3)
        b.rotation_euler = (math.radians(28), 0, a)
    fins = L.empty("fins", (0, 0, 0.14), body)
    for s in (-1, 1):
        L.cube((0.05, 0.42, 0.28), red, (0, s * 0.66, 0), parent=fins, bevel=0.022)
    L.mesh_obj("fin", [(-0.5, -0.025, -0.1), (-0.5, -0.025, 0.24), (-0.84, -0.025, -0.08), (-0.84, -0.025, 0.06),
                       (-0.5, 0.025, -0.1), (-0.5, 0.025, 0.24), (-0.84, 0.025, -0.08), (-0.84, 0.025, 0.06)],
               [(0, 1, 3, 2), (4, 6, 7, 5), (1, 5, 7, 3), (0, 2, 6, 4), (2, 3, 7, 6), (0, 4, 5, 1)], red, fins, smooth=False)
    lamp = L.empty("lamp", (0.28, -0.3, 1.47), body)
    L.cyl(0.085, 0.09, brass, parent=lamp)
    L.sphere(0.068, L.mat("#fff2b0", 0.1, emit=4.0), (0, 0, 0.05), (1, 1, 0.7), lamp)

    parts = {"port": port, "turret": turret, "scope": scope, "prop": prop, "fins": fins, "lamp": lamp}
    return {"root": root, "body": body, "parts": parts, "blades": blades, "handle": handle,
            "duck": duck, "tap": tap}


def show(part, k):
    """Teil mit Überschwingen einblenden; k<=0 versteckt."""
    s = 0.0 if k <= 0 else L.out_back(k)
    part.scale = (s, s, s)


def drops(n, radius, color="#bfe9ff", seed=5, emit=0.25):
    rnd = random.Random(seed)
    m = L.mat(color, 0.08, 0.1, emit=emit, alpha=0.7)
    return [(L.sphere(radius * rnd.uniform(0.5, 1.4), m, sub=2), rnd) for _ in range(n)]
