"""Shared tiling detail maps (albedo multiplier + normal) for character materials."""
import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "models", "sigilwoven", "textures")
N = 256
rng = np.random.default_rng(5)


def noise(scale, seed):
    """Tileable value noise in 0..1."""
    r = np.random.default_rng(seed).random((scale, scale))
    x = np.arange(N) * scale / N
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    a, b = i % scale, (i + 1) % scale
    top = r[np.ix_(a, a)] * (1 - f)[None, :] + r[np.ix_(a, b)] * f[None, :]
    bot = r[np.ix_(b, a)] * (1 - f)[None, :] + r[np.ix_(b, b)] * f[None, :]
    return top * (1 - f)[:, None] + bot * f[:, None]


def lines(count, length, width, seed):
    r = np.random.default_rng(seed)
    img = np.zeros((N, N))
    for _ in range(count):
        x, y = r.random(2) * N
        a = r.random() * np.pi
        t = np.arange(0, length * (.4 + r.random()), .7)
        px = (x + np.cos(a) * t).astype(int) % N
        py = (y + np.sin(a) * t).astype(int) % N
        for w in range(width):
            img[(py + w) % N, px] = .4 + .6 * r.random()
    return img


def cells(count, seed):
    """Distance to the nearest of `count` tiling points (leather grain)."""
    r = np.random.default_rng(seed)
    pts = r.random((count, 2)) * N
    yy, xx = np.mgrid[0:N, 0:N]
    d1 = np.full((N, N), 1e9)
    for px, py in pts:
        dx = np.minimum(np.abs(xx - px), N - np.abs(xx - px))
        dy = np.minimum(np.abs(yy - py), N - np.abs(yy - py))
        d1 = np.minimum(d1, dx * dx + dy * dy)
    d = np.sqrt(d1)
    return d / d.max()


def save(name, height, albedo, strength):
    albedo = np.clip(albedo, 0, 1)
    Image.fromarray((albedo * 255).astype(np.uint8), "L").convert("RGB").save(os.path.join(OUT, name + "_detail.png"), optimize=True)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack((-dx, dy, np.ones_like(dx)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8), "RGB").save(os.path.join(OUT, name + "_normal.png"), optimize=True)
    print(name, "mean", round(float(albedo.mean()), 3))


def main():
    os.makedirs(OUT, exist_ok=True)
    # metal: hammer dents, scratches, pitting
    dents = noise(12, 1) * .7 + noise(32, 2) * .3
    scratch = lines(90, 34, 1, 3)
    pit = (noise(96, 4) > .80).astype(float)
    save("metal", dents * 5 - scratch * .8 - pit * .7, .80 + .16 * (noise(6, 5) - .5) + .10 * (noise(40, 6) - .5) + .28 * scratch - .16 * pit, .55)
    # cloth: weave and soft creases
    yy, xx = np.mgrid[0:N, 0:N]
    weave = (np.sin(xx * np.pi / 3) * np.sin(yy * np.pi / 3))
    crease = noise(5, 7) * .6 + noise(11, 8) * .4
    save("cloth", weave * .35 + crease * 9 + noise(64, 9) * .5, .84 + .10 * weave + .20 * (crease - .5) + .14 * (noise(48, 10) - .5), .45)
    # leather / hide: pebbled grain and scuffs
    grain = cells(520, 11)
    scuff = lines(40, 22, 2, 12)
    save("leather", grain * 2.2 + noise(9, 13) * 4, .84 + .14 * (grain - .45) + .18 * (noise(7, 14) - .5) + .12 * scuff, .6)
    # bone, wood and stone: streaks and cracks
    streak = np.repeat(noise(64, 15)[:, ::8], 8, axis=1)
    crack = lines(22, 30, 1, 16)
    save("bone", noise(18, 17) * 3 + streak * 1.2 - crack * 1.4, .86 + .16 * (streak - .5) + .14 * (noise(10, 18) - .5) - .28 * crack, .55)
    stone = noise(8, 19) * .6 + noise(24, 20) * .3 + noise(80, 21) * .1
    save("stone", stone * 9 - lines(26, 40, 1, 22) * 1.3, .72 + .50 * stone - .2 * lines(26, 40, 1, 22), .6)


if __name__ == "__main__":
    main()
