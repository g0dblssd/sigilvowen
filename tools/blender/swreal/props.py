"""Training dummy and the rebirth totem (static meshes)."""
import math
import random

import numpy as np

from . import gear as g
from swlib.core import V, Model, Part, ball, bezier, box, extrude, horn, loft, ring_band, tube

from . import bones, sdf
from .creatures import boulder

# the earlier toy colours, weathered
WEATHER = {"#b09048": "#6e5a30", "#8a7350": "#55482f", "#6a5432": "#3e3220", "#7a1810": "#3c100c", "#c9bc98": "#6a604a",
           "#4b3624": "#33251a", "#5a4630": "#3a2c1c"}


WOOD = "#4b3624"
STRAW, BURLAP, ROPE = "#b09048", "#8a7350", "#6a5432"


def straw(m, centre, direction, n=18, length=.22):
    c, d = V(centre), V(direction).normalized()
    for _ in range(n):
        jitter = V((m.rng.uniform(-1, 1), m.rng.uniform(-1, 1), m.rng.uniform(-1, 1))) * .55
        tip = c + (d + jitter).normalized() * length * m.rng.uniform(.5, 1.1)
        m.add(tube([c + jitter * .04, tip], [.011, .002], 3, "matte", STRAW))


def old_dummy():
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
    return m


def _recolour(model):
    from swlib.core import srgb
    table = [(np.array(srgb(a)), srgb(b)) for a, b in WEATHER.items()]
    for p in model.parts:
        out = []
        for col in p.colours:
            for a, b in table:
                if np.abs(np.array(col) - a).max() < 1e-4:
                    col = b
                    break
            out.append(col)
        p.colours = out


def dummy():
    m = old_dummy()
    _recolour(m)
    for p in m.parts:
        if p.material == "matte" and p.colours and max(p.colours[0]) > .05 and p.colours[0][0] > p.colours[0][2] * 2.2:
            p.material = "linen"
    return {"model": m, "height": 1.6, "seed": 41}


class _M:
    def __init__(self, m):
        self.m = m


def totem_base():
    """Weathered stone dais with four iron-bound talons, chains and offerings."""
    m = Model("prop_totem_base", 42)
    rng = random.Random(42)

    def slab(z0, z1, r, colour, sides=8):
        for i in range(sides):
            a0, a1 = math.tau * i / sides + .012, math.tau * (i + 1) / sides - .012
            jr = r * rng.uniform(.96, 1.02)
            top = z1 + rng.uniform(-.012, .008)
            verts = []
            for z, k in ((z0, 1.0), (top - .03, .985), (top, .945)):
                for a, rad in ((a0, jr * k), ((a0 + a1) / 2, jr * k * rng.uniform(1.0, 1.03)), (a1, jr * k), ((a0 + a1) / 2, r * .25)):
                    verts.append(V((math.cos(a) * rad, math.sin(a) * rad, z)))
            faces = []
            for layer in (0, 1):
                for q in range(4):
                    a, b = layer * 4 + q, layer * 4 + (q + 1) % 4
                    faces.append((a, b, b + 4, a + 4))
            faces += [(8, 9, 10, 11), (3, 2, 1, 0)]
            p = Part(verts, faces, "root", colour, "stone")
            p.flat = True
            m.add(p)

    slab(0, .13, 1.30, "#3c3a38", 10)
    slab(.12, .28, 1.02, "#4c4944", 9)
    slab(.27, .46, .72, "#3e3c39", 7)
    m.add(loft([((0, 0, .40), .36, .36), ((0, 0, .448), .355, .355), ((0, 0, .456), .33, .33)], 14, "stone", "#34322f", "root"))
    # engraved channel holding a faint cold light, and small runes
    for i in range(20):
        a0 = math.tau * i / 20 + .03
        pts = [V((math.cos(a0 + j * .08) * .46, math.sin(a0 + j * .08) * .46, .462)) for j in range(4)]
        if i % 5:
            m.add(tube(pts, [.006] * 4, 3, "glow_1c5a78", "#ffffff", "root"))
    m.add(ring_band((0, 0, .462), .49, .022, .012, "#2a2724", "root", "metal", 32))
    m.add(ring_band((0, 0, .37), .715, .025, .075, "#4a4038", "root", "metal", 8))
    for i in range(16):
        a = math.tau * i / 16
        d = V((math.cos(a), math.sin(a), 0))
        side = V((-d.y, d.x, 0))
        lit = i % 4 == 0
        m.add(extrude([(-.018, 0), (0, .045), (.018, 0), (0, -.045)], d * 1.10 + V((0, 0, .134)), side, d, .008,
                      "#ffffff" if lit else "#262422", "root", "glow_1c5a78" if lit else "stone"))
    for i in range(4):
        a = math.tau * i / 4 + math.pi / 4
        d = V((math.cos(a), math.sin(a), 0))
        pts = [d * .80 + V((0, 0, .20)), d * 1.04 + V((0, 0, .70)), d * 1.03 + V((0, 0, 1.30)), d * .82 + V((0, 0, 1.80)), d * .50 + V((0, 0, 2.08))]
        fine = []
        for q in range(len(pts) - 1):
            fine += [pts[q].lerp(pts[q + 1], t / 3) for t in range(3)]
        fine.append(pts[-1])
        radii = np.interp(np.linspace(0, 4, len(fine)), range(5), (.19, .145, .115, .075, .012))
        p = loft([(q, r, r * .8) for q, r in zip(fine, radii)], 7, "stone", "#4a4742", "root", jitter=.020, rng=m.rng)
        p.flat = True
        m.add(p)
        for j in (1, 2):
            tan = (pts[j + 1] - pts[j - 1]).normalized()
            r = (.19, .145, .115)[j]
            m.add(loft([(pts[j] - tan * .05, r * 1.14, r * .95), (pts[j] + tan * .05, r * 1.14, r * .95)], 10, "metal", "#3c342c", "root", cap=(False, False)))
        inner = pts[2] - d * .125
        m.add(extrude([(0, .09), (.022, 0), (0, -.09), (-.022, 0)], inner, V((-d.y, d.x, 0)), (0, 0, 1), .014, "#ffffff", "root", "glow_2470a0"))
        m.add(horn([pts[2] + d * .09, pts[2] + d * .22 + V((0, 0, .06)), pts[2] + d * .30 + V((0, 0, .22))], .055, "#6e6248", "root", "bone", 7))
        g.chain(m, bezier(pts[2] + d * .10, d * 1.25 + V((0, 0, .75)), d * 1.25 + V((0, 0, .45)), d * 1.20 + V((0, 0, .14)), 8), .045, "root", "#3a362f")
    proxy = _M(m)
    for i in range(5):
        a = .5 + i * 1.31
        bones.skull(proxy, (math.cos(a) * 1.04, math.sin(a) * 1.04, .22), rng.uniform(.75, .95), "root", "#7e7258", jaw=False, tris=350)
    for i in range(14):
        a = rng.uniform(0, math.tau)
        base = V((math.cos(a) * rng.uniform(.8, .98), math.sin(a) * rng.uniform(.8, .98), .28))
        h = rng.uniform(.05, .14)
        m.add(tube([base, base + V((0, 0, h))], [.022, .018], 6, "linen", "#8a7a58", "root"))
        if i % 2 == 0:
            m.add(horn([base + V((0, 0, h)), base + V((0, 0, h + .045))], .010, "#ffffff", "root", "glow_c86a18", 4))
    return {"model": m, "height": 2.0, "seed": 42, "grime": .7}


def totem_crystal():
    """A dark, fractured soul-crystal, centred on the origin so the game can float and spin it."""
    m = Model("prop_totem_crystal", 43)
    rng = random.Random(43)

    def shard(c, height, radius, lean=(0, 0)):
        c = V(c)
        top = V((lean[0], lean[1], height * .5))
        rings = [(c - top, .004, .004), (c - top * .55, radius * .72, radius * .66), (c - top * .05, radius * .9, radius),
                 (c + top * .45, radius * .85, radius * .72), (c + top, .004, .004)]
        p = loft(rings, 6, "eye", "#1e4a64", "root", jitter=radius * .14, rng=rng)
        p.flat = True
        m.add(p)
        for i in range(0, 6, 2):
            a = math.tau * (i + .5) / 6
            d = V((math.sin(a), -math.cos(a), 0))
            m.add(tube([c - top * .5 + d * radius * .70, c + d * radius * .93 + V((0, 0, rng.uniform(-.1, .1))), c + top * .55 + d * radius * .68],
                       [.003, .007, .002], 3, "glow_3a90c0", "#ffffff", "root"))

    shard((0, 0, 0), 1.70, .25)
    shard((.22, .06, -.22), .80, .12, (.14, .04))
    shard((-.20, -.10, -.30), .66, .10, (-.13, -.07))
    shard((-.06, .22, -.10), .72, .09, (-.04, .15))
    m.add(ring_band((0, 0, -.10), .36, .026, .060, "#5e4a2c", "root", "gold", 28))
    for i in range(6):
        a = math.tau * i / 6
        d = V((math.cos(a), math.sin(a), 0))
        m.add(horn([d * .37 + V((0, 0, -.10)), d * .50 + V((0, 0, -.16))], .028, "#5e4a2c", "root", "gold", 5))
    return {"model": m, "height": 1.0, "seed": 43, "grime": 0.0, "size": 512}


def totem_shard():
    m = Model("prop_totem_shard", 44)
    boulder(m, (0, 0, 0), (.085, .045, .15), "root", "#46423c", 44, 160, .35)
    for dy in (-.050, .050):
        m.add(tube([V((0, dy, -.07)), V((.012, dy * 1.04, 0)), V((-.006, dy, .075))], [.003, .006, .002], 3, "glow_2c80ac", "#ffffff", "root"))
        m.add(tube([V((-.028, dy, .01)), V((.03, dy, .03))], [.003, .003], 3, "glow_2c80ac", "#ffffff", "root"))
    return {"model": m, "height": .3, "seed": 44, "grime": 0.0, "size": 256}


MODELS = {"prop_dummy": dummy, "prop_totem_base": totem_base, "prop_totem_crystal": totem_crystal, "prop_totem_shard": totem_shard}
