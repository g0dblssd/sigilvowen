"""Small signed-distance toolkit for organic shapes: skulls, pelvises, beasts, rocks."""
import numpy as np
from skimage import measure

from . import mesh as M


def capsule(a, b, ra, rb=None):
    a, b = np.array(a, float), np.array(b, float)
    rb = ra if rb is None else rb
    ab = b - a

    def f(p):
        t = np.clip((p - a) @ ab / max(ab @ ab, 1e-9), 0, 1)
        return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)

    return f


def ellipsoid(c, r):
    c, r = np.array(c, float), np.array(r, float)

    def f(p):
        q = (p - c) / r
        k = np.linalg.norm(q, axis=1)
        return (k - 1) * r.min()

    return f


def union(*fs, k=0.0):
    def f(p):
        d = fs[0](p)
        for g in fs[1:]:
            e = g(p)
            if k > 0:
                h = np.clip(.5 + .5 * (e - d) / k, 0, 1)
                d = e * (1 - h) + d * h - k * h * (1 - h)
            else:
                d = np.minimum(d, e)
        return d

    return f


def cut(base, *holes, k=0.0):
    def f(p):
        d = base(p)
        for g in holes:
            d = np.maximum(d, -g(p))
        return d

    return f


def build(f, lo, hi, cell, tris=800, smooth=1):
    """Surface of f < 0 inside the box, decimated to `tris`."""
    lo, hi = np.array(lo, float) - cell * 2, np.array(hi, float) + cell * 2
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    axes = [lo[i] + np.arange(n[i]) * cell for i in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
    vol = f(grid).reshape(n)
    V, F, _, _ = measure.marching_cubes(vol, 0.0, spacing=(cell, cell, cell))
    V = V + lo
    V = M.smooth(V, F, smooth, .5)
    return M.decimate(V, F, tris)
