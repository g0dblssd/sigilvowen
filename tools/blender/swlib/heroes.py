"""The seven playable classes."""
from .anims import clips, stance
from .body import Body
from .core import V, Model, ball, bezier, box, loft, tube, horn, extrude, ring_band
from .gear import *  # noqa: F401,F403
from . import gear as g


def pack(b, style, roll=True, hunch=0.0, crouch=3.0, robe=False, heavy=False):
    return {"model": b.m, "skel": b.skel, "clips": clips(style, roll=roll, robe=robe, heavy=heavy),
            "base": stance(style, hunch, crouch)}


SKIN = "#b98a6c"
SKIN_P = "#c7a290"


def runeblade():
    m = Model("hero_runeblade")
    b = Body(m, H=1.9, shoulders=.122, chest=1.06, bulk=1.05)
    b.flesh(torso="#23303f", upper="#2a3442", lower="#2b2420", legs="#262a31", boots=LEATHER_D, gloves="#1d1a19")
    b.head(SKIN, glow_eyes="4fd0ff", stubble="#2a2019")
    beard(b, "#2e2016", .045)
    hair(b, "#2e2016", .045, wild=.2, locks=46)
    scarf(b, "#5c1218")
    breastplate(b, g.DARKSTEEL, g.BRONZE)
    gorget(b, g.DARKSTEEL)
    g.sigil(b, V((0, -.155, 1.37)), .065, "#62d8ff", "chest", "glow_3cc8ff")
    pauldron(b, ".L", 1.28, g.STEEL, g.BRONZE, 3, spikes=2)
    pauldron(b, ".R", 1.05, g.STEEL, g.BRONZE, 3)
    for side in (".L", ".R"):
        bracer(b, side, g.DARKSTEEL)
        greave(b, side, g.DARKSTEEL)
        cuisse(b, side, g.DARKSTEEL)
    belt(b)
    tabard(b, "#5c1520", g.BRONZE, z1=.27)
    cape(b, "#4a1018", .60, 1.05, ragged=.09, lining="#22080c")
    sword(b, ".R", 1.12, .066, "#8d99a8", g.BRONZE, glow="35c4ff")
    return pack(b, "sword")


def aetherist():
    m = Model("hero_aetherist")
    b = Body(m, H=1.83, shoulders=.100, bulk=.80, chest=.90, hips=1.05, female=True)
    skin = "#b78a70"
    wine, night = "#4c1426", "#1d1420"
    b.flesh(torso=night, upper=wine, lower=wine, legs="#1a121a", boots="#1b1218", gloves=skin)
    b.head(skin, glow_eyes="c07bff")
    hair(b, "#140d0c", .24, wild=.6, locks=60)
    b.torso(night, grow=.008, z0=.62, z1=.79)
    skirt(b, wine, .585, .045, flare=2.0, gap=52, ragged=.03)
    skirt(b, night, .575, .035, flare=1.75)
    tabard(b, "#3a1a3e", g.GOLD, z1=.16, width=.055, back=False, grow=.050)
    folds(b, "#2a1410", .565, .016, 3)
    belt(b, "#24160e", g.GOLD, pouches=2, grow=.024)
    for side in (".L", ".R"):
        el, wr = b.j["elbow" + side], b.j["wrist" + side]
        m.add(loft([(el.lerp(wr, .05), .040, .042), (el.lerp(wr, .55), .052, .062), (el.lerp(wr, .94), .072, .100)], 12, "cloth", wine,
                   "forearm" + side, cap=(False, False), double=True))
        m.add(g.ring_band(wr.lerp(el, .06), .066, .007, .016, g.GOLD, "forearm" + side, seg=14, squash=1.4))
    mantle(b, "#2c0f1c", .84, fur=False)
    # layered necklaces and hanging medallions
    for z, w, n in ((1.47, .07, 9), (1.41, .10, 13)):
        for i in range(n):
            t = i / (n - 1) * 2 - 1
            m.add(ball((t * w, -.135 - .012 * (1 - t * t), z - .055 * (1 - t * t)), .0095, g.GOLD, "chest", "metal", 1))
    for x, z in ((0, 1.33), (-.075, 1.25), (.0, 1.16)):
        m.add(extrude([(0, .034), (.028, 0), (0, -.034), (-.028, 0)], V((x, -.165, z)), (1, 0, 0), (0, 0, 1), .012, g.GOLD,
                      "chest" if z > 1.25 else "spine", "metal", .35))
    g.sigil(b, V((0, -.172, 1.33)), .026, "#c98cff", "chest", "glow_b36bff")
    staff(b, ".R", "#2b2035", "orb", "a45cff", 2.1)
    # the grimoire and drifting shards at the free hand
    c = b.j["grip.L"] + V((.05, -.05, .0))
    m.add(box(c, (.055, .17, .22), "#3a140e", "hand.L", bevel=.012))
    m.add(box(c + V((0, -.006, 0)), (.040, .17, .20), "#c9bc98", "hand.L", bevel=.004))
    m.add(box(c + V((.030, 0, 0)), (.006, .06, .06), g.GOLD, "hand.L", "metal", bevel=.002))
    for dx, dz, k in ((.04, .26, .9), (.12, .38, .55), (-.02, .46, .4)):
        sh = loft([(c + V((dx, 0, dz - .075 * k)), .004, .004), (c + V((dx, 0, dz)), .040 * k, .040 * k),
                   (c + V((dx, 0, dz + .11 * k)), .003, .003)], 5, "glow_b36bff", "#ffffff", "hand.L")
        sh.flat = True
        m.add(sh)
    return pack(b, "staff", robe=True)


def warden():
    m = Model("hero_warden")
    b = Body(m, H=1.82, shoulders=.103, bulk=.86, chest=.92, female=True)
    skin = "#b98a6c"
    b.flesh(torso="#22261c", upper="#262d20", lower=LEATHER_D, legs="#2e2a20", boots="#2c1e14", gloves=LEATHER_D, boot_h=.8)
    b.head(skin, eyes="#1a2a12")
    hair(b, "#4a2a14", .20, wild=.3, locks=22, top=False)
    hood(b, "#34452a", 1.15, peak=.6, open_deg=62, brow=.104)
    b.torso("#2c3222", grow=.009, z0=.60, z1=.79)
    strap(b, LEATHER, 1)
    strap(b, LEATHER, -1)
    studs(b, .66, 6)
    folds(b, "#4a2e1a", .575, .016, 4)
    belt(b, pouches=3, grow=.024)
    skirt(b, "#2a3320", .57, .30, flare=1.6, gap=64, ragged=.05)
    mantle(b, "#34452a", .92, fur=False)
    g.sigil(b, V((0, -.158, 1.34)), .038, "#7fe0a0", "chest", "glow_48d884")
    pauldron(b, ".L", .90, "#4c3620", "#7c684a", 3, mat="matte")
    bracer(b, ".L", "#46301c", "#7c684a", 1.05, "matte")
    bracer(b, ".R", "#46301c", "#7c684a", 1.0, "matte")
    greave(b, ".L", "#3e2c1c", "#7c684a", mat="matte")
    greave(b, ".R", "#3e2c1c", "#7c684a", mat="matte")
    cape(b, "#3a5230", .66, 1.1, ragged=.11, lining="#1c2a16")
    quiver(b)
    bow(b, ".L", 1.12, "#5a3c22")
    return pack(b, "bow")


def berserker():
    m = Model("hero_berserker")
    b = Body(m, H=1.98, shoulders=.138, bulk=1.34, chest=1.2, leg_bulk=1.15, head=.95)
    skin = "#b07858"
    b.flesh(torso=skin, upper=skin, lower=skin, legs="#41302a", boots="#2e2119", gloves="#2b1d15", boot_h=.7)
    b.head(skin, glow_eyes="ff5a2a", stubble="#2a1a10")
    hair(b, "#3a2414", .15, wild=1.0, locks=56)
    beard(b, "#32200f", .13)
    # pectorals and war paint
    for s in (-1, 1):
        m.add(ball((s * .085, -.135, 1.40), .085, skin, "chest", "matte", 2, (1.15, .5, .8)))
        m.add(tube([V((s * .17, -.158, 1.48)), V((s * .07, -.186, 1.40)), V((s * .02, -.165, 1.24))], [.016, .020, .006], 5, "matte", "#7c120c", "chest", flat=.35))
    for i, z in enumerate((1.28, 1.20, 1.12)):
        for s in (-1, 1):
            m.add(box((s * .048, -.128 + i * .004, z), (.080, .030, .062), skin, "spine", bevel=.022))
    strap(b, LEATHER_D, 1, .030)
    belt(b, "#2a1a10", "#a89878", pouches=2, grow=.018)
    m.add(skull(m, V((0, -.135, 1.085)), .062, "hips") or [])
    mantle(b, "#54422f", 1.0, fur=True)
    pauldron(b, ".L", 1.25, g.IRON, "#6b5a40", 2, spikes=3)
    skirt(b, "#54422f", .565, .38, flare=1.4, ragged=.09, mat="cloth", grow=.020)
    tabard(b, "#6d1510", z1=.25, width=.09)
    for side in (".L", ".R"):
        bracer(b, side, g.IRON, "#8a7450", 1.1)
        greave(b, side, g.IRON, "#8a7450", knee=(side == ".L"))
    for z in (.40, .70):
        for s in (-1, 1):
            a = b.j["shoulder.L" if s > 0 else "shoulder.R"].lerp(b.j["elbow.L" if s > 0 else "elbow.R"], z)
            m.add(g.ring_band(a, .066, .012, .030, "#7c120c" if z < .5 else LEATHER_D, "upper_arm.L" if s > 0 else "upper_arm.R", "matte", 14))
    axe(b, ".R", 1.02, .34, g.STEEL, double=True)
    return pack(b, "twohand", heavy=True)


def necromancer():
    m = Model("hero_necromancer")
    b = Body(m, H=1.84, shoulders=.100, bulk=.78, chest=.90, female=True)
    skin = "#c4bcb6"
    b.flesh(torso="#151517", upper="#1b1b1f", lower="#101012", legs="#121212", boots="#141210", gloves=skin)
    b.head(skin, glow_eyes="3fe0b0", gaunt=.3)
    hair(b, "#d6d0bc", .27, wild=.45, locks=62)
    skirt(b, "#1a1a1e", .59, .040, flare=2.05, gap=30, ragged=.075)
    skirt(b, "#0c0c0f", .58, .060, flare=1.7, ragged=.04)
    b.torso("#1a1a1f", grow=.008, z0=.61, z1=.79)
    # bone lattice laced over the bodice
    for i, z in enumerate((1.14, 1.20, 1.26)):
        (c, rx, ry) = b.torso_rings(.016, z / b.H, z / b.H + .001)[0]
        for s in (-1, 1):
            pts = [V((s * rx * math.sin(a) * 1.04, -ry * math.cos(a) * 1.08 + c[1], z + .03 * (a - .2))) for a in (.14, .5, .95, 1.45)]
            m.add(horn(pts, .014, g.BONE, "chest" if z > 1.3 else "spine", "bone"))
    m.add(tube([V((0, -.115, 1.10)), V((0, -.135, 1.22)), V((0, -.155, 1.34))], [.010, .014, .012], 6, "bone", g.BONE, "spine"))
    for i in range(11):
        t = i / 10 * 2 - 1
        p = V((t * .095, -.135 - .022 * (1 - t * t), 1.46 - .08 * (1 - t * t)))
        m.add(horn([p, p + V((0, -.008, -.055))], .009, g.BONE, "chest", "bone", 4))
    belt(b, "#0e0c0b", "#8e8872", pouches=1, grow=.018)
    m.add(skull(m, V((0, -.130, 1.00)), .045, "hips") or [])
    mantle(b, "#121216", .92, fur=True)
    for s, bone in ((1, "upper_arm.L"), (-1, "upper_arm.R")):
        sh = b.j["shoulder.L" if s > 0 else "shoulder.R"]
        g.skull(m, sh + V((s * .055, -.02, .060)), .062, "chest")
        for k, (dx, dz) in enumerate(((.12, .17), (.17, .07), (.05, .20))):
            base = sh + V((s * .06, .01 + k * .025, .04))
            m.add(horn([base, base + V((s * dx * .6, .02, dz * .8)), base + V((s * dx, .05, dz))], .019, g.BONE, "chest", "bone"))
    for side in (".L", ".R"):
        el, wr = b.j["elbow" + side], b.j["wrist" + side]
        m.add(loft([(el.lerp(wr, .10), .038, .040), (el.lerp(wr, .60), .052, .068), (el.lerp(wr, .90), .066, .110)], 12, "cloth", "#17171b",
                   "forearm" + side, cap=(False, False), double=True, jitter=.009, rng=m.rng))
    cape(b, "#101013", .70, 1.05, ragged=.20, lining="#1c2e2a")
    scythe(b, ".R", "3fe0b0")
    held = b.j["grip.L"] + V((.04, -.07, .03))
    m.add(g.skull(m, held, .062, "hand.L", "#b4a888", glow="3fe0b0") or [])
    for i in range(4):
        a = i * 1.57
        m.add(horn([held + V((math.cos(a) * .08, math.sin(a) * .06, .0)), held + V((math.cos(a) * .10, math.sin(a) * .08, .08)),
                    held + V((math.cos(a) * .05, math.sin(a) * .04, .18))], .012, "#bfffe8", "hand.L", "glow_3fe0b0", 5))
    return pack(b, "staff", robe=True)


def shadowstalker():
    m = Model("hero_shadowstalker")
    b = Body(m, H=1.80, shoulders=.103, bulk=.84, chest=.92, female=True)
    b.flesh(torso="#1d1b22", upper="#22202a", lower="#19171d", legs="#1b1a20", boots="#121014", gloves="#131116", boot_h=.85)
    b.head(SKIN_P, glow_eyes="c8ff3a")
    mask(b, "#1c1622", .030)
    hair(b, "#100c10", .07, wild=.25, ponytail=True, locks=44)
    scarf(b, "#1c1622")
    b.torso("#2d2530", grow=.008, z0=.60, z1=.79)
    strap(b, "#5a2d22", 1)
    strap(b, "#5a2d22", -1)
    folds(b, "#5a1f2c", .565, .012, 4, .018)
    belt(b, "#140f12", "#8f8f98", pouches=3, grow=.020)
    pauldron(b, ".R", .92, "#2e2a36", "#777080", 3)
    for side in (".L", ".R"):
        bracer(b, side, "#2e2a36", "#85808f")
        greave(b, side, "#2e2a36", "#85808f", knee=True)
        cuisse(b, side, "#27232e", "matte")
    # throwing knives on the chest
    for i in range(4):
        z = 1.40 - i * .065
        x = -.085 + i * .058
        m.add(extrude([(-.012, 0), (0, .075), (.012, 0), (0, -.012)], V((x, -.155, z - .03)), (1, 0, -.4), (.4, 0, 1), .008, "#b8bfc6", "chest"))
    cape(b, "#241a33", .52, .95, ragged=.24, lining="#120c1c")
    skirt(b, "#241a33", .56, .33, flare=1.45, ragged=.10, back_only=True, grow=.022)
    dagger(b, ".R", glow="a6e22e")
    dagger(b, ".L", glow="a6e22e")
    return pack(b, "dual", crouch=10.0, hunch=9.0)


def templar():
    m = Model("hero_templar")
    b = Body(m, H=1.88, shoulders=.112, bulk=.96, chest=.98, female=True)
    b.flesh(torso="#5b5e66", upper="#5b5e66", lower="#6b6e75", legs="#54565d", boots="#4a4c52", gloves="#3f4046", boot_h=.6, arm_mat="metal", torso_mat="metal")
    b.head(SKIN, eyes="#2a3c5a")
    hair(b, "#6a4222", .10, wild=.15, locks=46)
    braid(b, "#6a4222")
    m.add(g.ring_band((0, .004, b.j["head"].z + .172), .093, .006, .020, g.GOLD, "head", seg=24, squash=1.2))
    gorget(b, "#9b9da3", 1.05)
    breastplate(b, "#a2a4aa", g.GOLD, .012, .61, .818, ridge=False)
    tabard(b, "#cfc4a8", g.GOLD, .60, .22, .095, grow=.026, emblem=None)
    b.torso("#cfc4a8", "cloth", grow=.020, z0=.595, z1=.74, cap=(False, False))
    sigil(b, V((0, -.175, 1.36)), .085, "#9a2018", "chest", "matte")
    for side in (".L", ".R"):
        pauldron(b, side, 1.32, "#a2a4aa", g.GOLD, 3)
        bracer(b, side, "#8d9097", g.GOLD, 1.08)
        greave(b, side, "#8d9097", g.GOLD)
        cuisse(b, side, "#8d9097")
    belt(b, LEATHER_D, g.GOLD, pouches=1, grow=.030)
    cape(b, "#c4baa0", .66, 1.1, ragged=.02, lining="#6a1612")
    scarf(b, "#c4baa0")
    mace(b, ".R", .66, "#9b9da3")
    shield(b, "kite", "#cfc4a8", g.STEEL, "#9a2018", 1.0)
    return pack(b, "shield", heavy=True)


import math  # noqa: E402

MODELS = {
    "hero_runeblade": runeblade, "hero_aetherist": aetherist, "hero_warden": warden, "hero_berserker": berserker,
    "hero_necromancer": necromancer, "hero_shadowstalker": shadowstalker, "hero_templar": templar,
}
