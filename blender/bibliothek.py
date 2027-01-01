"""Modell-Baukasten: Autos, Häuser, Figuren aus anpassbaren Werten.

baue(art, **werte) erzeugt ein Modell in der aktuellen Szene.
AUSWAHL enthält die Vorschläge; in den Ordner modelle\\ kommt nur, was ausgewählt wurde.
"""
import math

import bpy

import lib as L
from models import DARK, organic, person, prism, skin


# ---- Autos ----
AUTOFORMEN = {  # Seitenprofile (y, z), vorne = +y
    "limousine": dict(
        rumpf=[(-1.82, .42), (-1.86, .88), (-1.6, 1.0), (-.9, 1.04), (.85, 1.0), (1.55, .88), (1.86, .72), (1.84, .4), (1.5, .32), (-1.5, .32)],
        dach=[(-1.22, .98), (-.82, 1.5), (-.45, 1.6), (.25, 1.58), (.95, .98)],
        fenster=[(-1.04, 1.06), (-.74, 1.48), (.2, 1.48), (.78, 1.06)], achse=1.18, laenge=1.86),
    "kleinwagen": dict(
        rumpf=[(-1.38, .42), (-1.42, 1.0), (-1.2, 1.08), (.7, 1.04), (1.22, .9), (1.44, .7), (1.42, .4), (1.1, .32), (-1.1, .32)],
        dach=[(-1.34, 1.0), (-1.18, 1.68), (-.8, 1.8), (.15, 1.76), (.85, 1.0)],
        fenster=[(-1.18, 1.1), (-1.05, 1.66), (.12, 1.66), (.68, 1.1)], achse=.94, laenge=1.43),
    "gelaendewagen": dict(
        rumpf=[(-1.86, .52), (-1.9, 1.16), (-1.75, 1.24), (.9, 1.2), (1.75, 1.1), (1.9, .9), (1.88, .5), (1.5, .42), (-1.5, .42)],
        dach=[(-1.84, 1.18), (-1.74, 1.96), (-1.5, 2.04), (.4, 2.0), (1.05, 1.18)],
        fenster=[(-1.66, 1.28), (-1.6, 1.9), (.36, 1.9), (.86, 1.28)], achse=1.22, laenge=1.9),
    "pickup": dict(
        rumpf=[(-2.05, .52), (-2.08, 1.14), (1.1, 1.18), (1.85, 1.08), (2.02, .88), (2.0, .5), (1.6, .42), (-1.6, .42)],
        dach=[(-.4, 1.15), (-.34, 1.92), (-.12, 2.0), (.62, 1.96), (1.25, 1.15)],
        fenster=[(-.22, 1.26), (-.2, 1.86), (.58, 1.86), (1.06, 1.26)], achse=1.32, laenge=2.06),
}


def auto(form="limousine", farbe="#c2362b", felgen="#d7dbe0", radgroesse=1.0, loc=(0, 0, 0), dreh=0.0):
    f = AUTOFORMEN[form]
    g = L.empty("auto", loc)
    g.rotation_euler.z = dreh
    lack, glas = L.mat(farbe, .16, .55), L.mat("#122438", .03, .85)
    schwarz, chrom = L.mat(DARK, .55), L.mat(felgen, .12, 1.0)
    prism(f["rumpf"], 1.76, lack, g, .15)
    prism(f["dach"], 1.52, lack, g, .11)
    prism(f["fenster"], 1.55, glas, g, .04)
    (y0, z0), (y1, z1), (y2, z2), (y3, z3) = f["fenster"]
    L.cube((.07, .09, z1 - z0), lack, (.755, (y1 + y2) / 2, (z0 + z1) / 2), parent=g)  # Mittelholm
    L.cube((.07, .09, z1 - z0), lack, (-.755, (y1 + y2) / 2, (z0 + z1) / 2), parent=g)
    prism([(y3 + .03, z3), (y2 + .04, z2 + .03), (y2, z2), (y3 - .03, z3 - .02)], 1.34, glas, g, .01)  # Frontscheibe
    prism([(y0 - .09, z0), (y1 - .05, z1 + .02), (y1 - .01, z1), (y0 - .05, z0)], 1.34, glas, g, .01)  # Heckscheibe
    if form == "pickup":
        for x in (-.82, .82):
            L.cube((.09, 1.55, .22), lack, (x, -1.25, 1.24), parent=g, bevel=.035)
        L.cube((1.72, .09, .22), lack, (0, -2.02, 1.24), parent=g, bevel=.035)
    r, n = .36 * radgroesse, f["laenge"]
    for sx in (-1, 1):
        for y in (-f["achse"], f["achse"]):
            L.cyl(r + .07, .06, schwarz, (sx * .875, y, r + .02), (0, math.pi / 2, 0), g, bevel=.02)
            L.cyl(r, .27, L.mat("#0d0e10", .8), (sx * .86, y, r), (0, math.pi / 2, 0), g, bevel=.09)
            L.cyl(r * .62, .03, chrom, (sx * 1.0, y, r), (0, math.pi / 2, 0), g, bevel=.012)
            for k in range(5):
                a = k / 5 * math.tau
                L.cube((.03, r * .17, r * .47), schwarz, (sx * 1.017, y + math.sin(a) * r * .3, r + math.cos(a) * r * .3),
                       (-a, 0, 0), g, bevel=.012)
            L.cyl(r * .15, .05, chrom, (sx * 1.02, y, r), (0, math.pi / 2, 0), g)
        L.cube((.2, .12, .13), lack, (sx * .96, y3 - .15, z3 + .1), parent=g, bevel=.045)
        L.cube((.4, .07, .14), L.mat("#ff2a1c", .2, emit=3), (sx * .55, -n - .01, f["rumpf"][1][1] - .14), parent=g, bevel=.03)
        L.cube((.38, .07, .13), L.mat("#fff3c8", .2, emit=4), (sx * .54, n - .01, f["rumpf"][-4][1] - .12), parent=g, bevel=.04)
    L.cube((1.7, .12, .17), schwarz, (0, -n, f["rumpf"][0][1]), parent=g, bevel=.05)
    L.cube((1.7, .12, .17), schwarz, (0, n - .02, f["rumpf"][0][1] - .02), parent=g, bevel=.05)
    L.cube((.52, .03, .13), L.mat("#eef1f4", .4), (0, n + .06, f["rumpf"][0][1] + .06), parent=g, bevel=.01)
    return g


# ---- Häuser ----
def _fenster(g, x, y, z, b=.55, h=.7, licht=False, laeden=None):
    rahmen = L.mat("#f3efe6", .6)
    glas = L.mat("#ffd27a", .4, emit=2.0) if licht else L.mat("#1d2b3a", .08, .6)
    L.cube((b + .1, .07, h + .1), rahmen, (x, y, z), parent=g, bevel=.012)
    L.cube((b, .05, h), glas, (x, y - .025, z), parent=g, bevel=.004)
    L.cube((.035, .03, h), rahmen, (x, y - .055, z), parent=g, bevel=.004)
    L.cube((b, .03, .035), rahmen, (x, y - .055, z + h * .12), parent=g, bevel=.004)
    L.cube((b + .18, .16, .06), L.mat("#b9b3a8", .8), (x, y - .04, z - h / 2 - .08), parent=g, bevel=.012)
    if laeden:
        for s in (-1, 1):
            cx = x + s * (b / 2 + .2)
            L.cube((.26, .06, h + .08), L.mat(laeden, .7), (cx, y - .02, z), parent=g, bevel=.012)
            for i in range(6):
                L.cube((.2, .03, .025), L.mat("#00000000"[:7], .8), (cx, y - .055, z - h / 2 + .09 + i * h / 6.4), parent=g, bevel=.004)


def _dach(g, breite, tiefe, z, hoehe, farbe, vorsprung=.3):
    """Satteldach, Giebel nach vorne."""
    b = breite / 2 + vorsprung
    mat = L.mat(farbe, .75, noise=.22, noise_scale=7, bump=.5)
    for s in (-1, 1):
        lang = math.hypot(b, hoehe)
        w = math.atan2(hoehe, b)
        L.cube((lang + .08, tiefe + 2 * vorsprung, .12), mat, (s * b / 2, 0, z + hoehe / 2), (0, s * w, 0), g, bevel=.025)
        for i in range(1, 9):  # Ziegelreihen
            k = i / 9
            L.cube((.05, tiefe + 2 * vorsprung + .02, .05), mat, (s * b * k, 0, z + hoehe * (1 - k) + .075), (0, s * w, 0), g, bevel=.012)


def _giebel(g, breite, y, z, hoehe, material):
    L.mesh_obj("giebel", [(-breite / 2, y, z), (breite / 2, y, z), (0, y, z + hoehe)], [(0, 1, 2)], material, g, smooth=False)


def haus(typ="einfamilienhaus", wand="#e8dcc4", dach="#8e3b2a", laeden="#3f6b4f", tuer="#6b4326", loc=(0, 0, 0), dreh=0.0):
    g = L.empty("haus", loc)
    g.rotation_euler.z = dreh
    putz = L.mat(wand, .92, noise=.06, noise_scale=12, bump=.2)
    holz = L.mat("#7a4a28", .8, noise=.35, noise_scale=5, bump=.3)
    sockel = L.mat("#8d8a84", .9, noise=.25, noise_scale=9, bump=.5)
    tuerm = L.mat(tuer, .55, noise=.2, noise_scale=6)
    if typ in ("einfamilienhaus", "chalet"):
        chalet = typ == "chalet"
        b, t, h = (4.6, 3.6, 2.9) if chalet else (4.0, 3.4, 2.9)
        dh = 1.35 if chalet else 1.7
        y = -t / 2
        L.cube((b, t, h), putz, (0, 0, h / 2), parent=g, bevel=.03)
        L.cube((b + .1, t + .1, .35), sockel, (0, 0, .17), parent=g, bevel=.025)
        _giebel(g, b, y + .001, h, dh * b / (b + (1.4 if chalet else .6)), holz if chalet else putz)
        _dach(g, b, t, h, dh, dach, .7 if chalet else .3)
        if chalet:
            L.cube((b + .04, t + .04, 1.25), holz, (0, 0, h - .62), parent=g, bevel=.02)
            L.cube((b + .5, .75, .1), holz, (0, y - .35, h - 1.25), parent=g, bevel=.02)
            L.cube((b + .5, .08, .09), holz, (0, y - .68, h - .72), parent=g, bevel=.02)
            for i in range(22):
                L.cube((.09, .05, .52), holz, (-b / 2 - .2 + i * (b + .4) / 21, y - .68, h - .98), parent=g, bevel=.012)
        oben = h - .68 if chalet else h - .75
        for x in (-1.15, 1.15):
            _fenster(g, x, y - .04, oben, licht=x > 0, laeden=laeden)
        _fenster(g, -1.15, y - .04, 1.05, licht=False, laeden=laeden)
        _fenster(g, 0, y - .04, h + dh * .3, .45, .45, licht=True)
        L.cube((.85, .08, 1.65), tuerm, (1.0, y - .02, 1.15), parent=g, bevel=.025)
        L.sphere(.045, L.mat("#d9b45a", .2, 1.0), (.72, y - .09, 1.1), parent=g, sub=3)
        L.cube((1.2, .5, .14), sockel, (1.0, y - .25, .22), parent=g, bevel=.03)
        L.cube((.42, .42, 1.1), L.mat("#9a4a36", .9, noise=.3, noise_scale=10, bump=.4), (-1.1, .5, h + dh * .7), parent=g, bevel=.03)
        return g
    stadt = typ == "stadthaus"
    b, t, stock = (3.4, 3.0, 4) if stadt else (5.6, 3.2, 5)
    sh = 1.05
    h = stock * sh + .5
    y = -t / 2
    L.cube((b, t, h), putz, (0, 0, h / 2), parent=g, bevel=.035)
    L.cube((b + .12, t + .12, .4), sockel, (0, 0, .2), parent=g, bevel=.025)
    spalten = (-1.0, 0, 1.0) if stadt else (-2.05, -1.03, 0, 1.03, 2.05)
    for i in range(1, stock):
        L.cube((b + .08, t + .08, .08), L.mat("#cfc8ba", .8), (0, 0, i * sh + .38), parent=g, bevel=.02)
        for j, x in enumerate(spalten):
            _fenster(g, x, y - .04, i * sh + .95, .52, .68, licht=(i * 7 + j * 3) % 4 == 0, laeden=laeden if stadt else None)
    if stadt:
        _fenster(g, -.6, y - .04, .88, 1.5, .85, licht=True)
        L.cube((2.0, .55, .09), L.mat(dach, .6), (-.6, y - .25, 1.45), (.3, 0, 0), g, bevel=.02)
        _giebel(g, b, y + .001, h, .95, putz)
        _dach(g, b, t, h, 1.15, dach, .22)
        tx = 1.15
    else:
        for x in spalten:
            if abs(x) > .5:
                _fenster(g, x, y - .04, .95, .52, .68)
        for i in range(1, stock):
            for x in (-1.54, 1.54):  # Balkone
                L.cube((1.55, .5, .09), sockel, (x, y - .22, i * sh + .45), parent=g, bevel=.02)
                L.cube((1.55, .04, .4), L.mat(laeden, .5, .3), (x, y - .46, i * sh + .68), parent=g, bevel=.012)
        L.cube((b + .25, t + .25, .22), L.mat(dach, .8), (0, 0, h + .1), parent=g, bevel=.05)
        L.cube((1.2, 1.0, .6), sockel, (1.2, .3, h + .5), parent=g, bevel=.04)
        tx = 0
    L.cube((.8, .08, 1.3), tuerm, (tx, y - .03, 1.02), parent=g, bevel=.025)
    L.cube((1.1, .45, .12), sockel, (tx, y - .22, .4), parent=g, bevel=.03)
    return g


# ---- Figuren ----
def _weg(obj):
    for c in list(obj.children):
        _weg(c)
        bpy.data.objects.remove(c)


def _gesicht(kopf, haut, iris, haarfarbe, frisur, bart, brille):
    """Rundes Gesicht mit grossen Augen (Stil des Profilbilds), Radius 0.48 -> auf Figurgrösse verkleinert."""
    k = L.empty("gesicht", (0, 0, 0), kopf)
    k.scale = (.56,) * 3
    h = L.mat(haut, .5, noise=.04, noise_scale=10)
    haar = L.mat(haarfarbe, .45, noise=.18, noise_scale=20)
    organic([[((0, 0, .03), .48)], [((0, -.06, -.2), .36)], [((-.19, -.17, -.14), .23)], [((.19, -.17, -.14), .23)]],
            h, k, voxel=.012, smooth=70)
    organic([[((0, -.455, -.035), .03), ((0, -.468, -.095), .055)]], h, k, voxel=.006, smooth=5)
    for s in (-1, 1):
        organic([[((s * .47, .0, -.04), .09), ((s * .49, .01, .04), .07)]], h, k, voxel=.01, smooth=4)
        x = s * .17
        L.sphere(.115, L.mat("#f6f3ee", .12), (x, -.405, .005), (1, .66, 1.1), k, sub=5)
        L.sphere(.072, L.mat(iris, .15), (x * .95, -.478, -.002), (1, .34, 1), k, sub=4)
        L.sphere(.042, L.mat("#07090c", .08), (x * .94, -.497, -.002), (1, .3, 1), k, sub=4)
        L.sphere(.019, L.mat("#ffffff", .1, emit=2.5), (x * .95 - .022, -.512, .03), (1, .4, 1), k, sub=3)
        lid = [(x + .118 * math.cos(a), -.452 - .03 * math.sin(a), .01 + .128 * math.sin(a))
               for a in [math.radians(d) for d in range(24, 157, 8)]]
        L.tube(lid, .01, L.mat("#2a140c", .55), k)
        organic([[((s * .07, -.45, .19), .02), ((s * .17, -.452, .212), .022), ((s * .27, -.397, .178), .012)]],
                haar, k, voxel=.005, smooth=3)
        L.sphere(.07, L.mat("#f08a78", .6, alpha=.3), (s * .27, -.385, -.14), (1, .3, .65), k, sub=3)
        if brille:
            L.torus(.125, .013, L.mat("#2b2f36", .3, .7), (x, -.535, .0), (math.pi / 2, 0, 0), k)
            L.tube([(s * .29, -.53, .02), (s * .45, -.36, .04), (s * .5, -.02, .02)], .012, L.mat("#2b2f36", .3, .7), k)
    if brille:
        L.tube([(-.048, -.545, .025), (0, -.56, .045), (.048, -.545, .025)], .012, L.mat("#2b2f36", .3, .7), k)
    mund = [(x, -.435 + x * x * .9, -.255 + x * x * 3.2) for x in [i / 100 for i in range(-10, 11, 2)]]
    L.tube(mund, .014, L.mat("#a8474c", .35), k)
    if bart:
        organic([[((-.27, -.2, -.24), .08), ((-.15, -.34, -.38), .11), ((0, -.37, -.43), .12),
                  ((.15, -.34, -.38), .11), ((.27, -.2, -.24), .08)],
                 [((-.02, -.44, -.185), .04), ((-.13, -.42, -.22), .022)], [((.02, -.44, -.185), .04), ((.13, -.42, -.22), .022)]],
                haar, k, voxel=.012, smooth=6)
    # Haare: Kappe mit Aussparung fürs Gesicht, darauf Strähnen
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=.515)
    unten = {"lang": -.34, "kurz": -.06, "dutt": -.12, "glatze": .0}[frisur]
    weg = [v for v in bm.verts if (v.co.y < -.13 and v.co.z < .3 - .7 * max(0, abs(v.co.x) - .3)) or v.co.z < unten
           or (frisur == "glatze" and (v.co.z > .2 or v.co.y < .02))]
    bmesh.ops.delete(bm, geom=weg, context="VERTS")
    me = bpy.data.meshes.new("haar")
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(haar)
    o = L.link(bpy.data.objects.new("haar", me), k)
    o.location = (0, .015, .03)
    m = o.modifiers.new("solid", "SOLIDIFY")
    m.thickness, m.offset = .05, 1
    if frisur != "glatze":
        for x0, x1, x2, z2 in ((-.1, -.27, -.37, .2), (-.02, -.14, -.22, .31), (.05, .0, -.06, .33), (.12, .15, .14, .31), (.18, .3, .38, .2)):
            organic([[((x0, -.24, .48), .085), ((x1, -.42, .41), .062), ((x2, -.43 + abs(x2) * .22, z2), .012)]],
                    haar, k, voxel=.01, smooth=4)
    if frisur == "lang":
        for s in (-1, 1):
            organic([[((s * .45, .05, .1), .14), ((s * .5, .06, -.16), .15), ((s * .49, .03, -.45), .11), ((s * .42, .0, -.6), .03)]],
                    haar, k, voxel=.015, smooth=6)
    if frisur == "dutt":
        organic([[((0, .17, .55), .21)]], haar, k, voxel=.015)
        L.torus(.14, .03, L.mat("#c8402f", .4), (0, .14, .45), (math.radians(-18), 0, 0), k)


def figur(shirt="#3f7fbf", haar="#4a2a14", haut="#f0b894", iris="#4a3020", frisur="kurz", groesse=1.0,
          bart=False, brille=False, loc=(0, 0, 0), dreh=0.0):
    p = person(shirt, haar, groesse)
    _weg(p["head"])
    _gesicht(p["head"], haut, iris, haar, frisur, bart, brille)
    if haut != "#f0b894":  # Hals und Hände an die Hautfarbe anpassen
        neu = L.mat(haut, .48, noise=.05, noise_scale=14)
        for o in [p["root"], *p["root"].children_recursive]:
            if getattr(o, "data", None) and hasattr(o.data, "materials"):
                for i, m in enumerate(o.data.materials):
                    if m == skin():
                        o.data.materials[i] = neu
    p["root"].location, p["root"].rotation_euler.z = loc, dreh
    return p["root"]


ARTEN = {"auto": auto, "haus": haus, "figur": figur}


def baue(art, **werte):
    return ARTEN[art](**werte)


# Kürzel: (Name, Art, Werte)
AUSWAHL = {
    "A1": ("Limousine", "auto", dict(form="limousine", farbe="#c2362b")),
    "A2": ("Kleinwagen", "auto", dict(form="kleinwagen", farbe="#f2b418")),
    "A3": ("Geländewagen", "auto", dict(form="gelaendewagen", farbe="#2f5d46")),
    "A4": ("Pickup", "auto", dict(form="pickup", farbe="#2d5fa8")),
    "H1": ("Einfamilienhaus", "haus", dict(typ="einfamilienhaus")),
    "H2": ("Chalet", "haus", dict(typ="chalet", wand="#eee6d6", dach="#4c4038", laeden="#a8322a")),
    "H3": ("Wohnblock", "haus", dict(typ="wohnblock", wand="#c9bfae", dach="#55565c", laeden="#c46a3a")),
    "H4": ("Stadthaus", "haus", dict(typ="stadthaus", wand="#d99a6c", dach="#5a3a4a", laeden="#2f5f6b")),
    "F1": ("Vater", "figur", dict(shirt="#3d6b52", haar="#3a2212", frisur="kurz", bart=True, groesse=1.08)),
    "F2": ("Mutter", "figur", dict(shirt="#a8415b", haar="#7a3d18", iris="#2f7d6a", frisur="lang", groesse=1.02)),
    "F3": ("Kind", "figur", dict(shirt="#f2b61f", haar="#c98a2e", iris="#2f6a9d", frisur="kurz", groesse=.72)),
    "F4": ("Grossmutter", "figur", dict(shirt="#6a5a9a", haar="#c9c9cc", frisur="dutt", brille=True, groesse=.95)),
}
