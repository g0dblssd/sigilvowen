"""Triangle-mesh operations on numpy arrays (V, F, A = per-vertex attributes)."""
import bpy
import numpy as np
from scipy import sparse


def clip(V, F, f, A):
    """Keep the part of the mesh where the scalar field f >= 0, cutting triangles cleanly."""
    keep = f >= 0
    k = keep[F].sum(1)
    faces = [tuple(x) for x in F[k == 3]]
    extra_v, extra_a, cache = [], [], {}
    n = len(V)

    def cut(i, j):
        key = (min(i, j), max(i, j))
        if key not in cache:
            t = f[i] / (f[i] - f[j])
            extra_v.append(V[i] + (V[j] - V[i]) * t)
            extra_a.append(A[i] + (A[j] - A[i]) * t)
            cache[key] = n + len(extra_v) - 1
        return cache[key]

    for tri in F[(k > 0) & (k < 3)]:
        poly = []
        for e in range(3):
            i, j = int(tri[e]), int(tri[(e + 1) % 3])
            if keep[i]:
                poly.append(i)
            if keep[i] != keep[j]:
                poly.append(cut(i, j))
        for q in range(1, len(poly) - 1):
            faces.append((poly[0], poly[q], poly[q + 1]))
    if extra_v:
        V = np.vstack([V, extra_v])
        A = np.vstack([A, extra_a])
    return compact(V, np.array(faces, int).reshape(-1, 3), A)


def compact(V, F, A):
    used = np.unique(F)
    remap = -np.ones(len(V), int)
    remap[used] = np.arange(len(used))
    return V[used], remap[F], A[used]


def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    out = np.zeros_like(V)
    for c in range(3):
        np.add.at(out, F[:, c], n)
    return out / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-12)


def boundary_edges(F):
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = np.sort(e, axis=1)
    _, inv, count = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    return e[count[inv] == 1]


def smooth(V, F, iters, amount=.6):
    """Laplacian smoothing; open edges are only smoothed along themselves."""
    if iters <= 0 or len(F) == 0:
        return V
    n = len(V)
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    be = boundary_edges(F)
    onb = np.zeros(n, bool)
    onb[be.ravel()] = True
    rows = np.concatenate([e[:, 0], e[:, 1]])
    cols = np.concatenate([e[:, 1], e[:, 0]])
    m = sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), (n, n))
    m.data[:] = 1
    mb = sparse.csr_matrix((np.ones(len(be) * 2), (np.concatenate([be[:, 0], be[:, 1]]), np.concatenate([be[:, 1], be[:, 0]]))), (n, n))
    keep = sparse.diags((~onb).astype(float))
    m = keep @ m + mb
    deg = np.asarray(m.sum(1)).ravel()
    deg[deg == 0] = 1
    W = sparse.diags(1 / deg) @ m
    for _ in range(iters):
        V = V + (W @ V - V) * amount
    return V


def rim(V, F, A, depth):
    """Turn open edges inwards so shells show thickness."""
    be = boundary_edges(F)
    if len(be) == 0 or depth <= 0:
        return V, F, A
    N = normals(V, F)
    ids = np.unique(be)
    remap = {int(i): len(V) + n for n, i in enumerate(ids)}
    V2 = np.vstack([V, V[ids] - N[ids] * depth])
    A2 = np.vstack([A, A[ids]])
    extra = []
    for a, b in be:
        a, b = int(a), int(b)
        extra += [(b, a, remap[a]), (b, remap[a], remap[b])]
    return V2, np.vstack([F, extra]), A2


def decimate(V, F, target):
    """Collapse-decimate to about `target` triangles."""
    if len(F) <= target or len(F) < 8:
        return V, F
    mesh = bpy.data.meshes.new("dec")
    mesh.from_pydata(V.tolist(), [], F.tolist())
    mesh.update()
    obj = bpy.data.objects.new("dec", mesh)
    bpy.context.collection.objects.link(obj)
    mod = obj.modifiers.new("d", "DECIMATE")
    mod.ratio = max(.02, target / len(F))
    mod.use_collapse_triangulate = True
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    V2 = np.array([v.co for v in me.vertices], float)
    F2 = np.array([list(p.vertices) for p in me.polygons], int)
    ev.to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return V2, F2
