"""Checks for the orbit maths and data (no 3D engine needed).

    python -m unittest discover tests
"""
import math
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from solar import data, orbits  # noqa: E402


def angle_diff(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def days(*args) -> float:
    return orbits.days_since_j2000(datetime(*args, tzinfo=timezone.utc))


class OrbitTests(unittest.TestCase):
    def test_earth_at_march_equinox(self):
        # At the March equinox the Sun is at longitude 0 seen from Earth, so Earth is at 180 seen
        # from the Sun. Circular orbits are off by at most 2e ~ 1.9 degrees for Earth.
        earth = orbits.planet_position(data.BY_ID["earth"], days(2026, 3, 20, 14, 46))
        self.assertLess(angle_diff(orbits.ecliptic_longitude(earth), 180), 2.5)

    def test_new_moon_lines_up_with_the_sun(self):
        # Total solar eclipse of 12 August 2026: the Moon sits between Earth and the Sun.
        d = days(2026, 8, 12, 17, 37)
        earth_lon = orbits.ecliptic_longitude(orbits.planet_position(data.BY_ID["earth"], d))
        moon_lon = orbits.ecliptic_longitude(orbits.moon_offset(d))
        self.assertLess(angle_diff(moon_lon, earth_lon + 180), 8)   # the Moon's equation of centre is up to 6.3 deg

    def test_full_moon_is_opposite(self):
        d = days(2026, 3, 3, 11, 38)  # full moon and total lunar eclipse, 3 March 2026
        earth_lon = orbits.ecliptic_longitude(orbits.planet_position(data.BY_ID["earth"], d))
        moon_lon = orbits.ecliptic_longitude(orbits.moon_offset(d))
        self.assertLess(angle_diff(moon_lon, earth_lon), 8)

    def test_orbits_are_circles_of_the_right_size(self):
        for p in data.PLANETS:
            for d in (0, 1234.5, 9876.5):
                pos = orbits.planet_position(p, d)
                self.assertAlmostEqual(math.dist(pos, (0, 0, 0)), orbits.orbit_radius(p.a), places=6)

    def test_inclination_tilts_the_orbit(self):
        mercury = data.BY_ID["mercury"]
        top = max(y for _, y, _ in orbits.orbit_path(mercury, 720))
        r = orbits.orbit_radius(mercury.a)
        self.assertAlmostEqual(top, r * math.sin(math.radians(mercury.incl)), delta=r * 0.001)
        flat = max(abs(y) for _, y, _ in orbits.orbit_path(data.BY_ID["earth"]))
        self.assertLess(flat, 1e-9)

    def test_planets_move_anticlockwise_seen_from_above(self):
        earth = data.BY_ID["earth"]
        a = orbits.ecliptic_longitude(orbits.planet_position(earth, 0))
        b = orbits.ecliptic_longitude(orbits.planet_position(earth, 10))
        self.assertAlmostEqual((b - a) % 360, 3600 / earth.period, places=3)

    def test_inner_planets_are_faster(self):
        periods = [p.period for p in data.PLANETS]
        self.assertEqual(periods, sorted(periods))
        radii = [orbits.orbit_radius(p.a) for p in data.PLANETS]
        self.assertEqual(radii, sorted(radii))
        self.assertGreater(radii[0], orbits.SUN_RADIUS * 2)

    def test_dates(self):
        self.assertEqual(orbits.format_date(0), "2000-01-01  12:00 UTC")
        self.assertEqual(orbits.format_date(days(2030, 1, 1)), "2030-01-01  00:00 UTC")
        self.assertTrue(orbits.format_date(1e12).startswith("9999-"))   # clamped, no overflow
        self.assertTrue(orbits.format_date(-1e12).startswith("0001-"))


class DataTests(unittest.TestCase):
    def test_bodies(self):
        self.assertEqual([b.id for b in data.ALL_BODIES],
                         ["sun", "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "moon"])
        self.assertTrue(data.BY_ID["saturn"].rings)

    def test_facts(self):
        venus = dict(data.facts_for(data.BY_ID["venus"]))
        self.assertIn("(retrograde)", venus["Length of day"])
        self.assertEqual(venus["Orbital period"], "224.7 days")
        self.assertEqual(dict(data.facts_for(data.BY_ID["neptune"]))["Orbital period"], "164.8 years")
        sun = dict(data.facts_for(data.SUN))
        self.assertIn("Rotation (equator)", sun)
        self.assertEqual(sun["Surface temperature"], "5,500 °C")
        self.assertEqual(dict(data.facts_for(data.MOON))["Distance from Earth"], "384,400 km")

    def test_speeds(self):
        self.assertEqual(len(data.SPEEDS), 7)
        self.assertEqual(data.SPEEDS[data.DEFAULT_SPEED_INDEX][0], "1 week / s")


if __name__ == "__main__":
    unittest.main()
