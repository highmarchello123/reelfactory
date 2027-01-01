"""Serie "9 Minuten": Ich-Perspektive. Berlin, Figuren, Hände, Bunker."""
import math
import random

import bpy
from mathutils import Vector

import lib as L
from models import car, hand, organic, person, teddy

SKIN, DARK, CONCRETE = "#e8b593", "#15171a", "#6d7174"


# ---------- Bausteine ----------
def text(body, loc, size, color, emit=1.5, parent=None, rot=(math.pi / 2, 0, 0)):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = body, size, "CENTER", "CENTER"
    try:
        cu.font = bpy.data.fonts.load(r"C:\Windows\Fonts\arialbd.ttf", check_existing=True)
    except RuntimeError:
        pass
    cu.extrude, cu.bevel_depth = size * 0.06, size * 0.008
    cu.materials.append(L.mat(color, 0.4, emit=emit))
    o = L.link(bpy.data.objects.new("t", cu), parent)
    o.location, o.rotation_euler = loc, rot
    return o


def fear(p, k, t):
    """k 0..1: Augen weit, Brauen hoch, Mund auf, Zittern."""
    blink = 0.12 if (t % 2.7) < 0.1 else 1.0
    for e in p["eyes"]:
        e.scale = (1 + 0.15 * k, 1, (1 + 0.22 * k) * blink)
    for s, b in zip((-1, 1), p["brows"]):
        b.location.z = 0.145 + 0.035 * k
        b.rotation_euler.y = s * 0.32 * k
    p["mouth"].scale = (1.3 - 0.4 * k, 0.35, 0.35 + 0.9 * k)
    p["head"].location.x = math.sin(t * 37) * 0.004 * k


def pov(lens=28):
    return L.camera(lens, None)


def look(cam, pos, target, t, shake=0.004):
    """Blick mit leichtem Atmen und Zittern, wie durch eigene Augen."""
    p = Vector(pos) + Vector((math.sin(t * 2.1) * shake, 0, math.sin(t * 3.3) * shake * 1.5))
    L.aim(cam, p, Vector(target) + Vector((math.sin(t * 13) * shake * 0.6, 0, math.cos(t * 11) * shake * 0.6)))


# ---------- Berlin ----------
def city(dusk=True):
    L.world("#27365f" if dusk else "#6f95c4", "#f59a55" if dusk else "#d8e6f0", 0.85)
    L.sun((-0.8, -0.35, 0.28), 2.6, "#ffb070", 4)
    L.area((4, -6, 6), (0, 4, 0), 300, 5, "#8fa8ff")
    L.mesh_obj("ground", [(-90, -30, -6), (90, -30, -6), (90, 90, -6), (-90, 90, -6)], [(0, 1, 2, 3)],
               L.mat("#2b2d33", 0.9, noise=0.3, noise_scale=0.3))
    rnd = random.Random(4)
    walls = [L.mat(c, 0.8) for c in ("#8a6f66", "#a59a8c", "#5f6b7a", "#7d5c50", "#9b8b70")]
    lit, off = L.mat("#ffd27a", 0.4, emit=2.2), L.mat("#1c2430", 0.15, 0.5)
    for row, y in enumerate((9, 14, 20, 27)):
        x = -22.0
        while x < 22:
            w = rnd.uniform(1.6, 3.0)
            h = rnd.uniform(3.0, 5.5) + row * 0.5
            L.cube((w, 1.8, h), walls[rnd.randrange(5)], (x + w / 2, y, -6 + h / 2), bevel=0.04)
            roof = L.mat("#3a2c2c" if row % 2 else "#4a3a34", 0.85, noise=0.3, noise_scale=8)
            L.cube((w + 0.14, 1.95, 0.14), roof, (x + w / 2, y, -6 + h + 0.05), bevel=0.04)
            if rnd.random() < 0.45:
                top = L.cyl(0.95, w, roof, (x + w / 2, y, -6 + h + 0.1), (0, math.pi / 2, 0), segments=3, bevel=0.03)
                top.scale = (0.6, 1.0, 1.0)
            else:
                L.cube((0.3, 0.3, 0.45), roof, (x + w * 0.7, y, -6 + h + 0.35), bevel=0.05)
            if row < 2:
                for i in range(int(w / 0.5)):
                    for j in range(int(h / 0.75)):
                        L.cube((0.24, 0.05, 0.36), lit if rnd.random() < 0.28 else off,
                               (x + 0.35 + i * 0.5, y - 1.93, -5.4 + j * 0.75), bevel=0)
            x += w + 0.25
    # Fernsehturm
    concrete = L.mat("#b9bcc0", 0.7)
    L.cyl(0.5, 12, concrete, (2.6, 24, 0), radius2=0.24)
    L.sphere(1.25, L.mat("#aeb6c2", 0.18, 0.9), (2.6, 24, 6.4), sub=3)
    L.cyl(1.3, 0.16, L.mat("#ffcf70", 0.4, emit=2.5), (2.6, 24, 6.2))
    L.cyl(0.16, 2.0, concrete, (2.6, 24, 8.5))
    for i in range(6):
        L.cyl(0.09, 0.45, L.mat("#d0382c" if i % 2 == 0 else "#f0f0f0", 0.5), (2.6, 24, 9.7 + i * 0.45))


def balcony():
    rail = L.mat("#23262b", 0.35, 0.8)
    L.cube((5, 1.6, 0.2), L.mat(CONCRETE, 0.9, bump=0.4), (0, -0.4, -0.1))
    L.cube((5, 0.09, 0.07), rail, (0, 0.35, 1.02))
    for i in range(29):
        L.cyl(0.018, 1.0, rail, (-2.45 + i * 0.175, 0.35, 0.5), segments=10)


def mushroom(center):
    g = L.empty("cloud", center)
    hot = L.mat("#ff7a1f", 0.8, emit=5.0, noise=0.5, noise_scale=1.2)
    warm = L.mat("#c2553a", 0.9, emit=0.9, noise=0.5, noise_scale=1.5)
    smoke = L.mat("#5b4a48", 1.0, noise=0.4, noise_scale=1.5)
    cap = L.empty("cap", (0, 0, 7), g)
    rnd = random.Random(8)
    L.blob(hot, (0, 0, 0), 2.1, seed=1, rough=0.22, parent=cap)
    for i in range(14):
        a = i / 14 * math.tau
        L.blob(warm if i % 2 else smoke, (math.cos(a) * 2.2, math.sin(a) * 1.6, rnd.uniform(-0.6, 0.5)),
               rnd.uniform(0.9, 1.4), seed=i + 2, rough=0.2, parent=cap)
    stem = L.empty("stem", (0, 0, 0), g)
    for i in range(12):
        L.blob(warm if i > 6 else smoke, (math.sin(i * 2.4) * 0.25, 0, i * 0.6), 0.75 + 0.02 * i, seed=40 + i,
               rough=0.2, parent=stem)
    base = L.empty("base", (0, 0, 0), g)
    for i in range(16):
        a = i / 16 * math.tau
        L.blob(smoke, (math.cos(a) * 2.6, math.sin(a) * 1.5, 0), 0.9, seed=60 + i, rough=0.25, parent=base)

    def update(k):
        """k: Alter der Wolke in Sekunden."""
        on = 0.0 if k <= 0 else 1.0
        rise = 1 - math.exp(-max(0.0, k) * 1.1)
        cap.location.z = 2.0 + 6.0 * rise
        cap.scale = (on * (0.3 + rise),) * 3
        cap.rotation_euler.z = k * 0.3
        stem.scale = (on * (0.5 + 0.6 * rise), on * (0.5 + 0.6 * rise), on * rise * 1.05)
        base.scale = (on * (0.3 + k * 0.5),) * 3

    return update


def mug(parent, loc):
    g = L.empty("mug", loc, parent)
    L.cyl(0.05, 0.11, L.mat("#d84a3a", 0.3), rot=(math.pi / 2, 0, 0), parent=g, bevel=0.012)
    L.cyl(0.042, 0.012, L.mat("#3a2012", 0.2), (0, 0.056, 0), (math.pi / 2, 0, 0), g, bevel=0)
    L.torus(0.032, 0.009, L.mat("#d84a3a", 0.3), (0.06, 0, 0), parent=g)
    return g


def phone(parent, loc):
    g = L.empty("phone", loc, parent)
    L.cube((0.17, 0.33, 0.018), L.mat(DARK, 0.2, 0.5), parent=g, bevel=0.008)
    screen = L.cube((0.15, 0.3, 0.004), L.mat("#16334d", 0.2, emit=1.0), (0, 0, 0.012), parent=g, bevel=0)
    alarm = L.empty("alarm", (0, 0, 0.018), g)
    L.cube((0.15, 0.3, 0.004), L.mat("#c01818", 0.3, emit=1.6), parent=alarm, bevel=0)
    text("RAKETEN-\nALARM", (0, 0.03, 0.006), 0.026, "#ffffff", 2.0, alarm, (0, 0, 0))
    text("KEINE ÜBUNG", (0, -0.075, 0.006), 0.016, "#ffe9a0", 2.0, alarm, (0, 0, 0))
    return g, screen, alarm


# ---------- Einstellungen Folge 1 ----------
def teaser(cues, dur):
    city()
    balcony()
    cloud = mushroom((-3.6, 34, -1.0))
    bpy.data.objects["cloud"].scale = (1.35,) * 3
    glow = L.sphere(5, L.mat("#fff4d8", 1.0, emit=25), (-3.6, 38, 3.5), sub=3)
    big = text("9:00", (-0.35, 6.0, 5.6), 1.25, "#ff4a36", 3.0)
    cam = pov(30)
    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    boom = 0.9

    def update(t):
        age = t - boom
        flash = math.exp(-age * 2.4) if age > 0 else 0.0
        bg.inputs["Strength"].default_value = 0.85 + flash * 9
        glow.scale = (max(0.0, flash * 1.4 - 0.05),) * 3
        cloud(age * 2.0)
        k = L.out_back(L.clamp(t / 0.3))
        big.scale = (k * (1 + 0.05 * math.exp(-(t % 1.0) * 8)),) * 3
        big.data.body = "9:00" if t < 1 else f"8:{60 - int(t):02d}"
        shake = 0.05 * math.exp(-max(0, age - 0.5) * 2) if age > 0.5 else 0.002
        look(cam, (0, -0.9, 1.65), (-0.6, 8, 3.6), t, shake)

    return update


def evening(cues, dur):
    city()
    balcony()
    cam = pov()
    left, right = hand(cam, -1), hand(cam, 1)
    cup = mug(cam, (0.17, -0.3, -0.95))

    def update(t):
        k = L.smooth(t / dur)
        sip = math.sin(L.clamp((t - 1.2) / 1.6) * math.pi)
        right.location = (0.2 - 0.06 * sip, -0.45 + 0.2 * sip, -1.0 + 0.12 * sip)
        cup.location = (0.15 - 0.08 * sip, -0.33 + 0.22 * sip, -0.93 + 0.12 * sip)
        cup.rotation_euler.x = 0.7 * sip
        left.location = (-0.24, -0.6, -1.0)
        look(cam, (0, -0.9, 1.65), L.lerp((-1.6, 8, 0.9), (1.2, 8, 1.3), k), t, 0.003)

    return update


def alarm(cues, dur):
    city()
    balcony()
    cam = pov()
    left, right = hand(cam, -1), hand(cam, 1)
    g, screen, red = phone(cam, (0, -0.1, -0.75))
    lamp = L.area((0.5, -0.5, 2.0), (0, -0.5, 1.4), 0, 0.5, "#ff2a1a")
    second = cues[1] if len(cues) > 1 else dur / 2

    def update(t):
        up = L.out_back(L.clamp(t / 0.5), 1.2)
        jitter = math.sin(t * 90) * 0.006 if (t % 0.9) < 0.45 else 0
        g.location = (jitter, -0.6 + 0.52 * up, -0.72)
        g.rotation_euler = (-0.12, jitter * 4, jitter * 3)
        left.location = (-0.13 + jitter, -0.86 + 0.52 * up, -0.76)
        right.location = (0.13 + jitter, -0.86 + 0.52 * up, -0.76)
        pulse = (math.sin(t * 9) + 1) / 2
        red.scale = (1, 1, 1) if t > 0.35 else (0, 0, 0)
        lamp.data.energy = 25 * pulse
        zoom = L.smooth((t - second) / 1.5)
        cam.data.lens = 28 + 9 * zoom
        look(cam, (0, -0.9, 1.65), (0, 6, 0.4), t, 0.006)

    return update


def mia(cues, dur):
    city()
    balcony()
    p = person("#f2c43d", "#5a3018", 0.78, long_hair=True)
    p["root"].location = (0.08, -0.05, 0)
    teddy((0.16, -0.3, 0.72))
    L.area((-0.8, -1.6, 2.0), (0, 0, 1.1), 35, 1.0, "#ffd9b0")
    cam = pov(40)
    ask = cues[-1]

    def update(t):
        k = L.smooth(t / dur)
        fear(p, L.smooth((t - ask + 0.2) / 0.5) * 0.8 + 0.15, t)
        p["head"].rotation_euler = (-0.22, math.sin(t * 1.5) * 0.06, 0)
        for s, a in zip((-1, 1), p["arms"]):
            a.rotation_euler = (-0.75, s * 0.45, 0)
        look(cam, (0, -2.4 + 0.7 * k, 1.75), (0.05, 0, 1.12), t, 0.005)

    return update


def street(cues, dur):
    L.world("#27365f", "#f59a55", 0.7)
    L.sun((-0.7, -0.5, 0.35), 2.2, "#ffb070", 4)
    L.area((0, -2, 5), (0, 5, 0), 250, 4, "#8fa8ff")
    L.mesh_obj("road", [(-40, -20, 0), (40, -20, 0), (40, 80, 0), (-40, 80, 0)], [(0, 1, 2, 3)],
               L.mat("#2a2b2e", 0.75, noise=0.35, noise_scale=1.5, bump=0.5))
    for i in range(20):
        L.cube((0.14, 1.2, 0.01), L.mat("#e8e4d8", 0.6), (0, i * 2.6 - 4, 0.006), bevel=0)
    rnd = random.Random(6)
    for s in (-1, 1):
        for i in range(12):
            h = rnd.uniform(5, 9)
            L.cube((2.5, 3.6, h), L.mat(rnd.choice(("#8a6f66", "#a59a8c", "#5f6b7a")), 0.85), (s * 6.3, i * 4 - 2, h / 2))
            for j in range(int(h / 1.2)):
                for k in range(3):
                    L.cube((0.05, 0.6, 0.6), L.mat("#ffd27a", 0.4, emit=2) if rnd.random() < 0.35 else L.mat("#1c2430", 0.2, 0.5),
                           (s * 5.02, i * 4 - 3.1 + k * 1.1, 1.2 + j * 1.2), bevel=0)
    colors = ("#c0392b", "#2e6da4", "#d9d9d9", "#3c7a4c", "#e0a020", "#55565c")
    for i in range(12):
        car(colors[i % 6], (-1.35 if i % 2 else 1.35, 3.0 + (i // 2) * 4.3 + rnd.uniform(-0.4, 0.4), 0), rnd.uniform(-0.12, 0.12))
    runners = []
    for i in range(9):
        p = person(rnd.choice(colors), rnd.choice(("#2a1a10", "#8a5a2a", "#111111", "#c9a15a")), rnd.uniform(0.85, 1.05))
        runners.append((p, (-0.3, 0.35, -0.05)[i % 3] + rnd.uniform(-0.12, 0.12), 8.5 + i * 1.9, rnd.uniform(2.4, 3.8), rnd.uniform(0, 6)))
    cam = pov(26)

    def update(t):
        for p, x, y, speed, ph in runners:
            p["root"].location = (x, y - t * speed * 0.5, abs(math.sin(t * 9 + ph)) * 0.09)
            p["root"].rotation_euler.x = 0.18
            for s, a in zip((-1, 1), p["arms"]):
                a.rotation_euler.x = math.sin(t * 9 + ph) * 1.1 * s
            fear(p, 0.9, t + ph)
        pan = math.sin(t * 1.7) * 1.8
        look(cam, (0.1, -2.5 + t * 0.35, 1.7 + abs(math.sin(t * 6)) * 0.05), (pan, 9, 1.2), t, 0.02)

    return update


def room(w=5.0, d=5.0, h=3.0, opening=False):
    wall = L.mat(CONCRETE, 0.92, noise=0.35, noise_scale=2.2, bump=0.7)
    floor = L.mat("#4a4c4f", 0.85, noise=0.4, noise_scale=1.5, bump=0.5)
    L.cube((w, d, 0.2), floor, (0, 0, -0.1))
    L.cube((0.2, d, h), wall, (-w / 2, 0, h / 2))
    L.cube((0.2, d, h), wall, (w / 2, 0, h / 2))
    if opening:  # Rückwand mit Türloch
        for s in (-1, 1):
            L.cube((w / 2 - 0.68, 0.2, h), wall, (s * (w / 4 + 0.34), d / 2, h / 2))
        L.cube((1.36, 0.2, h - 2.34), wall, (0, d / 2, (h + 2.34) / 2))
    else:
        L.cube((w, 0.2, h), wall, (0, d / 2, h / 2))
    L.cube((w, d, 0.2), wall, (0, 0, h + 0.1))
    pipe = L.mat("#7a4b34", 0.5, 0.8, noise=0.4, noise_scale=6)
    for x in (-1.9, -1.7):
        L.tube([(x, -d / 2, h - 0.15), (x, d / 2, h - 0.15)], 0.055, pipe)


def choice(cues, dur):
    """Links geht es in den Bunker, rechts zum Auto."""
    L.world("#27365f", "#f59a55", 0.55)
    L.sun((-0.4, -0.6, 0.5), 2.0, "#ffb070", 4)
    L.area((0, -3, 3.5), (0, 0, 1), 120, 2.5, "#aabfff")
    L.mesh_obj("ground", [(-30, -20, 0), (30, -20, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)],
               L.mat("#2a2b2e", 0.8, noise=0.35, noise_scale=1.5, bump=0.5))
    wall = L.mat("#7d5c50", 0.9, noise=0.3, noise_scale=5, bump=0.6)
    for x, w in ((-2.0, 0.6), (-0.45, 0.5)):
        L.cube((w, 0.5, 2.7), wall, (x, 1.5, 1.35))
    L.cube((1.9, 0.5, 0.4), wall, (-1.2, 1.5, 2.55))
    L.cube((1.15, 0.15, 2.35), L.mat("#0a0a0c", 1.0), (-1.22, 1.8, 1.18))
    for i in range(6):
        L.cube((1.1, 0.3, 0.12), L.mat(CONCRETE, 0.9), (-1.22, 1.35 - i * 0.28, -0.04 * i + 0.12))
    L.area((-1.22, 1.2, 2.2), (-1.22, 1.6, 0.8), 30, 0.5, "#ffb84a")
    car("#c0392b", (1.35, 2.2, 0), -0.35)
    signs = []
    for label, x, color, at in (("BUNKER", -0.95, "#ffcc33", cues[0]), ("AUTO", 0.98, "#ff5a47", cues[1] if len(cues) > 1 else 1.5)):
        g = L.empty("sign", (x, 0.6, 3.25))
        L.cube((1.55 if label == "BUNKER" else 1.2, 0.12, 0.52), L.mat("#101216", 0.4), parent=g, bevel=0.06)
        text(label, (0, -0.075, 0), 0.33, color, 2.5, g)
        signs.append((g, at))
    count = [text(f"{n}:00", (0, 0.4, 4.25), 0.65, "#ffffff", 2.5) for n in (6, 5)]
    count[0].data.body, count[1].data.body = "6:00", "5:59"
    cam = pov(32)

    def update(t):
        for g, at in signs:
            s = L.out_back((t - at) / 0.35) if t > at else 0.0
            g.scale = (s, s, s)
        last = cues[-1]
        count[0].scale = (1, 1, 1) if last < t < last + 1.0 else (0, 0, 0)
        count[1].scale = (1, 1, 1) if t >= last + 1.0 else (0, 0, 0)
        turn = -math.sin(t * 1.4) * 0.35 * (1 - L.smooth((t - last) / 0.6))
        look(cam, (0, -5.6 + 0.5 * L.smooth(t / dur), 1.9), (turn * 0.6, 1.0, 2.15), t, 0.012)

    return update


def vote(cues, dur):
    L.world("#1a0f14", "#05050a", 1.0)
    L.area((0, -3, 2), (0, 0, 1), 60, 2, "#ff9a70")
    cards = []
    for label, z, color in (("BUNKER", 2.15, "#ffcc33"), ("oder", 1.45, "#ffffff"), ("AUTO", 0.75, "#ff5a47")):
        cards.append((text(label, (0, 0, z), 0.52 if label != "oder" else 0.25, color, 2.2), len(cards)))
    rnd = random.Random(2)
    sparks = [(L.sphere(rnd.uniform(0.008, 0.022), L.mat("#ff8a30", 0.5, emit=6), sub=2), rnd.uniform(-1.6, 1.6),
               rnd.uniform(-0.5, 2), rnd.uniform(0, 4), rnd.uniform(0.15, 0.5)) for _ in range(90)]
    cam = pov(40)

    def update(t):
        for o, i in cards:
            k = L.clamp((t - i * 0.18) / 0.35)
            s = L.out_back(k) * (1 + 0.04 * math.sin(t * 6 + i * 2)) if k > 0 else 0
            o.scale = (s, s, s)
        for o, x, y, z, v in sparks:
            o.location = (x + math.sin(t + z * 3) * 0.08, y, (z + v * t) % 4 - 0.4)
        look(cam, (0, -5.6 + 0.3 * t / dur, 1.5), (0, 0, 1.5), t, 0.006)

    return update


def news(cues, dur):
    """Wohnzimmer: der Fernseher unterbricht das Programm."""
    L.world("#0d1020", "#05060a", 1.0)
    L.mesh_obj("floor", [(-6, -6, 0), (6, -6, 0), (6, 3, 0), (-6, 3, 0)], [(0, 1, 2, 3)],
               L.mat("#6b4a30", 0.6, noise=0.35, noise_scale=3))
    L.cube((9, 0.2, 5), L.mat("#4c4a63", 0.9, noise=0.08, noise_scale=20), (0, 2.6, 2.5))
    L.cube((2.4, 0.55, 0.5), L.mat("#3a2a20", 0.5), (0, 2.1, 0.25), bevel=0.06)
    L.cube((1.9, 0.09, 1.15), L.mat("#0c0d10", 0.2, 0.6), (0, 2.25, 1.35), bevel=0.04)
    L.cube((1.78, 0.02, 1.03), L.mat("#a81414", 0.4, emit=0.9), (0, 2.19, 1.35), bevel=0)
    L.cube((1.78, 0.02, 0.22), L.mat("#f4f4f4", 0.4, emit=1.0), (0, 2.175, 1.02), bevel=0)
    banner = text("EILMELDUNG", (0, 2.16, 1.55), 0.24, "#ffffff", 1.8)
    text("SOFORT SCHUTZ SUCHEN", (0, 2.15, 1.02), 0.11, "#14161a", 0.0)
    glow = L.area((0, 1.9, 1.4), (0, -1, 1.0), 40, 1.4, "#ff4030")
    L.area((-2.5, -0.5, 2.5), (0, 1.5, 1.0), 45, 1.2, "#ffb878")
    for i in range(22):
        a = i * 0.9
        L.blob(L.mat("#2f6a34", 0.7), (1.5 + math.cos(a) * 0.18, 2.1 + math.sin(a) * 0.12, 0.65 + i * 0.022), 0.09, seed=i)
    L.cyl(0.16, 0.34, L.mat("#b8603a", 0.6), (1.5, 2.1, 0.17))
    L.area((0.6, -2.6, 1.9), (0.1, -1.4, 1.0), 14, 0.6, "#ffe2c8")
    cam = pov(40)
    right = hand(cam, 1)
    remote = L.cube((0.07, 0.2, 0.025), L.mat("#15171a", 0.35), (0.02, 0.05, -0.04), parent=right, bevel=0.012)
    L.sphere(0.012, L.mat("#ff3020", 0.3, emit=3), (0, 0.06, 0.018), parent=remote, sub=2)

    def update(t):
        pulse = (math.sin(t * 7) + 1) / 2
        glow.data.energy = 25 + 35 * pulse
        banner.scale = (1 + 0.04 * pulse,) * 3
        right.location = (0.13, -0.34 - 0.04 * L.smooth((t - 1.5) / 1.0), -0.95)
        k = L.smooth(t / dur)
        look(cam, (0, -2.6 + 0.7 * k, 1.35), (0, 2.2, 1.3), t, 0.004)

    return update


def packing(cues, dur):
    """Rucksack packen: Wasser, Lampe, Bär - jedes Teil fällt beim Stichwort hinein."""
    L.world("#241a22", "#0a0809", 1.0)
    table((0, 0.5, 0))
    L.cube((6, 0.2, 4), L.mat("#6d5560", 0.9, noise=0.1, noise_scale=15), (0, 2.0, 2.0))
    L.area((-1.2, -0.8, 2.6), (0, 0.5, 0.8), 55, 1.0, "#ffd2a0")
    L.area((1.5, 1.2, 1.8), (0, 0.5, 0.9), 30, 0.8, "#7f9bff")
    pack = L.mat("#2f6f62", 0.85, noise=0.15, noise_scale=30, bump=0.3)
    dark = L.mat("#1f4a42", 0.8, noise=0.15, noise_scale=30, bump=0.3)
    strap = L.mat("#15171a", 0.6)
    organic([[((-0.09, 0.62, 0.89), 0.15), ((0.09, 0.62, 0.89), 0.15)], [((-0.08, 0.63, 1.04), 0.14), ((0.08, 0.63, 1.04), 0.14)]],
            pack, voxel=0.012, smooth=10)
    organic([[((-0.1, 0.48, 0.84), 0.07), ((0.1, 0.48, 0.84), 0.07)]], dark, voxel=0.008)
    organic([[((-0.11, 0.54, 1.13), 0.055), ((0.11, 0.54, 1.13), 0.055)]], dark, voxel=0.008)
    for x in (-0.11, 0.11):
        L.tube([(x, 0.5, 1.13), (x, 0.46, 1.0), (x, 0.47, 0.94)], 0.016, strap, None)
        L.cube((0.05, 0.03, 0.04), L.mat("#d7dbe0", 0.2, 1.0), (x, 0.455, 0.95), bevel=0.008)
        L.tube([(x * 1.9, 0.62, 1.1), (x * 2.5, 0.52, 0.95), (x * 2.2, 0.5, 0.78)], 0.022, strap, None)
    L.tube([(-0.07, 0.65, 1.17), (-0.04, 0.65, 1.23), (0.04, 0.65, 1.23), (0.07, 0.65, 1.17)], 0.018, strap, None)
    L.torus(0.035, 0.006, L.mat("#d7dbe0", 0.2, 1.0), (0, 0.405, 0.87), (math.pi / 2, 0, 0))

    water = L.empty("water")
    L.cyl(0.07, 0.28, L.mat("#7fc4ef", 0.08, 0.2, alpha=0.75), parent=water, bevel=0.03)
    L.cyl(0.035, 0.05, L.mat("#1f5fb0", 0.4), (0, 0, 0.165), parent=water)
    L.cyl(0.072, 0.09, L.mat("#f2f4f6", 0.5), parent=water, bevel=0)
    lamp = L.empty("torch")
    L.cyl(0.045, 0.22, L.mat("#23262b", 0.35, 0.8), parent=lamp)
    L.cyl(0.07, 0.07, L.mat("#c9ced2", 0.2, 1.0), (0, 0, 0.13), parent=lamp)
    L.cyl(0.058, 0.01, L.mat("#fff2b0", 0.2, emit=6), (0, 0, 0.168), parent=lamp, bevel=0)
    bear = L.empty("b")
    teddy((0, 0, 0), bear)
    items = [(water, (-0.4, 0.3, 0.9), 0), (lamp, (0.4, 0.34, 0.88), 1), (bear, (0.22, 0.05, 0.9), 2)]
    cam = pov()
    left, right = hand(cam, -1), hand(cam, 1)

    def update(t):
        active = 0
        for obj, home, n in items:
            start = cues[min(n + 1, len(cues) - 1)] + (0.25 if n == 2 else 0) if n else cues[0] + 0.7
            k = L.smooth((t - start) / 0.55)
            x, y, z = L.lerp(home, (0, 0.62, 1.16), k)
            obj.location = (x, y, z + math.sin(k * math.pi) * 0.32)
            obj.rotation_euler = (0, k * 1.2, 0)
            s = 1.0 if k < 0.97 else 0.0
            obj.scale = (s, s, s)
            if 0 < k < 1:
                active = n + 1
        reach = -0.12 if active == 1 else 0.12 if active else 0.0
        left.location = (-0.24 + max(0, -reach), -0.52 + abs(min(0, reach)), -0.95)
        right.location = (0.24 + min(0, -reach), -0.52 + max(0, reach), -0.95)
        look(cam, (0, -0.85, 1.85), (0, 0.55, 0.98), t, 0.004)

    return update


def follow(cues, dur):
    L.world("#1b0f2a", "#06040c", 1.0)
    L.area((0, -3, 2.5), (0, 0, 1.5), 70, 2, "#ffb0d0")
    top = text("FOLGE 2", (0, 0, 2.55), 0.4, "#ffffff", 1.6)
    button = L.empty("button", (0, 0, 1.6))
    L.cube((2.0, 0.16, 0.58), L.mat("#ff2f55", 0.25, emit=1.1), parent=button, bevel=0.14)
    label = text("+ FOLGEN", (0, -0.095, 0), 0.3, "#ffffff", 1.6, button)
    ask = text("BUNKER oder AUTO?\nSchreib es unten!", (0, 0, 0.55), 0.21, "#ffd76a", 1.8)
    cursor = L.empty("finger", (0.9, -0.5, 0.4))
    cursor.scale = (1.7, 1.7, 1.7)
    organic([[((0, 0, 0), 0.07), ((-0.16, 0, 0.3), 0.055)], [((0, 0, 0), 0.07), ((0.14, 0, -0.05), 0.06)],
             [((0.06, 0, -0.08), 0.09), ((0.22, 0, -0.34), 0.11)]], L.mat("#eab99a", 0.5), cursor, voxel=0.012)
    rnd = random.Random(5)
    hearts = [(L.sphere(rnd.uniform(0.012, 0.03), L.mat(rnd.choice(("#ff4f7b", "#ffd76a", "#7fd0ff")), 0.4, emit=4), sub=2),
               rnd.uniform(-1.3, 1.3), rnd.uniform(0, 4), rnd.uniform(0.3, 0.9)) for _ in range(70)]
    press = cues[0] + 1.1
    cam = pov(40)

    def update(t):
        k = L.out_back(L.clamp(t / 0.35))
        top.scale = (k,) * 3
        go = L.smooth((t - press + 0.5) / 0.5)
        cursor.location = L.lerp((1.2, -0.5, 0.2), (0.92, -0.35, 1.08), go)
        tap = math.exp(-((t - press) ** 2) * 90)
        done = t > press
        button.scale = (k * (1 - 0.12 * tap),) * 3
        label.data.body = "GEFOLGT" if done else "+ FOLGEN"
        a = L.out_back(L.clamp((t - press - 0.4) / 0.35)) if t > press + 0.4 else 0
        ask.scale = (a * (1 + 0.03 * math.sin(t * 7)),) * 3
        for o, x, z, v in hearts:
            o.location = (x, 0.5, (z + v * t) % 3.6)
            s = 1.0 if done else 0.0
            o.scale = (s, s, s)
        look(cam, (0, -6.4, 1.5), (0, 0, 1.5), t, 0.005)

    return update


# ---------- Einstellungen Folge 2 ----------
def stairs():
    """Treppe nach oben hinter der Tür, kaltes Licht vom Ausgang."""
    step = L.mat("#6a6d70", 0.9, noise=0.35, noise_scale=3, bump=0.6)
    edge = L.mat("#c9a227", 0.6)
    L.cube((1.5, 1.0, 0.2), step, (0, 3.0, -0.1))
    for i in range(12):
        y, top = 2.95 + i * 0.27, (i + 1) * 0.19
        L.cube((1.36, 0.27, top), step, (0, y, top / 2))
        L.cube((1.36, 0.03, 0.025), edge, (0, y - 0.135, top))
    for s in (-1, 1):
        L.cube((0.16, 3.9, 4.2), step, (s * 0.78, 4.45, 2.1))
    L.tube([(0.62, 2.9, 1.05), (0.62, 5.9, 3.15)], 0.025, L.mat("#c9ced2", 0.3, 1.0))
    L.area((0, 5.6, 3.9), (0, 3.4, 0.6), 220, 0.9, "#a9c4ff")
    L.area((0, 2.75, 2.25), (0, 3.6, 0.5), 25, 0.5, "#a9c4ff")


def bunker_room(opening=False):
    L.world("#06070a", "#030304", 0.5)
    room(opening=opening)
    if opening:
        stairs()
    L.sphere(0.07, L.mat("#ffd89a", 0.3, emit=12), (0.3, 0.2, 2.75))
    L.tube([(0.3, 0.2, 3.0), (0.3, 0.2, 2.8)], 0.008, L.mat(DARK, 0.6))
    key = L.area((0.3, 0.0, 2.65), (0.1, 0.6, 0), 120, 0.35, "#ffc37a")
    L.area((-1.8, -2.0, 2.0), (0, 1, 1), 38, 1.0, "#6f8cff")
    return key


def can(loc, color, parent=None):
    g = L.empty("can", loc, parent)
    tin = L.mat("#b8bdc2", 0.3, 1.0)
    L.cyl(0.085, 0.2, tin, (0, 0, 0.1), parent=g)
    L.cyl(0.087, 0.13, L.mat(color, 0.6), (0, 0, 0.1), parent=g, bevel=0)
    return g


def table(loc):
    g = L.empty("table", loc)
    wood = L.mat("#6b4a2e", 0.75, noise=0.35, noise_scale=7, bump=0.4)
    L.cube((1.8, 0.9, 0.08), wood, (0, 0, 0.72), parent=g)
    for x in (-0.82, 0.82):
        for y in (-0.38, 0.38):
            L.cube((0.08, 0.08, 0.7), wood, (x, y, 0.35), parent=g)
    return g


def candle(loc):
    L.cyl(0.035, 0.18, L.mat("#efe6d0", 0.6), (loc[0], loc[1], loc[2] + 0.09))
    flame = L.sphere(0.022, L.mat("#ffb030", 0.3, emit=14), (loc[0], loc[1], loc[2] + 0.215), (1, 1, 1.8), sub=3)
    light = L.area((loc[0], loc[1] - 0.05, loc[2] + 0.3), (loc[0], loc[1] - 0.6, loc[2]), 5, 0.1, "#ff9a3a")

    def flicker(t):
        k = 1 + 0.18 * math.sin(t * 23) + 0.1 * math.sin(t * 41)
        flame.scale = (1, 1, 1.5 + 0.35 * k)
        light.data.energy = 5 * k

    return flicker


COLORS = ("#c0392b", "#2e7d52", "#d9a521", "#2e6da4")


def count_cans(cues, dur):
    bunker_room()
    table((0, 0.5, 0))
    flick = candle((0.62, 0.65, 0.76))
    cans = [can((-0.4 + (i % 5) * 0.2, 0.28 + (i // 5) * 0.23, 0.76), COLORS[i % 4]) for i in range(10)]
    label = text("10 TAGE", (0, 0.9, 1.45), 0.2, "#ffd76a", 2.0)
    cam = pov()
    left, right = hand(cam, -1), hand(cam, 1)
    start = cues[-1]

    def update(t):
        flick(t)
        tap = t * 2.6
        i = int(tap) % 10
        right.location = (-0.12 + (i % 5) * 0.09, -0.34 + (i // 5) * 0.07 + math.sin((tap % 1) * math.pi) * 0.05, -0.9)
        left.location = (-0.27, -0.5, -0.95)
        for n, c in enumerate(cans):
            c.location.z = 0.76 + (0.05 * math.sin(L.clamp(tap - int(tap)) * math.pi) if n == i else 0)
        s = L.out_back((t - start) / 0.4) if t > start else 0.0
        label.scale = (s, s, s)
        look(cam, (0, -0.75, 1.75), (0, 0.6, 0.98), t, 0.003)

    return update


def child(cues, dur):
    bunker_room()
    p = person("#f2c43d", "#5a3018", 0.78, long_hair=True)
    p["root"].location = (0, 0.6, 0)
    flick = candle((-0.55, 0.35, 0.55))
    L.cube((0.5, 0.5, 0.55), L.mat("#5d4630", 0.8, noise=0.3, noise_scale=8), (-0.55, 0.35, 0.275))
    L.cube((1.5, 0.9, 0.22), L.mat("#49606b", 0.95, bump=0.5), (0.5, 1.4, 0.11), bevel=0.08)
    L.area((-1.0, -1.2, 1.6), (0, 0.6, 1.0), 14, 0.7, "#ffc890")
    cam = pov(40)
    lie = cues[-1]

    def update(t):
        flick(t)
        k = L.smooth(t / dur)
        fear(p, 0.35, t)
        p["mouth"].scale = (1.2, 0.35, 0.3 + (0.5 * abs(math.sin(t * 11)) if t < lie - 0.3 else 0))
        p["head"].rotation_euler = (-0.18 + 0.4 * L.smooth((t - lie) / 0.8), math.sin(t * 1.2) * 0.05, 0)
        look(cam, (0, -2.0 + 0.5 * k, 1.6), (0, 0.6, 1.02), t, 0.003)

    return update


def steel_door():
    metal = L.mat("#4d555c", 0.45, 0.85, noise=0.4, noise_scale=3, bump=0.35)
    frame = L.mat("#30353a", 0.5, 0.8)
    g = L.empty("door", (0, 2.3, 0))
    for x in (-0.76, 0.76):
        L.cube((0.16, 0.22, 2.5), frame, (x, 0, 1.25), parent=g)
    L.cube((1.68, 0.22, 0.16), frame, (0, 0, 2.42), parent=g)
    hinge = L.empty("hinge", (-0.67, -0.06, 0), g)
    leaf = L.empty("leaf", (0.67, 0.06, 0), hinge)
    L.cube((1.35, 0.14, 2.3), metal, (0, 0, 1.15), parent=leaf, bevel=0.03)
    for x in (-0.56, 0.56):
        for i in range(9):
            L.sphere(0.028, frame, (x, -0.08, 0.15 + i * 0.25), parent=leaf, sub=2)
    L.torus(0.09, 0.025, frame, (0, -0.09, 1.62), (math.pi / 2, 0, 0), leaf)
    L.cyl(0.07, 0.02, L.mat("#ffb35a", 0.2, emit=2.5), (0, -0.085, 1.62), (math.pi / 2, 0, 0), leaf)
    bolt = L.empty("bolt", (0.3, -0.13, 1.12), leaf)
    L.cyl(0.035, 0.48, L.mat("#c9ced2", 0.25, 1.0), rot=(0, math.pi / 2, 0), parent=bolt)
    L.cube((0.05, 0.07, 0.17), L.mat("#b03226", 0.4), (-0.18, -0.04, -0.06), parent=bolt)
    return g, bolt, hinge

def knocking(cues, dur):
    bunker_room()
    door, _, _ = steel_door()
    rnd = random.Random(12)
    dust = [(L.sphere(rnd.uniform(0.006, 0.016), L.mat("#b8a890", 0.9, emit=0.4), sub=1), rnd.uniform(-0.8, 0.8),
             rnd.uniform(0.05, 0.4), rnd.uniform(0, 0.2)) for _ in range(90)]
    cam = pov(30)
    hits = [c + d for c in (0.15, cues[-1] + 1.2) for d in (0.0, 0.33, 0.66)]

    def update(t):
        since = min((t - h for h in hits if t >= h), default=9)
        jolt = math.exp(-since * 14)
        door.location.y = 2.3 - 0.05 * jolt
        for o, x, y, delay in dust:
            age = since - delay
            z = 2.35 - 2.5 * age * age
            o.location = (x, 2.2 - y, z)
            s = 1.0 if 0 < age < 0.9 else 0.0
            o.scale = (s, s, s)
        k = L.smooth(t / dur)
        look(cam, (0.05, -2.4 + 1.2 * k, 1.6), (0, 2.3, 1.35), t, 0.004 + 0.035 * jolt)

    return update


def peephole(cues, dur):
    L.world("#0b0d12", "#050506", 0.6)
    room(3.4, 6.0, 2.8)
    L.area((0.2, -0.4, 2.6), (0, 0.8, 1.0), 45, 0.4, "#ffb86a")
    tom = person("#55707e", "#3a2a1a", 1.05)
    son = person("#c0553a", "#6a4420", 0.68)
    tom["root"].location, son["root"].location = (-0.22, 0.55, 0), (0.34, 0.3, 0)
    L.area((-0.5, -1.2, 1.8), (0, 0.5, 1.2), 10, 0.5, "#b0c8ff")
    cam = pov(24)
    ring = [(math.cos(i / 64 * math.tau), math.sin(i / 64 * math.tau)) for i in range(64)]
    verts = [(x * 0.205, y * 0.205, -0.6) for x, y in ring] + [(x * 2, y * 2, -0.6) for x, y in ring]
    L.mesh_obj("mask", verts, [(i, (i + 1) % 64, 64 + (i + 1) % 64, 64 + i) for i in range(64)],
               L.mat("#000000", 1.0), cam, smooth=False)
    L.torus(0.207, 0.008, L.mat("#8a6a3a", 0.3, 1.0), (0, 0, -0.6), parent=cam)
    boy = cues[-1]

    def update(t):
        fear(tom, 0.75, t)
        fear(son, 0.95, t + 1)
        tom["arms"][0].rotation_euler.x = -2.0 + math.sin(t * 10) * 0.25 if t < boy else -0.2
        son["head"].rotation_euler.x = -0.25
        shift = L.smooth((t - boy + 0.2) / 0.8)
        look(cam, (0, -1.5, 1.5), L.lerp((-0.18, 0.55, 1.42), (0.3, 0.3, 0.98), shift), t, 0.004)
        cam.data.lens = 24 + 10 * shift

    return update


def split_cans(cues, dur):
    bunker_room()
    table((0, 0.5, 0))
    flick = candle((0.75, 0.75, 0.76))
    cans = [can((0, 0, 0.76), COLORS[i % 4]) for i in range(10)]
    ten = text("10 TAGE", (0, 0.9, 1.55), 0.24, "#ffd76a", 2.0)
    five = text("5 TAGE", (0, 0.9, 1.55), 0.3, "#ff4a36", 2.8)
    cam = pov()
    halve = cues[-1]

    def update(t):
        flick(t)
        k = L.smooth((t - halve + 0.25) / 0.7)
        for i, c in enumerate(cans):
            start = (-0.4 + (i % 5) * 0.2, 0.3 + (i // 5) * 0.24)
            end = (-0.48 + (i % 5 % 3) * 0.17 if i % 2 == 0 else 0.14 + (i % 5 % 3) * 0.17, 0.28 + (i % 5 // 3) * 0.26)
            x, y = L.lerp(start, end, k)
            c.location = (x, y, 0.76 + math.sin(k * math.pi) * 0.22 * (i % 2))
        a = 1.0 if k < 0.6 else 0.0
        ten.scale = (a, a, a)
        s = L.out_back((t - halve - 0.15) / 0.4) if k >= 0.6 else 0.0
        five.scale = (s, s, s)
        look(cam, (0, -0.95, 1.9), (0, 0.6, 1.02), t, 0.003)

    return update


def latch(cues, dur):
    bunker_room()
    _, bolt, _ = steel_door()
    cam = pov(34)
    right = hand(cam, 1)

    def update(t):
        reach = L.smooth(t / (cues[-1] + 0.3))
        tremble = math.sin(t * 31) * 0.004 + math.sin(t * 47) * 0.003
        right.location = (L.lerp(0.34, 0.11, reach) + tremble, L.lerp(-0.62, -0.19, reach) + tremble, -0.9)
        bolt.location.x = 0.3 - 0.015 * L.smooth((t - cues[-1]) / 0.3)
        k = L.smooth(t / dur)
        look(cam, (0.25, 0.7 + 0.35 * k, 1.35), (0.2, 2.3, 1.2), t, 0.005)

    return update


def vote_door(cues, dur):
    L.world("#0d1018", "#030304", 1.0)
    L.area((0, -3, 2), (0, 0, 1), 60, 2, "#ff9a70")
    cards = [(text(label, (0, 0, z), size, color, 2.2), i) for i, (label, z, size, color) in enumerate(
        (("AUF", 2.15, 0.65, "#5fe39a"), ("oder", 1.45, 0.25, "#ffffff"), ("ZU", 0.75, 0.65, "#ff5a47")))]
    next_ = text("FOLGE 3 folgt", (0, 0, -0.15), 0.2, "#9aa4b8", 1.2)
    cam = pov(40)

    def update(t):
        for o, i in cards:
            k = L.clamp((t - i * 0.18) / 0.35)
            s = L.out_back(k) * (1 + 0.04 * math.sin(t * 6 + i * 2)) if k > 0 else 0
            o.scale = (s, s, s)
        a = L.smooth((t - 1.0) / 0.5)
        next_.scale = (a, a, a)
        beat = 0.03 * math.exp(-((t % 1.0) * 9))
        look(cam, (0, -5.6 + beat * 4, 1.4), (0, 0, 1.4), t, 0.004)

    return update


# ---------- Einstellungen Folge 3 ----------
def talk(p, t, start, end):
    """Mund bewegt sich, solange die Figur spricht."""
    p["mouth"].scale = (1.1, 0.35, 0.3 + (0.55 * abs(math.sin(t * 12)) if start <= t < end else 0))


def mattress():
    L.cube((1.8, 1.0, 0.22), L.mat("#49606b", 0.95, bump=0.5), (0.1, 1.0, 0.11), bevel=0.08)


def door_open(cues, dur):
    bunker_room(opening=True)
    _, bolt, hinge = steel_door()
    tom, son = person("#55707e", "#3a2a1a", 1.0), person("#c0553a", "#6a4420", 0.66)
    tom["root"].location, son["root"].location = (-0.18, 2.52, 0), (0.28, 2.46, 0)
    cam = pov(30)
    right = hand(cam, 1)
    pull = cues[0] + 0.5

    def update(t):
        bolt.location.x = 0.3 - 0.2 * L.smooth(t / 0.5)
        k = L.smooth((t - pull) / 1.4)
        hinge.rotation_euler.z = -math.radians(105) * k
        fear(tom, 0.8, t)
        fear(son, 0.95, t + 1)
        right.location = (L.lerp(0.12, 0.42, k), L.lerp(-0.2, -0.65, k), -0.9)
        look(cam, (0.05, -1.5 + 0.4 * k, 1.55), (0, 2.4, 1.15), t, 0.006)

    return update


def enter(cues, dur):
    bunker_room(opening=True)
    _, _, hinge = steel_door()
    tom, son = person("#55707e", "#3a2a1a", 1.02), person("#c0553a", "#6a4420", 0.68)
    L.area((-0.6, -1.2, 1.8), (0, 0.8, 1.1), 22, 0.8, "#ffc890")
    cam = pov(30)
    slam = 0.9

    def update(t):
        k = L.smooth(t / 1.3)
        tom["root"].location = (-0.25, L.lerp(1.95, 0.9, k), 0)
        son["root"].location = (0.3, L.lerp(1.9, 0.6, k), 0)
        hinge.rotation_euler.z = -math.radians(105) * (1 - L.smooth((t - slam) / 0.35))
        fear(tom, 0.55, t)
        fear(son, 0.8, t + 1)
        son["head"].rotation_euler.x = -0.2
        jolt = math.exp(-max(t - slam - 0.25, 0) * 12) if t > slam + 0.25 else 0
        look(cam, (0, -2.1, 1.55), (0.02, 0.9, 1.05), t, 0.004 + 0.03 * jolt)

    return update


def kids(cues, dur):
    bunker_room()
    mattress()
    flick = candle((-0.85, 0.75, 0.22))
    mia_, ben = person("#f2c43d", "#5a3018", 0.74, long_hair=True), person("#c0553a", "#6a4420", 0.68)
    mia_["root"].location, ben["root"].location = (0.33, 0.9, 0.22), (-0.33, 0.9, 0.22)
    mia_["root"].rotation_euler.z, ben["root"].rotation_euler.z = -0.35, 0.35
    L.area((-0.4, -1.2, 1.5), (0, 0.9, 0.8), 18, 0.8, "#ffc890")
    cam = pov(40)
    answer = cues[-1]

    def update(t):
        flick(t)
        fear(ben, 0.35, t)
        fear(mia_, 0.15, t + 1)
        talk(ben, t, cues[0], answer - 0.25)
        talk(mia_, t, answer, dur - 0.5)
        ben["head"].rotation_euler.z = 0.35 * L.smooth(t / 0.6)
        mia_["head"].rotation_euler.z = -0.35 * L.smooth((t - answer + 0.4) / 0.6)
        k = L.smooth(t / dur)
        look(cam, (0, -2.1 + 0.35 * k, 1.5), (0, 0.9, 0.95), t, 0.003)

    return update


def shelves():
    wood = L.mat("#6b4a2e", 0.75, noise=0.35, noise_scale=7, bump=0.4)
    for z in (0.55, 0.95, 1.35):
        L.cube((1.5, 0.35, 0.05), wood, (0.35, 1.9, z))
        for i in range(6 if z < 1.3 else 3):
            can((-0.2 + i * 0.22, 1.85, z + 0.025), COLORS[(i + int(z * 3)) % 4])


def thief(cues, dur):
    L.world("#05070d", "#020203", 0.6)
    room()
    shelves()
    L.area((-1.7, -0.5, 2.2), (0.3, 1.8, 0.8), 150, 0.9, "#6f8cf0")
    L.area((0.9, 0.4, 1.9), (0.2, 1.4, 1.0), 25, 0.3, "#ffc890")
    tom = person("#55707e", "#3a2a1a", 1.0)
    tom["root"].rotation_euler.z = math.pi - 1.35
    cam = pov(34)

    def update(t):
        tom["root"].location = (0.15, 1.35, -0.28)
        tom["arms"][1].rotation_euler.x = -1.5 - 0.5 * abs(math.sin(t * 2.4))
        tom["head"].rotation_euler.z = 0.7 * L.smooth((t - cues[-1] - 1.2) / 0.5)
        k = L.smooth(t / dur)
        look(cam, (-0.7 + 0.25 * k, -1.2 + 0.4 * k, 1.05), (0.25, 1.6, 0.9), t, 0.006)

    return update


def caught(cues, dur):
    L.world("#030406", "#010102", 0.4)
    room()
    shelves()
    tom = person("#55707e", "#3a2a1a", 1.02)
    tom["root"].location = (0, 1.15, 0)
    tin = can((0.02, 0.82, 0.98), COLORS[0])
    beam = L.area((0.1, -1.0, 1.5), (0, 1.15, 1.25), 0, 0.12, "#fff4d8")
    cam = pov(40)

    def update(t):
        on = 1.0 if t > 0.25 else 0.0
        beam.data.energy = 55 * on
        fear(tom, 0.9, t)
        talk(tom, t, cues[0], dur - 0.4)
        for s, a in zip((-1, 1), tom["arms"]):
            a.rotation_euler = (-1.15, s * 0.7, 0)
        tin.location.x = 0.02 + math.sin(t * 29) * 0.007
        k = L.smooth(t / dur)
        look(cam, (0.05, -1.7 + 0.5 * k, 1.5), (0, 1.1, 1.15), t, 0.007)

    return update


def fever(cues, dur):
    bunker_room()
    mattress()
    ben = person("#c0553a", "#6a4420", 0.72)
    ben["root"].rotation_euler.x = -math.pi / 2
    ben["root"].location = (0.1, 0.1, 0.42)
    glow = L.area((0.1, 0.75, 1.1), (0.1, 0.95, 0.4), 12, 0.4, "#ff5a3a")
    L.area((-0.8, -0.6, 1.7), (0.1, 0.9, 0.4), 16, 0.8, "#ffc890")
    cam = pov(36)
    right = hand(cam, 1)
    pill = L.cyl(0.018, 0.012, L.mat("#ffffff", 0.35, emit=0.8), (0.0, 0.085, 0.05), (math.pi / 2, 0, 0), parent=right)
    show = cues[-1] - 0.4
    label = text("1 TABLETTE", (0.1, 1.0, 1.15), 0.17, "#ffd76a", 2.2)

    def update(t):
        fear(ben, 0.2, t)
        breathe = abs(math.sin(t * 5.5))
        ben["mouth"].scale = (1.0, 0.35, 0.3 + 0.35 * breathe)
        glow.data.energy = 9 + 6 * breathe
        k = L.smooth((t - show) / 0.6)
        right.location = (L.lerp(0.4, 0.07, k), L.lerp(-0.8, -0.3, k) + math.sin(t * 27) * 0.003, -0.8)
        s = L.out_back((t - show - 0.2) / 0.4) if t > show + 0.2 else 0.0
        label.scale = (s, s, s)
        pill.scale = (1, 1, 1)
        look(cam, (0.1, -0.9, 1.75), (0.1, 1.0, 0.55), t, 0.003)

    return update


def vote_pill(cues, dur):
    L.world("#0d1018", "#030304", 1.0)
    L.area((0, -3, 2), (0, 0, 1), 60, 2, "#ff9a70")
    cards = [(text(label, (0, 0, z), size, color, 2.2), i) for i, (label, z, size, color) in enumerate(
        (("JA", 2.15, 0.65, "#5fe39a"), ("oder", 1.45, 0.25, "#ffffff"), ("NEIN", 0.75, 0.65, "#ff5a47")))]
    next_ = text("FOLGE 4 folgt", (0, 0, -0.15), 0.2, "#9aa4b8", 1.2)
    cam = pov(40)

    def update(t):
        for o, i in cards:
            k = L.clamp((t - i * 0.12 + 0.12) / 0.35)  # erste Karte sofort, kein Schwarzbild
            s = L.out_back(k) * (1 + 0.04 * math.sin(t * 6 + i * 2)) if k > 0 else 0
            o.scale = (s, s, s)
        a = L.smooth((t - 1.0) / 0.5)
        next_.scale = (a, a, a)
        beat = 0.03 * math.exp(-((t % 1.0) * 9))
        look(cam, (0, -5.6 + beat * 4, 1.4), (0, 0, 1.4), t, 0.004)

    return update

SHOTS = {f.__name__: f for f in (news, packing, follow, teaser, evening, alarm, mia, street, choice, vote,
                                 count_cans, child, knocking, peephole, split_cans, latch, vote_door,
                                 door_open, enter, kids, thief, caught, fever, vote_pill)}
