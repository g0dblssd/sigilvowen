#!/usr/bin/env python3
"""Downloads CC0 ambientCG surfaces and packs them for the world shaders.

Usage: python3 tools/world/fetch_textures.py   (needs numpy + Pillow)
Per surface writes <name>.jpg (albedo), <name>-normal.jpg (OpenGL) and
<name>-hrm.jpg (R height, G roughness, B ambient occlusion) into assets/textures/world,
plus the noise / crack masks the shaders use for blending.
"""
import io
import os
import sys
import urllib.request
import zipfile

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures", "world")
SOURCES = {
    "grass": "Ground037", "litter": "Ground023", "dirt": "Ground081", "mud": "Ground048",
    "rock": "Rock030", "cliff": "Rock051", "flagstone": "Bricks089", "cobble": "PavingStones142",
    "wall": "Bricks076C", "wood": "Planks023A", "bark": "Bark012", "iron": "Metal046B",
    "rust": "Rust004", "cloth": "Fabric036",
}
IMPORT = '[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\ncompress/mode=0\nmipmaps/generate=true\n'


def write(image, name, quality=88):
    path = os.path.join(OUT, name)
    image.save(path, quality=quality)
    with open(path + ".import", "w") as handle:
        handle.write(IMPORT)


def surface(name, asset, size=1024):
    request = urllib.request.Request(f"https://ambientcg.com/get?file={asset}_1K-JPG.zip", headers={"User-Agent": "texture-fetch"})
    archive = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(request, timeout=120).read()))

    def load(suffix, mode):
        for entry in archive.namelist():
            if entry.endswith(f"_{suffix}.jpg"):
                return Image.open(io.BytesIO(archive.read(entry))).convert(mode).resize((size, size), Image.LANCZOS)
        return None

    write(load("Color", "RGB"), f"{name}.jpg")
    write(load("NormalGL", "RGB"), f"{name}-normal.jpg", 90)
    height = load("Displacement", "L")
    h = np.asarray(height if height else load("Color", "L"), np.float32)
    low, high = np.percentile(h, (1, 99))
    h = Image.fromarray((np.clip((h - low) / max(1.0, high - low), 0, 1) * 255).astype(np.uint8))
    rough = load("Roughness", "L") or Image.new("L", (size, size), 220)
    occlusion = load("AmbientOcclusion", "L") or Image.new("L", (size, size), 255)
    write(Image.merge("RGB", (h, rough, occlusion)), f"{name}-hrm.jpg", 85)


def noise(seed, beta, size=512):
    """Periodic fractal noise in [0,1]."""
    spec = np.fft.fft2(np.random.default_rng(seed).standard_normal((size, size)))
    fx = np.fft.fftfreq(size) * size
    r = np.sqrt(fx[None, :] ** 2 + fx[:, None] ** 2)
    out = np.real(np.fft.ifft2(spec * np.where(r >= 1, 1.0 / np.maximum(r, 1) ** beta, 0)))
    low, high = np.percentile(out, (1, 99))
    return np.clip((out - low) / (high - low), 0, 1)


def masks():
    rgb = np.stack([noise(70, 1.7), noise(71, 1.7), noise(72, 1.1)], -1)
    path = os.path.join(OUT, "noise.png")
    Image.fromarray((rgb * 255).astype(np.uint8)).save(path)
    with open(path + ".import", "w") as handle:
        handle.write(IMPORT)
    # thin branching cracks: ridges of two warped noise fields
    ridge = 1.0 - np.abs(noise(73, 1.6) - 0.5) * 2.0
    cracks = np.clip((ridge - 0.93) / 0.07, 0, 1) * np.clip((noise(74, 1.5) - 0.35) * 3, 0, 1)
    path = os.path.join(OUT, "ash-cracks.png")
    Image.fromarray((cracks * 255).astype(np.uint8)).save(path)
    with open(path + ".import", "w") as handle:
        handle.write(IMPORT)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for key, asset in SOURCES.items():
        if len(sys.argv) < 2 or key in sys.argv[1:]:
            surface(key, asset)
            print("done", key, asset, flush=True)
    masks()
