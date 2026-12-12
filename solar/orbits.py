"""Time, scale and orbit maths. Pure Python (no 3D engine), so it can be unit-tested.

Coordinates are Ursina's: x to the right, y up (towards the north ecliptic pole), z away from
the viewer. Ecliptic longitude 0° is +x and longitude 90° is +z, so seen from above the planets
move anticlockwise, as they do in the real sky.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from .data import MOON, BodyInfo

DEG = math.pi / 180
J2000 = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
# Keep the date inside what Python's datetime can show (years 1 to 9999).
MIN_DAYS = (datetime(1, 1, 2, tzinfo=timezone.utc) - J2000).total_seconds() / 86_400
MAX_DAYS = (datetime(9999, 12, 30, tzinfo=timezone.utc) - J2000).total_seconds() / 86_400

# ---- Visual scale -----------------------------------------------------------
# At true scale the planets would be invisible specks, so distances are compressed
# with a square root and radii with a power curve (Earth = 1 unit).
SUN_RADIUS = 6.0
MOON_ORBIT_RADIUS = 2.6
MOON_RADIUS = 0.36
RING_INNER = 1.24   # Saturn radii
RING_OUTER = 2.34
BELT_PERIOD_DAYS = 2.7 ** 1.5 * 365.25   # Kepler's third law at 2.7 AU
MAX_SPIN = 2.5      # rad/s: cap on the on-screen spin so fast speeds don't strobe


def orbit_radius(au: float) -> float:
    return 12 + 28 * math.sqrt(au)


def body_radius(km: float) -> float:
    return (km / 6371) ** 0.55


# ---- Time -------------------------------------------------------------------
def days_since_j2000(when: datetime | None = None) -> float:
    when = when or datetime.now(timezone.utc)
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return (when - J2000).total_seconds() / 86_400


def clamp_days(days: float) -> float:
    return min(max(days, MIN_DAYS), MAX_DAYS)


def date_from_days(days: float) -> datetime:
    return J2000 + timedelta(days=clamp_days(days))


def format_date(days: float) -> str:
    return date_from_days(days).strftime("%Y-%m-%d  %H:%M UTC")


# ---- Orbits -----------------------------------------------------------------
def _rot_x(v, a):
    x, y, z = v
    c, s = math.cos(a), math.sin(a)
    return (x, y * c - z * s, y * s + z * c)


def _rot_y(v, a):
    x, y, z = v
    c, s = math.cos(a), math.sin(a)
    return (x * c + z * s, y, -x * s + z * c)


def orbit_point(radius: float, u: float, node_deg: float = 0.0, incl_deg: float = 0.0):
    """Point on a circular orbit, `u` radians past the ascending node.

    The orbit plane is turned by the longitude of the ascending node and tipped by the
    inclination. The maths runs in a right-handed frame and is mirrored into Ursina's
    left-handed one at the end (z -> -z)."""
    p = (radius * math.cos(u), 0.0, -radius * math.sin(u))
    x, y, z = _rot_y(_rot_x(p, incl_deg * DEG), node_deg * DEG)
    return (x, y, -z)


def mean_longitude(body: BodyInfo, days: float) -> float:
    """Mean longitude in degrees: it grows linearly with time (L = L0 + n * t)."""
    return body.L0 + 360.0 / body.period * days


def planet_position(body: BodyInfo, days: float):
    """Heliocentric position of a planet (circular orbit) in scene units."""
    u = (mean_longitude(body, days) - body.node) * DEG
    return orbit_point(orbit_radius(body.a), u, body.node, body.incl)


def orbit_path(body: BodyInfo, segments: int = 256):
    r = orbit_radius(body.a)
    return [orbit_point(r, i / segments * math.tau, body.node, body.incl) for i in range(segments)]


def moon_offset(days: float):
    """Position of the Moon relative to Earth, in scene units."""
    angle = mean_longitude(MOON, days) * DEG
    return orbit_point(MOON_ORBIT_RADIUS, angle, 0.0, MOON.incl)


def moon_path(segments: int = 128):
    return [orbit_point(MOON_ORBIT_RADIUS, i / segments * math.tau, 0.0, MOON.incl) for i in range(segments)]


def ecliptic_longitude(pos) -> float:
    """Longitude in degrees (0..360) of a scene position, measured from +x towards +z."""
    return math.degrees(math.atan2(pos[2], pos[0])) % 360
