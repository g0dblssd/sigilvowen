"""The three townsfolk."""
import math

from swlib import gear as g
from swlib.anims import clips, stance
from swlib.core import V, ball, bezier, box, extrude, horn, loft, tube

from . import bones, kit as k
from .char import AND, Char


def pack(c, style, paint, hunch=0.0, crouch=2.0):
    keep = ("Idle", "Cast")
    return {"char": c, "clips": [x for x in clips(style, robe=True) if x.name in keep], "base": stance(style, hunch, crouch, 1.0), "paint": paint}


def mantle(c, colour, z=.765, mat="cloth", off=.028, armt=.6, folds=.007):
    c.cover(lambda d: AND(d.z - z + abs(d.x) * .1, .862 - d.z, armt - d.armt, .5 - d.head), off, mat, colour, 800, smooth=12,
            rim=.012, hide=False, folds=folds)


def guide():
    """An old sigil-weaver: pale weathered robes, deep hood and a lantern staff."""
    c = Char("npc_guide", 1.82, sex=1, age=1.0, muscle=.35, weight=.4, seed=71,
             details={"cheek/l-cheek-volume-decr": .5, "cheek/r-cheek-volume-decr": .5, "nose/nose-hump-incr": .5})
    H = c.H
    robe, inner = "#6e6656", "#24323a"
    k.shirt(c, inner, "cloth", sleeves=1.7, neck=.85)
    k.trousers(c, "#2a2620", tris=400)
    k.boots(c, "#241a12", top=1.45, tris=400)
    c.skirt(inner, .59, .050, 1.7, grow=.012, seg=36, rows=10)
    c.skirt(robe, .60, .040, 2.05, gap=54, grow=.024, seg=40, rows=12, ragged=.035, trim="#7a6434")
    c.cover(lambda d: AND(d.z - .58, .815 - d.z, .36 - d.arm), .020, "cloth", robe, 700, smooth=8, rim=.01, folds=.006)
    c.band(.590 * H, .06, "#35241a", grow=.04, sag=.012)
    c.band(.612 * H, .022, "#7a6434", grow=.045, tilt=.012)
    c.tabard("#1d3a48", .585, .15, .07, back=False, grow=.072, trim="#8a7040")
    for s in (".L", ".R"):
        el, wr = c.j["elbow" + s], c.j["wrist" + s]
        c.m.add(loft([(el.lerp(wr, .0), .046, .048), (el.lerp(wr, .55), .056, .068), (el.lerp(wr, .92), .070, .100)], 16, "cloth", robe,
                     "forearm" + s, cap=(False, False), jitter=.005, rng=c.m.rng))
    mantle(c, "#56503f")
    g.hood(c, "#5c5546", 1.35, peak=.25, open_deg=66, drape=False, brow=.112)
    c.beard("#8e8a82", .20, tufts=90)
    c.hair("#8e8a82", .18, locks=30, volume=.006, raise_=.008)
    k.sigil(c, .742 * H, .048, "#8a7040", "3a8cc0", grow=.012)
    c.m.add(tube([V((.17, .03, .98)), V((.25, -.01, .72))], .038, 10, "leather", "#4a301c", "hips"))
    c.pouch(-70, .555 * H, 1.3, grow=.045)
    c.eyes()
    c.skin("#a8785c")
    g.staff(c, ".R", "#46331f", "lantern", "4a9cd0", 1.95)
    return pack(c, "staff", c.painter(iris="#4a6478", brows="#9a968e", veins=.12), hunch=12)


def merchant():
    """Varra, relic broker: wide hat, rust-red scarf and an overloaded pack."""
    c = Char("npc_merchant", 1.80, sex=0, age=.5, muscle=.55, weight=.6, race=(.45, .15, .4), seed=73,
             details={"cheek/l-cheek-bones-incr": .4, "cheek/r-cheek-bones-incr": .4, "nose/nose-hump-incr": .3})
    H = c.H
    coat, leather, gold = "#47291a", "#2e1e12", "#8a6c30"
    k.shirt(c, "#8a7a5c", "linen", sleeves=1.9, neck=.845)
    k.trousers(c, "#2a231c", "suede")
    k.boots(c, "#20150e", top=1.05, cuff="#3c2616")
    c.cover(lambda d: AND(d.z - .575, .805 - d.z, 1.75 - d.armt, .5 - d.head,
                          np_where((d.z > .70) & (d.y < 0), abs(d.x) - (d.z - .70) * .2, 1.0)), .018, "suede", coat, 1200, smooth=7,
            rim=.008, folds=.004, bust=True)
    c.skirt(coat, .59, .25, 1.55, gap=84, ragged=.05, grow=.022, seg=36, rows=9, mat="suede")
    c.band(.590 * H, .05, leather, grow=.035, sag=.02)
    c.band(.620 * H, .03, "#6a5020", "cloth", grow=.028, tilt=.014)
    for a, z, sz in ((55, .575, 1.2), (-52, .57, 1.3), (-95, .578, 1.0), (105, .575, 1.1)):
        c.pouch(a, z * H, sz, grow=.04)
    c.strap(.60 * H, .815 * H, 38, -34, .03, leather, grow=.02)
    k.gloves(c, leather, cuff=1.7)
    k.vambraces(c, leather, "leather", trim=gold, off=.012)
    mantle(c, "#5a1a10", .810, "linen", .026, .25, .011)
    c.tabard("#5a1a10", .80, .66, .045, back=False, grow=.03)
    for i in range(5):
        p = c.surface_point((.735 - .008 * (2 - abs(i - 2))) * H, math.radians(-28 + i * 14), .008)
        c.m.add(ball(p, .013, "#b08830", "chest", "gold", 1))
    c.hair("#140c08", .20, locks=50, volume=.010)
    c.eyes()
    c.skin("#7a4a32")
    # wide travelling hat
    z0, y0 = c.eye_z + .038 * H, c.eye_y + .045 * H

    def brim(u, v):
        a = u * math.tau
        r = (.050 + (.066 + .008 * math.sin(a * 2 + 1)) * v) * H
        return V((math.sin(a) * r, y0 - math.cos(a) * r, z0 + (.016 * v * abs(math.sin(a)) - .014 * v * max(0, math.cos(a))) * H))

    c.m.add(g.surface(brim, 30, 4, "suede", "#2a1a10", "head", closed_u=True))
    c.m.add(loft([((0, y0, z0 - .002 * H), .053 * H, .062 * H), ((0, y0 + .002 * H, z0 + .040 * H), .049 * H, .056 * H),
                  ((0, y0 + .004 * H, z0 + .058 * H), .030 * H, .036 * H)], 18, "suede", "#2a1a10", "head"))
    c.m.add(g.ring_band((0, y0, z0 + .010 * H), .054 * H, .004 * H, .013 * H, gold, "head", mat="gold", seg=24, squash=1.14))
    c.m.add(tube(bezier((.05 * H, y0, z0 + .015 * H), (.11 * H, y0 + .03 * H, z0 + .08 * H), (.11 * H, y0 + .09 * H, z0 + .09 * H),
                        (.07 * H, y0 + .15 * H, z0 + .05 * H), 8), [.003, .018, .022, .022, .018, .014, .010, .006, .001], 5,
                 "linen", "#6a1a10", "head", flat=.25))
    # the pack
    back = c.surface_point(.72 * H, math.pi).y
    y, z = back + .14, .72 * H
    c.m.add(box((0, y, z), (.38, .22, .42), "#43301c", "chest", "suede", bevel=.07))
    c.m.add(box((0, y + .012, z + .17), (.41, .25, .13), leather, "chest", "leather", bevel=.05))
    for s in (-1, 1):
        c.m.add(box((s * .11, y + .125, z), (.036, .012, .44), leather, "chest", "leather", bevel=.004))
        c.m.add(box((s * .11, y + .134, z + .09), (.050, .012, .038), gold, "chest", "gold", bevel=.006))
        c.m.add(box((s * .225, y, z - .11), (.09, .16, .17), "#38261a", "chest", "leather", bevel=.035))
    c.m.add(tube([V((-.28, y, z + .31)), V((.28, y, z + .31))], .075, 14, "linen", "#4a1a14", "chest"))
    for x in (-.19, 0, .19):
        c.m.add(g.ring_band((x, y, z + .31), .074, .008, .028, leather, "chest", "leather", 14, "X"))
    c.m.add(tube([V((.16, y + .06, z + .26)), V((.24, y + .09, z + .70))], [.013, .011], 7, "wood", "#3a2a1a", "chest"))
    c.m.add(ball((.245, y + .093, z + .74), .030, "#ffffff", "chest", "glow_c87818", 2))
    for i in range(3):
        base = V((-.14 + i * .045, y + .03, z + .34))
        c.m.add(horn([base, base + V((-.05, .02, .16)), base + V((-.11 - i * .02, .03, .27))], .020, bones.BONE, "chest", "bone"))
    bones.skull(c, (-.24, y + .07, z - .22), .55, "chest", "#8d8068", jaw=False, tris=350)
    # hand lantern
    q = c.j["grip.L"] + V((.015, -.03, -.12))
    c.m.add(box(q, (.070, .070, .09), "#ffffff", "hand.L", "glow_b86c14", bevel=.02))
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.m.add(tube([q + V((sx * .040, sy * .040, -.055)), q + V((sx * .040, sy * .040, .055))], .006, 4, "iron", "#3a3430", "hand.L"))
    for dz in (-.058, .058):
        c.m.add(box(q + V((0, 0, dz)), (.095, .095, .018), "#3a3430", "hand.L", "iron", bevel=.006))
    c.m.add(tube([q + V((0, 0, .065)), c.j["grip.L"]], .004, 4, "iron", "#3a3430", "hand.L"))
    return pack(c, "none", c.painter(iris="#2a1a0e", lips="#5c2c28", brows="#140c08", scars=1), hunch=8)


def np_where(cond, a, b):
    import numpy
    return numpy.where(cond, a, b)


def gambler():
    """Keeper of the Crooked Wheel: tall battered hat, long violet tails and an old wheel on his back."""
    c = Char("npc_gambler", 1.94, sex=1, age=.55, muscle=.35, weight=.25, seed=79, stretch=1.05,
             details={"cheek/l-cheek-volume-decr": 1.0, "cheek/r-cheek-volume-decr": 1.0, "cheek/l-cheek-bones-incr": .8,
                      "cheek/r-cheek-bones-incr": .8, "chin/chin-prominent-incr": .9, "nose/nose-scale-vert-incr": .7,
                      "mouth/mouth-scale-horiz-incr": .7, "mouth/mouth-angles-up": .8})
    H = c.H
    coat, vest, gold = "#24132c", "#3c0e1e", "#8a6c30"
    k.shirt(c, "#8e887c", "linen", sleeves=1.9, neck=.858, tris=600)
    k.trousers(c, "#151218", "cloth")
    k.boots(c, "#100c10", top=1.3)
    c.cover(lambda d: AND(d.z - .57, .80 - d.z, .34 - d.arm, np_where((d.z > .70) & (d.y < 0), abs(d.x) - (d.z - .70) * .2, 1.0)),
            .012, "cloth", vest, 600, smooth=6)
    c.cover(lambda d: AND(d.z - .58, .845 - d.z, 1.86 - d.armt, .5 - d.head,
                          np_where((d.z > .62) & (d.y < 0), abs(d.x) - .030 - abs(d.z - .72) * .05, 1.0)), .024, "suede", coat, 1500,
            smooth=7, rim=.01, folds=.004)
    for i in range(5):
        z = (.60 + i * .030) * H
        c.rivets(z, (0,), "#a08038", grow=.016, r=.011)
    c.band(.578 * H, .05, "#140c10", grow=.035, sag=.01)
    c.skirt(coat, .585, .13, 1.55, arc=(48, 312), ragged=.10, grow=.026, seg=36, rows=11, mat="suede")
    c.m.add(tube([c.surface_point(z * H, math.radians(a), .022) for z, a in ((.652, 12), (.626, 26), (.622, 42), (.640, 56))], .004, 4, "gold", gold, "spine"))
    for s in (".L", ".R"):
        el, wr = c.j["elbow" + s], c.j["wrist" + s]
        c.m.add(loft([(el.lerp(wr, .70), .046, .050), (el.lerp(wr, .93), .056, .062)], 14, "cloth", vest, "forearm" + s, cap=(False, False)))
    k.gloves(c, "#8e887c", cuff=1.9, mat="linen")
    mantle(c, "#2e1a36", .785, "suede", .032, .32)
    c.hair("#2c2830", .16, locks=34, volume=.004, raise_=.014)
    # thin moustache and a crooked, battered top hat
    for s in (-1, 1):
        z = c.eye_z - .036 * H
        c.m.add(tube(bezier((0, c.eye_y - .020, z), (s * .025, c.eye_y - .022, z - .004), (s * .040, c.eye_y - .006, z - .008),
                            (s * .055, c.eye_y, z + .008), 6), [.0035, .0040, .0034, .0026, .0018, .0012, .0006], 4, "hair", "#17121a", "head"))
    z0, y0 = c.eye_z + .038 * H, c.eye_y + .046 * H
    c.m.add(loft([((0, y0, z0 - .004 * H), .096 * H, .100 * H), ((0, y0, z0 + .004 * H), .094 * H, .098 * H)], 28, "suede", "#17101c", "head"))
    c.m.add(loft([((0, y0, z0), .052 * H, .062 * H), ((.008, y0, z0 + .070 * H), .049 * H, .058 * H),
                  ((.024, y0 + .008, z0 + .130 * H), .054 * H, .062 * H), ((.034, y0 + .012, z0 + .134 * H), .010 * H, .012 * H)],
                 18, "suede", "#17101c", "head", jitter=.0015 * H, rng=c.m.rng))
    c.m.add(g.ring_band((.002, y0, z0 + .016 * H), .053 * H, .003 * H, .022 * H, "#40101c", "head", mat="linen", seg=24, squash=1.18))
    for i, dx in enumerate((-.010, .012)):
        c.m.add(box((.040 * H + dx, y0 - .052 * H, z0 + .032 * H), (.028, .004, .042), "#b0a890", "head", "linen", bevel=.001))
    c.eyes()
    c.skin("#9a8478")
    # the wheel he keeps, strapped across his back: old wood, iron rim, tarnished pegs
    back = c.surface_point(.74 * H, math.pi).y + .16
    z, r = .76 * H, .38
    rim = [V((math.cos(a) * r, back, z + math.sin(a) * r)) for a in (math.tau * i / 36 for i in range(37))]
    c.m.add(tube(rim, .030, 6, "wood", "#3a2818", "chest", cap=(False, False)))
    c.m.add(tube([V((p.x * 1.08, p.y, z + (p.z - z) * 1.08)) for p in rim], .008, 5, "iron", "#3a3430", "chest", cap=(False, False)))
    for i in range(8):
        a = math.tau * i / 8 + .2
        end = V((math.cos(a) * r, back, z + math.sin(a) * r))
        c.m.add(tube([V((0, back, z)), end], [.022, .016], 6, "wood", "#46301c", "chest"))
        c.m.add(ball(V((math.cos(a) * r * 1.13, back, z + math.sin(a) * r * 1.13)), .022, gold, "chest", "gold", 1))
    c.m.add(tube([V((0, back - .06, z)), V((0, back + .05, z))], .075, 10, "iron", "#3a3430", "chest"))
    c.m.add(ball((0, back + .055, z), .030, gold, "chest", "gold", 2))
    g.staff(c, ".R", "#17121a", "orb", "6a30a0", 1.55)
    return pack(c, "staff", c.painter(iris="#a878d0", lips="#4a2834", brows="#1a141c", pale=.45, stubble="#3a343c", scars=1, glow="#9a68c8"),
                hunch=4)


MODELS = {"npc_guide": guide, "npc_merchant": merchant, "npc_gambler": gambler}
