"""Die Einstellungen. Jede baut ihre Szene und liefert update(t) mit t in Sekunden.

`cues` sind die Startzeiten der Sprechzeilen relativ zum Szenenbeginn, `dur` die Szenenlänge.
Dadurch läuft die Animation exakt zum Voiceover.
"""
import math
import random

import lib as L
import sets as S

UPRIGHT = (0, 0, 0)
LYING = (0, math.pi / 2, 0)  # lokal +Z -> Welt +X, lokal -X -> Welt +Z


def _hide_parts(b):
    for p in b["parts"].values():
        S.show(p, 0)


def _lay(b, center, roll=0.0, pitch=0.0, yaw=0.0):
    """Liegende Tonne so setzen, dass ihre Mitte bei `center` ist."""
    b["root"].location = center
    b["root"].rotation_euler = (roll, pitch, yaw)
    b["body"].rotation_euler = LYING
    b["body"].location = (-0.7, 0, 0)
    b["duck"].rotation_euler = (0, -math.pi / 2, 0)


def hook(cues, dur):
    S.garden()
    b = S.barrel()
    _hide_parts(b)
    cam = L.camera(48, 2.4)
    second = cues[1] if len(cues) > 1 else dur / 2

    def update(t):
        k = L.smooth(t / (second + 0.2))
        pos = L.lerp((-1.5, -3.5, 0.35), (-0.9, -5.0, 1.6), k)
        L.aim(cam, (pos[0] + t * 0.05, pos[1] + t * 0.06, pos[2]), (0, 0, L.lerp(0.95, 0.85, k)))
        # Tonne hüpft voller Vorfreude
        h, sq = 0.0, 0.0
        for start in (second, second + 0.55):
            x = (t - start) / 0.45
            if 0 < x < 1:
                h = math.sin(x * math.pi) * 0.3
                sq = -0.08 * math.sin(x * math.pi)
            elif 1 <= x < 1.4:
                sq = 0.07 * math.sin((x - 1) / 0.4 * math.pi)
        b["root"].location = (0, 0, h)
        b["body"].scale = (1 + sq, 1 + sq, 1 - sq)

    return update


def bored(cues, dur):
    S.garden()
    b = S.barrel()
    _hide_parts(b)
    cam = L.camera(62, 2.2)
    drops = S.drops(5, 0.028)

    def update(t):
        k = t / dur
        L.aim(cam, L.lerp((2.5, -4.3, 1.5), (0.5, -4.5, 0.85), L.smooth(k)),
              L.lerp((0, -0.15, 0.95), (0, -0.3, 0.6), L.smooth(k)))
        for i, (o, _) in enumerate(drops):
            x = (t * 1.1 + i * 0.2) % 1.0
            o.location = (0.2, 0.22, 1.57 - x * x * 0.11)
            o.scale = (1, 1, 1 + x) if x < 0.95 else (0, 0, 0)
        sag = 0.025 * math.sin(t * 2.1)
        b["body"].scale = (1 - sag / 2, 1 - sag / 2, 1 + sag)

    return update


def transform(cues, dur):
    S.garden()
    b = S.barrel()
    _hide_parts(b)
    cam = L.camera(46, 2.8)
    go, port_t, turret_t, scope_t, prop_t = (cues + [dur] * 6)[1:6]
    burst = S.drops(40, 0.035, "#ffd766", seed=9)
    rnd = random.Random(11)
    dirs = [(rnd.uniform(-1, 1), rnd.uniform(-1, 0.4), rnd.uniform(-0.4, 1)) for _ in burst]
    events = {"port": port_t, "turret": turret_t, "scope": scope_t, "prop": prop_t,
              "fins": prop_t + 0.35, "lamp": prop_t + 0.65}

    def update(t):
        lift = L.smooth((t - go) / max(0.4, port_t - go))
        tip = L.smooth((t - go - 0.15) / max(0.5, port_t - go))
        b["root"].location = (L.lerp(0, 0.0, tip), 0, lift * 0.55 + math.sin(t * 3) * 0.03 * lift)
        b["root"].rotation_euler = (0, 0, 0)
        b["body"].rotation_euler = (0, tip * math.pi / 2, 0)
        b["duck"].rotation_euler.y = -tip * math.pi / 2
        b["body"].location = (-0.7 * tip, 0, 0.62 * tip)
        shake = math.sin(t * 60) * 0.015 if go - 0.5 < t < go else 0
        b["root"].location.x += shake
        for name, start in events.items():
            S.show(b["parts"][name], (t - start) / 0.35)
        b["blades"].rotation_euler.z = max(0, t - prop_t) ** 2 * 9
        last = max([e for e in events.values() if e <= t], default=None)
        for (o, _), d in zip(burst, dirs):
            age = t - last if last is not None else 9
            if 0 <= age < 0.45:
                r = 0.3 + age * 2.6
                o.location = (d[0] * r, -0.5 + d[1] * r * 0.4, 1.2 + d[2] * r - age * age * 2)
                s = 1 - age / 0.45
                o.scale = (s, s, s)
            else:
                o.scale = (0, 0, 0)
        k = L.smooth(t / dur)
        ang = L.lerp(-0.75, 0.42, k)
        dist = L.lerp(5.2, 6.4, L.smooth((t - go) / 1.5))
        L.aim(cam, (math.sin(ang) * dist, -math.cos(ang) * dist, L.lerp(1.4, 2.2, k)),
              (0, 0, L.lerp(0.75, 1.3, lift)))

    return update


def dive(cues, dur):
    waves = S.pond()
    b = S.barrel()
    cam = L.camera(40, 3.2)
    splash_t = 1.25
    spray = S.drops(170, 0.035, seed=13)
    rnd = random.Random(17)
    vel = [(rnd.uniform(0, math.tau), rnd.uniform(0.3, 1.7), rnd.uniform(1.4, 4.4), rnd.uniform(0, 0.18)) for _ in spray]

    def update(t):
        waves(t, splash_t)
        if t < 0.55:
            z, pitch = 1.15 + math.sin(t * 5) * 0.04, 0.0
        else:
            x = (t - 0.55) / (splash_t - 0.55)
            z = 1.15 + 0.5 * math.sin(L.clamp(x) * math.pi) - 1.15 * L.clamp(x) ** 2
            pitch = L.smooth(x) * 0.55
        if t > splash_t:
            z = 0.0 - (t - splash_t) * 0.8
        _lay(b, (0, 0, z), pitch=pitch)
        b["blades"].rotation_euler.z = t * 22
        for (o, _), (a, out, up, delay) in zip(spray, vel):
            age = t - splash_t - delay
            zz = up * age - 4.9 * age * age
            if age <= 0 or zz < -0.05:
                o.scale = (0, 0, 0)
                continue
            r = 0.45 + out * age
            o.location = (math.cos(a) * r * 1.4, math.sin(a) * r, zz + 0.05)
            o.scale = (1, 1, 1.5)
        shake = math.sin(t * 55) * 0.04 * math.exp(-(t - splash_t) * 5) if t > splash_t else 0
        L.aim(cam, (-2.4 + t * 0.25, -6.0 + t * 0.15, 1.5 + shake), (0, 0, 0.6 - 0.2 * L.smooth(t / dur)))

    return update


def cruise(cues, dur):
    water = S.underwater()
    b = S.barrel()
    cam = L.camera(42, 2.8)
    trail = S.drops(60, 0.035, "#e6fbff", seed=21)

    def update(t):
        water(t)
        x = -1.5 + 2.6 * L.smooth(t / dur * 0.9 + 0.05)
        z = 1.25 + math.sin(t * 1.8) * 0.12
        _lay(b, (x, 0, z), pitch=math.sin(t * 1.8 + 1.4) * 0.07)
        b["blades"].rotation_euler.z = t * 16
        b["duck"].rotation_euler.y = -math.pi / 2 + math.sin(t * 3.2) * 0.22
        for i, (o, _) in enumerate(trail):
            age = (t * 1.4 + i / len(trail) * 2.0) % 2.0
            o.location = (x - 0.95 - age * 0.9, math.sin(i * 7) * 0.22 * age, z + age * age * 0.28 + math.sin(i + t * 6) * 0.05)
            s = 0.4 + age * 0.6 if age < 1.8 else 0
            o.scale = (s, s, s)
        close = L.smooth((t - (cues[-1] if cues else dur * 0.7)) / 0.8)
        pos = L.lerp((x * 0.5 + 1.6 - t * 0.35, -8.0, 1.9), (x + 0.5, -4.8, z + 0.35), close)
        L.aim(cam, pos, L.lerp((x * 0.75, 0, z + 0.1), (x + 0.1, -0.3, z + 0.1), close))

    return update


def leak(cues, dur):
    water = S.underwater()
    b = S.barrel()
    cam = L.camera(55, 2.2)
    reveal = cues[-1]
    jet = S.drops(110, 0.022, "#dffaff", seed=31)

    def update(t):
        water(t + 7)
        sink = max(0.0, t - reveal - 0.45)
        z = 1.25 - sink ** 2 * 0.35 + math.sin(t * 1.8) * 0.05 * (1 - L.clamp(sink))
        roll = math.sin(t * 13) * 0.03 * L.clamp(sink * 3)
        _lay(b, (0, 0, z), roll=roll, pitch=-min(0.35, sink * 0.25))
        b["blades"].rotation_euler.z = t * max(1.0, 14 - sink * 9)
        # Zapfhahn liegt nach dem Kippen unten an der Seite (lokal z=0.24 -> x=-0.46)
        tap = (-0.46, -0.72, z - 0.02)
        b["handle"].rotation_euler.z = L.smooth((t - reveal) / 0.3) * 1.5
        flow = t - reveal - 0.15
        for i, (o, _) in enumerate(jet):
            if flow <= 0:
                o.scale = (0, 0, 0)
                continue
            age = (t * 1.6 + (i * 0.618) % 1) % 1.0
            o.location = (tap[0] + math.sin(i * 12.9) * 0.32 * age, tap[1] - age * 0.35 + math.cos(i * 7.3) * 0.2 * age,
                          tap[2] - 0.05 + age * age * 1.1 + math.sin(i * 3.1) * 0.22 * age)
            s = 0.4 + age * (0.4 + (i % 5) * 0.2)
            o.scale = (s, s, s)
        b["duck"].scale = (1 + 0.3 * L.smooth((t - reveal - 0.5) / 0.2),) * 3
        b["duck"].rotation_euler.y = -math.pi / 2 + math.sin(t * 20) * 0.25 * L.clamp(sink * 2)
        k = L.smooth(t / (reveal + 0.4))
        L.aim(cam, L.lerp((1.9, -7.0, 2.2), (-0.9, -5.0, 1.4), k),
              L.lerp((0, 0, 1.3), (-0.4, -0.6, z + 0.05), k))

    return update


def ending(cues, dur):
    S.garden()
    b = S.barrel()
    _hide_parts(b)
    S.show(b["parts"]["scope"], 1)  # Das Periskop ist als Andenken geblieben
    cam = L.camera(48, 2.6)
    spray = S.drops(40, 0.025, seed=41)
    b["parts"]["scope"].location = (0.1, 0.1, 1.5)
    b["parts"]["scope"].rotation_euler = (0, math.pi / 2, 0)

    def update(t):
        land = L.clamp(t / 0.3)
        b["root"].location = (0, 0, (1 - land * land) * 1.6)
        sq = 0.1 * math.exp(-(t - 0.3) * 6) * math.cos((t - 0.3) * 20) if t > 0.3 else 0
        b["body"].scale = (1 + sq, 1 + sq, 1 - sq)
        b["parts"]["scope"].rotation_euler.z = math.sin(t * 1.4) * 1.2
        for i, (o, _) in enumerate(spray):
            age = (t * 1.9 + (i * 0.618) % 1) % 1.0
            o.location = (math.sin(i * 5) * 0.03 * (1 + age), -0.73 - age * 0.34 + math.cos(i * 3) * 0.02, 0.16 - age * age * 0.14)
            o.scale = (0.7, 0.7, 1.4) if t > 1.6 else (0, 0, 0)
        k = L.smooth(t / dur)
        L.aim(cam, L.lerp((0.8, -4.2, 1.2), (2.2, -7.6, 3.0), k), L.lerp((0, -0.2, 0.8), (0, 0, 1.15), k))

    return update


SHOTS = {"hook": hook, "bored": bored, "transform": transform, "dive": dive,
         "cruise": cruise, "leak": leak, "ending": ending}

import bunker  # noqa: E402

SHOTS.update(bunker.SHOTS)
