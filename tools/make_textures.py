#!/usr/bin/env python3
"""Paint the planet textures used by the desktop app.

    python tools/make_textures.py            # writes assets/textures/*.jpg|png and assets/icon.ico

Every surface is procedural: each pixel of an equirectangular map (longitude across,
latitude down) samples 3D value noise at its point on a unit sphere, so there is no seam
at the date line and no pinching at the poles. This is a numpy port of web/js/textures.js
(same seeds, same noise, same colour ramps), so both versions look alike.

The generated files are committed to the repository, so you only need this script (and
numpy) if you want to change how a planet looks. Requires: numpy, Pillow.
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures"
TAU = math.tau


# ------------------------------------------------------------------- noise --
def mulberry32(seed: int):
    """Same small seeded PRNG as the JavaScript version (bit-for-bit)."""
    state = seed & 0xFFFFFFFF

    def imul(a, b):
        return (a * b) & 0xFFFFFFFF

    def rand():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = imul(state ^ (state >> 15), 1 | state)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    return rand


class ValueNoise3D:
    """3D value noise with smooth interpolation, plus fractal Brownian motion (fbm)."""

    def __init__(self, seed: int = 1):
        rand = mulberry32(seed)
        p = list(range(256))
        for i in range(255, 0, -1):
            j = int(rand() * (i + 1))
            p[i], p[j] = p[j], p[i]
        self.perm = np.array(p + p, dtype=np.int32)
        self.values = np.array([rand() for _ in range(256)], dtype=np.float64)

    def noise(self, x, y, z):
        """Smooth noise in [0, 1] for arrays (or scalars) x, y, z."""
        x, y, z = np.asarray(x, float), np.asarray(y, float), np.asarray(z, float)
        xi, yi, zi = np.floor(x), np.floor(y), np.floor(z)
        xf, yf, zf = x - xi, y - yi, z - zi
        xi, yi, zi = xi.astype(np.int64), yi.astype(np.int64), zi.astype(np.int64)
        u = xf * xf * (3 - 2 * xf)
        v = yf * yf * (3 - 2 * yf)
        w = zf * zf * (3 - 2 * zf)
        P, V = self.perm, self.values
        X0, X1 = xi & 255, (xi + 1) & 255
        Y0, Y1 = yi & 255, (yi + 1) & 255
        Z0, Z1 = zi & 255, (zi + 1) & 255
        PX0, PX1 = P[X0], P[X1]

        def lat(PX, Y, Z):
            return V[P[P[PX + Y] + Z]]

        a, b = lat(PX0, Y0, Z0), lat(PX1, Y0, Z0)
        c, d = lat(PX0, Y1, Z0), lat(PX1, Y1, Z0)
        e, f = lat(PX0, Y0, Z1), lat(PX1, Y0, Z1)
        g, h = lat(PX0, Y1, Z1), lat(PX1, Y1, Z1)
        x1, x2 = a + (b - a) * u, c + (d - c) * u
        x3, x4 = e + (f - e) * u, g + (h - g) * u
        y1, y2 = x1 + (x2 - x1) * v, x3 + (x4 - x3) * v
        return y1 + (y2 - y1) * w

    def fbm(self, x, y, z, octaves: int = 5):
        total, amp, freq, norm = 0.0, 0.5, 1.0, 0.0
        for _ in range(octaves):
            total = total + amp * self.noise(x * freq, y * freq, z * freq)
            norm += amp
            amp *= 0.5
            freq *= 2.03
        return total / norm


# ------------------------------------------------------------------ colour --
def clamp01(t):
    return np.clip(t, 0.0, 1.0)


def smooth(e0, e1, t):
    k = clamp01((t - e0) / (e1 - e0))
    return k * k * (3 - 2 * k)


def wrap_angle(a):
    """Wrap an angle difference into [-pi, pi)."""
    return np.mod(a + math.pi, TAU) - math.pi


def ramp(stops, t):
    """Colour ramp: stops = [(position, (r, g, b)), ...]. Returns an (..., 3) array."""
    pos = [s[0] for s in stops]
    return np.stack([np.interp(t, pos, [s[1][c] for s in stops]) for c in range(3)], axis=-1)


def mix_into(out, rgb, k):
    out += (np.asarray(rgb, float) - out) * np.asarray(k)[..., None]


# ----------------------------------------------------------------- painter --
def sphere_grid(width: int, height: int):
    j = (np.arange(height) + 0.5) / height
    i = (np.arange(width) + 0.5) / width
    lat = ((0.5 - j) * math.pi)[:, None] * np.ones((1, width))
    lon = (i * TAU)[None, :] * np.ones((height, 1))
    cos_lat = np.cos(lat)
    return cos_lat * np.cos(lon), np.sin(lat), cos_lat * np.sin(lon), lat, lon


def surface(rgb, alpha=None) -> Image.Image:
    rgb = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
    if alpha is None:
        return Image.fromarray(rgb, "RGB")
    a = np.clip(np.rint(alpha), 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, a]), "RGBA")


def paint_sun(w, h):
    n = ValueNoise3D(7)
    x, y, z, lat, lon = sphere_grid(w, h)
    t = n.fbm(x * 6, y * 6, z * 6, 5) * 0.7 + n.fbm(x * 22, y * 22, z * 22, 2) * 0.3
    return surface(ramp([(0.32, (240, 110, 20)), (0.5, (255, 175, 55)), (0.68, (255, 228, 140))], t))


def paint_mercury(w, h):
    n = ValueNoise3D(11)
    x, y, z, lat, lon = sphere_grid(w, h)
    base = n.fbm(x * 3 + 5, y * 3, z * 3, 5)
    ridges = 1 - np.abs(n.noise(x * 14, y * 14, z * 14) * 2 - 1)
    t = base * 0.85 + ridges * 0.2 - 0.05
    return surface(ramp([(0.3, (72, 68, 64)), (0.55, (140, 134, 126)), (0.8, (204, 198, 190))], t))


def paint_venus(w, h):
    n = ValueNoise3D(23)
    x, y, z, lat, lon = sphere_grid(w, h)
    warp = n.fbm(x * 3, y * 3, z * 3, 3) * 1.5
    t = n.fbm(x * 1.5 + warp, y * 5, z * 1.5, 5)
    return surface(ramp([(0.3, (168, 118, 58)), (0.5, (214, 170, 100)), (0.7, (242, 218, 164))], t))


def paint_earth(w, h):
    n = ValueNoise3D(3)
    sea = 0.52
    x, y, z, lat, lon = sphere_grid(w, h)
    height_ = n.fbm(x * 1.8 + 10, y * 1.8, z * 1.8, 6)
    abs_lat = np.abs(lat)
    ocean = ramp([(0.3, (8, 28, 78)), (sea, (28, 88, 152))], height_)
    land = ramp([(sea, (64, 118, 52)), (0.6, (92, 124, 58)), (0.68, (128, 108, 78)), (0.76, (205, 205, 205))], height_)
    # Deserts are most common around +-25 degrees latitude.
    dry = n.fbm(x * 4 + 3, y * 4, z * 4, 3)
    band = 1 - clamp01(np.abs(abs_lat - 0.42) / 0.25)
    mix_into(land, (208, 178, 122), smooth(0.48, 0.6, dry) * band * 0.85)
    out = np.where((height_ < sea)[..., None], ocean, land)
    ice = smooth(1.17, 1.27, abs_lat + (n.noise(x * 6, y * 6, z * 6) - 0.5) * 0.25)
    mix_into(out, (238, 243, 248), ice)
    return surface(out)


def paint_earth_clouds(w, h):
    n = ValueNoise3D(31)
    x, y, z, lat, lon = sphere_grid(w, h)
    c = n.fbm(x * 2.5, y * 5, z * 2.5, 5)
    return surface(np.full(c.shape + (3,), 255.0), smooth(0.5, 0.72, c) * 235)


def paint_mars(w, h):
    n = ValueNoise3D(41)
    x, y, z, lat, lon = sphere_grid(w, h)
    out = ramp([(0.3, (112, 46, 22)), (0.5, (182, 88, 46)), (0.7, (218, 142, 92))], n.fbm(x * 2.2, y * 2.2, z * 2.2, 6))
    dark = n.fbm(x * 1.2 + 3, y * 1.2, z * 1.2, 4)
    mix_into(out, (82, 42, 30), smooth(0.5, 0.62, dark) * 0.55)
    ice = smooth(1.28, 1.38, np.abs(lat) + (n.noise(x * 5, y * 5, z * 5) - 0.5) * 0.15)
    mix_into(out, (236, 230, 224), ice)
    return surface(out)


def paint_jupiter(w, h):
    n = ValueNoise3D(53)
    x, y, z, lat, lon = sphere_grid(w, h)
    turb = (n.fbm(x * 3, y * 3, z * 3, 4) - 0.5) * 0.35
    # A slow sine inside the fast one makes the belts and zones different widths.
    band = np.sin((lat + turb * 0.4) * 20 + np.sin(lat * 6) * 1.6) * 0.5 + 0.5
    fine = n.fbm(x * 6, y * 30, z * 6, 3)
    out = ramp([(0.15, (160, 112, 80)), (0.4, (204, 166, 126)), (0.65, (230, 212, 184)), (0.9, (244, 236, 222))],
               band * 0.65 + fine * 0.35)
    # The Great Red Spot, about 22 degrees south.
    e = (wrap_angle(lon - 4.2) / 0.28) ** 2 + ((lat + 0.38) / 0.1) ** 2
    mix_into(out, (192, 96, 66), (1 - smooth(0.6, 1.0, e)) * 0.9)
    return surface(out)


def paint_saturn(w, h):
    n = ValueNoise3D(61)
    x, y, z, lat, lon = sphere_grid(w, h)
    turb = (n.fbm(x * 2, y * 2, z * 2, 3) - 0.5) * 0.2
    band = np.sin((lat + turb * 0.3) * 16) * 0.5 + 0.5
    fine = n.fbm(x * 4, y * 24, z * 4, 3)
    return surface(ramp([(0.1, (176, 146, 96)), (0.5, (216, 190, 140)), (0.9, (240, 226, 182))], band * 0.6 + fine * 0.4))


def paint_uranus(w, h):
    n = ValueNoise3D(71)
    x, y, z, lat, lon = sphere_grid(w, h)
    t = n.fbm(x * 2, y * 10, z * 2, 3) * 0.5 + (np.sin(lat * 8) * 0.5 + 0.5) * 0.15 + 0.2
    return surface(ramp([(0.3, (140, 204, 214)), (0.7, (186, 236, 240))], t))


def paint_neptune(w, h):
    n = ValueNoise3D(83)
    x, y, z, lat, lon = sphere_grid(w, h)
    turb = (n.fbm(x * 3, y * 3, z * 3, 4) - 0.5) * 0.3
    band = np.sin((lat + turb) * 12) * 0.5 + 0.5
    out = ramp([(0.2, (34, 58, 158)), (0.6, (60, 100, 210)), (0.95, (122, 162, 240))],
               band * 0.5 + n.fbm(x * 5, y * 20, z * 5, 3) * 0.5)
    # A "Great Dark Spot" like the one Voyager 2 saw in 1989.
    e = (wrap_angle(lon - 1.0) / 0.25) ** 2 + ((lat + 0.35) / 0.1) ** 2
    mix_into(out, (24, 34, 100), (1 - smooth(0.5, 1.0, e)) * 0.8)
    return surface(out)


def paint_moon(w, h):
    n = ValueNoise3D(97)
    x, y, z, lat, lon = sphere_grid(w, h)
    out = ramp([(0.3, (96, 96, 96)), (0.7, (192, 192, 186))], n.fbm(x * 3, y * 3, z * 3, 5))
    maria = smooth(0.52, 0.58, n.fbm(x * 1.3 + 7, y * 1.3, z * 1.3, 4))
    mix_into(out, (70, 70, 72), maria * 0.6)
    return surface(out)


def saturn_rings(inner_r: float = 1.24, outer_r: float = 2.34, width: int = 1024) -> Image.Image:
    """Saturn's rings as a 1-pixel-high strip: x = 0 at the inner edge, x = width-1 at the outer edge.
    The bands roughly follow the real C, B, A and F rings (radii in Saturn radii)."""
    n = ValueNoise3D(5)
    i = np.arange(width, dtype=float)
    r = inner_r + i / (width - 1) * (outer_r - inner_r)
    edges = [(1.53, 0.22), (1.95, 0.92), (2.03, 0.06), (2.205, 0.72), (2.215, 0.1), (2.27, 0.66),
             (2.32, 0.0), (2.335, 0.45)]                        # C, B, Cassini, A, Encke, A, gap, F
    alpha = np.zeros(width)
    lower = -np.inf
    for upper, a in edges:
        alpha[(r >= lower) & (r < upper)] = a
        lower = upper
    alpha *= 0.75 + 0.25 * n.noise(i * 0.35, 0.5, 0.5)
    shade = 0.82 + 0.18 * n.noise(i * 0.08, 3.1, 1.7)
    rgb = np.stack([214 * shade, 192 * shade, 150 * shade], axis=-1)[None, :, :]
    return surface(rgb, (alpha * 255)[None, :])


def sun_glow(size: int = 256) -> Image.Image:
    """Soft radial gradient for the Sun's glow."""
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.hypot(xx + 0.5 - size / 2, yy + 0.5 - size / 2) / (size / 2)
    stops = [(0.0, (255, 236, 190, 1.0)), (0.18, (255, 196, 110, 0.75)), (0.45, (255, 150, 50, 0.18)), (1.0, (255, 120, 0, 0.0))]
    pos = [s[0] for s in stops]
    rgba = [np.interp(d, pos, [s[1][c] for s in stops]) for c in range(4)]
    return surface(np.stack(rgba[:3], axis=-1), rgba[3] * 255)


def app_icon(sun: Image.Image, saturn: Image.Image) -> Image.Image:
    """A small ringed planet in front of a sun-coloured disc, for the window icon."""
    s = 512
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    disc = sun.resize((s, s // 2)).crop((0, 0, s // 2, s // 2)).resize((s, s))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).ellipse((8, 8, s - 8, s - 8), fill=255)
    img.paste(disc, (0, 0), mask)
    planet = saturn.resize((s, s // 2)).crop((s // 4, 0, s // 2 + s // 4, s // 2)).resize((300, 300))
    pmask = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(pmask).ellipse((0, 0, 299, 299), fill=255)
    ring = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(ring)
    d.ellipse((40, 200, s - 40, s - 200), outline=(250, 236, 200, 255), width=26)
    shadow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((96, 96, s - 96, s - 96), fill=(10, 10, 20, 150))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14)))
    back = ring.crop((0, 0, s, s // 2))
    img.alpha_composite(Image.new("RGBA", (s, s), (0, 0, 0, 0)), (0, 0))
    img.alpha_composite(back, (0, 0))
    img.paste(planet, (106, 106), pmask)
    img.alpha_composite(ring.crop((0, s // 2, s, s)), (0, s // 2))
    return img


SURFACES = {
    # name: (painter, width, height, file name)
    "sun": (paint_sun, 1024, 512, "sun.jpg"),
    "mercury": (paint_mercury, 1024, 512, "mercury.jpg"),
    "venus": (paint_venus, 1024, 512, "venus.jpg"),
    "earth": (paint_earth, 2048, 1024, "earth.jpg"),
    "earth_clouds": (paint_earth_clouds, 2048, 1024, "earth_clouds.png"),
    "mars": (paint_mars, 1024, 512, "mars.jpg"),
    "jupiter": (paint_jupiter, 2048, 1024, "jupiter.jpg"),
    "saturn": (paint_saturn, 1024, 512, "saturn.jpg"),
    "uranus": (paint_uranus, 1024, 512, "uranus.jpg"),
    "neptune": (paint_neptune, 1024, 512, "neptune.jpg"),
    "moon": (paint_moon, 1024, 512, "moon.jpg"),
}


def save(img: Image.Image, path: Path) -> None:
    if path.suffix == ".jpg":
        img.convert("RGB").save(path, quality=90, optimize=True, progressive=True)
    else:
        img.save(path, optimize=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    images = {}
    for name, (painter, w, h, filename) in SURFACES.items():
        if only and name not in only:
            continue
        start = time.perf_counter()
        images[name] = painter(w, h)
        save(images[name], OUT / filename)
        print(f"  {filename:18} {w}x{h}  {time.perf_counter() - start:5.2f} s")
    if not only or "rings" in only:
        save(saturn_rings(), OUT / "saturn_rings.png")
        print("  saturn_rings.png")
    if not only or "glow" in only:
        save(sun_glow(), OUT / "sun_glow.png")
        print("  sun_glow.png")
    if "sun" in images and "saturn" in images:
        icon = app_icon(images["sun"], images["saturn"])
        icon.save(ROOT / "assets" / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        print("  ../icon.ico")
    print(f"Textures written to {OUT.relative_to(ROOT).as_posix()}/")


if __name__ == "__main__":
    main()
