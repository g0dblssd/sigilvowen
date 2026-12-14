#!/usr/bin/env python3
"""Generates the tileable ground/rock textures used by the world shaders.

Usage: python3 tools/world/gen_textures.py   (needs numpy + Pillow)
Writes <name>.jpg (albedo, height in no channel) and <name>-normal.jpg into assets/textures/world.
"""
import os
import numpy as np
from PIL import Image

SIZE = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures", "world")


def noise(seed, beta, low=1.0, high=None):
    """Periodic fractal noise in [0,1]: white noise shaped by a 1/f^beta spectrum."""
    rng = np.random.default_rng(seed)
    spec = np.fft.fft2(rng.standard_normal((SIZE, SIZE)))
    fx = np.fft.fftfreq(SIZE) * SIZE
    r = np.sqrt(fx[None, :] ** 2 + fx[:, None] ** 2)
    amp = np.where(r >= low, 1.0 / np.maximum(r, 1.0) ** beta, 0.0)
    if high:
        amp *= np.exp(-(r / high) ** 2)
    out = np.real(np.fft.ifft2(spec * amp))
    out -= out.min()
    return out / out.max()


def voronoi(seed, cells, jitter=0.85):
    """Periodic voronoi: returns (distance to nearest, distance to second, cell id)."""
    rng = np.random.default_rng(seed)
    step = SIZE / cells
    pts = (np.stack(np.meshgrid(np.arange(cells), np.arange(cells)), -1) + 0.5
           + (rng.random((cells, cells, 2)) - 0.5) * jitter) * step
    ys, xs = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64)
    # domain warp so stones do not look like a lattice
    xs = xs + (noise(seed + 1, 1.8) - 0.5) * step * 0.55
    ys = ys + (noise(seed + 2, 1.8) - 0.5) * step * 0.55
    d1 = np.full((SIZE, SIZE), 1e18)
    d2 = np.full((SIZE, SIZE), 1e18)
    ident = np.zeros((SIZE, SIZE), np.int64)
    cx = np.floor(xs / step).astype(int)
    cy = np.floor(ys / step).astype(int)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            ix, iy = cx + ox, cy + oy
            p = pts[iy % cells, ix % cells]
            px = p[..., 0] + (ix // cells) * SIZE
            py = p[..., 1] + (iy // cells) * SIZE
            d = np.hypot(xs - px, ys - py)
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            ident = np.where(closer, (iy % cells) * cells + ix % cells, ident)
            d1 = np.where(closer, d, d1)
    return d1 / step, d2 / step, ident


def ramp(t, stops):
    t = np.clip(t, 0, 1)
    pos = [s[0] for s in stops]
    return np.stack([np.interp(t, pos, [s[1][c] for s in stops]) for c in range(3)], -1)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def strokes(seed, count, length, width, height_map, color, palette, curl=0.35):
    """Scatter short tapered strokes (grass blades, twigs, straw) with wrap-around."""
    rng = np.random.default_rng(seed)
    for _ in range(count):
        x, y = rng.random(2) * SIZE
        ang = rng.random() * np.pi * 2
        bend = (rng.random() - 0.5) * curl
        n = int(length * (0.5 + rng.random()))
        col = np.array(palette[rng.integers(len(palette))])
        for i in range(n):
            t = i / max(1, n - 1)
            w = max(1, int(round(width * (1 - t * 0.8))))
            ix, iy = int(x), int(y)
            for dx in range(w):
                for dy in range(w):
                    px, py = (ix + dx) % SIZE, (iy + dy) % SIZE
                    color[py, px] = col * (0.75 + 0.45 * t)
                    height_map[py, px] = max(height_map[py, px], 0.55 + 0.4 * t)
            x += np.cos(ang)
            y += np.sin(ang)
            ang += bend / max(1, n) * 6


def save(name, color, height, strength):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((np.clip(color, 0, 1) * 255).astype(np.uint8)).save(
        os.path.join(OUT, name + ".jpg"), quality=88)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(dx)], -1)  # OpenGL (+Y up) convention
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(
        os.path.join(OUT, name + "-normal.jpg"), quality=90)


def dirt():
    base = noise(10, 1.7)
    fine = noise(11, 0.7)
    d1, _, ident = voronoi(12, 36, 1.0)
    rng = np.random.default_rng(13)
    peb = rng.random(36 * 36)
    size = 0.12 + peb[ident[::-1, :]] * 0.34
    stone = smooth(size, size * 0.6, d1 + (noise(14, 1.0) - 0.5) * 0.35) * (peb[ident] > 0.82)
    h = base * 0.55 + fine * 0.2 + stone * 0.45
    col = ramp(base * 0.7 + fine * 0.3, [(0, (0.12, 0.09, 0.065)), (0.5, (0.25, 0.19, 0.135)), (1, (0.37, 0.29, 0.21))])
    scol = ramp((peb[ident] - 0.82) * 5.5, [(0, (0.24, 0.22, 0.2)), (1, (0.46, 0.43, 0.38))])
    col = col * (1 - stone[..., None]) + scol * stone[..., None] * (0.8 + 0.4 * fine[..., None])
    save("dirt", col, h, 9.0)


def grass():
    base = noise(20, 1.6)
    fine = noise(21, 0.8)
    col = ramp(base * 0.6 + fine * 0.4, [(0, (0.075, 0.075, 0.045)), (0.6, (0.17, 0.165, 0.09)), (1, (0.27, 0.23, 0.13))])
    h = base * 0.3 + fine * 0.15
    strokes(22, 7000, 22, 2.4, h, col,
            [(0.19, 0.22, 0.10), (0.28, 0.27, 0.13), (0.36, 0.31, 0.16), (0.14, 0.17, 0.08), (0.41, 0.34, 0.2)])
    save("grass", col, h, 5.0)


def mud():
    base = noise(30, 2.0)
    fine = noise(31, 1.0)
    d1, d2, _ = voronoi(32, 7)
    crack = smooth(0.09, 0.0, d2 - d1)
    h = base * 0.8 + fine * 0.12 - crack * 0.18
    col = ramp(base * 0.75 + fine * 0.25, [(0, (0.035, 0.045, 0.035)), (0.5, (0.10, 0.11, 0.072)), (1, (0.20, 0.18, 0.12))])
    col *= (1 - crack[..., None] * 0.35)
    moss = smooth(0.55, 0.75, noise(33, 1.6)) * fine
    col = col * (1 - moss[..., None]) + np.array((0.12, 0.17, 0.07)) * moss[..., None]
    save("mud", col, h, 7.0)


def ash():
    os.makedirs(OUT, exist_ok=True)
    base = noise(40, 1.8)
    fine = noise(41, 0.6)
    d1, d2, _ = voronoi(42, 9)
    crack = smooth(0.07, 0.0, d2 - d1) * smooth(0.2, 0.55, noise(43, 1.7))
    h = base * 0.5 + fine * 0.22 - crack * 0.5
    col = ramp(base * 0.55 + fine * 0.45, [(0, (0.045, 0.04, 0.04)), (0.55, (0.14, 0.125, 0.12)), (1, (0.33, 0.30, 0.285))])
    col *= (1 - crack[..., None] * 0.75)
    Image.fromarray((crack * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "ash-cracks.png"))
    save("ash", col, h, 8.0)


def rock():
    base = noise(50, 2.1)
    mid = noise(51, 1.4)
    fine = noise(52, 0.7)
    d1, d2, ident = voronoi(53, 5, 1.0)
    crack = smooth(0.06, 0.0, d2 - d1) * smooth(0.3, 0.6, noise(54, 1.5))
    facets = np.random.default_rng(55).random(25)[ident]
    h = base * 0.7 + mid * 0.35 + fine * 0.08 - crack * 0.3 + facets * 0.12
    col = ramp(mid * 0.45 + fine * 0.25 + base * 0.3, [(0, (0.17, 0.17, 0.17)), (0.5, (0.33, 0.32, 0.31)), (1, (0.52, 0.49, 0.45))])
    col *= 0.88 + facets[..., None] * 0.22
    col *= (1 - crack[..., None] * 0.55)
    lichen = smooth(0.66, 0.78, noise(56, 1.5)) * smooth(0.35, 0.6, fine)
    col = col * (1 - lichen[..., None] * 0.6) + np.array((0.34, 0.37, 0.22)) * lichen[..., None] * 0.6
    save("rock", col, h, 10.0)


def flagstone():
    """Large worn paving slabs in a warped running bond."""
    ys, xs = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64)
    wx = xs + (noise(61, 1.9) - 0.5) * 34
    wy = ys + (noise(62, 1.9) - 0.5) * 34
    rows = 6
    rh = SIZE / rows
    row = np.floor(wy / rh).astype(int) % rows
    rng = np.random.default_rng(63)
    offset = rng.random(rows) * SIZE
    counts = np.array([4, 5, 4, 3, 5, 4])
    w = SIZE / counts[row]
    u = (wx + offset[row]) % SIZE
    idx = np.floor(u / w).astype(int)
    lx = u - idx * w
    ly = wy % rh
    edge = np.minimum(np.minimum(lx, w - lx), np.minimum(ly, rh - ly))
    edge += (noise(64, 1.1) - 0.5) * 16
    slab = smooth(3.0, 15.0, edge)
    tone = rng.random((rows, 8))[row, idx % 8]
    base = noise(65, 1.6)
    fine = noise(66, 0.7)
    d1, d2, _ = voronoi(67, 4, 1.0)
    crack = smooth(0.025, 0.0, d2 - d1) * smooth(0.45, 0.65, noise(68, 1.5))
    col = ramp(base * 0.6 + fine * 0.4, [(0, (0.2, 0.19, 0.185)), (0.5, (0.34, 0.325, 0.305)), (1, (0.49, 0.46, 0.42))])
    col *= (0.8 + tone[..., None] * 0.35)
    col *= (1 - crack[..., None] * 0.6)
    gap = ramp(noise(69, 1.2), [(0, (0.035, 0.035, 0.025)), (0.7, (0.09, 0.085, 0.055)), (1, (0.13, 0.15, 0.07))])
    col = gap * (1 - slab[..., None]) + col * slab[..., None]
    h = slab * (0.6 + base * 0.3 + tone * 0.1) + fine * 0.08 - crack * 0.25
    save("flagstone", col, h, 7.0)


def water_noise():
    """R/G: two independent noises for shader distortion, mist and dissolves."""
    img = np.stack([noise(70, 1.7), noise(71, 1.7), noise(72, 1.1)], -1)
    for c in range(3):
        lo, hi = np.percentile(img[..., c], (1, 99))
        img[..., c] = np.clip((img[..., c] - lo) / (hi - lo), 0, 1)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((img * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(
        os.path.join(OUT, "noise.png"))


if __name__ == "__main__":
    for fn in (dirt, grass, mud, ash, rock, flagstone, water_noise):
        fn()
        print("done", fn.__name__)
