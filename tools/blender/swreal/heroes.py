"""The seven playable classes."""
import math

import numpy as np

from swlib import gear as g
from swlib.anims import clips, stance
from swlib.core import V, Model, ball, bezier, box, extrude, horn, loft, tube

from . import kit as k
from .char import AND, OR, Char


def pack(c, style, paint, roll=True, hunch=0.0, crouch=3.0, robe=False, heavy=False, spread=1.0):
    return {"char": c, "clips": clips(style, roll=roll, robe=robe, heavy=heavy), "base": stance(style, hunch, crouch, spread),
            "paint": paint}


def runeblade():
    c = Char("hero_runeblade", 1.9, sex=1, age=.3, muscle=.82, weight=.55, seed=3, bulk=1.06,
             details={"chin/chin-width-incr": .6, "chin/chin-prominent-incr": .5, "nose/nose-hump-incr": .5,
                      "head/head-square": .5, "eyebrows/eyebrows-trans-down": .5, "cheek/l-cheek-bones-incr": .5, "cheek/r-cheek-bones-incr": .5})
    k.shirt(c, "#2c2a2c", "linen", sleeves=2.0)
    k.trousers(c, "#2a2624", "leather")
    c.cover(lambda d: AND(d.z - .50, .84 - d.z, 1.05 - np.maximum(d.armt, 0), .42 - np.where(d.z < .7, d.arm, 0)),
            .012, "chain", "#6a6b6e", 850, smooth=6)
    k.cuirass(c, "#4a505c", trim=k.BRONZE)
    k.gorget(c, "#454a54")
    k.faulds(c, "#484e58", .595, 3)
    k.boots(c, "#211913", top=1.45)
    k.greaves(c, "#4a505a", trim=k.BRONZE)
    k.cuisses(c, "#474d57")
    k.gloves(c, "#1f1915")
    k.vambraces(c, "#4a505c", trim=k.BRONZE)
    c.band(.585 * c.H, .055, k.LEATHER_D, grow=.016, sag=.01)
    c.tabard("#4e141a", .58, .25, .085, grow=.036, trim=k.BRONZE, ragged=.04)
    c.pouch(62, .57 * c.H, 1.1, grow=.03)
    g.pauldron(c, ".L", 1.12, "#4a505a", k.BRONZE, 4, spikes=0)
    g.pauldron(c, ".R", .92, "#4a505a", k.BRONZE, 3)
    c.strap(.64 * c.H, .80 * c.H, -42, 35, .03, grow=.014)
    k.sigil(c, .745 * c.H, .046, k.BRONZE, "2f9fd8", grow=.016)
    c.cape("#3c1014", .66, 1.15, ragged=.10, top=.822)
    c.beard("#1c130d", .030, tufts=30)
    c.hair("#1e150e", .09, locks=55, volume=.010, raise_=.001)
    c.eyes()
    c.skin("#a9795d")
    g.sword(c, ".R", 1.08, .050, "#848c96", k.BRONZE, glow="2a8fc4")
    return pack(c, "sword", c.painter(iris="#4d6a78", brows="#1c120b", stubble="#1c130d", scars=2))


def aetherist():
    c = Char("hero_aetherist", 1.82, sex=0, age=.05, muscle=.42, weight=.42, seed=5,
             details={"chin/chin-width-decr": .4, "cheek/l-cheek-bones-incr": .7, "cheek/r-cheek-bones-incr": .7,
                      "nose/nose-scale-horiz-decr": .3, "mouth/mouth-scale-vert-incr": .2, "head/head-oval": .5})
    plum, night, trim = "#47182c", "#1e1620", "#8a7042"
    k.shirt(c, plum, "cloth", sleeves=1.86, off=.008, neck=.838, vneck=.22)
    k.trousers(c, "#171216")
    k.boots(c, "#1d1418", top=1.4)
    c.cover(lambda d: AND(d.z - .585, .760 - d.z - np.exp(-(d.x / .03) ** 2) * .025, .34 - d.arm), .016, "leather", "#2a1a20", 800,
            smooth=8, rim=.008, bust=True)
    for z in (.615, .645, .675, .705, .735):
        c.strap(z * c.H, (z + .014) * c.H, -16, 16, .006, "#6e5a3a", "gold", grow=.006, n=4)
    c.skirt(night, .598, .045, 1.95, grow=.010, seg=40, rows=10)
    c.skirt(plum, .600, .035, 2.15, gap=58, grow=.022, seg=36, rows=10, ragged=.02, trim=trim)
    c.band(.600 * c.H, .060, "#24160f", grow=.028, sag=.012)
    c.tabard("#33183a", .585, .13, .055, back=False, grow=.072, trim=trim)
    c.pouch(70, .565 * c.H, 1.0, grow=.03)
    c.pouch(-105, .57 * c.H, .8, grow=.03)
    # wide hanging sleeves
    for s in (".L", ".R"):
        el, wr = c.j["elbow" + s], c.j["wrist" + s]
        rings = [(el.lerp(wr, .02), .046, .048), (el.lerp(wr, .45), .056, .066), (el.lerp(wr, .80), .068, .090), (el.lerp(wr, .99), .078, .118)]
        c.m.add(loft(rings, 18, "cloth", plum, "forearm" + s, cap=(False, False), jitter=.005, rng=c.m.rng))
        k.ring_(c, el.lerp(wr, .97), (wr - el).normalized(), .076, .113, .014, trim, "gold", "forearm" + s, seg=18, thick=.004)
        k.arm_band(c, s, .62, .03, "#6e5a3a", "gold")
    k.gloves(c, "#24161c", cuff=1.6, tris=900)
    # layered capelet and collar
    c.cover(lambda d: AND(d.z - .765 + np.abs(d.x) * .12, .852 - d.z, .62 - d.armt, .5 - d.head), .026, "suede", "#24101c", 700,
            smooth=10, rim=.012, hide=False)
    for z, spread_, n in ((.800, 34, 9), (.772, 44, 13)):
        for i in range(n):
            t = i / (n - 1) * 2 - 1
            p = c.surface_point((z + .022 * t * t) * c.H, math.radians(t * spread_), .006)
            c.m.add(ball(p, .0075, "#8a7042", "chest", "gold", 1))
    k.sigil(c, .722 * c.H, .030, trim, "9a5cd8", grow=.012)
    c.cape("#2a0f1e", .66, 1.05, ragged=.07)
    c.hair("#120c0a", .24, locks=80, volume=.012, wild=.25)
    c.eyes()
    c.skin("#b4846a")
    g.staff(c, ".R", "#2e2126", "orb", "4a2a78", 2.08)
    q = c.j["grip.L"] + V((.055, -.035, -.02))
    c.m.add(box(q, (.050, .16, .21), "#3a160f", "hand.L", "leather", bevel=.010))
    c.m.add(box(q + V((.002, -.008, 0)), (.038, .156, .19), "#b8aa84", "hand.L", "linen", bevel=.003))
    c.m.add(box(q + V((.028, 0, 0)), (.006, .055, .055), trim, "hand.L", "gold", bevel=.002))
    return pack(c, "staff", c.painter(iris="#5b3f78", lips="#6e2c34", brows="#160e0b"), robe=True)


def warden():
    c = Char("hero_warden", 1.82, sex=0, age=.2, muscle=.66, weight=.45, seed=7, race=(.15, .1, .75),
             details={"chin/chin-width-decr": .2, "nose/nose-scale-horiz-decr": .2, "cheek/l-cheek-bones-incr": .5,
                      "cheek/r-cheek-bones-incr": .5, "head/head-oval": .3, "mouth/mouth-scale-horiz-incr": .2})
    moss, hide = "#2e3524", "#4a3422"
    k.shirt(c, "#4c4a38", "linen", sleeves=1.9, neck=.845)
    k.trousers(c, "#38301f", "suede")
    k.boots(c, "#2c2015", top=1.12, cuff="#4a3422")
    for s in (".L", ".R"):
        for f in (1.35, 1.62, 1.86):
            kn, an = c.j["knee" + s], c.j["ankle" + s]
            k.leg_band(c, s, kn.lerp(an, f - 1).z, .018, "#1c130c", grow=.018)
    c.cover(lambda d: AND(d.z - .555, .805 - d.z, .36 - d.arm), .016, "leather", hide, 1000, smooth=8, rim=.008, bust=True)
    c.cover(lambda d: AND(d.z - .705, .815 - d.z, .42 - d.arm, -d.y + .0), .024, "leather", "#3a2718", 350, smooth=14, rim=.006, hide=False)
    c.skirt("#2d3420", .59, .34, 1.25, gap=46, grow=.018, ragged=.05, mat="cloth", seg=44)
    c.skirt(hide, .60, .47, 1.12, gap=30, grow=.028, seg=30, mat="leather", folds=.3, rows=4)
    c.band(.595 * c.H, .050, "#21160d", grow=.030)
    c.band(.632 * c.H, .022, "#3a2718", grow=.012, tilt=.012)
    c.strap(.60 * c.H, .815 * c.H, 38, -36, .030, grow=.016)
    c.strap(.60 * c.H, .815 * c.H, 222, 140, .030, grow=.016)
    for a, z in ((55, .575), (-50, .57), (-85, .575), (100, .575)):
        c.pouch(a, z * c.H, 1.0, grow=.032)
    k.gloves(c, "#2a1c12", cuff=1.72)
    k.vambraces(c, "#4a3220", "leather", t1=1.82, trim=None, off=.010)
    k.arm_band(c, ".R", 1.45, .03, "#1c130c", grow=.014)
    g.pauldron(c, ".L", .96, "#43301f", "#6e5a3c", 3, mat="matte")
    # deep hood with its own capelet
    g.hood(c, moss, 1.2, peak=.55, open_deg=64, drape=False, brow=.108)
    c.cover(lambda d: AND(d.z - .755 + np.abs(d.x) * .10 + (d.y > 0) * .02, .862 - d.z, .75 - d.armt, .5 - d.head), .030, "cloth", moss, 800,
            smooth=12, rim=.012, hide=False, folds=.007)
    c.cape("#343c26", .68, 1.12, ragged=.12)
    k.sigil(c, .715 * c.H, .030, k.BRONZE, None, grow=.018)
    c.hair("#3c1e0e", .22, locks=30, volume=.008, raise_=.006, cap=True)
    c.eyes()
    c.skin("#a87558")
    g.quiver(c, "#3a2616", "#6e1f18")
    g.bow(c, ".L", 1.12, "#3c2616")
    return pack(c, "bow", c.painter(iris="#4a5a30", lips="#74403a", brows="#2c160a", warpaint="#1c2412", blood=0))


def berserker():
    c = Char("hero_berserker", 2.0, sex=1, age=.3, muscle=1.0, weight=.72, seed=11, bulk=1.36, race=(.1, 0, .9),
             details={"chin/chin-width-incr": .9, "chin/chin-bones-incr": .7, "head/head-square": .7, "neck/neck-scale-horiz-incr": .8,
                      "nose/nose-hump-incr": .9, "nose/nose-scale-horiz-incr": .4, "eyebrows/eyebrows-trans-down": .9,
                      "torso/torso-vshape-incr": .8})
    k.trousers(c, "#3a2c20", "suede")
    k.boots(c, "#2a1e14", top=1.3, off=.016)
    for s in (".L", ".R"):
        kn, an = c.j["knee" + s], c.j["ankle" + s]
        for f in (1.45, 1.68, 1.88):
            k.leg_band(c, s, kn.lerp(an, f - 1).z, .03, "#17100a", grow=.022)
    k.gloves(c, "#2a1c12", cuff=1.95)
    k.vambraces(c, "#4a3424", "leather", trim=None, off=.014, t0=1.35)
    for s in (".L", ".R"):
        for t in (1.45, 1.62, 1.8):
            k.arm_band(c, s, t, .020, "#6a5a40" if t == 1.62 else "#1c130c", grow=.022)
    k.arm_band(c, ".R", .62, .045, "#2a1c12", grow=.008)
    k.arm_band(c, ".R", .62, .012, "#8a7452", "gold", grow=.016)
    c.strap(.60 * c.H, .80 * c.H, -52, 40, .048, grow=.008)
    c.strap(.60 * c.H, .80 * c.H, 232, 138, .048, grow=.008)
    c.skirt("#46331f", .575, .32, 1.28, grow=.022, gap=34, ragged=.09, mat="suede", seg=36, folds=.7)
    c.tabard("#4a120e", .575, .22, .10, grow=.05, ragged=.07)
    c.band(.583 * c.H, .085, "#2a1a0f", grow=.02, sag=.015)
    c.band(.583 * c.H, .022, "#6a5a40", "gold", grow=.030, sag=.015)
    p = c.surface_point(.575 * c.H, 0, .05)
    g.skull(c.m, p, .055, "hips", "#9a8c70", jaw=False)
    c.pouch(75, .565 * c.H, 1.2, grow=.035)
    c.fur("#453524", .805, 1.05, 190, .055)
    g.pauldron(c, ".L", 1.05, "#4a4440", "#6b5a40", 2, spikes=3)
    c.beard("#24150a", .085, tufts=60)
    c.hair("#2a190c", .17, locks=70, volume=.014, wild=.6, raise_=.004)
    c.eyes()
    c.skin("#9c664a", tris=4200)
    g.axe(c, ".R", 1.02, .33, "#777b80", double=True)
    return pack(c, "twohand", c.painter(iris="#5a3a1c", brows="#24140a", stubble="#24150a", scars=4, warpaint="#4a0d08", blood=.22),
                heavy=True, spread=3)


def necromancer():
    c = Char("hero_necromancer", 1.84, sex=0, age=.45, muscle=.3, weight=.25, seed=13,
             details={"cheek/l-cheek-volume-decr": .8, "cheek/r-cheek-volume-decr": .8, "cheek/l-cheek-bones-incr": .9,
                      "cheek/r-cheek-bones-incr": .9, "chin/chin-prominent-incr": .3, "nose/nose-curve-convex": .5,
                      "head/head-fat-decr": .6})
    black, ash = "#1a1a1d", "#2a2a2c"
    k.shirt(c, black, "cloth", sleeves=1.8, neck=.85, off=.008)
    k.trousers(c, "#141416")
    k.boots(c, "#171412", top=1.4)
    c.cover(lambda d: AND(d.z - .575, .790 - d.z, .36 - d.arm), .016, "leather", "#1c1917", 800, smooth=8, rim=.008, bust=True)
    c.skirt("#101013", .59, .040, 1.9, grow=.012, seg=40, rows=10, ragged=.03)
    c.skirt(ash, .595, .030, 2.2, gap=34, grow=.024, seg=38, rows=11, ragged=.085)
    c.band(.595 * c.H, .045, "#0e0b09", grow=.030, sag=.02)
    c.tabard("#1c2b28", .58, .18, .060, back=False, grow=.075, ragged=.07)
    # ribs laced over the bodice and a bone collar
    for i, z in enumerate((.650, .678, .706, .734)):
        for s in (-1, 1):
            pts = [c.surface_point((z + .016 * t) * c.H, math.radians(s * (6 + 62 * t)), .008) for t in (0, .33, .66, 1)]
            c.m.add(horn(pts, .0095, k.BONE, "chest" if z > .66 else "spine", "bone"))
    c.m.add(tube([c.surface_point(z * c.H, 0, .008) for z in (.63, .66, .70, .74, .775)], .011, 6, "bone", k.BONE, "chest"))
    for i in range(13):
        t = i / 12 * 2 - 1
        p = c.surface_point((.795 + .028 * t * t) * c.H, math.radians(t * 50), .010)
        c.m.add(horn([p, p + V((0, -.012, -.050))], .0075, k.BONE, "chest", "bone", 5))
    g.skull(c.m, c.surface_point(.565 * c.H, math.radians(48), .06), .042, "hips", "#9a8c70")
    c.fur("#17161a", .808, .9, 170, .075)
    for s, sg in ((".L", 1), (".R", -1)):
        sh = c.j["shoulder" + s]
        g.skull(c.m, sh + V((sg * .045, -.015, .055)), .056, "chest", "#a4967a", jaw=False)
        for i, (dx, dz) in enumerate(((.11, .15), (.15, .06), (.06, .18))):
            base = sh + V((sg * .045, .015 + i * .025, .035))
            c.m.add(horn([base, base + V((sg * dx * .55, .02, dz * .8)), base + V((sg * dx, .06, dz))], .016, k.BONE, "chest", "bone", 6))
        el, wr = c.j["elbow" + s], c.j["wrist" + s]
        rings = [(el.lerp(wr, .05), .044, .046), (el.lerp(wr, .55), .052, .068), (el.lerp(wr, .90), .066, .105)]
        c.m.add(loft(rings, 16, "cloth", black, "forearm" + s, cap=(False, False), jitter=.008, rng=c.m.rng))
        k.arm_band(c, s, 1.2, .025, "#0e0b09", grow=.012)
    k.gloves(c, "#141210", cuff=1.75)
    g.hood(c, "#151518", 1.35, peak=.35, open_deg=74, drape=False, brow=.112)
    c.cape("#121214", .73, 1.1, ragged=.19)
    c.hair("#a9a394", .26, locks=46, volume=.007, raise_=.008)
    c.eyes("#8f918a")
    c.skin("#a39a94")
    g.scythe(c, ".R", "2c9a78")
    held = c.j["grip.L"] + V((.03, -.055, .01))
    g.skull(c.m, held, .055, "hand.L", "#8f8268", glow="2c9a78")
    return pack(c, "staff", c.painter(iris="#9fc8b8", lips="#4a3440", brows="#8a8478", pale=.5, veins=.45, glow="#8fd8c0"), robe=True)


def shadowstalker():
    c = Char("hero_shadowstalker", 1.80, sex=0, age=.1, muscle=.7, weight=.4, seed=17, race=(.1, .4, .5),
             details={"cheek/l-cheek-bones-incr": .6, "cheek/r-cheek-bones-incr": .6, "chin/chin-width-decr": .3,
                      "eyes/l-eye-corner1-up": .5, "eyes/r-eye-corner1-up": .5})
    night, hide = "#1d1c22", "#2a2428"
    k.shirt(c, night, "linen", sleeves=2.0, neck=.858, off=.006)
    k.trousers(c, "#1a181c", "leather")
    k.boots(c, "#141014", top=1.1)
    c.cover(lambda d: AND(d.z - .565, .815 - d.z, .36 - d.arm), .014, "leather", hide, 1100, smooth=7, rim=.008, bust=True)
    for z in (.615, .650, .685):
        c.band(z * c.H, .018, "#151013", grow=.004, thick=.005, tilt=.008)
    c.strap(.60 * c.H, .815 * c.H, 40, -38, .028, "#3c2016", grow=.014)
    c.strap(.60 * c.H, .815 * c.H, -40, 38, .028, "#3c2016", grow=.016)
    # sheathed throwing knives along the baldric
    for i in range(4):
        t = .30 + i * .13
        p = c.surface_point((.60 + .215 * t) * c.H, math.radians(40 - 78 * t), .030)
        c.m.add(extrude([(-.010, 0), (0, .075), (.010, 0), (0, -.010)], p, (1, 0, -.45), (.45, 0, 1), .007, "#9aa0a6", "chest", "plate"))
        c.m.add(box(p + V((.008, -.002, -.016)), (.016, .012, .040), "#1c130c", "chest", "leather", bevel=.003))
    c.band(.585 * c.H, .06, "#120d10", grow=.022, sag=.02)
    for a, z in ((60, .565), (-62, .565), (115, .57)):
        c.pouch(a, z * c.H, .95, grow=.034)
    c.skirt("#1f1a26", .575, .33, 1.3, arc=(70, 290), grow=.026, ragged=.11, seg=34)
    c.tabard("#3a1520", .575, .30, .060, back=False, grow=.045, ragged=.09)
    g.pauldron(c, ".R", .96, "#34303c", "#66606c", 3)
    k.vambraces(c, "#38343f", trim="#66606c", off=.011)
    k.greaves(c, "#322e39", off=.018, trim=None)
    for s in (".L", ".R"):
        for t in (.35, .5):
            k.leg_band(c, s, c.j["hip" + s].lerp(c.j["knee" + s], t).z, .022, "#17100e")
    k.gloves(c, "#131014", cuff=1.6)
    # cloth mask over mouth and nose
    c.cover(lambda d: AND(-d.dz - .016 - np.abs(d.x) * .12, d.dz + .09, .055 - d.dy, d.head + d.neck - .5), .006, "linen", "#1a1620", 450,
            smooth=5, rim=.004, hide=True, shell=False, folds=.002)
    g.hood(c, "#1c1924", 1.25, peak=.45, open_deg=66, drape=False, brow=.106)
    c.cover(lambda d: AND(d.z - .772 + np.abs(d.x) * .08 + (d.y > 0) * .02, .862 - d.z, .6 - d.armt, .5 - d.head), .022, "cloth", "#1c1924", 600,
            smooth=12, rim=.01, hide=False, folds=.006)
    c.cape("#1e1a2a", .56, .98, ragged=.20)
    c.hair("#0e0a0c", .10, locks=26, volume=.006, raise_=.004)
    c.eyes()
    c.skin("#b08064")
    g.dagger(c, ".R", "#7e8890", glow="5e8a20")
    g.dagger(c, ".L", "#7e8890", glow="5e8a20")
    return pack(c, "dual", c.painter(iris="#7a8a28", brows="#100a0a", scars=1), crouch=10.0, hunch=9.0, spread=3)


def templar():
    c = Char("hero_templar", 1.88, sex=0, age=.25, muscle=.82, weight=.55, seed=19, race=(0, 0, 1), bulk=1.04,
             details={"chin/chin-width-incr": .3, "chin/chin-bones-incr": .2, "cheek/l-cheek-bones-incr": .4,
                      "cheek/r-cheek-bones-incr": .4, "nose/nose-hump-incr": .2})
    steel, cream, red = "#8d9096", "#a89c80", "#5e1612"
    k.shirt(c, "#3a3430", "linen", sleeves=2.0, neck=.85)
    k.trousers(c, "#33302e", "leather")
    c.cover(lambda d: AND(d.z - .46, .845 - d.z, 1.15 - np.maximum(d.armt, 0), .42 - np.where(d.z < .7, d.arm, 0)),
            .012, "chain", "#77787c", 850, smooth=6)
    k.cuirass(c, steel, trim=k.GOLD, off=.022, ridge=.016)
    k.gorget(c, steel)
    k.boots(c, "#3a3c40", "plate", top=1.5, off=.013, sole="#1c1a18")
    k.greaves(c, steel)
    k.cuisses(c, steel)
    k.faulds(c, steel, .60, 3)
    for sg in (1, -1):
        c.cover(lambda d: AND(d.armt - .35, .88 - d.armt, d.arm - .5, (d.left - .5) * sg), .016, "plate", steel, 200, smooth=10,
                rim=.008, hide=False, shell=False)
    k.vambraces(c, steel, trim=k.GOLD, off=.015)
    k.gloves(c, "#55575c", "plate", cuff=1.8, off=.005)
    c.band(.590 * c.H, .05, k.LEATHER_D, grow=.034, sag=.012)
    c.tabard(cream, .585, .20, .105, grow=.050, trim=k.GOLD, ragged=.03, mat="linen")
    c.pouch(68, .565 * c.H, 1.0, grow=.04)
    for s in (".L", ".R"):
        g.pauldron(c, s, 1.10, "#94979d", k.GOLD, 4)
    k.sigil(c, .738 * c.H, .062, "#7a1c14", None, grow=.012)
    c.cape("#8c8068", .68, 1.15, ragged=.03, mat="linen")
    c.tabard(red, .70, .60, .001, back=False, grow=.0)
    c.hair("#4a2c14", .06, locks=34, volume=.010)
    g.braid(c, "#4a2c14")
    c.m.add(g.ring_band((0, c.j["head"].y + .004, c.eye_z + .040 * c.H), .089, .006, .016, k.GOLD, "head", mat="gold", seg=28, squash=1.18))
    c.eyes()
    c.skin("#ad7c60")
    g.mace(c, ".R", .66, "#83868c")
    g.shield(c, "kite", "#8f836a", "#7c8086", "#6e1a12", 1.0)
    return pack(c, "shield", c.painter(iris="#3c5474", lips="#74403a", brows="#3a220f", scars=1), heavy=True)


MODELS = {
    "hero_runeblade": runeblade, "hero_aetherist": aetherist, "hero_warden": warden, "hero_berserker": berserker,
    "hero_necromancer": necromancer, "hero_shadowstalker": shadowstalker, "hero_templar": templar,
}
