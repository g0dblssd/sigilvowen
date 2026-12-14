"""The three townsfolk."""
import math

from .anims import clips, stance
from .body import Body
from .core import V, Model, ball, bezier, box, extrude, horn, loft, tube, ring_band
from . import gear as g


def pack(b, style, hunch=0.0, crouch=2.0):
    keep = ("Idle", "Cast")
    return {"model": b.m, "skel": b.skel, "clips": [c for c in clips(style, robe=True) if c.name in keep],
            "base": stance(style, hunch, crouch)}


def guide():
    """An old sigil-weaver: pale robes, deep hood and a lantern staff."""
    m = Model("npc_guide", 21)
    b = Body(m, H=1.82, shoulders=.106, bulk=.84, chest=.95)
    skin = "#b89078"
    robe, inner = "#8e8874", "#2e4652"
    b.flesh(torso=inner, upper=robe, lower=robe, legs=inner, boots="#2a2018", gloves=skin)
    b.head(skin, eyes="#2a3a4a", gaunt=.6)
    g.beard(b, "#c9c4bc", .24)
    g.hood(b, robe, 1.3, open_deg=66, brow=.112)
    b.torso(robe, grow=.012, z0=.60, z1=.80)
    g.skirt(b, robe, .59, .050, flare=1.95, gap=52, ragged=.03)
    g.skirt(b, inner, .58, .050, flare=1.6)
    g.tabard(b, "#2a6478", g.GOLD, .59, .14, .07, back=False, grow=.040, emblem=None)
    g.folds(b, "#4a3422", .555, .022, 3)
    g.mantle(b, "#6c6656", .94, fur=False)
    g.sigil(b, V((0, -.150, 1.36)), .055, "#66d8ff", "chest", "glow_4fc8ff")
    for side in (".L", ".R"):
        el, wr = b.j["elbow" + side], b.j["wrist" + side]
        m.add(loft([(el, .044, .046), (el.lerp(wr, .55), .052, .064), (el.lerp(wr, .92), .068, .100)], 12, "cloth", robe,
                   "forearm" + side, cap=(False, False), double=True, jitter=.004, rng=m.rng))
    # scroll case and books at the hip
    m.add(tube([V((.17, .02, .98)), V((.24, -.01, .72))], .038, 10, "matte", "#5a3a20", "hips"))
    m.add(box((-.19, -.04, .90), (.06, .15, .19), "#4a1c18", "hips", bevel=.012))
    m.add(box((-.19, -.04, .90), (.048, .16, .17), "#c9bc98", "hips", bevel=.004))
    g.staff(b, ".R", "#5a4430", "lantern", "66d0ff", 1.95)
    return pack(b, "staff", hunch=12)


def merchant():
    """Varra, relic broker: wide hat, scarlet scarf and an overloaded pack."""
    m = Model("npc_merchant", 22)
    b = Body(m, H=1.80, shoulders=.106, bulk=.90, chest=.94, hips=1.08)
    skin = "#8a5a40"
    coat, leather = "#6a3a1c", "#3c2616"
    b.flesh(torso="#c2ad84", upper=coat, lower="#c2ad84", legs="#2e2620", boots="#24170e", gloves=leather, boot_h=.95)
    h, z0 = b.H, b.j["head"].z
    b.head(skin, eyes="#20120a")
    g.hair(b, "#140c08", .14, wild=.1, locks=40, top=False)

    def brim(u, v):
        a = u * math.tau
        r = (.048 + (.070 + .010 * math.sin(a * 2 + 1)) * v) * h
        return V((math.sin(a) * r, -math.cos(a) * r + .006 * h, z0 + (.110 + .022 * v * abs(math.sin(a)) - .010 * v * max(0, math.cos(a))) * h))

    m.add(g.surface(brim, 28, 4, "cloth", "#3a2414", "head", closed_u=True))
    m.add(loft([((0, .006 * h, z0 + .108 * h), .052 * h, .060 * h), ((0, .008 * h, z0 + .150 * h), .048 * h, .054 * h),
                ((0, .010 * h, z0 + .166 * h), .030 * h, .036 * h)], 16, "matte", "#3a2414", "head"))
    m.add(ring_band((0, .007 * h, z0 + .118 * h), .053 * h, .004 * h, .014 * h, "#c29638", "head", seg=20, squash=1.12))
    m.add(tube(bezier((.05 * h, .01 * h, z0 + .125 * h), (.11 * h, .03 * h, z0 + .19 * h), (.11 * h, .09 * h, z0 + .20 * h), (.07 * h, .15 * h, z0 + .16 * h), 8),
               [.004, .022, .028, .028, .024, .019, .014, .008, .001], 6, "matte", "#b02a1c", "head", flat=.3))
    for s in (-1, 1):
        m.add(ring_band((s * .048 * h, .0, z0 + .022 * h), .012 * h, .0035 * h, .004 * h, "#d8aa40", "head", seg=10, axis="X"))
    # scarf
    for i, z in enumerate((.828, .846)):
        m.add(loft([((0, .006 * h, (z - .012) * h), (.056 - i * .008) * h, (.054 - i * .008) * h),
                    ((0, .004 * h, (z + .004) * h), (.064 - i * .008) * h, (.062 - i * .008) * h),
                    ((0, .006 * h, (z + .018) * h), (.048 - i * .006) * h, (.048 - i * .006) * h)], 16, "cloth", "#b02a1c", "chest",
                   cap=(False, False), double=True, jitter=.004 * h, rng=m.rng))
    m.add(tube([V((.06, -.10, 1.50)), V((.10, -.150, 1.33)), V((.11, -.150, 1.16))], [.040, .034, .016], 8, "cloth", "#b02a1c", "chest", flat=.25))
    b.torso(coat, grow=.009, z0=.60, z1=.79)
    g.skirt(b, coat, .585, .24, flare=1.7, gap=80, ragged=.05)
    g.folds(b, "#a8862c", .555, .016, 2)
    g.belt(b, leather, "#c29638", pouches=4, grow=.026, z=.55)
    g.strap(b, leather, 1, .030, .018)
    for side in (".L", ".R"):
        g.bracer(b, side, leather, "#c29638", 1.05, "matte")
    for i in range(5):
        x = -.10 + i * .05
        m.add(ball((x, -.148, 1.27 - .02 * (2 - abs(i - 2))), .016, "#e0b040", "chest", "metal", 1))
    # the pack
    m.add(box((0, .27, 1.28), (.40, .24, .46), "#5a3c20", "chest", bevel=.06))
    m.add(box((0, .285, 1.46), (.43, .27, .13), leather, "chest", bevel=.04))
    for s in (-1, 1):
        m.add(box((s * .11, .398, 1.28), (.038, .012, .47), leather, "chest", bevel=.004))
        m.add(box((s * .11, .406, 1.36), (.052, .012, .040), "#c29638", "chest", "metal", bevel=.008))
        m.add(box((s * .235, .27, 1.16), (.09, .17, .17), "#4a3018", "chest", bevel=.025))
    m.add(tube([V((-.30, .26, 1.60)), V((.30, .26, 1.60))], .085, 12, "matte", "#7a2a22", "chest"))
    for x in (-.20, 0, .20):
        m.add(ring_band((x, .26, 1.60), .083, .010, .030, leather, "chest", "matte", 14, "X"))
    m.add(tube([V((.16, .33, 1.55)), V((.24, .36, 2.02))], [.014, .012], 8, "metal", g.GOLD, "chest"))
    m.add(ball((.245, .363, 2.06), .045, "#ffffff", "chest", "glow_ffae30", 2))
    for i in range(3):
        base = V((-.14 + i * .045, .30, 1.62))
        m.add(horn([base, base + V((-.05, .02, .18)), base + V((-.11 - i * .02, .03, .30))], .022, g.BONE, "chest", "bone"))
    g.skull(m, V((-.24, .34, 1.03)), .055, "chest", "#a89a78")
    m.add(box((b.j["grip.L"].x + .02, b.j["grip.L"].y - .03, b.j["grip.L"].z - .10), (.085, .085, .11), "#ffffff", "hand.L", "glow_ffae30", bevel=.022))
    for z in (-.162, -.036):
        m.add(box((b.j["grip.L"].x + .02, b.j["grip.L"].y - .03, b.j["grip.L"].z + z), (.11, .11, .020), g.IRON, "hand.L", "metal", bevel=.007))
    return pack(b, "none", hunch=8)


def gambler():
    """Keeper of the Crooked Wheel: tall hat, long violet tails and a wheel on his back."""
    m = Model("npc_gambler", 23)
    b = Body(m, H=1.94, shoulders=.108, bulk=.80, chest=.92, hips=.86, arm_len=1.12)
    skin = "#b9a49c"
    coat, vest, gold = "#32173f", "#5a1430", "#c09a3c"
    b.flesh(torso=vest, upper=coat, lower=coat, legs="#17131c", boots="#0f0c12", gloves="#d8d0c4")
    h, z0 = b.H, b.j["head"].z
    b.head(skin, glow_eyes="c060ff", gaunt=.9)
    g.hair(b, "#2a2430", .07, locks=30, top=False)
    m.add(tube(bezier((-.040, -.108, z0 + .030), (-.015, -.128, z0 + .012), (.015, -.128, z0 + .012), (.040, -.108, z0 + .030), 8),
               [.001, .005, .007, .007, .006, .007, .007, .005, .001], 6, "matte", "#17121a", "head"))
    tilt = V((.018, .006, 0))
    m.add(loft([((0, .006, z0 + .118 * h), .100 * h, .104 * h), ((0, .006, z0 + .124 * h), .098 * h, .102 * h)], 20, "matte", "#140f18", "head"))
    m.add(loft([((0, .006, z0 + .120 * h), .056 * h, .062 * h), (tilt * .5 + V((0, 0, z0 + .190 * h)), .050 * h, .055 * h),
                (tilt + V((0, 0, z0 + .262 * h)), .062 * h, .068 * h)], 20, "matte", "#1c1424", "head"))
    m.add(ring_band((0, .006, z0 + .134 * h), .056 * h, .004 * h, .030 * h, "#8a2ac0", "head", "matte", 22, squash=1.1))
    m.add(extrude([(-.035, -.055), (.035, -.055), (.035, .055), (-.035, .055)], V((.085, -.075, z0 + .30)), (1, 0, -.35), (.35, 0, 1), .006, "#e8e0cc", "head", "matte", edge=gold))
    b.torso(coat, grow=.010, z0=.60, z1=.80, cap=(False, False))
    g.skirt(b, coat, .58, .17, flare=1.6, gap=110, grow=.022)
    for s in (-1, 1):
        m.add(extrude([(0, 0), (.09, .05), (.085, .22), (0, .30), (.02, .13)], V((s * .02, -.150, 1.33)), (s, 0, 0), (0, .12, 1), .012,
                      "#7a2aa8", "chest", "matte", .08, edge=gold))
    for i in range(5):
        m.add(ball((0, -.152 + .004 * i, 1.34 - i * .065), .014, gold, "chest" if i < 2 else "spine", "metal", 1))
    g.belt(b, "#140c10", gold, pouches=2, grow=.022)
    for side in (".L", ".R"):
        el, wr = b.j["elbow" + side], b.j["wrist" + side]
        m.add(loft([(el.lerp(wr, .62), .036, .038), (el.lerp(wr, .90), .052, .058)], 14, "cloth", gold, "forearm" + side, cap=(False, False), double=True))
    g.mantle(b, "#24102e", .9, fur=True)
    # the crooked wheel
    centre = V((0, .25, 1.55))
    m.add(ring_band(centre, .38, .045, .055, "#5a3a20", "chest", "matte", 28, "Y"))
    m.add(ring_band(centre, .424, .014, .065, gold, "chest", "metal", 28, "Y"))
    for i in range(10):
        a = math.tau * i / 10
        d = V((math.cos(a), 0, math.sin(a)))
        m.add(tube([centre, centre + d * .39], .014, 6, "metal", gold, "chest"))
        m.add(ball(centre + d * .47, .028, "#ffffff" if i % 2 else gold, "chest", "glow_b050ff" if i % 2 else "metal", 1))
    m.add(ball(centre, .075, gold, "chest", "metal", 2, (1, .6, 1)))
    g.staff(b, ".R", "#1c1014", "orb", "b050ff", 1.35, direction=V((.05, -.35, 1)))
    c = b.j["grip.L"] + V((.02, -.07, .06))
    for i in range(3):
        a = (i - 1) * .5
        m.add(extrude([(-.032, 0), (.032, 0), (.032, .11), (-.032, .11)], c + V((i * .012 - .012, -.004 * i, 0)),
                      (math.cos(a), 0, -math.sin(a)), (math.sin(a), 0, math.cos(a)), .004, "#e8e0cc", "hand.L", "matte", edge="#8a2ac0"))
    return pack(b, "none")


MODELS = {"npc_guide": guide, "npc_merchant": merchant, "npc_gambler": gambler}
