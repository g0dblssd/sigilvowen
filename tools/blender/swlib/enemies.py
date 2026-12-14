"""The eleven enemy archetypes. Model heights match the gameplay hitboxes."""
import math
import random

from .anims import clips, stance
from .body import Body
from .core import V, Model, ball, bezier, box, extrude, horn, loft, tube, lerp, srgb
from . import gear as g


def pack(b, style, hunch=0.0, crouch=3.0, spread=3.0, robe=False, heavy=False):
    return {"model": b.m, "skel": b.skel, "clips": clips(style, robe=robe, heavy=heavy),
            "base": stance(style, hunch, crouch, spread)}


def teeth(b, y=-.056, z=.020, n=6, w=.030, size=.010, colour="#cdbf9c"):
    h, k, z0 = b.H, b.head_scale, b.j["head"].z
    b.m.add(box((0, y * h * k + .004 * h, z0 + z * h * k), (w * h * k * 1.1, .006 * h, size * h * k * 1.3), "#160806", "head", bevel=0))
    for i in range(n):
        x = (i / (n - 1) - .5) * w * h * k
        for up in (1, -1):
            base = V((x, y * h * k, z0 + z * h * k + up * size * .55 * h * k))
            b.m.add(horn([base, base - V((0, .001 * h, up * size * .7 * h * k))], .0026 * h, colour, "head", "bone", 4))


def wraps(b, side, part, colour, n=5, r=.030):
    """Bandage rings around a limb."""
    a, c = {"forearm": ("elbow", "wrist"), "shin": ("knee", "ankle"), "upper_arm": ("shoulder", "elbow"), "thigh": ("hip", "knee")}[part]
    p, q = b.j[a + side], b.j[c + side]
    k = b.bulk if "arm" in part else b.leg_bulk
    for i in range(n):
        t = .18 + .7 * i / max(1, n - 1)
        rr = r * b.H * k * (1.12 - .35 * t)
        c0 = p.lerp(q, t)
        d = (q - p).normalized()
        tilt = V((b.m.rng.uniform(-.006, .006), b.m.rng.uniform(-.006, .006), 0))
        b.m.add(loft([(c0 - d * .022, rr, rr), (c0 + d * .022 + tilt, rr, rr)], 9, "cloth", colour, part + side,
                     cap=(False, False), double=True))


def raider():
    m = Model("enemy_raider", 3)
    b = Body(m, H=1.9, shoulders=.116, bulk=1.02)
    skin = "#9a6c52"
    b.flesh(torso="#4a2018", upper=skin, lower=skin, legs="#3a2c22", boots="#2a1d13", gloves="#33221a", boot_h=.66)
    b.head(skin, glow_eyes="ff4a1a", stubble="#1c120c", gaunt=.45)
    mask_c = "#6b1c12"
    g.mask(b, mask_c, .030, "cloth")
    g.hood(b, "#3d2a1c", .9, open_deg=72, brow=.104)
    b.torso("#3f2a1a", grow=.010, z0=.60, z1=.79)
    g.strap(b, "#1f140c", 1, .026)
    g.studs(b, .73, 5, "#8a8a8a")
    g.folds(b, "#5a2a1a", .56, .014, 3)
    g.belt(b, pouches=3, grow=.022)
    g.pauldron(b, ".L", 1.12, g.IRON, "#7a6448", 2, spikes=3)
    g.bracer(b, ".L", "#33241a", "#77684e", 1.05, "matte")
    wraps(b, ".R", "forearm", "#8b7a5e", 5)
    g.greave(b, ".R", g.IRON, "#6b5a40")
    g.skirt(b, "#4a2018", .565, .34, flare=1.4, ragged=.12, gap=40)
    g.cape(b, "#5a2014", .44, .9, ragged=.22)
    g.sword(b, ".R", .80, .085, "#7d766e", g.IRON, curve=.055)
    return pack(b, "sword", hunch=10, crouch=9)


def brute():
    m = Model("enemy_brute", 4)
    b = Body(m, H=2.34, shoulders=.150, bulk=1.55, chest=1.36, belly=.030, hips=1.2, head=.80, leg_bulk=1.34, arm_len=1.05, stance=1.25)
    skin = "#8d6a5a"
    b.flesh(torso=skin, upper=skin, lower=skin, legs="#2f261f", boots="#261a12", gloves=skin, boot_h=.55)
    b.head(skin, glow_eyes="ff7a20", gaunt=0)
    h = b.H
    # riveted iron muzzle
    g.mask(b, g.IRON, .034, "metal")
    for z in (.014, .030, .044):
        m.add(box((0, -.054 * h * .8, b.j["head"].z + z * h * .8), (.050 * h, .006 * h, .005 * h), "#8b8b88", "head", "metal", bevel=.001))
    for s in (-1, 1):
        m.add(horn(bezier((s * .035 * h, 0, b.j["head"].z + .10 * h), (s * .08 * h, 0, b.j["head"].z + .11 * h),
                          (s * .10 * h, -.02 * h, b.j["head"].z + .14 * h), (s * .085 * h, -.05 * h, b.j["head"].z + .17 * h), 6),
                   .018 * h, "#8d806a", "head", "bone", 7))
    # scars and stitches over the belly
    for i in range(7):
        z = 1.62 - i * .085
        front = b.torso_rings(.004, z / h, z / h + .001)[0]
        y = front[0][1] - front[2]
        x = -.14 + i * .030
        m.add(box((x, y - .004, z), (.085, .012, .016), "#4a1a14", "spine", bevel=.003))
        m.add(box((x, y - .010, z), (.012, .012, .060), "#1b120c", "spine", bevel=.002))
    g.strap(b, "#2a1a10", 1, .050, .016)
    g.belt(b, "#2a1a10", "#8a8478", z=.56, pouches=2, grow=.026)
    for i, a in enumerate((-55, -18, 20, 58)):
        rad = math.radians(a)
        (c, rx, ry) = b.torso_rings(.034, .545, .546)[0]
        m.add(g.skull(m, V((math.sin(rad) * rx, -math.cos(rad) * ry + c[1], c[2] - .09)), .052, "hips", "#a89a78") or [])
    g.skirt(b, "#4b3726", .55, .30, flare=1.35, ragged=.12, mat="cloth", grow=.020)
    g.tabard(b, "#3b1410", z0=.56, z1=.24, width=.11, grow=.030)
    g.pauldron(b, ".L", 1.30, g.IRON, "#6b5a40", 3, spikes=4)
    g.bracer(b, ".L", g.IRON, "#7a6448", 1.14)
    g.bracer(b, ".R", g.IRON, "#7a6448", 1.14)
    g.greave(b, ".L", g.IRON, "#6b5a40")
    g.greave(b, ".R", g.IRON, "#6b5a40")
    # chain around the off arm
    el, wr = b.j["elbow.L"], b.j["wrist.L"]
    pts = []
    for i in range(20):
        t = i / 19
        a = t * math.tau * 2.5
        pts.append(el.lerp(wr, .15 + t * .8) + V((math.cos(a) * .10, math.sin(a) * .10, 0)))
    g.chain(m, pts, .026, "forearm.L", "#55514c")
    g.maul(b, ".R", 1.02, 1.25)
    return pack(b, "twohand", hunch=17, crouch=10, spread=5, heavy=True)


def hexer():
    m = Model("enemy_hexer", 5)
    b = Body(m, H=1.9, shoulders=.100, bulk=.74, chest=.86, arm_len=1.08)
    skin = "#8b9a8c"
    b.flesh(torso="#151a33", upper="#1c2346", lower=skin, legs="#10131f", boots="#0e1018", gloves=skin,
            claws="#1c1a20")
    h, z0 = b.H, b.j["head"].z
    b.head(skin, glow_eyes="66a8ff", gaunt=.8)
    g.hair(b, "#3c3a48", .24, wild=.55, locks=40, top=False)
    # wide crooked hat
    def brim(u, v):
        a = u * math.tau
        r = lerp(.046, .150 + .018 * math.sin(a * 3 + 1) + .008 * math.sin(a * 7), v) * h
        droop = -.032 * h * v ** 2 + .012 * h * v * math.sin(a * 2)
        return V((math.sin(a) * r, -math.cos(a) * r * .95 + .008 * h, z0 + .112 * h + droop + .012 * h * v * max(0, math.cos(a))))

    m.add(g.surface(brim, 30, 6, "cloth", "#1a1c38", "head", closed_u=True))
    cone = [(0, .006, .112, .052), (0, .012, .150, .044), (.008, .026, .195, .032), (.026, .052, .232, .022),
            (.052, .090, .250, .013), (.070, .128, .236, .003)]
    m.add(loft([((x * h, y * h, z0 + z * h), r * h, r * h) for x, y, z, r in cone], 14, "cloth", "#1a1c38", "head"))
    m.add(g.ring_band((0, .007 * h, z0 + .122 * h), .051 * h, .004 * h, .016 * h, "#8a7440", "head", seg=20))
    m.add(ball((0, -.052 * h, z0 + .122 * h), .010 * h, "#ffffff", "head", "glow_66a8ff", 1, (1, .6, 1.3)))
    b.torso("#232a55", grow=.008, z0=.62, z1=.80)
    g.skirt(b, "#1c2248", .59, .030, flare=2.3, ragged=.09, gap=34)
    g.skirt(b, "#0f1226", .58, .050, flare=1.8, ragged=.07)
    g.mantle(b, "#131730", 1.0, fur=True)
    g.folds(b, "#3a2a50", .565, .012, 3)
    for side in (".L", ".R"):
        el, wr = b.j["elbow" + side], b.j["wrist" + side]
        m.add(loft([(el.lerp(wr, .0), .042, .044), (el.lerp(wr, .5), .055, .070), (el.lerp(wr, .82), .072, .125)], 12, "cloth", "#1c2248",
                   "forearm" + side, cap=(False, False), double=True, jitter=.008, rng=m.rng))
    # bone charms
    for i in range(7):
        a = math.radians(-60 + i * 20)
        p = V((math.sin(a) * .185, -math.cos(a) * .130, 1.50 - .09 * math.cos(a)))
        m.add(horn([p, p + V((0, -.015, -.08))], .013, g.BONE, "chest", "bone"))
    g.cape(b, "#12152a", .68, 1.0, ragged=.2)
    g.staff(b, ".R", "#2e241c", "crook", "66a8ff", 2.12)
    c = b.j["grip.L"] + V((.03, -.08, -.02))
    m.add(ball(c, .048, "#ffffff", "hand.L", "glow_4f8cff", 2))
    for i in range(3):
        a = i * 2.1
        m.add(ball(c + V((math.cos(a) * .10, math.sin(a) * .07, .03 * math.sin(a * 2))), .016, "#ffffff", "hand.L", "glow_66a8ff", 1))
    return pack(b, "staff", hunch=14, crouch=5, robe=True)


def guardian():
    """Boss: a crowned grave knight in blackened plate with a two-handed greatsword."""
    m = Model("enemy_guardian", 6)
    b = Body(m, H=3.05, shoulders=.140, bulk=1.32, chest=1.24, hips=1.12, head=.86, leg_bulk=1.24, stance=1.2)
    plate, trim, dark = "#4b4a50", "#a8802f", "#2e2d33"
    b.flesh(torso=dark, upper=dark, lower=dark, legs=dark, boots="#38373d", gloves="#35343a", boot_h=.62, arm_mat="metal", torso_mat="metal")
    h, z0 = b.H, b.j["head"].z
    k = b.head_scale
    b.head("#3a3630", face=False, ears=False)
    g.helm(b, "horned", plate, trim)
    for s in (-1, 1):
        m.add(ball((s * .017 * h * k, -.064 * h * k, z0 + .062 * h * k), .0075 * h, "#ffffff", "head", "glow_ffa818", 1, (1.7, .6, .6)))
    # crown of iron spikes
    for i in range(9):
        a = math.tau * i / 9
        base = V((math.sin(a) * .052 * h * k, -math.cos(a) * .058 * h * k, z0 + .122 * h * k))
        m.add(horn([base, base + V((math.sin(a) * .014 * h, -math.cos(a) * .014 * h, .050 * h + .014 * h * (i % 3 == 0)))],
                   .0085 * h, trim, "head", "metal", 5))
    g.gorget(b, plate, 1.25)
    g.breastplate(b, plate, trim, .015, .60, .820)
    b.torso(plate, "metal", grow=.010, z0=.53, z1=.61, cap=(False, False))
    for z in (.555, .59):
        (c, rx, ry) = b.torso_rings(.016, z, z + .001)[0]
        m.add(loft([((0, c[1], c[2] - .014 * h), rx * 1.03, ry * 1.03), ((0, c[1], c[2] + .012 * h), rx, ry)], 18, "metal", plate,
                   b.torso_w, cap=(False, False), double=True))
    g.sigil(b, V((0, -.148 * h * .93, .722 * h)), .045 * h, "#ffffff", "chest", "glow_ff9410")
    for i in range(4):
        a = math.tau * (i + .5) / 4
        m.add(tube([V((math.cos(a) * .10, -.142 * h * .9, .722 * h + math.sin(a) * .10)),
                    V((math.cos(a) * .27, -.118 * h * .9, .722 * h + math.sin(a) * .20))], [.014, .002], 5, "glow_ff7a10", "#ffffff", "chest"))
    for side in (".L", ".R"):
        g.pauldron(b, side, 1.55, plate, trim, 4, spikes=3)
        g.bracer(b, side, plate, trim, 1.18)
        g.greave(b, side, plate, trim, size=1.08)
        g.cuisse(b, side, plate)
        sh = b.j["shoulder" + side]
        s = 1 if side == ".L" else -1
        g.skull(m, sh + V((s * .11, -.20, .05)), .085, "chest", "#8f846a", glow="ff9410")
    g.belt(b, "#1c140e", trim, z=.565, pouches=0, grow=.034)
    g.tabard(b, "#57120e", trim, .565, .16, .10, grow=.040)
    g.skirt(b, "#2a1210", .555, .20, flare=1.55, ragged=.10, gap=80, grow=.026)
    g.cape(b, "#5a100d", .74, 1.35, ragged=.16, lining="#1e0706", seg=14)
    g.mantle(b, "#2a2420", .98, fur=True)
    for i in range(3):
        sx = (i - 1) * .22
        base = V((sx, .30, 2.42 - .06 * abs(i - 1)))
        m.add(horn([base, base + V((sx * .5, .20, .26)), base + V((sx * .9, .28, .55))], .055, plate, "chest", "metal", 6))
    # greatsword with a burning fuller
    g.sword(b, ".R", 1.95, .125, "#54545c", trim, glow="ff8a14")
    grip = b.j["grip.R"]
    d = g.FORWARD.normalized()
    s_ax = (V((0, 0, 1)) - d * d.z).normalized()
    for t, ln in ((.55, .14), (.95, .12), (1.35, .10)):
        for sg in (-1, 1):
            base = grip + d * t + s_ax * sg * .11
            m.add(horn([base, base + s_ax * sg * ln + d * .10], .034, "#77767e", "hand.R", "metal", 5))
    return pack(b, "twohand", hunch=7, crouch=7, spread=6, heavy=True)


def berserker():
    m = Model("enemy_berserker", 7)
    b = Body(m, H=2.12, shoulders=.136, bulk=1.30, chest=1.18, head=.92, leg_bulk=1.08, arm_len=1.04)
    skin = "#a5654c"
    b.flesh(torso=skin, upper=skin, lower=skin, legs="#3b2a24", boots="#271a12", gloves="#2a1b13", boot_h=.6)
    h, z0 = b.H, b.j["head"].z
    b.head(skin, glow_eyes="ff2408")
    teeth(b, -.055, .018, 6, .030)
    g.hair(b, "#17100c", .10, wild=1.0, locks=34)
    # wolf-head pelt
    def wolf():
        top = z0 + .128 * h
        m.add(loft([((0, .045 * h, top - .010 * h), .056 * h, .046 * h), ((0, -.005 * h, top + .010 * h), .055 * h, .040 * h),
                    ((0, -.050 * h, top + .004 * h), .036 * h, .026 * h), ((0, -.095 * h, top - .014 * h), .022 * h, .016 * h),
                    ((0, -.108 * h, top - .022 * h), .012 * h, .010 * h)], 12, "matte", "#6a6258", "head", jitter=.004 * h, rng=m.rng))
        for s in (-1, 1):
            m.add(horn([V((s * .035 * h, .010 * h, top + .030 * h)), V((s * .056 * h, .020 * h, top + .085 * h))], .020 * h, "#57504a", "head"))
            m.add(ball((s * .024 * h, -.052 * h, top + .022 * h), .007 * h, "#ffffff", "head", "glow_ff6010", 1))
            m.add(horn([V((s * .014 * h, -.098 * h, top - .022 * h)), V((s * .014 * h, -.100 * h, top - .050 * h))], .005 * h, "#d8ceb2", "head", "bone", 4))
    wolf()
    g.mantle(b, "#5c5349", 1.05, fur=True)
    g.cape(b, "#4a423a", .42, .95, ragged=.18)
    for s in (-1, 1):
        m.add(ball((s * .085, -.140, 1.50), .09, skin, "chest", "matte", 2, (1.15, .5, .8)))
        for i in range(3):
            m.add(tube([V((s * (.04 + i * .045), -.185 + i * .006, 1.56)), V((s * (.02 + i * .04), -.178 + i * .006, 1.34))],
                       [.014, .003], 5, "matte", "#70090a", "chest", flat=.3))
    for i, z in enumerate((1.37, 1.28, 1.20)):
        for s in (-1, 1):
            m.add(box((s * .050, -.130 + i * .004, z), (.086, .032, .070), skin, "spine", bevel=.024))
    g.belt(b, "#241610", "#9b8d6c", pouches=1, grow=.022)
    g.skirt(b, "#3a2a20", .562, .34, flare=1.45, ragged=.14, gap=36, grow=.020)
    g.tabard(b, "#70100c", z0=.57, z1=.26, width=.085)
    for side in (".L", ".R"):
        wraps(b, side, "forearm", "#4a1a14", 6, .034)
        g.greave(b, side, g.IRON, "#8a7450", knee=False)
    g.axe(b, ".R", .62, .27, "#8a8378", direction=V((-.15, -1, .15)))
    g.axe(b, ".L", .62, .27, "#8a8378", direction=V((.15, -1, .15)))
    return pack(b, "dual", hunch=12, crouch=11, spread=5)


def shieldbearer():
    m = Model("enemy_shieldbearer", 8)
    b = Body(m, H=2.12, shoulders=.130, bulk=1.24, chest=1.18, head=.93, leg_bulk=1.18)
    plate, trim = "#6d7178", "#5d6a80"
    b.flesh(torso="#34373d", upper="#3d4046", lower="#34373d", legs="#34373d", boots="#33353a", gloves="#2c2d31", arm_mat="metal")
    b.head("#4a3a32", face=False, ears=False)
    h, z0, k = b.H, b.j["head"].z, b.head_scale
    g.helm(b, "great", plate, "#8a8f98")
    for s in (-1, 1):
        m.add(ball((s * .018 * h * k, -.063 * h * k, z0 + .062 * h * k), .006 * h, "#ffffff", "head", "glow_58a0ff", 1, (1.8, .6, .6)))
    m.add(extrude([(-.055, 0), (-.030, .075), (.040, .080), (.075, .020), (.060, -.010)], V((0, 0, z0 + .140 * h * k)), (0, 1, 0), (0, 0, 1),
                  .022, "#2a4068", "head", "metal", .2, edge="#8a8f98"))
    g.gorget(b, plate, 1.12)
    g.breastplate(b, plate, "#8a8f98", .014, .61, .820)
    g.belt(b, "#1f150e", "#8a8f98", pouches=1, grow=.030)
    g.tabard(b, "#1e3258", "#8a8f98", .585, .25, .085, grow=.030)
    g.skirt(b, "#2b2e34", .565, .38, flare=1.35, grow=.022, ragged=.03, mat="metal")
    for side in (".L", ".R"):
        g.pauldron(b, side, 1.22, plate, "#9aa0a8", 3)
        g.bracer(b, side, plate, "#9aa0a8", 1.1)
        g.greave(b, side, plate, "#9aa0a8")
        g.cuisse(b, side, plate)
    g.mace(b, ".R", .58, "#777a80")
    g.shield(b, "tower", "#22375f", "#8a8f98", "#b5bcc6", 1.12)
    return pack(b, "shield", hunch=10, crouch=12, spread=6, heavy=True)


def leaper():
    m = Model("enemy_leaper", 9)
    b = Body(m, H=1.86, shoulders=.112, bulk=.86, chest=1.0, hips=.9, arm_len=1.30, head=1.02, leg_bulk=.90)
    skin = "#8a6a4a"
    b.flesh(torso=skin, upper=skin, lower=skin, legs="#4a3522", boots=None, gloves="#3a281a", claws="#d9c9a0")
    h, z0 = b.H, b.j["head"].z
    b.head(skin, glow_eyes="ffa010", gaunt=.7)
    # horned beast mask
    g.mask(b, "#b3a283", .034, "bone")
    teeth(b, -.062, .016, 6, .032)
    for s in (-1, 1):
        m.add(horn(bezier((s * .035 * h, -.01 * h, z0 + .115 * h), (s * .08 * h, .02 * h, z0 + .18 * h),
                          (s * .09 * h, .09 * h, z0 + .18 * h), (s * .07 * h, .14 * h, z0 + .12 * h), 8), .022 * h, "#c9b98f", "head", "bone", 7))
    g.hair(b, "#8a3a10", .20, wild=1.0, locks=36, top=False)
    g.strap(b, "#2a1a10", 1, .024)
    g.belt(b, "#2a1a10", "#8a7450", pouches=2)
    g.skirt(b, "#8a4a16", .56, .34, flare=1.4, ragged=.15, gap=60)
    g.cape(b, "#6a3410", .34, .7, ragged=.22)
    for side in (".L", ".R"):
        wraps(b, side, "forearm", "#a58a5e", 6, .032)
        wraps(b, side, "shin", "#a58a5e", 6, .030)
        b.boot(side, "#33231a", height=.18)
        el, wr = b.j["elbow" + side], b.j["wrist" + side]
        s = 1 if side == ".L" else -1
        for dy in (-.022, .012, .046):
            base = wr + V((s * .025, dy, .02))
            tip = base + V((s * .015, -.14 + dy, -.26))
            m.add(horn([base, base.lerp(tip, .5) + V((s * .04, -.02, 0)), tip], .019, "#d3c6a2", "hand" + side, "bone", 5))
        sh = b.j["shoulder" + side]
        for i in range(3):
            p = sh + V((s * (.04 + i * .02), .03 + i * .03, .04))
            m.add(horn([p, p + V((s * .06, .08, .11 - i * .015))], .020, "#c9b98f", "upper_arm" + side, "bone", 5))
    for i in range(6):
        z = 1.05 + i * .085
        (c, rx, ry) = b.torso_rings(0, z / h, z / h + .001)[0]
        m.add(horn([V((0, c[1] + ry - .01, z)), V((0, c[1] + ry + .075, z + .045))], .022, "#c9b98f", "chest" if z > 1.3 else "spine", "bone", 5))
    return pack(b, "claws", hunch=30, crouch=30, spread=6)


def necromancer():
    m = Model("enemy_necromancer", 10)
    b = Body(m, H=2.0, shoulders=.108, bulk=.78, chest=.92, hips=.9, arm_len=1.06)
    robe, deep, green = "#14261a", "#0b130e", "4cff6a"
    b.flesh(torso="#121812", upper=robe, lower=deep, legs=deep, boots="#0e100c", gloves="#a89c7e", claws="#1a160f")
    h, z0 = b.H, b.j["head"].z
    k = b.head_scale
    g.skull(m, V((0, 0, z0 + .060 * h)), .056 * h, "head", "#c4b797", glow=green)
    m.add(loft([((0, .008 * h, .815 * h), .030 * h, .030 * h, {"chest": 1}), ((0, .004 * h, .87 * h), .016 * h, .016 * h, {"head": 1})],
               8, "bone", "#a99c7c"))
    # tall forked collar and antler crown
    for s in (-1, 1):
        m.add(extrude([(0, -.02), (.17, .03), (.24, .42), (.16, .26), (.11, .46), (.06, .22), (-.02, .28)],
                      V((s * .03, .13, 1.62)), (s, -.22, 0), (0, .24, 1), .022, "#1c3a26", "chest", "matte", .06, edge="#8f8462"))
        main = bezier((s * .08, .02, z0 + .20), (s * .20, .04, z0 + .28), (s * .20, .02, z0 + .40), (s * .10, -.03, z0 + .46), 7)
        m.add(horn(main, .030, "#b9ab8c", "head", "bone", 7))
        m.add(horn([main[3], main[3] + V((s * .12, .0, .04)), main[3] + V((s * .16, -.02, .13))], .018, "#b9ab8c", "head", "bone"))
        sh = b.j["shoulder.L" if s > 0 else "shoulder.R"]
        for i in range(4):
            base = sh + V((s * (.02 + i * .028), .01, .05 - i * .008))
            m.add(horn([base, base + V((s * .07, .02, .15)), base + V((s * .15, .03, .22 - i * .02))], .026, g.BONE, "chest", "bone"))
    g.hood(b, "#12241a", 1.2, peak=.5, open_deg=62, brow=.120)
    b.torso(robe, grow=.010, z0=.62, z1=.80)
    g.skirt(b, "#16301f", .59, .020, flare=2.25, gap=38, ragged=.10)
    g.skirt(b, deep, .58, .040, flare=1.85, ragged=.06)
    g.tabard(b, "#2c4a2c", "#8f8462", .57, .12, .06, back=False, grow=.056)
    g.folds(b, "#2a1f16", .56, .016, 3)
    for side in (".L", ".R"):
        el, wr = b.j["elbow" + side], b.j["wrist" + side]
        m.add(loft([(el, .042, .044), (el.lerp(wr, .55), .056, .075), (el.lerp(wr, .90), .078, .140)], 12, "cloth", robe,
                   "forearm" + side, cap=(False, False), double=True, jitter=.01, rng=m.rng))
    for i in range(5):
        z = 1.22 + i * .072
        (c, rx, ry) = b.torso_rings(.014, z / h, z / h + .001)[0]
        for s in (-1, 1):
            m.add(horn([V((s * rx * math.sin(a) * 1.04, -ry * math.cos(a) * 1.08 + c[1], z + .035 * a)) for a in (.12, .55, 1.1, 1.5)],
                       .016, g.BONE, "chest", "bone", 5))
    g.cape(b, "#0d1a12", .74, 1.2, ragged=.22, lining="#1d3a24", seg=12)
    g.staff(b, ".R", "#2a221a", "skull", green, 2.3)
    c = b.j["grip.L"] + V((.03, -.09, .0))
    m.add(g.skull(m, c, .058, "hand.L", "#b0a484", glow=green) or [])
    for i in range(5):
        a = i * 1.257
        p = c + V((math.cos(a) * .10, math.sin(a) * .08, -.02))
        m.add(tube(bezier(p, p + V((0, 0, .08)), c + V((math.cos(a + 1) * .08, math.sin(a + 1) * .06, .11)), c + V((0, 0, .21)), 6),
                   [.012, .014, .012, .009, .007, .004, .001], 5, "glow_" + green, "#ffffff", "hand.L"))
    return pack(b, "staff", hunch=8, crouch=3, robe=True)


def ghoul():
    m = Model("enemy_ghoul", 11)
    b = Body(m, H=1.92, shoulders=.118, bulk=.70, chest=1.02, hips=.82, arm_len=1.34, head=1.04, leg_bulk=.72)
    skin, dk = "#7d8a5a", "#56603c"
    b.flesh(torso=skin, upper=skin, lower=skin, legs=dk, boots=None, gloves=dk, claws="#cfc49c")
    h, z0 = b.H, b.j["head"].z
    b.head(skin, glow_eyes="d8ff40", gaunt=1.0)
    teeth(b, -.054, .014, 7, .036, .013)
    for i in range(9):
        a = m.rng.uniform(1.6, 4.7)
        p = V((math.sin(a) * .042 * h, -math.cos(a) * .05 * h, z0 + m.rng.uniform(.09, .128) * h))
        m.add(tube([p, p + V((math.sin(a) * .04, .07, -.05)), p + V((math.sin(a) * .06, .11, -.20))], [.007, .005, .001], 4, "matte", "#2a2418", "head"))
    # ribs, spine and boils
    for i in range(5):
        z = 1.18 + i * .065
        (c, rx, ry) = b.torso_rings(.002, z / h, z / h + .001)[0]
        for s in (-1, 1):
            m.add(tube([V((s * rx * math.sin(a), -ry * math.cos(a) * 1.02 + c[1], z - .02 + .03 * a)) for a in (.25, .7, 1.15, 1.6)],
                       [.008, .013, .011, .004], 5, "matte", "#a9ac82", "chest"))
    for i in range(8):
        z = 1.0 + i * .075
        (c, rx, ry) = b.torso_rings(0, z / h, z / h + .001)[0]
        m.add(horn([V((0, c[1] + ry - .012, z)), V((0, c[1] + ry + .050, z + .025))], .024, "#b9b48c", "chest" if z > 1.3 else "spine", "bone", 5))
    for x, y, z, r, bone in ((-.16, .05, 1.50, .06, "chest"), (-.12, .09, 1.42, .04, "chest"), (.11, -.07, 1.02, .04, "spine"),
                             (.21, .02, 1.56, .045, "chest")):
        m.add(ball((x, y, z), r, "#9a7a3c", bone, "skin", 2, (1, 1, .85), jitter=.14, rng=m.rng))
    m.add(box((-.02, -.100, 1.10), (.07, .03, .20), "#4a0e0c", "spine", bevel=.012, jitter=.008, rng=m.rng))
    g.belt(b, "#3a2c1c", "#6b6150", pouches=0, z=.555)
    g.skirt(b, "#4a3c28", .555, .34, flare=1.4, ragged=.18, gap=50)
    wraps(b, ".L", "forearm", "#8a7c5c", 4, .030)
    wraps(b, ".R", "shin", "#8a7c5c", 4, .030)
    for side in (".L", ".R"):
        an = b.j["ankle" + side]
        m.add(loft([(an, .030, .034, {"foot" + side: 1}), (an + V((0, -.07, -.055)), .045, .030), (an + V((0, -.14, -.07)), .050, .018)],
                   8, "skin", dk, "foot" + side))
        for dx in (-.03, 0, .03):
            p = an + V((dx, -.14, -.07))
            m.add(horn([p, p + V((dx * .4, -.07, -.008))], .012, "#cfc49c", "foot" + side, "bone", 4))
    return pack(b, "claws", hunch=44, crouch=26, spread=6)


def skeleton_body(m, H=1.9, bone="#bdb092", eyes="ff6a20", thick=1.0, H_kw=None):
    """An actual skeleton on the humanoid rig."""
    b = Body(m, H=H, shoulders=.112, bulk=1.0, head=1.08)
    h, j = H, b.j
    t = thick * h
    g.skull(m, V((0, 0, j["head"].z + .062 * h)), .060 * h, "head", bone, glow=eyes)
    for i in range(10):
        z = lerp(.545, .855, i / 9)
        w = b.torso_w(V((0, 0, z * h)))
        m.add(loft([((0, .030 * h, (z - .010) * h), .016 * t, .016 * t), ((0, .030 * h, (z + .008) * h), .012 * t, .012 * t)],
                   8, "bone", bone, w))
    for i, z in enumerate((.640, .668, .697, .727, .757, .784)):
        rx = (.066, .080, .090, .092, .086, .070)[i] * h
        ry = (.048, .056, .062, .062, .056, .046)[i] * h
        for s in (-1, 1):
            pts = [V((s * rx * math.sin(a), ry * math.cos(a) * .85 - .006 * h, (z - .022 * (a / math.pi)) * h)) for a in (.10, .6, 1.3, 2.0, 2.65)]
            m.add(tube(pts, [.0085 * t, .0095 * t, .0095 * t, .0085 * t, .0060 * t], 6, "bone", bone, "chest" if z > .66 else "spine"))
    m.add(tube([V((0, -.058 * h, .655 * h)), V((0, -.070 * h, .790 * h))], [.010 * t, .014 * t], 6, "bone", bone, "chest"))
    # pelvis
    for s in (-1, 1):
        m.add(tube(bezier((0, .034 * h, .555 * h), (s * .095 * h, .02 * h, .590 * h), (s * .095 * h, -.02 * h, .520 * h), (0, -.030 * h, .505 * h), 8),
                   .015 * t, 7, "bone", bone, "hips"))
        side = ".L" if s > 0 else ".R"
        sh, el, wr = j["shoulder" + side], j["elbow" + side], j["wrist" + side]
        hp, kn, an = j["hip" + side], j["knee" + side], j["ankle" + side]
        m.add(tube([V((0, -.050 * h, .805 * h)), V((s * .05 * h, -.040 * h, .815 * h)), sh], .010 * t, 6, "bone", bone, "chest"))

        def limb(p, q, r, name):
            m.add(tube([p, p.lerp(q, .12), p.lerp(q, .5), p.lerp(q, .88), q], [r * 1.5, r * .9, r * .72, r * .9, r * 1.4], 8, "bone", bone, name))

        limb(sh, el, .015 * t, "upper_arm" + side)
        for off in (-.010, .010):
            limb(el + V((off * h, 0, 0)), wr + V((off * h * .6, 0, 0)), .0085 * t, "forearm" + side)
        limb(hp, kn, .020 * t, "thigh" + side)
        limb(kn, an, .016 * t, "shin" + side)
        m.add(ball(kn + V((0, -.022 * h, 0)), .018 * t, bone, "shin" + side, "bone", 1))
        for dx in (-.018, 0, .018):
            m.add(tube([an, V((an.x + dx * h, -.045 * h, .016 * h)), V((an.x + dx * h * 1.5, -.095 * h, .008 * h))], [.012 * t, .009 * t, .004 * t], 5,
                       "bone", bone, "foot" + side))
        b.hand(side, bone, "bone", .92)
    return b


def skeletonarcher():
    m = Model("enemy_skeletonarcher", 12)
    b = skeleton_body(m, 1.92, eyes="ff7a18", thick=1.15)
    h, z0 = b.H, b.j["head"].z
    g.helm(b, "open", "#6a4a32", "#86633c")
    g.pauldron(b, ".L", 1.05, "#6a4a32", "#86633c", 2, spikes=1)
    g.bracer(b, ".L", "#4a3020", "#86633c", 1.0, "matte")
    g.belt(b, "#33221a", "#8a7450", z=.56, pouches=1, grow=.010)
    g.strap(b, "#33221a", -1, .022, .014)
    g.skirt(b, "#4b3d2a", .555, .33, flare=1.35, ragged=.16, gap=60, grow=.014)
    g.cape(b, "#3d3022", .50, .85, ragged=.26)
    g.quiver(b, "#3a271a", "#8a7a50")
    g.bow(b, ".L", 1.1, "#4a3a2a")
    return pack(b, "bow", hunch=10, crouch=6)


def vampire():
    m = Model("enemy_vampire", 13)
    b = Body(m, H=2.1, shoulders=.122, bulk=.90, chest=1.04, hips=.95, arm_len=1.04, head=.96)
    skin, coat, red, gold = "#c9c2c4", "#16111a", "#7a0c18", "#a8883c"
    b.flesh(torso=coat, upper=coat, lower=coat, legs="#120f14", boots="#0d0b0f", gloves=skin, claws="#2a0a10", boot_h=.85)
    h, z0 = b.H, b.j["head"].z
    b.head(skin, glow_eyes="ff1028", gaunt=.6)
    g.hair(b, "#17131a", .08, locks=40)
    for s in (-1, 1):
        m.add(horn([V((s * .007 * h, -.0545 * h, z0 + .020 * h)), V((s * .007 * h, -.056 * h, z0 + .006 * h))], .0028 * h, "#f0e8d8", "head", "bone", 4))
        m.add(horn([V((s * .042 * h, .004 * h, z0 + .048 * h)), V((s * .068 * h, .020 * h, z0 + .085 * h))], .009 * h, skin, "head", "skin", 5))
        # flared collar, black outside and crimson within
        outline = [(0, -.03), (.12, .0), (.22, .26), (.13, .20), (.07, .30), (-.01, .10)]
        m.add(extrude(outline, V((s * .035, .115, 1.69)), (s, -.30, 0), (0, .22, 1), .014, red, "chest", "matte", .06, edge=coat))
    m.add(loft([((0, -.100, 1.73), .030, .014), ((0, -.135, 1.66), .058, .020), ((0, -.150, 1.55), .040, .016), ((0, -.150, 1.47), .006, .006)],
               10, "cloth", "#d8d2c8", "chest", jitter=.005, rng=m.rng))
    m.add(ball((0, -.155, 1.71), .028, "#ffffff", "chest", "glow_ff1830", 1, (1, .7, 1.3)))
    g.breastplate(b, "#3a1018", gold, .008, .60, .76, ridge=False, mat="matte")
    for i in range(4):
        z = 1.30 + i * .062
        (c, rx, ry) = b.torso_rings(.012, z / h, z / h + .001)[0]
        for s in (-1, 1):
            m.add(ball((s * .045, c[1] - ry - .004, z), .012, gold, "chest" if z > 1.42 else "spine", "metal", 1))
        m.add(tube([V((-.045, c[1] - ry - .006, z)), V((.045, c[1] - ry - .006, z))], .005, 4, "metal", gold, "chest" if z > 1.42 else "spine"))
    g.belt(b, "#241016", gold, pouches=0, grow=.016)
    g.skirt(b, coat, .585, .16, flare=1.75, gap=95, ragged=.06, grow=.020)
    g.skirt(b, red, .583, .175, flare=1.66, gap=100, ragged=.06, grow=.016)
    for side in (".L", ".R"):
        s = 1 if side == ".L" else -1
        g.pauldron(b, side, .92, "#241a26", gold, 2)
        el, wr = b.j["elbow" + side], b.j["wrist" + side]
        m.add(loft([(el.lerp(wr, .45), .034, .036), (el.lerp(wr, .80), .046, .050), (el.lerp(wr, .92), .052, .058)], 12, "cloth", red,
                   "forearm" + side, cap=(False, False), double=True))
        m.add(loft([(el.lerp(wr, .88), .026, .026), (wr + V((0, 0, -.02)), .046, .050)], 14, "cloth", "#d8d2c8",
                   "forearm" + side, cap=(False, False), double=True, jitter=.006, rng=m.rng))
    g.cape(b, "#1a0e16", .76, 1.3, ragged=.05, lining=red, seg=14, top=.815)
    g.sword(b, ".R", 1.05, .030, "#b8bcc4", gold)
    return pack(b, "sword", hunch=0, crouch=2)


MODELS = {
    "enemy_raider": raider, "enemy_brute": brute, "enemy_hexer": hexer, "enemy_guardian": guardian,
    "enemy_berserker": berserker, "enemy_shieldbearer": shieldbearer, "enemy_leaper": leaper,
    "enemy_necromancer": necromancer, "enemy_ghoul": ghoul, "enemy_skeletonarcher": skeletonarcher,
    "enemy_vampire": vampire,
}
