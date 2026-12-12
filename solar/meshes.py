"""Procedural meshes: UV sphere, ring, orbit lines, asteroid belt and star field."""
from __future__ import annotations

import colorsys
import math
import random

from ursina import Mesh, color

from . import orbits


def uv_sphere(lon_segments: int = 64, lat_segments: int = 32) -> Mesh:
    """Unit sphere with equirectangular UVs: u follows longitude, v = 1 at the north pole.

    Triangles are wound anticlockwise as seen from outside (Ursina's front face)."""
    verts, uvs, normals, tris = [], [], [], []
    for j in range(lat_segments + 1):
        lat = math.pi / 2 - j * math.pi / lat_segments
        for i in range(lon_segments + 1):
            lon = i * math.tau / lon_segments
            p = (math.cos(lat) * math.cos(lon), math.sin(lat), math.cos(lat) * math.sin(lon))
            verts.append(p)
            normals.append(p)
            uvs.append((i / lon_segments, 1 - j / lat_segments))
    row = lon_segments + 1
    for j in range(lat_segments):
        for i in range(lon_segments):
            a, b = j * row + i, j * row + i + 1
            c, d = a + row, b + row
            if j != 0:                       # in the top row a and b are both the north pole
                tris.append((a, d, b))
            if j != lat_segments - 1:        # in the bottom row c and d are both the south pole
                tris.append((a, c, d))
    return Mesh(vertices=verts, triangles=tris, uvs=uvs, normals=normals)


def ring(inner: float, outer: float, segments: int = 160) -> Mesh:
    """Flat ring in the xz plane. u runs from 0 at the inner edge to 1 at the outer edge."""
    verts, uvs, tris = [], [], []
    for i in range(segments + 1):
        t = i / segments * math.tau
        c, s = math.cos(t), math.sin(t)
        verts += [(inner * c, 0, inner * s), (outer * c, 0, outer * s)]
        uvs += [(0.0, 0.5), (1.0, 0.5)]
    for i in range(segments):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        tris += [(a, b, d), (a, d, c)]
    return Mesh(vertices=verts, triangles=tris, uvs=uvs)


def line_loop(points, thickness: float = 1.5) -> Mesh:
    pts = list(points) + [points[0]]
    return Mesh(vertices=pts, mode="line", thickness=thickness)


def asteroid_belt(count: int = 1600, seed: int = 2) -> Mesh:
    """One mesh holding `count` small, randomly squashed and rotated octahedra between 2.15 and 3.3 AU."""
    rnd = random.Random(seed)
    base = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    verts, normals, tris = [], [], []
    for _ in range(count):
        r = orbits.orbit_radius(2.15 + rnd.random() * 1.15)
        angle = rnd.random() * math.tau
        centre = (r * math.cos(angle), (rnd.random() - 0.5) * 2.2, r * math.sin(angle))
        k = 0.12 * (0.35 + rnd.random() * 1.1)
        size = (k * (0.7 + rnd.random() * 0.6), k * (0.6 + rnd.random() * 0.5), k * (0.7 + rnd.random() * 0.6))
        yaw, pitch = rnd.random() * math.tau, rnd.random() * math.tau
        cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)

        def place(v):
            x, y, z = v[0] * size[0], v[1] * size[1], v[2] * size[2]
            y, z = y * cp - z * sp, y * sp + z * cp
            x, z = x * cy + z * sy, -x * sy + z * cy
            return (x, y, z)

        rock = [place(v) for v in base]
        for f in faces:
            a, b, c = (rock[i] for i in f)
            n = _cross(_sub(b, a), _sub(c, a))
            # Ursina is left-handed: a front face's (right-handed) cross product points inwards.
            if _dot(n, _add(a, _add(b, c))) > 0:
                b, c = c, b
                n = (-n[0], -n[1], -n[2])
            ln = math.sqrt(_dot(n, n)) or 1.0
            n = (-n[0] / ln, -n[1] / ln, -n[2] / ln)   # outward normal
            start = len(verts)
            for v in (a, b, c):
                verts.append((centre[0] + v[0], centre[1] + v[1], centre[2] + v[2]))
                normals.append(n)
            tris.append((start, start + 1, start + 2))
    return Mesh(vertices=verts, triangles=tris, normals=normals)


def starfield(count: int = 7000, seed: int = 9) -> Mesh:
    """Points spread over a thick shell far outside the planets, with slightly tinted colours."""
    rnd = random.Random(seed)
    verts, cols = [], []
    for _ in range(count):
        u = rnd.random() * 2 - 1
        phi = rnd.random() * math.tau
        s = math.sqrt(1 - u * u)
        r = 1800 + rnd.random() * 1200
        verts.append((r * s * math.cos(phi), r * u, r * s * math.sin(phi)))
        hue = 0.6 if rnd.random() < 0.7 else 0.1
        rgb = colorsys.hls_to_rgb(hue, 0.6 + rnd.random() * 0.35, 0.4 * rnd.random())
        cols.append(color.rgba(*rgb, 0.9))
    return Mesh(vertices=verts, colors=cols, mode="point", thickness=2, render_points_in_3d=False)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
