"""Summoned minions. Beast skeletons and clips come from swlib.creatures; the flesh, bone and
stone over them is sculpted here."""
import math
import random

import numpy as np

from swlib import creatures as rigs, gear as g
from swlib.anims import clips, stance
from swlib.core import V, Model, Part, ball, bezier, box, extrude, horn, loft, srgb, surface, tube
from swlib.rig import Clip

from . import bones, kit as k, sdf
from .char import AND, OR, Char

S = lambda p: math.sin(p * math.tau)


def bone_weights(P, sk, names, sharp=4.0):
    """Skin weights from the distance to the rest-pose bone segments."""
    D = []
    for n in names:
        a, b = np.array(sk.head[n]), np.array(sk.tail[n])
        ab = b - a
        t = np.clip((P - a) @ ab / max(ab @ ab, 1e-9), 0, 1)
        D.append(np.linalg.norm(P - a - t[:, None] * ab, axis=1))
    D = np.array(D).T
    W = 1.0 / (D + .02) ** sharp
    W /= W.sum(1, keepdims=True)
    return [{names[j]: float(row[j]) for j in np.nonzero(row > .03)[0]} for row in W]


def organic(m, sk, shape, lo, hi, cell, tris, colour, mat, names, lumps=0.0, seed=1):
    V_, F = sdf.build(shape, lo, hi, cell, tris)
    if lumps:
        from . import mesh as M, tex
        N = M.normals(V_, F)
        V_ = V_ + N * ((tex.fbm(V_.astype(np.float32), 14.0, seed) - .5) * lumps)[:, None]
    weights = bone_weights(V_, sk, names) if len(names) > 1 else names[0]
    return m.add(Part(V_.tolist(), F.tolist(), weights, colour, mat))


def tufts(m, part, n, length, width, colour, direction=(0, .6, -.4), seed=5, mat="fur", where=None):
    """Bristles standing off a surface."""
    rng = random.Random(seed)
    ids = [i for i, v in enumerate(part.verts) if where is None or where(v)]
    if not ids:
        return
    centre = sum(part.verts, V((0, 0, 0))) / len(part.verts)
    col = np.array(srgb(colour))
    for _ in range(n):
        i = ids[rng.randrange(len(ids))]
        p = part.verts[i]
        out = (p - centre).normalized()
        d = (V(direction) + out * .8 + V((rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(-.3, .3)))).normalized()
        m.add(tube([p - out * .006, p + d * length * rng.uniform(.6, 1.4)], [width, .0006], 3, mat,
                   tuple(np.minimum(1, col * rng.uniform(.6, 1.7))), part.weights[i], cap=(False, False)))


# ------------------------------------------------------------------ hound

def hound():
    old = rigs.hound()
    sk = old["skel"]
    m = Model("minion_hound", 31)
    hide, dark, bone = "#2e2420", "#14100e", "#8d8064"
    H = lambda n: np.array(sk.head[n])
    T = lambda n: np.array(sk.tail[n])
    body = sdf.union(
        sdf.ellipsoid((0, -.22, .70), (.175, .22, .225)),           # deep chest
        sdf.ellipsoid((0, .02, .68), (.125, .22, .155)),            # tucked belly
        sdf.ellipsoid((0, .30, .69), (.140, .165, .165)),           # haunches
        sdf.capsule((0, -.30, .80), (0, -.50, .94), .125, .085),    # neck
        sdf.ellipsoid((-.085, -.20, .80), (.075, .11, .12)), sdf.ellipsoid((.085, -.20, .80), (.075, .11, .12)),
        sdf.capsule((0, -.18, .86), (0, .28, .80), .070, .060),     # spine ridge
        k=.06)
    parts = [body]
    for s, side in ((1, ".L"), (-1, ".R")):
        for name, rad in (("fore", ((.090, .052), (.050, .030), (.032, .030))), ("rear", ((.120, .055), (.058, .030), (.030, .028)))):
            for seg, (ra, rb) in zip("abc", rad):
                n = f"{name}_{seg}{side}"
                parts.append(sdf.capsule(H(n), T(n), ra, rb))
            paw = T(f"{name}_c{side}")
            parts.append(sdf.ellipsoid(paw + [0, -.02, .012], (.055, .080, .036)))
    shape = sdf.union(*parts, k=.035)
    names = [n for n in sk.order if n not in ("root", "head", "jaw", "tail1", "tail2")]
    skin = organic(m, sk, shape, (-.34, -.56, -.02), (.34, .50, 1.05), .014, 5200, hide, "fur", names, lumps=.024, seed=31)
    tufts(m, skin, 650, .030, .006, "#2e2420", (0, .9, -.3), 39, where=lambda v: v.z > .20)
    # skull-like head with a long muzzle and a separate jaw
    head = sdf.union(sdf.ellipsoid((0, -.56, .955), (.098, .105, .090)),
                     sdf.capsule((0, -.60, .945), (0, -.83, .915), .062, .034),
                     sdf.capsule((-.075, -.60, .985), (-.02, -.66, 1.0), .028), sdf.capsule((.075, -.60, .985), (.02, -.66, 1.0), .028),
                     sdf.capsule((0, -.48, .93), (0, -.54, .95), .09), k=.03)
    head = sdf.cut(head, sdf.ellipsoid((-.056, -.655, .982), (.022, .028, .018)), sdf.ellipsoid((.056, -.655, .982), (.022, .028, .018)),
                   sdf.ellipsoid((0, -.74, .84), (.09, .17, .045)), k=.012)
    organic(m, sk, head, (-.12, -.87, .84), (.12, -.40, 1.07), .008, 2200, hide, "fur", ["head"], lumps=.012)
    jaw = sdf.union(sdf.capsule((-.05, -.55, .875), (-.012, -.80, .835), .024, .013), sdf.capsule((.05, -.55, .875), (.012, -.80, .835), .024, .013),
                    sdf.ellipsoid((0, -.66, .850), (.042, .12, .020)), k=.02)
    organic(m, sk, jaw, (-.08, -.82, .81), (.08, -.52, .91), .007, 600, dark, "leather", ["jaw"])
    m.add(ball((0, -.845, .925), .024, "#0c0908", "head", "leather", 2, (1.2, .9, .9)))
    for s in (-1, 1):
        m.add(ball((s * .050, -.650, .982), .012, "#ffffff", "head", "glow_c83008", 1))
        m.add(horn([V((s * .062, -.54, 1.02)), V((s * .105, -.50, 1.12)), V((s * .105, -.44, 1.19))], .040, dark, "head", "leather", 7))
        for i in range(6):
            y = -.665 - i * .030
            x = s * (.052 - i * .0055)
            long = .048 if i == 4 else .022
            m.add(horn([V((x, y, .915)), V((x, y - .004, .915 - long))], .0070, "#b8ac8c", "head", "bone", 4))
            m.add(horn([V((x * .85, y + .012, .848)), V((x * .85, y + .010, .848 + long * .8))], .0060, "#b8ac8c", "jaw", "bone", 4))
        side = ".L" if s > 0 else ".R"
        for name in ("fore", "rear"):
            paw = V(sk.tail[f"{name}_c{side}"])
            for dx in (-.030, 0, .030):
                q = paw + V((dx, -.085, .014))
                m.add(horn([q, q + V((dx * .3, -.040, .004)), q + V((dx * .4, -.060, -.012))], .010, bone, f"{name}_c{side}", "bone", 4))
    # ragged mane, exposed spine and ribs
    tufts(m, skin, 420, .060, .010, "#1c1512", (0, .7, .15), 33, where=lambda v: v.z > .80 and v.y < .10)
    for i in range(10):
        y = -.34 + i * .078
        z = .945 - .085 * min(1.0, max(0, y + .2) * 2.2)
        bw = "spine" if y < .10 else "hips"
        m.add(horn([V((0, y, z - .05)), V((0, y + .035, z + .03)), V((0, y + .085, z + .055 - .003 * i))], .022, bone, bw, "bone", 5))
    for s in (-1, 1):
        for i in range(4):
            y = -.18 + i * .065
            m.add(tube([V((s * .09, y, .83)), V((s * .175 - s * i * .012, y + .015, .72)), V((s * .14 - s * i * .012, y + .03, .57 + .02 * i))],
                       [.008, .011, .004], 5, "bone", bone, "spine"))
    m.add(tube([V((0, .42, .73)), V((0, .66, .82)), V((0, .92, .74))], [.048, .032, .006], 9, "skin", hide,
               lambda p: {"tail1": 1} if p.y < .66 else {"tail2": 1}))
    m.add(g.ring_band((0, -.40, .84), .120, .016, .045, "#2a1a12", "neck", "leather", 20, "Y"))
    for i in range(8):
        a = math.tau * i / 8
        d = V((math.cos(a), 0, math.sin(a)))
        base = V((0, -.40, .84)) + d * .133
        m.add(horn([base, base + d * .055], .014, "#5a5a5c", "neck", "iron", 5))
    return {"model": m, "skel": sk, "clips": old["clips"], "height": 1.0, "size": 1024}


# ------------------------------------------------------------------ spider

def spider():
    old = rigs.spider()
    sk = old["skel"]
    m = Model("minion_spider", 32)
    chitin, pale, ice = "#1c222a", "#6a7a84", "#8ca4b0"
    organic(m, sk, sdf.union(sdf.ellipsoid((0, -.07, .44), (.17, .22, .12)), sdf.ellipsoid((0, -.28, .44), (.105, .10, .085)), k=.04),
            (-.2, -.4, .3), (.2, .16, .6), .011, 1400, chitin, "leather", ["body"], lumps=.016)
    abdomen = organic(m, sk, sdf.union(sdf.ellipsoid((0, .35, .56), (.24, .31, .22)), sdf.capsule((0, .06, .46), (0, .2, .52), .05, .09), k=.05),
                      (-.27, -.02, .3), (.27, .69, .8), .014, 1800, "#232a32", "skin", ["abdomen"], lumps=.035, seed=5)
    tufts(m, abdomen, 260, .045, .005, "#56646e", (0, .8, .1), 37)
    rng = random.Random(9)
    for i in range(16):
        base = V((rng.uniform(-.16, .16), rng.uniform(.18, .55), .70))
        base.z = .56 + .20 * math.sqrt(max(0, 1 - (base.x / .25) ** 2 - ((base.y - .35) / .32) ** 2))
        tip = base + V((base.x * .5 + rng.uniform(-.03, .03), rng.uniform(.0, .12), rng.uniform(.07, .20)))
        p = loft([(base, .022, .022), (base.lerp(tip, .5), .015, .012), (tip, .001, .001)], 5, "eye", ice, "abdomen")
        p.flat = True
        m.add(p)
    for dx, dz, r in ((-.036, .040, .020), (.036, .040, .020), (-.070, .020, .011), (.070, .020, .011), (-.018, .068, .010), (.018, .068, .010)):
        m.add(ball((dx, -.368 + abs(dx) * .3, .448 + dz), r, "#ffffff", "body", "glow_5ab8d8", 1))
    for s in (-1, 1):
        m.add(tube([V((s * .045, -.355, .43)), V((s * .068, -.43, .37))], [.040, .028], 9, "leather", chitin, "body"))
        m.add(horn([V((s * .068, -.43, .37)), V((s * .070, -.49, .29)), V((s * .030, -.49, .20))], .024, "#0c0d10", "body", "iron", 7))
        m.add(tube([V((s * .09, -.33, .43)), V((s * .16, -.45, .40)), V((s * .14, -.55, .25))], [.022, .019, .006], 6, "fur", chitin, "body"))
    for bone in sk.order:
        if not bone.startswith("leg"):
            continue
        a, b = sk.head[bone], sk.tail[bone]
        upper = "_a" in bone
        d = b - a
        mid = a.lerp(b, .5) + V((0, 0, .035 if upper else 0)) + (V((d.x, d.y, 0)).normalized() * (0 if upper else .06))
        radii = [.040, .050, .034] if upper else [.034, .024, .004]
        m.add(tube([a, mid, b], radii, 8, "leather", chitin, bone))
        m.add(ball(a, radii[0] * 1.15, "#2a333c", bone, "leather", 2))
        if upper:
            m.add(ball(b, .040, pale, bone, "bone", 2, (1, 1, .9)))
            m.add(horn([b, b + V((d.x, d.y, 0)).normalized() * .05 + V((0, 0, .09))], .016, ice, bone, "eye", 5))
        for i in range(22):
            t = rng.uniform(.05, .9)
            p = a.lerp(mid, t * 2) if t < .5 else mid.lerp(b, t * 2 - 1)
            out = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.4, 1))).normalized()
            m.add(tube([p + out * .02, p + out * .06], [.0035, .0004], 3, "fur", "#4a545c", bone, cap=(False, False)))
    return {"model": m, "skel": sk, "clips": old["clips"], "height": .9}


# ------------------------------------------------------------------ phoenix

def phoenix():
    old = rigs.phoenix()
    sk = old["skel"]
    m = Model("minion_phoenix", 33)
    ash, rust, ember, gold = "#2a1a14", "#64200e", "#a84812", "#b07a22"
    body = sdf.union(sdf.ellipsoid((0, -.03, 1.20), (.15, .20, .16)), sdf.capsule((0, -.10, 1.28), (0, -.27, 1.54), .095, .052),
                     sdf.capsule((0, .05, 1.16), (0, .24, 1.03), .11, .03), sdf.ellipsoid((0, -.31, 1.60), (.072, .085, .072)), k=.05)
    skin = organic(m, sk, body, (-.18, -.42, .9), (.18, .3, 1.7), .012, 1800, rust, "fur", ["body", "neck", "head"], lumps=.01)
    tufts(m, skin, 420, .075, .014, "#7a2a0e", (0, .8, -.45), 41)
    m.add(horn([V((0, -.375, 1.61)), V((0, -.455, 1.595)), V((0, -.480, 1.535))], .034, "#3a2c1c", "head", "bone", 8))
    m.add(horn([V((0, -.375, 1.575)), V((0, -.440, 1.552))], .018, "#2a2016", "head", "bone", 6))
    for s in (-1, 1):
        m.add(ball((s * .056, -.362, 1.622), .012, "#ffffff", "head", "glow_d89020", 1))

    def feather(base, tip, width, bone, colour, glow=False, lift=0.0):
        base, tip = V(base), V(tip)
        d = tip - base
        side = d.cross(V((0, 0, 1))).normalized()
        if side.length < .1:
            side = V((1, 0, 0))
        up = side.cross(d).normalized()
        if up.z < 0:
            up = -up
        verts, faces = [], []
        stations = ((0, .25), (.2, .85), (.45, 1.0), (.7, .85), (.88, .55), (1.0, .06))
        for t, wd in stations:
            c = base + d * t + up * (lift + math.sin(t * math.pi) * .012)
            verts += [c - side * width * wd - up * .006, c + up * .004, c + side * width * wd * .7 - up * .006]
        for i in range(len(stations) - 1):
            for q in range(2):
                a = i * 3 + q
                faces.append((a, a + 1, a + 4, a + 3))
        m.add(Part(verts, faces, bone, colour, "fur"))
        if glow:
            m.add(tube([base + d * .55 + up * (lift + .016), base + d * .95 + up * (lift + .008)], [.006, .001], 4, "glow_c85008", "#ffffff", bone))

    for s, side in ((1, ".L"), (-1, ".R")):
        a, b = "wing_a" + side, "wing_b" + side
        m.add(tube([V((s * .10, -.05, 1.28)), V((s * .36, -.05, 1.40)), V((s * .58, .02, 1.45))], [.062, .045, .034], 8, "fur", ash, a))
        m.add(tube([V((s * .58, .02, 1.45)), V((s * .86, .05, 1.44)), V((s * 1.12, .14, 1.38))], [.034, .022, .008], 8, "fur", ash, b))
        for i in range(12):
            t = i / 11
            base = V((s * (.14 + .44 * t), -.04 + .06 * t, 1.29 + .15 * t))
            feather(base, base + V((s * .10 * t, .36 + .08 * t, -.18 - .10 * t)), .050, a, rust if i % 2 else ash, i % 4 == 0)
            feather(base + V((0, -.02, .012)), base + V((s * .05 * t, .22, -.07)), .042, a, ember if i % 3 else rust, lift=.012)
            feather(base + V((0, -.035, .022)), base + V((s * .02 * t, .11, -.01)), .034, a, gold if i % 2 else ember, lift=.022)
        for i in range(14):
            t = i / 13
            base = V((s * (.56 + .55 * t), .01 + .13 * t, 1.45 - .07 * t))
            tip = base + V((s * (.04 + .46 * t ** 2), .46 - .13 * t, -.24 + .22 * t))
            feather(base, tip, .046, b, ash if i % 2 else rust, i > 8)
            feather(base + V((0, -.015, .012)), base.lerp(tip, .55) + V((0, 0, .03)), .038, b, rust if i % 2 else ember, lift=.012)
            if i < 11:
                feather(base + V((0, -.028, .022)), base.lerp(tip, .25) + V((0, 0, .035)), .032, b, ember, lift=.02)
    for i in range(9):
        x = (i - 4) * .048
        long = 1.0 - abs(i - 4) * .11
        mid = V((x * 1.8, .56, .90 - abs(x) * .1))
        feather((x * .4, .18, 1.10), mid, .046, "tail1", rust if i % 2 else ash)
        feather(mid + V((0, -.12, .05)), (x * 3.0, .56 + .62 * long, .90 - .38 * long), .050, "tail2", ember if i % 2 == 0 else rust, i % 2 == 0)
    for i in range(7):
        x = (i - 3) * .022
        m.add(tube(bezier((x, -.31, 1.665), (x * 2, -.22, 1.78), (x * 3, -.09, 1.79), (x * 4, .03, 1.85 - abs(x) * 2), 6),
                   [.008, .012, .011, .009, .006, .004, .001], 4, "fur", ember if i % 2 else gold, "head", flat=.3))
    return {"model": m, "skel": sk, "clips": old["clips"], "height": .5, "grime": 0.0}


# ------------------------------------------------------------------ imp

def imp():
    """A wiry little fiend: beast skull of a face, horns, leathery wings and a barbed tail."""
    c = Char("minion_imp", 1.05, sex=1, age=.95, muscle=.85, weight=.05, seed=34, stretch=1.3, grip=.3)
    H = c.H
    sk = c.skel
    for s, side in ((1, ".L"), (-1, ".R")):
        sk.bone("wing" + side, (s * .07, .09, .72 * H), (s * .50, .20, .95 * H), "chest")
    sk.bone("tail", (0, .07, .53 * H), (0, .42, .40 * H), "hips")
    skin, dk, horny = "#5c2014", "#240c08", "#2a1c14"
    c.band(.555 * H, .045, "#20130c", grow=.014)
    c.skirt("#2a1a10", .56, .36, 1.4, ragged=.16, grow=.014, seg=22, rows=5, mat="suede")
    c.strap(.60 * H, .79 * H, -44, 40, .026, "#20130c")
    c.fur("#1c100a", .80, .42, 70, .035)
    for s in (".L", ".R"):
        k.arm_band(c, s, 1.6, .030, "#3a3430", "iron")
        k.arm_band(c, s, .7, .022, "#3a3430", "iron")
    # a snouted, heavy-browed head with fangs
    hz, hy = c.eye_z + .002, c.eye_y + .058
    P = lambda x, y, z: np.array([x, hy + y, hz + z])
    head = sdf.union(sdf.ellipsoid(P(0, .008, .012), (.070, .078, .068)),
                     sdf.capsule(P(0, -.045, -.022), P(0, -.108, -.036), .037, .022),
                     sdf.capsule(P(-.052, -.052, .018), P(-.006, -.070, .004), .018), sdf.capsule(P(.052, -.052, .018), P(.006, -.070, .004), .018),
                     sdf.capsule(P(-.048, -.030, -.030), P(-.020, -.070, -.045), .022), sdf.capsule(P(.048, -.030, -.030), P(.020, -.070, -.045), .022),
                     sdf.capsule(P(-.040, -.005, -.045), P(0, -.085, -.074), .016, .020), sdf.capsule(P(.040, -.005, -.045), P(0, -.085, -.074), .016, .020),
                     k=.018)
    head = sdf.cut(head, sdf.ellipsoid(P(-.028, -.078, -.010), (.017, .022, .010)), sdf.ellipsoid(P(.028, -.078, -.010), (.017, .022, .010)),
                   sdf.ellipsoid(P(0, -.095, -.056), (.040, .070, .009)), sdf.ellipsoid(P(-.011, -.128, -.028), (.006, .010, .006)),
                   sdf.ellipsoid(P(.011, -.128, -.028), (.006, .010, .006)), k=.006)
    V_, F = sdf.build(head, P(-.09, -.15, -.10), P(.09, .10, .09), .0058, 2600)
    c.m.add(Part(V_.tolist(), F.tolist(), "head", skin, "skin"))
    for s in (-1, 1):
        c.m.add(ball(P(s * .026, -.064, -.011), .0085, "#ffffff", "head", "glow_d88008", 1, (1.4, .8, .7)))
        for i, long in enumerate((.026, .012, .015, .010)):
            y = -.106 + i * .022
            x = s * (.010 + i * .009)
            c.m.add(horn([V(P(x, y, -.046)), V(P(x, y - .003, -.046 - long))], .0045, "#a89c80", "head", "bone", 4))
            c.m.add(horn([V(P(x * .9, y + .008, -.070)), V(P(x * .9, y + .006, -.070 + long * .8))], .0040, "#a89c80", "head", "bone", 4))
        base = V(P(s * .040, -.020, .060))
        c.m.add(horn(bezier(base, base + V((s * .06, -.02, .09)), base + V((s * .12, .06, .12)), base + V((s * .09, .15, .08)), 8),
                     .030, horny, "head", "bone", 8))
        ear = V(P(s * .062, .012, .004))
        p = loft([(ear, .016, .026), (ear + V((s * .070, .030, .030)), .009, .016), (ear + V((s * .130, .070, .070)), .001, .001)], 6, "skin", skin, "head")
        c.m.add(p)
    for i in range(5):
        p = V(P(0, -.01 + i * .022, .082 - i * i * .005))
        c.m.add(horn([p, p + V((0, .03, .035 - i * .004))], .010, horny, "head", "bone", 4))
    for s, side in ((1, ".L"), (-1, ".R")):
        an = c.j["ankle" + side]
        c.m.add(horn([an + V((0, .02, 0)), an + V((0, .08, .02))], .016, horny, "foot" + side, "bone", 5))
        root = V((s * .07, .085, .72 * H))
        elbow = V((s * .36, .17, 1.03 * H))
        tips = [V((s * .68, .26, .96 * H)), V((s * .56, .26, .68 * H)), V((s * .38, .22, .52 * H)), V((s * .15, .14, .52 * H))]
        bone = "wing" + side
        c.m.add(tube([root, elbow], [.024, .018], 8, "skin", dk, bone))
        for t in tips[:3]:
            c.m.add(tube([elbow, elbow.lerp(t, .55) + V((0, -.012, .012)), t], [.014, .008, .001], 6, "skin", dk, bone))

        def membrane(u, v, root=root, elbow=elbow, tips=tips):
            path = tips
            f = u * (len(path) - 1)
            i = min(int(f), len(path) - 2)
            outer = path[i].lerp(path[i + 1], f - i).lerp(elbow, abs(math.sin((f - i) * math.pi)) * .16)
            inner = elbow.lerp(root, u ** 1.6)
            p = inner.lerp(outer, v)
            return p + V((0, math.sin(v * math.pi) * .02 * math.sin(f * math.pi), 0))

        c.m.add(surface(membrane, 24, 5, "skin", "#38110c", bone))
        c.m.add(horn([elbow, elbow + V((s * .02, -.02, .08))], .016, "#8d7c5a", bone, "bone", 5))
    pts = bezier((0, .07, .53 * H), (0, .34, .34 * H), (0, .50, .42 * H), (0, .50, .66 * H), 12)
    c.m.add(tube(pts, [.032 - .002 * i for i in range(13)], 8, "skin", skin, "tail"))
    c.m.add(extrude([(-.045, 0), (0, .10), (.045, 0), (0, .022)], pts[-1], (1, 0, 0), (0, .05, 1), .012, "#241712", "tail", "bone", .2))
    c.skin(skin, tris=5200, head=False)
    for side in (".L", ".R"):
        for f in c.human.fingers[side]:
            a, b = V(tuple(f[-2])), V(tuple(f[-1]))
            d = (b - a).normalized()
            c.m.add(horn([b - d * .008, b + d * .02, b + d * .032 + V((0, -.014, 0))], .006, "#1c120c", "hand" + side, "bone", 4))
    q = c.j["grip.R"] + V((-.02, -.05, .02))
    c.m.add(ball(q, .030, "#ffffff", "hand.R", "glow_d86010", 2))
    rng = random.Random(4)
    for i in range(7):
        a = math.tau * i / 7
        c.m.add(tube([q + V((math.cos(a) * .02, math.sin(a) * .02, 0)),
                      q + V((math.cos(a + .6) * .04, math.sin(a + .6) * .03, .05)), q + V((rng.uniform(-.02, .02), rng.uniform(-.02, .02), .11 + rng.uniform(0, .06)))],
                     [.009, .006, .0006], 4, "glow_b83808", "#ffffff", "hand.R"))

    def flap(clip, amp, rate):
        keys = []
        n = max(8, clip.frames // 2)
        for i in range(n + 1):
            t = i / n
            pose = dict(clip.sample(t))
            f = S(t * rate)
            pose.update({"wing.L": (0, -amp * f, -amp * .7 * f), "wing.R": (0, amp * f, amp * .7 * f), "tail": (10 * S(t), 0, 22 * S(t + .2))})
            keys.append((t, pose))
        return Clip(clip.name, clip.frames, keys, clip.loop, clip.ground)

    base = {x.name: x for x in clips("claws")}
    out = [flap(base["Idle"], 14, 3), flap(base["Run"], 30, 2), flap(base["Attack"], 26, 2)]
    out[1].name = "Walk"
    return {"char": c, "clips": out, "base": stance("claws", 18, 20, 7), "grime": .5,
            "paint": c.painter(brows="", veins=.55, rot=.3, scars=3)}


# ------------------------------------------------------------------ undead

def grave_servant():
    c = Char("minion_servant", 1.72, sex=1, age=.3, muscle=.4, weight=.3, seed=35)
    H = c.H
    bones.skeleton(c, "#8c8a6c", 1.25, glow="38a850")
    z0 = c.j["head"].z
    c.j["head"] = V((0, c.j["head"].y + .004, z0 + .012))
    g.helm(c, "open", "#3a3834", "#4a4436")
    g.pauldron(c, ".L", .95, "#3a3834", "#4a4436", 3)
    hz = c.j["hips"].z
    k.ring_(c, V((0, c.axis_y(hz), hz + .02)), V((0, 0, 1)), .115, .085, .045, "#1c1a12", "leather", "hips", seg=20)
    from .enemies import _cylinder
    c._add_shell(*_cylinder(c.axis_y(hz), .50 * H, .80 * H, .11, .085))
    c.skirt("#1c261c", .555, .30, 1.3, gap=56, ragged=.17, grow=.006, seg=24, rows=7, mat="linen")
    c.strap(.57 * H, .80 * H, -40, 40, .022, "#1c1a12", grow=.004)
    c.cape("#141c14", .48, .8, ragged=.3, seg=16, rows=10)
    g.sword(c, ".R", .78, .048, "#5c5a4e", "#4a4436")
    g.shield(c, "round", "#24281e", "#4e4e44", "#6a6a52", .85)
    c.m.add(ball((0, c.axis_y(.70 * H), .70 * H), .030, "#ffffff", "chest", "glow_2c8c40", 2))
    return {"char": c, "base": stance("shield", 12, 10, 4),
            "clips": [x for x in clips("shield") if x.name in ("Idle", "Walk", "Attack", "Death")]}


def bone_golem():
    """A hulking construct of fused remains around a corpse-light core."""
    c = Char("minion_golem", 2.3, sex=1, age=.3, muscle=1.0, weight=1.0, seed=36, bulk=1.6, stretch=1.22, arm_out=.085)
    H, j = c.H, c.j
    bone, dark = "#857a5e", "#3a3226"
    rng = random.Random(36)
    bones.skeleton(c, bone, 2.1, glow="38b878", skull_size=1.25, hands=False)

    def lump(centre, radii, weights, colour=bone, tris=260):
        ctr = np.array(centre, float)
        blobs = [sdf.ellipsoid(ctr, np.array(radii))]
        for _ in range(4):
            off = np.array([rng.uniform(-.8, .8) * radii[0], rng.uniform(-.8, .8) * radii[1], rng.uniform(-.8, .8) * radii[2]])
            blobs.append(sdf.capsule(ctr, ctr + off * 1.3, min(radii) * .55, min(radii) * .25))
        V_, F = sdf.build(sdf.union(*blobs, k=.02), ctr - np.array(radii) * 2, ctr + np.array(radii) * 2, min(radii) * .26, tris)
        c.m.add(Part(V_.tolist(), F.tolist(), weights, colour, "bone"))

    for s, side in ((1, ".L"), (-1, ".R")):
        sh, el, wr = j["shoulder" + side], j["elbow" + side], j["wrist" + side]
        hp, kn, an = j["hip" + side], j["knee" + side], j["ankle" + side]
        for p, q, r, name in ((sh, el, .050, "upper_arm" + side), (el, wr, .060, "forearm" + side), (hp, kn, .058, "thigh" + side),
                              (kn, an, .048, "shin" + side)):
            for _ in range(3):
                off = V((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * r * 1.2
                bones.long_bone(c, p + off, q + off * .7, r * rng.uniform(.35, .55), name, dark if rng.random() < .5 else bone, 6)
            k.ring_(c, p.lerp(q, .5), (q - p).normalized(), r * 1.9, r * 1.9, .045, "#2a2018", "leather", name, seg=14)
        lump(sh + V((s * .06, .0, .07)), (.15, .13, .11), "upper_arm" + side)
        bones.skull(c, tuple(sh + V((s * .12, -.08, .12))), 1.05, "upper_arm" + side, bone, glow="38b878" if s > 0 else None, tris=600)
        for i in range(3):
            p = sh + V((s * (.08 + i * .06), .03 + i * .04, .12 - i * .03))
            c.m.add(horn([p, p + V((s * .07, .03, .16)), p + V((s * .16, .06, .26 - i * .05))], .048, bone, "upper_arm" + side, "bone", 6))
        lump(el.lerp(wr, .55), (.095, .095, .12), "forearm" + side)
        lump(wr + V((0, -.02, -.10)), (.12, .11, .13), "hand" + side, dark, 360)
        for i in range(5):
            a = -1.6 + i * .8
            base = wr + V((math.sin(a) * .09, -math.cos(a) * .09, -.16))
            c.m.add(horn([base, base + V((math.sin(a) * .07, -math.cos(a) * .09, -.08)), base + V((math.sin(a) * .08, -math.cos(a) * .13, -.19))],
                         .040, bone, "hand" + side, "bone", 6))
        lump(kn + V((0, -.04, 0)), (.085, .08, .09), "shin" + side)
        lump(an + V((0, -.05, -.04)), (.11, .15, .065), "foot" + side, dark, 300)
        for dx in (-.06, .0, .06):
            p = an + V((dx, -.17, -.06))
            c.m.add(horn([p, p + V((dx * .4, -.11, -.02))], .030, bone, "foot" + side, "bone", 5))
    for i in range(9):
        a = rng.uniform(-1.4, 1.4)
        z = H * rng.uniform(.66, .81)
        bones.skull(c, (math.sin(a) * .24, c.axis_y(z) + .10 + math.cos(a) * .07, z), rng.uniform(.75, 1.0), "chest", "#776c52", jaw=False, tris=380)
    for i in range(10):
        x = rng.uniform(-.26, .26)
        z = rng.uniform(.68, .82) * H
        y = c.axis_y(z) + .14
        c.m.add(horn([V((x, y, z)), V((x * 1.4, y + .14, z + .08)), V((x * 1.8, y + .20 + rng.uniform(0, .1), z + .24))], .045, bone, "chest", "bone", 6))
    lump((0, c.axis_y(.80 * H) + .07, .79 * H), (.22, .11, .12), "chest", dark, 500)
    c.m.add(ball((0, c.axis_y(.70 * H) - .02, .70 * H), .10, "#ffffff", "chest", "glow_2a9860", 3, (1, .7, 1.2), jitter=.25, rng=rng))
    c.m.add(ball((0, c.axis_y(.70 * H) - .02, .70 * H), .065, "#ffffff", "chest", "glow_70e8b0", 2))
    g.chain(c.m, [V((-.30, -.17, .80 * H)), V((-.10, -.24, .66 * H)), V((.16, -.22, .60 * H)), V((.28, -.10, .70 * H))], .040, "chest", "#3e3a34")
    return {"char": c, "base": stance("claws", 16, 12, 7),
            "clips": [x for x in clips("claws", heavy=True) if x.name in ("Idle", "Walk", "Attack", "Death")]}


# ------------------------------------------------------------------ storm spirits

def boulder(m, centre, radii, bone, colour="#4a5058", seed=1, tris=420, rough=.45):
    from . import mesh as M, tex
    ctr, r = np.array(centre, float), np.array(radii, float)
    V_, F = sdf.build(sdf.ellipsoid(ctr, r), ctr - r, ctr + r, float(r.min()) * .22, tris * 3, smooth=0)
    d = V_ - ctr
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    facet = tex.noise(V_.astype(np.float32), 2.2 / float(r.min()) ** .5 * 2.0, seed)
    V_ = V_ + d * ((facet - .5) * float(r.min()) * rough * 2)[:, None]
    V_, F = M.decimate(V_, F, tris)
    part = Part(V_.tolist(), F.tolist(), bone, colour, "rock")
    part.flat = True
    m.add(part)
    return part


def arc(m, points, bone, rng, r=.008, colour="4a98d0", jag=.04, n=3):
    r *= .7
    pts = []
    for a, b in zip(points, points[1:]):
        a, b = V(a), V(b)
        for i in range(n):
            t = i / n
            pts.append(a.lerp(b, t) + (V((rng.uniform(-jag, jag), rng.uniform(-jag, jag), rng.uniform(-jag, jag))) if i else V((0, 0, 0))))
    pts.append(V(points[-1]))
    m.add(tube(pts, [r] * (len(pts) - 1) + [r * .2], 3, "glow_" + colour, "#ffffff", bone))


def elemental():
    old = rigs.elemental()
    sk = old["skel"]
    m = Model("minion_elemental", 37)
    rng = random.Random(37)
    rock, dk = "#484e56", "#343940"
    boulder(m, (0, .03, 1.42), (.33, .23, .27), "body", rock, 1, 900)
    boulder(m, (0, .04, 1.08), (.17, .15, .16), "body", dk, 2)
    boulder(m, (0, .02, .76), (.09, .085, .15), "body", rock, 3, 260)
    boulder(m, (0, 0, .48), (.055, .05, .10), "orbit", dk, 4, 120)
    boulder(m, (0, -.03, 1.79), (.135, .13, .155), "head", rock, 5, 500, .3)
    boulder(m, (0, -.12, 1.83), (.14, .06, .045), "head", dk, 6, 160, .3)
    for s in (-1, 1):
        side = ".L" if s > 0 else ".R"
        m.add(ball((s * .050, -.168, 1.775), .016, "#ffffff", "head", "glow_90d8f8", 1, (1.6, .7, .6)))
        boulder(m, (s * .41, .01, 1.56), (.18, .16, .15), "arm_a" + side, rock, 7 + s, 500)
        boulder(m, (s * .52, -.02, 1.27), (.09, .09, .15), "arm_a" + side, dk, 9 + s, 240)
        boulder(m, (s * .59, -.09, .99), (.12, .12, .19), "arm_b" + side, rock, 11 + s, 420)
        boulder(m, (s * .63, -.18, .70), (.15, .15, .14), "arm_b" + side, dk, 13 + s, 420)
        for i in range(3):
            base = V((s * (.58 + i * .05), -.22, .62))
            p = loft([(base, .045, .040), (base + V((s * .02 * i, -.08, -.20)), .004, .004)], 5, "rock", rock, "arm_b" + side)
            p.flat = True
            m.add(p)
        for base, tip, r, bone in (((s * .09, .0, 1.92), (s * .22, .08, 2.18), .055, "head"),
                                   ((s * .34, .06, 1.64), (s * .58, .16, 1.98), .090, "body"),
                                   ((s * .22, .15, 1.58), (s * .34, .38, 1.90), .065, "body")):
            p = loft([(V(base), r, r * .8), (V(base).lerp(V(tip), .55) + V((s * .02, 0, 0)), r * .6, r * .45), (V(tip), .004, .004)], 5,
                     "rock", "#5a626c", bone)
            p.flat = True
            m.add(p)
            arc(m, [V(base).lerp(V(tip), .4) + V((0, -r * .7, 0)), tip], bone, rng, .005)
        arc(m, [(s * .26, -.08, 1.52), (s * .42, -.13, 1.45), (s * .53, -.10, 1.28)], "arm_a" + side, rng, .007)
        arc(m, [(s * .53, -.11, 1.20), (s * .58, -.20, 1.00), (s * .63, -.31, .74)], "arm_b" + side, rng, .007)
    # light bleeding through fissures in the torso
    m.add(ball((0, -.17, 1.40), .055, "#ffffff", "body", "glow_90d8f8", 2, (1, .7, 1.3), jitter=.3, rng=rng))
    for i in range(7):
        a = math.tau * i / 7
        pts = [V((0, -.19, 1.40))] + [V((math.cos(a) * r, -.235 + r * r * .9, 1.40 + math.sin(a) * r)) for r in (.10, .19)]
        arc(m, pts, "body", rng, .006, jag=.025)
    arc(m, [(0, -.14, 1.28), (0, -.12, 1.08), (0, -.08, .78), (0, -.02, .52)], "body", rng, .008)
    for i in range(9):
        a = math.tau * i / 9
        ctr = (math.cos(a) * .50, math.sin(a) * .36, .90 + .18 * math.sin(a * 2))
        boulder(m, ctr, (.040, .040, .065), "orbit", rock, 20 + i, 80, .6)
    return {"model": m, "skel": sk, "clips": old["clips"], "height": .8, "grime": .3}


def wisp():
    old = rigs.wisp()
    sk = old["skel"]
    m = Model("minion_wisp", 38)
    rng = random.Random(38)
    m.add(ball((0, 0, 1.25), .085, "#ffffff", "body", "glow_b8e8ff", 3, jitter=.12, rng=rng))
    for i in range(5):
        d = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        boulder(m, V((0, 0, 1.25)) + d * .14, (.065, .06, .075), "body", "#3a424c", 40 + i, 130, .6)
    for i in range(12):
        d = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        arc(m, [V((0, 0, 1.25)) + d * .07, V((0, 0, 1.25)) + d * .22, V((0, 0, 1.25)) + d * rng.uniform(.3, .42)], "body", rng, .007, "4a98d0", .045)
    for bone, radius, tilt, n in (("orbit_a", .30, .45, 7), ("orbit_b", .42, -.6, 6)):
        for i in range(n):
            a = math.tau * i / n
            ctr = V((math.cos(a) * radius, math.sin(a) * radius, 1.25 + math.sin(a) * radius * tilt))
            boulder(m, ctr, (.035, .035, .060), bone, "#454d58", 50 + i, 90, .7)
            b = a + .5
            arc(m, [ctr, V((math.cos(b) * radius, math.sin(b) * radius, 1.25 + math.sin(b) * radius * tilt))], bone, rng, .0028, "4a98d0", .02, 4)
    arc(m, [(0, .05, 1.14), (0, .18, .96), (0, .30, .97), (0, .42, .80)], "body", rng, .016)
    return {"model": m, "skel": sk, "clips": old["clips"], "height": .5, "grime": 0.0, "size": 512}


MODELS = {
    "minion_hound": hound, "minion_spider": spider, "minion_phoenix": phoenix, "minion_imp": imp,
    "minion_servant": grave_servant, "minion_golem": bone_golem, "minion_elemental": elemental, "minion_wisp": wisp,
}
