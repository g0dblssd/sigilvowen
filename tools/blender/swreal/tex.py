"""CC0 PBR maps from ambientCG (downloaded on demand into a cache outside the repository)
and tileable noise used by the texture baker."""
import io
import os
import urllib.request
import zipfile

import numpy as np
from PIL import Image

CACHE = os.environ.get("SW_CC0_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "sigilwoven-cc0"))
if os.path.isdir("/home/claude/cc0tex"):
    CACHE = os.environ.get("SW_CC0_CACHE", "/home/claude/cc0tex")

# material -> (ambientCG asset, tiles per metre, roughness, roughness variation, metallic,
#              normal strength, albedo detail contrast)
MATERIALS = {
    "plate": ("Metal038", 1.6, .54, .45, .88, .6, .65),
    "iron": ("Metal046B", 1.8, .52, .40, .80, .8, .60),
    "gold": ("Metal038", 2.5, .36, .35, .95, .4, .45),
    "chain": ("Chainmail001", 3.2, .46, .40, .85, 1.2, 1.0),
    "leather": ("Leather037", 2.6, .62, .35, .0, .9, .9),
    "suede": ("Leather026", 2.2, .80, .25, .0, 1.0, .7),
    "cloth": ("Fabric030", 3.0, .93, .05, .0, .9, 1.0),
    "linen": ("Fabric062", 3.6, .90, .05, .0, .7, .8),
    "wood": ("Wood049", 1.8, .70, .25, .0, .8, .9),
    "bone": ("Rock030", 2.2, .60, .20, .0, .35, .30),
    "stone": ("Rock030", 1.1, .82, .20, .0, 1.3, .90),
    "rock": ("Rock051", .9, .85, .15, .0, 1.3, .80),
    "rust": ("Rust004", 1.5, .75, .20, .45, .8, 1.0),
    "skin": (None, 1.0, .56, .0, .0, 1.0, 1.0),
    "hair": (None, 1.0, .84, .0, .0, 1.0, 1.0),
    "eye": (None, 1.0, .18, .0, .0, .0, 1.0),
    "fur": (None, 1.0, .85, .0, .0, 1.0, 1.0),
}

_maps = {}


def asset(name):
    """{"color", "normal", "rough"} float arrays of an ambientCG 1K-JPG material."""
    if name in _maps:
        return _maps[name]
    folder = os.path.join(CACHE, name)
    color = os.path.join(folder, f"{name}_1K-JPG_Color.jpg")
    if not os.path.exists(color):
        os.makedirs(folder, exist_ok=True)
        req = urllib.request.Request(f"https://ambientcg.com/get?file={name}_1K-JPG.zip", headers={"User-Agent": "asset-build"})
        with urllib.request.urlopen(req, timeout=90) as r:
            zipfile.ZipFile(io.BytesIO(r.read())).extractall(folder)

    def load(suffix, mode):
        path = os.path.join(folder, f"{name}_1K-JPG_{suffix}.jpg")
        return np.asarray(Image.open(path).convert(mode).resize((512, 512), Image.LANCZOS), np.float32) / 255

    col = load("Color", "RGB")
    lum = col @ np.array([.3, .59, .11], np.float32)
    rough = load("Roughness", "L")
    _maps[name] = {"lum": lum / max(float(lum.mean()), 1e-3), "color": col, "normal": load("NormalGL", "RGB") * 2 - 1,
                   "rough": rough - rough.mean()}
    return _maps[name]


def sample(img, u, v):
    """Bilinear wrap-around lookup."""
    h, w = img.shape[:2]
    x = (u % 1.0) * w
    y = (v % 1.0) * h
    x0, y0 = x.astype(np.int64) % w, y.astype(np.int64) % h
    fx, fy = (x - np.floor(x)).astype(np.float32), (y - np.floor(y)).astype(np.float32)
    x1, y1 = (x0 + 1) % w, (y0 + 1) % h
    if img.ndim == 3:
        fx, fy = fx[:, None], fy[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x1] * fx * (1 - fy) +
            img[y1, x0] * (1 - fx) * fy + img[y1, x1] * fx * fy)


_lattice = np.random.default_rng(11).random(1 << 16).astype(np.float32)


def noise(p, freq, seed=0):
    """Value noise in 0..1 at points p (N,3)."""
    q = p * freq + seed * 17.31 + 100.0
    i = np.floor(q).astype(np.int64)
    f = (q - i).astype(np.float32)
    f = f * f * (3 - 2 * f)

    def at(dx, dy, dz):
        h = (i[:, 0] + dx) * 73856093 ^ (i[:, 1] + dy) * 19349663 ^ (i[:, 2] + dz) * 83492791
        return _lattice[h & 0xFFFF]

    x, y, z = f[:, 0], f[:, 1], f[:, 2]
    a = at(0, 0, 0) * (1 - x) + at(1, 0, 0) * x
    b = at(0, 1, 0) * (1 - x) + at(1, 1, 0) * x
    c = at(0, 0, 1) * (1 - x) + at(1, 0, 1) * x
    d = at(0, 1, 1) * (1 - x) + at(1, 1, 1) * x
    return (a * (1 - y) + b * y) * (1 - z) + (c * (1 - y) + d * y) * z


def fbm(p, freq, seed=0):
    return noise(p, freq, seed) * .6 + noise(p, freq * 2.7, seed + 1) * .28 + noise(p, freq * 7.1, seed + 2) * .12
