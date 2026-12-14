"""Training dummy and the rebirth totem (static meshes)."""
import math

from .core import V, Model, ball, bezier, box, extrude, horn, loft, ring_band, tube, lerp
from . import gear as g

STONE, STONE_D, WOOD = "#5c5a58", "#3a3938", "#4b3624"
STRAW, BURLAP, ROPE = "#b09048", "#8a7350", "#6a5432"


def straw(m, centre, direction, n=18, length=.22):
    c, d = V(centre), V(direction).normalized()
    for _ in range(n):
        jitter = V((m.rng.uniform(-1, 1), m.rng.uniform(-1, 1), m.rng.uniform(-1, 1))) * .55
        tip = c + (d + jitter).normalized() * length * m.rng.uniform(.5, 1.1)
        m.add(tube([c + jitter * .04, tip], [.011, .002], 3, "matte", STRAW))


def dummy():
    m = Model("prop_dummy", 41)
    for a in (0, 90):
        p = box((0, 0, .07), (1.15, .17, .13), WOOD, bevel=.025, jitter=.008, rng=m.rng)
        m.add(p.rot("Z", a + 45))
    for a in range(4):
        d = V((math.cos(a * math.pi / 2 + math.pi / 4), math.sin(a * math.pi / 2 + math.pi / 4), 0))
        m.add(tube([d * .40 + V((0, 0, .10)), V((0, 0, .55))], [.045, .040], 6, "matte", WOOD))
        m.add(ball(d * .50 + V((0, 0, .14)), .030, "#55504a", mat="metal", sub=1))
    m.add(tube([V((0, 0, .08)), V((.01, 0, .9)), V((0, 0, 1.75))], [.085, .075, .065], 9, "matte", WOOD))
    body = loft([((0, 0, .78), .11, .10), ((0, -.01, .90), .24, .19), ((0, -.02, 1.08), .27, .22), ((0, -.02, 1.28), .30, .23),
                 ((0, -.01, 1.48), .31, .21), ((0, 0, 1.60), .22, .17), ((0, 0, 1.68), .08, .08)], 16, "matte", BURLAP, jitter=.012, rng=m.rng)
    m.add(body)
    for z, rx, ry in ((.90, .247, .197), (1.10, .277, .227), (1.50, .315, .216)):
        m.add(loft([((0, -.015, z - .018), rx * .97, ry * .97), ((0, -.015, z), rx * 1.04, ry * 1.04), ((0, -.015, z + .018), rx * .97, ry * .97)],
                   18, "matte", ROPE, cap=(False, False), jitter=.004, rng=m.rng, double=True))
    # painted target
    for r, col, lift in ((.15, "#7a1810", 0), (.098, "#c9bc98", .006), (.048, "#7a1810", .012)):
        outline = [(math.cos(math.tau * i / 14) * r, math.sin(math.tau * i / 14) * r) for i in range(14)]
        m.add(extrude(outline, V((0, -.250 - lift, 1.29)), (1, 0, 0), (0, 0, 1), .012, col, mat="matte"))
    # patches and gashes
    m.add(box((-.17, -.205, 1.02), (.13, .02, .14), "#5a4630", bevel=.004).rot("Y", 14, (-.17, -.205, 1.02)))
    for x, z, a in ((.17, 1.04, 40), (-.16, 1.47, -30), (.20, 1.44, 55)):
        m.add(box((x, -.215, z), (.16, .014, .016), "#241a10", bevel=0).rot("Y", a, (x, -.215, z)))
        straw(m, (x, -.215, z), (x, -1, 0), 6, .09)
    # crossbar arms
    m.add(tube([V((-.78, .02, 1.46)), V((.78, .02, 1.46))], .048, 8, "matte", WOOD))
    for s in (-1, 1):
        m.add(loft([((s * .28, .02, 1.46), .105, .105), ((s * .48, .02, 1.45), .085, .085), ((s * .66, .02, 1.45), .070, .070)],
                   10, "matte", BURLAP, jitter=.010, rng=m.rng))
        m.add(ring_band((s * .65, .02, 1.45), .070, .014, .040, ROPE, "root", "matte", 14, "X"))
        straw(m, (s * .68, .02, 1.45), (s, 0, -.2))
    straw(m, (0, 0, .80), (0, -.3, -1), 24, .20)
    # sack head under a dented kettle helm
    m.add(ball((0, -.01, 1.86), .165, BURLAP, sub=3, scale=(1, .92, 1.1), jitter=.03, rng=m.rng))
    m.add(ring_band((0, -.005, 1.725), .095, .018, .040, ROPE, "root", "matte", 16))
    straw(m, (0, 0, 1.72), (0, 0, -1), 20, .13)
    for s in (-1, 1):
        for a in (35, -35):
            m.add(box((s * .058, -.160, 1.87), (.062, .010, .012), "#1a120a", bevel=0).rot("Y", a, (s * .058, -.160, 1.87)))
    helm = [loft([((0, 0, 1.93), .262, .255), ((0, 0, 1.955), .180, .175)], 18, "metal", "#5a5a5c", cap=(False, False), double=True),
            loft([((0, 0, 1.95), .178, .172), ((0, 0, 2.03), .150, .146), ((0, 0, 2.085), .085, .084), ((0, 0, 2.10), .012, .012)], 18, "metal", "#66666a")]
    for p in helm:
        m.add(p.rot("Y", -11, (0, 0, 1.95)))
    # a few stuck arrows
    for a, b in (((.16, -.20, 1.16), (.34, -.52, 1.24)), ((-.10, -.21, 1.40), (-.20, -.58, 1.52))):
        m.add(tube([V(a), V(b)], .010, 5, "matte", "#6a5034"))
        d = (V(b) - V(a)).normalized()
        for axis in (V((1, 0, 0)), V((0, 0, 1))):
            m.add(extrude([(0, -.030), (-.085, -.024), (-.070, 0), (-.085, .024), (0, .030), (.02, 0)], V(b), d, axis, .004, "#8a2b22", mat="matte"))
    return {"model": m, "bake": {"ao_dist": .35}}


def totem_base():
    """Stepped hexagonal dais with four iron-bound stone talons."""
    m = Model("prop_totem_base", 42)

    def slab(z0, z1, r, colour):
        p = loft([((0, 0, z0), r, r), ((0, 0, z1 - .03), r * .985, r * .985), ((0, 0, z1), r * .95, r * .95)], 8, "stone", colour,
                 jitter=.012, rng=m.rng)
        p.flat = True
        m.add(p)

    slab(0, .13, 1.30, STONE_D)
    slab(.12, .28, 1.02, STONE)
    slab(.27, .46, .72, STONE_D)
    m.add(ring_band((0, 0, .465), .46, .035, .016, "#ffffff", "root", "glow_2fb8ff", 40))
    m.add(ring_band((0, 0, .29), .86, .016, .012, "#ffffff", "root", "glow_2fb8ff", 48))
    m.add(ring_band((0, 0, .37), .715, .025, .075, "#4a4038", "root", "metal", 8))
    for i in range(16):
        a = math.tau * i / 16
        d = V((math.cos(a), math.sin(a), 0))
        side = V((-d.y, d.x, 0))
        m.add(extrude([(-.030, 0), (0, .075), (.030, 0), (0, -.075)], d * 1.10 + V((0, 0, .137)), side, d, .012, "#ffffff", mat="glow_2fb8ff" if i % 2 == 0 else "stone"))
    for i in range(4):
        a = math.tau * i / 4 + math.pi / 4
        d = V((math.cos(a), math.sin(a), 0))
        pts = [d * .80 + V((0, 0, .20)), d * 1.04 + V((0, 0, .70)), d * 1.03 + V((0, 0, 1.30)), d * .82 + V((0, 0, 1.80)), d * .50 + V((0, 0, 2.08))]
        p = loft([(q, r, r * .8) for q, r in zip(pts, (.19, .145, .115, .075, .012))], 6, "stone", STONE, jitter=.014, rng=m.rng)
        p.flat = True
        m.add(p)
        for j in (1, 2):
            tan = (pts[j + 1] - pts[j - 1]).normalized()
            r = (.19, .145, .115)[j]
            m.add(loft([(pts[j] - tan * .05, r * 1.12, r * .92), (pts[j] + tan * .05, r * 1.12, r * .92)], 8, "metal", "#4c4238", cap=(False, False), double=True))
        inner = pts[2] - d * .12
        m.add(extrude([(0, .14), (.045, 0), (0, -.14), (-.045, 0)], inner, V((-d.y, d.x, 0)), (0, 0, 1), .02, "#ffffff", mat="glow_2fb8ff"))
        m.add(horn([pts[2] + d * .09, pts[2] + d * .30 + V((0, 0, .18))], .055, "#8d806a", "root", "bone", 6))
        g.chain(m, bezier(pts[2] + d * .10, d * 1.25 + V((0, 0, .75)), d * 1.25 + V((0, 0, .45)), d * 1.20 + V((0, 0, .14)), 8), .045, "root", "#4a4640")
    for i in range(3):
        a = 1.0 + i * 1.9
        g.skull(m, V((math.cos(a) * 1.02, math.sin(a) * 1.02, .24)), .11, "root", "#9a8c6a")
    return {"model": m, "bake": {"ao_dist": .45, "height_shade": .6}}


def totem_crystal():
    """Centred on the origin so the game can float and spin it."""
    m = Model("prop_totem_crystal", 43)

    def shard(c, height, radius, lean=(0, 0)):
        c = V(c)
        top = V((lean[0], lean[1], height * .5))
        p = loft([(c - top, .004, .004), (c - top * .45, radius * .8, radius * .8), (c + top * .35, radius, radius), (c + top, .004, .004)],
                 6, "glow_1f9cf0", "#ffffff")
        p.flat = True
        m.add(p)

    shard((0, 0, 0), 1.75, .27)
    shard((.22, .06, -.22), .80, .12, (.14, .04))
    shard((-.20, -.10, -.30), .66, .10, (-.13, -.07))
    shard((-.06, .22, -.10), .72, .09, (-.04, .15))
    m.add(ring_band((0, 0, -.10), .36, .022, .055, "#8c6a38", "root", "metal", 28))
    for i in range(6):
        a = math.tau * i / 6
        d = V((math.cos(a), math.sin(a), 0))
        m.add(horn([d * .37 + V((0, 0, -.10)), d * .50 + V((0, 0, -.16))], .028, "#8c6a38", "root", "metal", 4))
    return {"model": m, "bake": {"ao_strength": .3, "height_shade": 0, "noise_amount": .4}}


def totem_shard():
    m = Model("prop_totem_shard", 44)
    p = box((0, 0, 0), (.17, .075, .27), STONE, mat="stone", bevel=.028, taper=.62, jitter=.01, rng=m.rng)
    m.add(p)
    for dy in (-.043, .043):
        m.add(box((0, dy * .93, 0), (.018, .008, .16), "#ffffff", mat="glow_66d8ff", bevel=0))
        m.add(box((0, dy * .93, 0), (.050, .008, .050), "#ffffff", mat="glow_66d8ff", bevel=0).rot("Y", 45))
    return {"model": m, "bake": {"height_shade": 0}}


MODELS = {"prop_dummy": dummy, "prop_totem_base": totem_base, "prop_totem_crystal": totem_crystal, "prop_totem_shard": totem_shard}
