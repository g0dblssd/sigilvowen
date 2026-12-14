"""The eleven enemy archetypes. Model heights match the gameplay hitboxes."""
import math
import random

import numpy as np

from swlib import gear as g
from swlib.anims import clips, stance
from swlib.core import V, ball, bezier, box, extrude, horn, loft, tube

from . import bones, kit as k
from .char import AND, OR, Char


def pack(c, style, paint=None, hunch=0.0, crouch=3.0, spread=3.0, robe=False, heavy=False, **extra):
    out = {"char": c, "clips": clips(style, robe=robe, heavy=heavy), "base": stance(style, hunch, crouch, spread), "paint": paint}
    out.update(extra)
    return out


def wraps(c, side, part, colour="#7d7058", n=5, grow=.006):
    """Filthy bandage windings around a limb."""
    for i in range(n):
        t = .22 + .68 * i / max(1, n - 1)
        if part == "forearm":
            k.arm_band(c, side, 1 + t, .030, colour, "linen", grow=grow + .002 * (i % 2))
        elif part == "upper_arm":
            k.arm_band(c, side, t, .030, colour, "linen", grow=grow)
        else:
            z = c.j["knee" + side].lerp(c.j["ankle" + side], t).z
            k.leg_band(c, side, z, .034, colour, "linen", grow=grow + .002 * (i % 2))


def rags(c, colour, z1=.34, gap=40, seg=28, ragged=.14, mat="linen"):
    c.skirt(colour, .565, z1, 1.3, gap=gap, ragged=ragged, grow=.014, seg=seg, rows=7, mat=mat, folds=.8)


def teeth(c, z, n=7, width=.026, size=.011, colour="#a89a78", open_=.004):
    """Bared teeth at a height relative to the eyes (fractions of H)."""
    H = c.H
    for i in range(n):
        u = i / (n - 1) - .5
        x = u * width * H
        for up in (1, -1):
            zz = c.eye_z + z * H + up * open_ * H
            front = [p for p in c.DV[(np.abs(c.DV[:, 0] - x) < .006) & (np.abs(c.DV[:, 2] - (c.eye_z + z * H)) < .008)]]
            y = min((p[1] for p in front), default=c.eye_y) - .003
            c.m.add(horn([V((x, y + .004, zz)), V((x, y - .002, zz - up * size * H * .6))], .0030 * H, colour, "head", "bone", 4))


def claws(c, length=.05, colour="#4a4034"):
    for side in (".L", ".R"):
        for n, f in enumerate(c.human.fingers[side]):
            a, b = V(tuple(f[-2])), V(tuple(f[-1]))
            d = (b - a).normalized()
            c.m.add(horn([b - d * .01, b + d * length * .6, b + d * length + V((0, -length * .4, 0))], .0085, colour, "hand" + side, "bone", 5))


def spine_spikes(c, z0, z1, n=7, size=.06, colour=bones.BONE):
    for i in range(n):
        z = (z0 + (z1 - z0) * i / (n - 1)) * c.H
        p = c.surface_point(z, math.pi, -.012)
        c.m.add(horn([p, p + V((0, size * .7, size * .45)), p + V((0, size, size * 1.0))], size * .28, colour,
                     c.torso_w(p), "bone", 5))


def raider():
    c = Char("enemy_raider", 1.9, sex=1, age=.3, muscle=.68, weight=.35, race=(.3, 0, .7), seed=23,
             details={"cheek/l-cheek-volume-decr": .8, "cheek/r-cheek-volume-decr": .8, "nose/nose-hump-incr": .8,
                      "chin/chin-prognathism-incr": .4, "eyebrows/eyebrows-trans-down": .8})
    k.trousers(c, "#2e261e", "suede")
    k.boots(c, "#221810", top=1.25)
    c.cover(lambda d: AND(d.z - .53, .80 - d.z + np.abs(d.x) * .1, .36 - d.arm), .012, "leather", "#33231a", 800, smooth=4, rim=.008)
    for z in (.62, .66, .70, .74):
        c.rivets(z * c.H, (-30, -10, 10, 30), grow=.010)
    c.strap(.60 * c.H, .805 * c.H, -48, 40, .035, "#1c120c", grow=.010)
    c.band(.578 * c.H, .06, "#20150e", grow=.018, sag=.012)
    c.pouch(58, .555 * c.H, 1.1, grow=.03)
    rags(c, "#3a1a14", .36, gap=50)
    g.pauldron(c, ".L", 1.10, "#3c3833", "#5c4a36", 3, spikes=3)
    k.vambraces(c, "#2e2018", "leather", ".L", trim=None, off=.012)
    wraps(c, ".R", "forearm", "#6e624c", 6)
    k.arm_band(c, ".R", .65, .04, "#1c120c")
    k.greaves(c, "#3c3833", "iron", off=.018, trim=None, knee=False)
    k.gloves(c, "#1e150e", cuff=1.9)
    g.hood(c, "#2c2018", 1.1, open_deg=70, drape=False, brow=.108)
    c.cover(lambda d: AND(d.z - .768 + np.abs(d.x) * .1, .862 - d.z, .6 - d.armt, .5 - d.head), .022, "cloth", "#2c2018", 500,
            smooth=12, rim=.01, hide=False, folds=.007)
    c.cover(lambda d: AND(-d.dz - .016 - np.abs(d.x) * .12, d.dz + .09, .055 - d.dy, d.head + d.neck - .5), .007, "linen", "#4a1a12", 400,
            smooth=5, rim=.004, shell=False, folds=.002)
    c.cape("#35160f", .46, .9, ragged=.22, seg=16, rows=10)
    c.eyes("#8a7c66")
    c.skin("#94664a")
    g.sword(c, ".R", .80, .082, "#6e675e", "#3c3833", curve=.055)
    return pack(c, "sword", c.painter(iris="#7a3010", brows="#1c100a", stubble="#1c120c", scars=3, blood=.25, warpaint="#2a0c08"),
                hunch=10, crouch=9)


def brute():
    c = Char("enemy_brute", 2.34, sex=1, age=.35, muscle=.95, weight=1.0, race=(.15, 0, .85), seed=29, bulk=1.55, head_scale=.92,
             details={"head/head-scale-vert-decr": .5, "neck/neck-scale-horiz-incr": 1.0, "head/head-square": .8,
                      "chin/chin-width-incr": 1.0, "eyebrows/eyebrows-trans-down": 1.0, "stomach/stomach-pregnant-incr": .25})
    H = c.H
    k.trousers(c, "#2a221c", "suede", legt=1.75)
    k.boots(c, "#201710", top=1.3, off=.020)
    c.band(.565 * H, .11, "#241811", grow=.022, sag=.04)
    c.band(.565 * H, .028, "#5a5550", "iron", grow=.036, sag=.04)
    rags(c, "#3a2c1e", .30, gap=20, mat="suede")
    c.tabard("#33110d", .56, .22, .12, grow=.055, ragged=.06)
    for a in (-50, -15, 22, 60):
        p = c.surface_point(.535 * H, math.radians(a), .06)
        bones.skull(c, tuple(p + V((0, 0, -.05))), .55, "hips", "#8d8068", jaw=False, tris=300)
    c.strap(.585 * H, .80 * H, -55, 38, .070, "#22160f", grow=.008)
    c.strap(.585 * H, .80 * H, 235, 142, .070, "#22160f", grow=.008)
    # crude stitches across the belly
    for i in range(8):
        a, z = -26 + i * 5.5, (.655 - i * .012) * H
        p0, p1 = c.surface_point(z - .025, math.radians(a), .004), c.surface_point(z + .025, math.radians(a + 2), .004)
        c.m.add(tube([p0, p1], .006, 4, "leather", "#140b07", "spine"))
    c.m.add(tube([c.surface_point((.655 - i * .012) * H, math.radians(-26 + i * 5.5), .003) for i in range(8)], .008, 5, "leather", "#3a120d", "spine"))
    g.pauldron(c, ".L", 1.20, "#3c3834", "#5c4a36", 3, spikes=4)
    for s in (".L", ".R"):
        k.vambraces(c, "#3c3834", "iron", s, trim="#5c4a36", off=.022)
    k.greaves(c, "#3c3834", "iron", off=.030, trim=None)
    k.gloves(c, "#2a1c12", cuff=1.9)
    # riveted iron muzzle
    c.cover(lambda d: AND(-d.dz - .012, d.dz + .085, .05 - d.dy, d.head + d.neck - .5), .012, "iron", "#48433d", 350, smooth=6,
            rim=.008, shell=False, hide=False)
    for z in (-.026, -.042, -.058):
        front = c.DV[(np.abs(c.DV[:, 0]) < .012) & (np.abs(c.DV[:, 2] - (c.eye_z + z * H)) < .012)]
        y = front[:, 1].min() - .016
        c.m.add(box((0, y, c.eye_z + z * H), (.11, .012, .011), "#8a8884", "head", "plate", bevel=.002))
    el, wr = c.j["elbow.L"], c.j["wrist.L"]
    pts = [el.lerp(wr, .1 + .85 * i / 19) + V((math.cos(i * .83) * .105, math.sin(i * .83) * .105, 0)) for i in range(20)]
    g.chain(c.m, pts, .030, "forearm.L", "#55514c")
    c.eyes("#8a7258")
    c.skin("#84604e", tris=4200)
    g.maul(c, ".R", 1.02, 1.25)
    return pack(c, "twohand", c.painter(iris="#8a3a0c", brows="#2a1a10", stubble="#20140d", scars=8, blood=.2, veins=.15),
                hunch=17, crouch=10, spread=5, heavy=True)


def hexer():
    c = Char("enemy_hexer", 1.9, sex=0, age=.95, muscle=.2, weight=.2, race=(0, .1, .9), seed=31, stretch=1.08,
             details={"nose/nose-hump-incr": 1.0, "nose/nose-scale-vert-incr": .8, "chin/chin-prominent-incr": 1.0,
                      "cheek/l-cheek-volume-decr": 1.0, "cheek/r-cheek-volume-decr": 1.0, "chin/chin-height-incr": .5,
                      "mouth/mouth-angles-down": .8, "head/head-fat-decr": .8})
    H = c.H
    deep, ink = "#171a2c", "#0e1019"
    k.shirt(c, deep, "cloth", sleeves=1.7, neck=.85, off=.008, vneck=0)
    k.trousers(c, ink, tris=400)
    k.boots(c, "#15110e", top=1.6, tris=400)
    c.skirt(ink, .59, .045, 1.9, grow=.012, seg=38, rows=10, ragged=.06)
    c.skirt("#1b1d33", .60, .030, 2.3, gap=40, grow=.024, seg=36, rows=11, ragged=.11)
    c.band(.595 * H, .04, "#120e0b", grow=.03, sag=.02, tilt=.01)
    c.tabard("#241a2a", .585, .14, .06, back=False, grow=.07, ragged=.09)
    for s in (".L", ".R"):
        el, wr = c.j["elbow" + s], c.j["wrist" + s]
        c.m.add(loft([(el.lerp(wr, .0), .042, .044), (el.lerp(wr, .5), .055, .070), (el.lerp(wr, .84), .070, .125)], 16, "cloth", deep,
                     "forearm" + s, cap=(False, False), jitter=.009, rng=c.m.rng))
        wraps(c, s, "forearm", "#4a3c30", 3, .004)
    c.fur("#15131a", .81, 1.0, 150, .10)
    # fetishes, teeth and feathers hung across the chest
    for i in range(9):
        t = i / 8 * 2 - 1
        p = c.surface_point((.755 + .028 * t * t) * H, math.radians(t * 48), .022)
        c.m.add(tube([p + V((0, 0, .03)), p], .002, 3, "leather", "#2a1c12", "chest"))
        c.m.add(horn([p, p + V((0, -.008, -.06 - .03 * (i % 2)))], .011, bones.BONE, "chest", "bone", 5))
    bones.skull(c, tuple(c.surface_point(.718 * H, 0, .04)), .42, "chest", "#8d8068", glow="3a6cd0", jaw=False, tris=350)
    g.hood(c, "#141522", 1.45, peak=.9, open_deg=70, drape=False, brow=.118)
    for s in (-1, 1):
        base = V((s * .06, c.eye_y + .08, c.eye_z + .11))
        main = bezier(base, base + V((s * .14, .02, .08)), base + V((s * .22, .0, .20)), base + V((s * .15, -.04, .30)), 6)
        c.m.add(horn(main, .020, "#4a3c2c", "head", "wood", 5))
        for i in (2, 4):
            c.m.add(horn([main[i], main[i] + V((s * .09, -.02, .06)), main[i] + V((s * .12, -.05, .14))], .011, "#4a3c2c", "head", "wood", 4))
    c.cape("#121424", .70, 1.05, ragged=.20)
    c.hair("#8a8880", .24, locks=34, volume=.006, wild=.5, raise_=.004)
    c.eyes("#9a9a90")
    c.skin("#8c8a7c")
    claws(c, .035, "#2a241c")
    g.staff(c, ".R", "#2a2018", "crook", "2c50a0", 2.12)
    q = c.j["grip.L"] + V((.03, -.07, -.02))
    c.m.add(ball(q, .030, "#ffffff", "hand.L", "glow_3a6cd0", 2))
    return pack(c, "staff", c.painter(iris="#7aa0e0", lips="#3a2a34", brows="#6a6a64", pale=.35, veins=.6, rot=.15, glow="#6a90d8"),
                hunch=16, crouch=6, robe=True)


def guardian():
    """Boss: a crowned grave knight in blackened plate with a two-handed greatsword."""
    c = Char("enemy_guardian", 3.05, sex=1, age=.2, muscle=1.0, weight=.75, seed=37, bulk=1.32, head_scale=.88,
             details={"head/head-scale-vert-decr": .4, "neck/neck-scale-horiz-incr": .8, "torso/torso-vshape-incr": .6})
    H = c.H
    plate, trim, dark = "#3c3c42", "#7a6030", "#262528"
    k.shirt(c, "#1c1a1a", "linen", sleeves=2.0, neck=.858, tris=500)
    k.trousers(c, "#1c1a1a", "leather", tris=500)
    c.cover(lambda d: AND(d.z - .46, .852 - d.z, 1.2 - np.maximum(d.armt, 0), .42 - np.where(d.z < .7, d.arm, 0)),
            .020, "chain", "#48484c", 900, smooth=6)
    k.cuirass(c, plate, "iron", z0=.62, z1=.82, off=.042, trim=trim, ridge=.04)
    k.cuirass(c, plate, "iron", z0=.575, z1=.645, off=.038, trim=None, ridge=0, tris=300)
    k.gorget(c, plate, "iron", .040)
    k.boots(c, "#2e2e33", "iron", top=1.5, off=.030, sole="#141312")
    k.greaves(c, plate, "iron", off=.045, trim=trim)
    k.cuisses(c, plate, "iron", off=.035)
    k.faulds(c, plate, .60, 4, mat="iron")
    for sg in (1, -1):
        c.cover(lambda d: AND(d.armt - .30, .90 - d.armt, d.arm - .5, (d.left - .5) * sg), .030, "iron", plate, 250, smooth=10,
                rim=.012, hide=False, shell=False)
    k.vambraces(c, plate, "iron", trim=trim, off=.032)
    k.gloves(c, "#303034", "iron", cuff=1.8, off=.012)
    c.band(.595 * H, .075, "#1c130d", grow=.045, sag=.02)
    c.tabard("#40100c", .575, .15, .10, grow=.085, trim=trim, ragged=.07)
    c.skirt("#24100e", .56, .20, 1.5, gap=80, grow=.04, seg=30, ragged=.10, rows=8)
    for s, sg in ((".L", 1), (".R", -1)):
        g.pauldron(c, s, 1.42, plate, trim, 4, spikes=3)
        sh = c.j["shoulder" + s]
        bones.skull(c, tuple(sh + V((sg * .12, -.24, .04))), .80, "chest", "#8d8068", glow="c86a10", jaw=False, tris=500)
    c.cape("#4a0e0c", .76, 1.3, ragged=.16, seg=24, rows=14, top=.83)
    c.fur("#1c1714", .815, .85, 120, .07)
    k.sigil(c, .73 * H, .12, trim, "d07810", grow=.035)
    c.head_scale *= 1.06
    g.helm(c, "horned", plate, trim)
    z0, kk = c.j["head"].z, c.head_scale
    for s in (-1, 1):
        c.m.add(ball((s * .016 * H * kk, c.j["head"].y - .064 * H * kk, z0 + .056 * H * kk), .0055 * H, "#ffffff", "head", "glow_e08a10", 1, (1.7, .7, .5)))
    for i in range(9):
        a = math.tau * i / 9
        base = V((math.sin(a) * .052 * H * kk, c.j["head"].y - math.cos(a) * .058 * H * kk, z0 + .122 * H * kk))
        c.m.add(horn([base, base + V((math.sin(a) * .014 * H, -math.cos(a) * .014 * H, .050 * H + .014 * H * (i % 3 == 0)))],
                     .0085 * H, trim, "head", "gold", 5))
    g.sword(c, ".R", 1.95, .11, "#48484e", trim, glow="d06a10")
    grip = c.j["grip.R"]
    d = g.FORWARD.normalized()
    ax = (V((0, 0, 1)) - d * d.z).normalized()
    for t, ln in ((.55, .12), (.95, .10), (1.35, .08)):
        for sg in (-1, 1):
            base = grip + d * t + ax * sg * .095
            c.m.add(horn([base, base + ax * sg * ln + d * .10], .032, "#4e4e54", "hand.R", "iron", 5))
    c.skin("#55504a", head=False, tris=300)
    return pack(c, "twohand", c.painter(iris="#e08a10", pale=.6), hunch=7, crouch=7, spread=6, heavy=True)


def berserker():
    c = Char("enemy_berserker", 2.12, sex=1, age=.2, muscle=1.0, weight=.55, race=(.25, 0, .75), seed=41, bulk=1.3,
             details={"chin/chin-prognathism-incr": .7, "eyebrows/eyebrows-trans-down": 1.0, "nose/nose-flaring-incr": .9,
                      "mouth/mouth-scale-horiz-incr": .6, "neck/neck-scale-horiz-incr": .7})
    H = c.H
    k.trousers(c, "#30231c", "suede", legt=1.7)
    k.boots(c, "#221710", top=1.25)
    wraps(c, ".L", "shin", "#4a3a2a", 4, .012)
    wraps(c, ".R", "shin", "#4a3a2a", 4, .012)
    c.band(.578 * H, .08, "#21150e", grow=.02, sag=.02)
    rags(c, "#33241a", .34, gap=36, mat="suede")
    c.tabard("#4a0e0a", .57, .26, .09, grow=.05, ragged=.08)
    for s in (".L", ".R"):
        wraps(c, s, "forearm", "#42160f", 6, .007)
        k.arm_band(c, s, .60, .035, "#1c110b", grow=.008)
    c.strap(.60 * H, .805 * H, -50, 42, .040, "#1c110b")
    c.fur("#3c352e", .805, 1.1, 190, .075)
    c.cape("#2e2720", .42, .95, ragged=.18, seg=16, rows=9, mat="suede")
    # wolf skull worn over the brow
    z, y = c.eye_z + .075 * H, c.eye_y
    wolf = "#7c705a"
    from . import sdf
    from swlib.core import Part
    P = lambda x, dy, dz: np.array([x, y + dy, z + dz])
    shape = sdf.cut(sdf.union(sdf.ellipsoid(P(0, .075, .015), (.085, .090, .055)), sdf.capsule(P(0, .03, .02), P(0, -.085, -.012), .048, .022),
                              sdf.capsule(P(-.052, .03, .01), P(-.03, -.04, -.004), .016), sdf.capsule(P(.052, .03, .01), P(.03, -.04, -.004), .016), k=.02),
                    sdf.ellipsoid(P(-.040, -.005, .030), (.018, .030, .014)), sdf.ellipsoid(P(.040, -.005, .030), (.018, .030, .014)),
                    sdf.ellipsoid(P(0, .06, -.06), (.10, .12, .055)))
    V_, F = sdf.build(shape, P(-.10, -.11, -.04), P(.10, .17, .09), .006, 700)
    c.m.add(Part(V_.tolist(), F.tolist(), "head", wolf, "bone"))
    for s in (-1, 1):
        c.m.add(horn([V((s * .016, y - .075, z - .020)), V((s * .017, y - .082, z - .062))], .008, "#a8987a", "head", "bone", 5))
        c.m.add(horn([V((s * .052, y + .08, z + .05)), V((s * .082, y + .10, z + .13))], .028, "#2e2720", "head", "fur", 5))
    c.hair("#140d09", .12, locks=40, wild=.8, volume=.010, cap=False)
    c.beard("#140d09", .045, tufts=30)
    k.gloves(c, "#1e130c", cuff=1.95)
    c.eyes("#8a7058")
    c.skin("#8c5a40", tris=4200)
    g.axe(c, ".R", .62, .27, "#77726a", direction=V((-.15, -1, .15)))
    g.axe(c, ".L", .62, .27, "#77726a", direction=V((.15, -1, .15)))
    return pack(c, "dual", c.painter(iris="#a82008", brows="#180d07", stubble="#180d07", scars=6, blood=.7, warpaint="#3c0a06"),
                hunch=12, crouch=11, spread=5)


def shieldbearer():
    c = Char("enemy_shieldbearer", 2.12, sex=1, age=.3, muscle=.95, weight=.7, seed=43, bulk=1.22,
             details={"neck/neck-scale-horiz-incr": .8})
    H = c.H
    plate, trim = "#55585e", "#6a6c70"
    k.shirt(c, "#22201f", "linen", sleeves=2.0, neck=.86, tris=500)
    k.trousers(c, "#22201f", "leather", tris=500)
    c.cover(lambda d: AND(d.z - .45, .855 - d.z, 1.2 - np.maximum(d.armt, 0), .42 - np.where(d.z < .7, d.arm, 0)),
            .014, "chain", "#56575b", 900, smooth=6)
    k.cuirass(c, plate, trim=trim, off=.028, ridge=.022)
    k.gorget(c, plate, off=.026)
    k.boots(c, "#37393e", "plate", top=1.5, off=.018)
    k.greaves(c, plate, off=.030, trim=trim)
    k.cuisses(c, plate, off=.024)
    k.faulds(c, plate, .60, 3)
    for sg in (1, -1):
        c.cover(lambda d: AND(d.armt - .35, .90 - d.armt, d.arm - .5, (d.left - .5) * sg), .022, "plate", plate, 220, smooth=10,
                rim=.01, hide=False, shell=False)
    k.vambraces(c, plate, trim=trim, off=.022)
    k.gloves(c, "#3a3c40", "plate", cuff=1.8, off=.008)
    c.band(.590 * H, .06, "#1c130d", grow=.04, sag=.012)
    c.tabard("#1a2438", .585, .24, .095, grow=.065, trim=trim, ragged=.05, mat="linen")
    for s in (".L", ".R"):
        g.pauldron(c, s, 1.18, plate, trim, 3)
    c.head_scale *= 1.08
    g.helm(c, "great", plate, trim)
    z0, kk = c.j["head"].z, c.head_scale
    for s in (-1, 1):
        c.m.add(ball((s * .017 * H * kk, c.j["head"].y - .058 * H * kk, z0 + .060 * H * kk), .0034 * H, "#ffffff", "head", "glow_3a70b0", 1, (1.8, .7, .5)))
    c.skin("#4a3a32", head=False, tris=300)
    g.mace(c, ".R", .58, "#5e6066")
    g.shield(c, "tower", "#232e44", "#62656a", "#72767c", 1.12)
    return pack(c, "shield", c.painter(), hunch=10, crouch=12, spread=6, heavy=True)


def leaper():
    c = Char("enemy_leaper", 1.86, sex=1, age=.1, muscle=.85, weight=.05, race=(.2, .2, .6), seed=47, stretch=1.24, grip=.35,
             details={"eyebrows/eyebrows-trans-down": 1.0, "nose/nose-scale-vert-decr": .6, "chin/chin-prognathism-incr": 1.0,
                      "mouth/mouth-scale-horiz-incr": .9, "head/head-fat-decr": 1.0, "cheek/l-cheek-bones-incr": 1.0,
                      "cheek/r-cheek-bones-incr": 1.0})
    H = c.H
    k.trousers(c, "#30241a", "suede", legt=1.25, tris=600)
    c.band(.565 * H, .05, "#20150e", grow=.016)
    rags(c, "#3a2a18", .36, gap=70, mat="suede")
    c.strap(.60 * H, .80 * H, -46, 40, .032, "#22160f")
    for s in (".L", ".R"):
        wraps(c, s, "forearm", "#6a5c44", 5)
        wraps(c, s, "shin", "#5c4e3a", 5, .010)
        sh = c.j["shoulder" + s]
        sg = 1 if s == ".L" else -1
        for i in range(3):
            p = sh + V((sg * (.01 + i * .025), .03 + i * .02, .045))
            c.m.add(horn([p, p + V((sg * .05, .05, .09 - i * .012))], .018, "#8d7c5a", "upper_arm" + s, "bone", 5))
    c.fur("#3a1c0c", .815, .9, 120, .09)
    # horned beast mask over the upper face
    c.cover(lambda d: AND(.052 - d.dz, d.dz + .022, .045 - d.dy, d.head - .5, (np.hypot(np.abs(d.x) - c.eye_x / H, d.dz) - .0105)), .012, "bone",
            "#8a7c5c", 600, smooth=4, rim=.008, shell=False, hide=False)
    for s in (-1, 1):
        base = V((s * .045, c.eye_y + .02, c.eye_z + .075))
        c.m.add(horn(bezier(base, base + V((s * .09, .05, .12)), base + V((s * .11, .17, .12)), base + V((s * .07, .25, .02)), 8),
                     .030, "#6a5a3e", "head", "bone", 7))
    spine_spikes(c, .61, .80, 6, .075, "#8d7c5a")
    c.hair("#3c160a", .24, locks=44, wild=1.0, volume=.012, cap=False, raise_=.012)
    teeth(c, -.047, 7, .026, .012)
    c.eyes("#a89060")
    c.skin("#86624a", tris=5200)
    claws(c, .085, "#3a3024")
    return pack(c, "claws", c.painter(iris="#d08a08", brows="#20100a", scars=4, blood=.6, rot=.25, veins=.3, warpaint="#20120a"),
                hunch=30, crouch=30, spread=6)


def necromancer():
    c = Char("enemy_necromancer", 2.0, sex=1, age=1.0, muscle=.15, weight=.05, seed=53, stretch=1.06)
    H = c.H
    robe, deep = "#161d16", "#0b0e0b"
    k.shirt(c, deep, "cloth", sleeves=1.5, neck=.84, tris=500)
    k.boots(c, "#14110d", top=1.4, tris=350)
    c.skirt(deep, .59, .040, 1.9, grow=.012, seg=36, rows=10, ragged=.06)
    c.skirt(robe, .60, .020, 2.35, gap=36, grow=.026, seg=40, rows=12, ragged=.11)
    c.cover(lambda d: AND(d.z - .575, .80 - d.z, .36 - d.arm), .018, "cloth", robe, 700, smooth=8, rim=.008, folds=.006)
    c.band(.595 * H, .04, "#14100a", grow=.035, sag=.02)
    c.tabard("#24321f", .585, .12, .065, back=False, grow=.075, trim="#6a5c3c", ragged=.07)
    for i, z in enumerate((.655, .686, .717, .748)):
        for s in (-1, 1):
            pts = [c.surface_point((z + .018 * t) * H, math.radians(s * (7 + 66 * t)), .012) for t in (0, .33, .66, 1)]
            c.m.add(horn(pts, .012, bones.BONE, "chest", "bone", 5))
    c.m.add(tube([c.surface_point(z * H, 0, .012) for z in (.64, .69, .74, .78)], .014, 6, "bone", bones.BONE, "chest"))
    for s in (".L", ".R"):
        el, wr = c.j["elbow" + s], c.j["wrist" + s]
        c.m.add(loft([(el.lerp(wr, -.25), .044, .046), (el.lerp(wr, .55), .056, .076), (el.lerp(wr, .88), .076, .140)], 16, "cloth", robe,
                     "forearm" + s, cap=(False, False), jitter=.011, rng=c.m.rng))
    k.arm_band(c, ".L", 1.75, .03, "#2a2014")
    k.arm_band(c, ".R", 1.75, .03, "#2a2014")
    c.fur("#10140f", .812, 1.05, 150, .09)
    # tall spined collar and shoulder trophies
    for s, sg in ((".L", 1), (".R", -1)):
        sh = c.j["shoulder" + s]
        c.m.add(extrude([(0, -.02), (.15, .02), (.21, .34), (.14, .22), (.10, .38), (.055, .19), (-.02, .24)],
                        V((sg * .03, c.axis_y(.81 * H) + .10, .805 * H)), (sg, -.22, 0), (0, .24, 1), .022, "#1a2416", "chest", "leather", .06))
        bones.skull(c, tuple(sh + V((sg * .06, -.02, .085))), .62, "upper_arm" + s, "#8d8068", glow="38a848", jaw=False, tris=400)
        for i in range(3):
            base = sh + V((sg * (.02 + i * .03), .03, .05))
            c.m.add(horn([base, base + V((sg * .07, .03, .14)), base + V((sg * .14, .05, .21 - i * .02))], .020, bones.BONE, "chest", "bone", 5))
    c.cape("#0e140e", .74, 1.2, ragged=.22, seg=24)
    # the face is bare bone under the cowl
    bones.skull(c, (0, c.eye_y + .070, c.eye_z + .002), 1.12, "head", "#968a6c", glow="48c858", tris=1400)
    g.hood(c, "#121a12", 1.5, peak=.7, open_deg=66, drape=False, brow=.128)
    for s in (-1, 1):
        base = V((s * .075, c.eye_y + .09, c.eye_z + .12))
        main = bezier(base, base + V((s * .13, .02, .08)), base + V((s * .13, .0, .22)), base + V((s * .04, -.05, .29)), 7)
        c.m.add(horn(main, .028, "#7c6c50", "head", "bone", 7))
        c.m.add(horn([main[3], main[3] + V((s * .11, .0, .04)), main[3] + V((s * .14, -.02, .12))], .016, "#7c6c50", "head", "bone", 5))
    bones.hand(c, ".L", 1.15, "#968a6c", claws="#2a241a")
    bones.hand(c, ".R", 1.15, "#968a6c", claws="#2a241a")
    g.staff(c, ".R", "#241c14", "skull", "38a848", 2.3)
    q = c.j["grip.L"] + V((.03, -.09, .0))
    bones.skull(c, tuple(q), .60, "hand.L", "#8d8068", glow="48c858", tris=450)
    for i in range(5):
        a = i * 1.257
        p = q + V((math.cos(a) * .10, math.sin(a) * .08, -.02))
        c.m.add(tube(bezier(p, p + V((0, 0, .08)), q + V((math.cos(a + 1) * .08, math.sin(a + 1) * .06, .11)), q + V((0, 0, .21)), 6),
                     [.006, .008, .007, .005, .004, .002, .001], 4, "glow_2c8a38", "#ffffff", "hand.L"))
    return pack(c, "staff", c.painter(), hunch=8, crouch=3, robe=True)


def ghoul():
    c = Char("enemy_ghoul", 1.92, sex=1, age=.9, muscle=.35, weight=0.0, race=(0, .1, .9), seed=59, stretch=1.3, grip=.25,
             details={"head/head-fat-decr": 1.0, "cheek/l-cheek-volume-decr": 1.0, "cheek/r-cheek-volume-decr": 1.0,
                      "nose/nose-scale-depth-decr": 1.0, "nose/nose-flaring-incr": .6, "mouth/mouth-scale-horiz-incr": 1.0,
                      "eyes/l-eye-scale-decr": .5, "eyes/r-eye-scale-decr": .5, "chin/chin-prognathism-incr": .6,
                      "ears/l-ear-shape-pointed": 1.0, "ears/r-ear-shape-pointed": 1.0})
    H = c.H
    c.band(.555 * H, .045, "#2c2014", grow=.012, sag=.01)
    rags(c, "#2e2418", .36, gap=50, ragged=.18)
    wraps(c, ".L", "forearm", "#5e5440", 4)
    wraps(c, ".R", "shin", "#5e5440", 4)
    k.arm_band(c, ".R", .7, .035, "#3a3228", "linen")
    c.strap(.62 * H, .80 * H, 30, -50, .022, "#2a1e12")
    spine_spikes(c, .57, .82, 9, .038, "#8a8468")
    c.hair("#2a2418", .18, locks=16, wild=.9, volume=.004, cap=False, raise_=.02)
    teeth(c, -.050, 8, .030, .013, "#9a8c60", .006)
    c.eyes("#a8a060")
    c.skin("#7a7c62", tris=7000, head_tris=3200)
    claws(c, .065, "#2c261a")
    return pack(c, "claws", c.painter(iris="#c8e030", lips="#3a2a26", brows="", pale=.2, rot=.75, veins=.7, blood=.45),
                hunch=44, crouch=26, spread=6)


def skeletonarcher():
    c = Char("enemy_skeletonarcher", 1.92, sex=1, age=.3, muscle=.4, weight=.3, seed=61)
    H = c.H
    bones.skeleton(c, "#9c9076", 1.2, glow="c85a10")
    z0 = c.j["head"].z
    c.j["head"] = V((0, c.j["head"].y + .004, z0 + .012))
    g.helm(c, "open", "#4a3a2c", "#5c4a36")
    g.pauldron(c, ".L", .95, "#3e3026", "#5c4a36", 2, spikes=1)
    k.ring_(c, c.j["elbow.L"].lerp(c.j["wrist.L"], .55), (c.j["wrist.L"] - c.j["elbow.L"]).normalized(), .030, .030, .14, "#3a281c", "leather", "forearm.L")
    hz = c.j["hips"].z
    k.ring_(c, V((0, c.axis_y(hz), hz + .03)), V((0, 0, 1)), .125, .09, .05, "#2a1c12", "leather", "hips", seg=20)
    c._add_shell(*_cylinder(c.axis_y(hz), .50 * H, .80 * H, .12, .09))
    c.skirt("#32281a", .555, .33, 1.3, gap=60, ragged=.16, grow=.006, seg=24, rows=7, mat="linen")
    c.strap(.57 * H, .80 * H, -40, 40, .026, "#2a1c12", grow=.004)
    c.strap(.57 * H, .80 * H, 220, 140, .026, "#2a1c12", grow=.004)
    c.cape("#2c2418", .50, .85, ragged=.26, seg=16, rows=10)
    g.quiver(c, "#2e2014", "#5a4a32")
    g.bow(c, ".L", 1.1, "#3a2c1e")
    return pack(c, "bow", None, hunch=10, crouch=6)


def _cylinder(cy, z0, z1, rx, ry, n=24):
    """A simple wrap surface for layering cloth on bare skeletons."""
    a = np.arange(n) / n * math.tau
    ring = np.stack([np.sin(a) * rx, cy - np.cos(a) * ry], 1)
    V_ = np.vstack([np.c_[ring, np.full(n, z)] for z in (z0, z1)])
    F = [t for i in range(n) for t in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i))]
    return V_, np.array(F)


def vampire():
    c = Char("enemy_vampire", 2.1, sex=1, age=.25, muscle=.5, weight=.35, seed=67, head_scale=.96,
             details={"cheek/l-cheek-bones-incr": 1.0, "cheek/r-cheek-bones-incr": 1.0, "cheek/l-cheek-volume-decr": .7,
                      "cheek/r-cheek-volume-decr": .7, "nose/nose-hump-incr": .4, "chin/chin-prominent-incr": .5,
                      "chin/chin-triangle": .5, "ears/l-ear-shape-pointed": .7, "ears/r-ear-shape-pointed": .7})
    H = c.H
    coat, red, gold = "#151015", "#40080e", "#7e6630"
    k.shirt(c, "#b6b0a6", "linen", sleeves=1.9, neck=.858, tris=600, vneck=0)
    k.trousers(c, "#100e12", "leather")
    k.boots(c, "#0e0c0e", top=1.05)
    c.cover(lambda d: AND(d.z - .53, .835 - d.z, 1.82 - d.armt, .5 - d.head,
                          np.where((d.z > .70) & (d.y < 0), np.abs(d.x) - (d.z - .70) * .22, 1.0)), .016, "suede", coat, 1400, smooth=6, rim=.008)
    c.cover(lambda d: AND(d.z - .60, .775 - d.z, .2 - d.arm, .075 - np.abs(d.x), -d.y), .026, "cloth", red, 300, smooth=8, rim=.006, hide=False)
    for i in range(4):
        z = (.625 + i * .035) * H
        for s in (-1, 1):
            c.rivets(z, (s * 17,), "#8a7038", grow=.012, r=.010)
        c.m.add(tube([c.surface_point(z, math.radians(a), .010) for a in (-17, -6, 6, 17)], .004, 4, "gold", gold, c.torso_w(V((0, 0, z)))))
    c.band(.585 * H, .045, "#1c0a0c", grow=.022)
    c.skirt(coat, .59, .16, 1.75, gap=80, ragged=.06, grow=.022, seg=36, rows=11, mat="suede")
    c.skirt(red, .585, .175, 1.68, gap=90, ragged=.06, grow=.014, seg=28, rows=9)
    for s, sg in ((".L", 1), (".R", -1)):
        g.pauldron(c, s, .86, "#1c141c", gold, 2)
        el, wr = c.j["elbow" + s], c.j["wrist" + s]
        c.m.add(loft([(el.lerp(wr, .45), .040, .042), (el.lerp(wr, .80), .050, .056), (el.lerp(wr, .92), .058, .064)], 14, "cloth", red,
                     "forearm" + s, cap=(False, False)))
        c.m.add(loft([(el.lerp(wr, .88), .030, .030), (wr + V((0, 0, -.02)), .048, .052)], 16, "linen", "#a8a298",
                     "forearm" + s, cap=(False, False), jitter=.006, rng=c.m.rng))
        # flared collar, black outside and crimson within
        outline = [(0, -.03), (.11, .0), (.19, .20), (.11, .15), (.06, .22), (-.01, .08)]
        cyn = c.axis_y(.83 * H)
        c.m.add(extrude(outline, V((sg * .035, cyn + .075, .822 * H)), (sg, -.35, 0), (0, .22, 1), .014, red, "chest", "leather", .05))
    for i, (dz, w) in enumerate(((.822, .030), (.795, .055), (.765, .040), (.742, .010))):
        pass
    c.m.add(loft([(c.surface_point(z * H, 0, .010), w, .016) for z, w in ((.832, .028), (.805, .055), (.775, .040), (.745, .006))],
                 10, "linen", "#b0aa9e", "chest", jitter=.006, rng=c.m.rng))
    c.m.add(ball(c.surface_point(.822 * H, 0, .030), .022, "#ffffff", "chest", "glow_8a0c18", 1, (1, .7, 1.3)))
    c.cape("#170c12", .76, 1.3, ragged=.05, seg=24, rows=15, top=.82)
    c.hair("#0e0a0c", .10, locks=46, volume=.008)
    k.gloves(c, "#1a1014", cuff=1.95)
    teeth(c, -.043, 4, .016, .016, "#c8beaa", .0)
    c.eyes("#9a8080")
    c.skin("#b0a6a4")
    g.sword(c, ".R", 1.05, .030, "#8a8e96", gold)
    return pack(c, "sword", c.painter(iris="#c00c18", lips="#4a1018", brows="#100a0c", pale=.75, veins=.3, glow="#d01828"), crouch=2)


MODELS = {
    "enemy_raider": raider, "enemy_brute": brute, "enemy_hexer": hexer, "enemy_guardian": guardian,
    "enemy_berserker": berserker, "enemy_shieldbearer": shieldbearer, "enemy_leaper": leaper,
    "enemy_necromancer": necromancer, "enemy_ghoul": ghoul, "enemy_skeletonarcher": skeletonarcher,
    "enemy_vampire": vampire,
}
