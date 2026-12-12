"""Physical and orbital data for the bodies in the scene, plus the time-speed steps.

Orbital elements are the J2000 mean elements from E. M. Standish, "Keplerian Elements for
Approximate Positions of the Major Planets" (NASA/JPL). Physical values are rounded from the
NASA Planetary Fact Sheet.

    a          semi-major axis [AU]
    period     sidereal orbital period [days]
    L0         mean longitude at J2000 (2000-01-01 12:00 TT) [deg]
    node       longitude of the ascending node [deg]
    incl       orbital inclination to the ecliptic [deg]
    radius_km  mean radius [km]
    day_hours  sidereal rotation period [hours] (absolute value; see `retrograde`)
    tilt       axial tilt / obliquity [deg] (values > 90 mean the planet spins backwards)
"""
from __future__ import annotations

from dataclasses import dataclass

AU_KM = 149_597_870.7


@dataclass(frozen=True)
class BodyInfo:
    id: str
    name: str
    type: str
    color: str
    radius_km: float
    day_hours: float
    tilt: float
    gravity: float
    temp_c: float
    description: str
    a: float | None = None
    period: float | None = None
    L0: float | None = None
    node: float | None = None
    incl: float | None = None
    retrograde: bool = False
    rings: bool = False
    parent: str | None = None
    distance_km: float | None = None


SUN = BodyInfo(
    id="sun", name="Sun", type="G-type main-sequence star", color="#ffb347",
    radius_km=695_700, day_hours=609.12, tilt=7.25, gravity=274, temp_c=5500,
    description="A hot ball of hydrogen and helium that holds 99.8% of the Solar System's mass. "
                "Nuclear fusion in its core turns about 4 million tonnes of matter into energy every second.",
)

PLANETS = [
    BodyInfo(
        id="mercury", name="Mercury", type="Terrestrial planet", color="#a8a29a",
        a=0.38710, period=87.969, L0=252.2503, node=48.3308, incl=7.0050,
        radius_km=2439.7, day_hours=1407.6, tilt=0.03, gravity=3.7, temp_c=167,
        description="The smallest planet and the closest to the Sun. It has almost no atmosphere, so its cratered "
                    "surface swings from about 430 °C in the day to -180 °C at night.",
    ),
    BodyInfo(
        id="venus", name="Venus", type="Terrestrial planet", color="#e3c07b",
        a=0.72333, period=224.701, L0=181.9791, node=76.6799, incl=3.3947,
        radius_km=6051.8, day_hours=5832.5, tilt=177.4, retrograde=True, gravity=8.9, temp_c=464,
        description="Almost Earth's twin in size, but wrapped in thick carbon-dioxide clouds. A runaway greenhouse "
                    "effect makes it the hottest planet, and it rotates slowly backwards.",
    ),
    BodyInfo(
        id="earth", name="Earth", type="Terrestrial planet", color="#4f8fe0",
        a=1.00000, period=365.256, L0=100.4646, node=-11.2606, incl=0.0000,
        radius_km=6371.0, day_hours=23.934, tilt=23.44, gravity=9.8, temp_c=15,
        description="Our home: the only world known to have liquid water on its surface and life. "
                    "Its axial tilt of 23.4° gives us the seasons.",
    ),
    BodyInfo(
        id="mars", name="Mars", type="Terrestrial planet", color="#d1603d",
        a=1.52368, period=686.980, L0=-4.5534, node=49.5596, incl=1.8497,
        radius_km=3389.5, day_hours=24.623, tilt=25.19, gravity=3.7, temp_c=-65,
        description="A cold desert world coloured by iron-oxide dust. It has polar ice caps, the tallest volcano "
                    "in the Solar System (Olympus Mons) and the vast Valles Marineris canyon.",
    ),
    BodyInfo(
        id="jupiter", name="Jupiter", type="Gas giant", color="#d8b48a",
        a=5.20288, period=4332.59, L0=34.3964, node=100.4739, incl=1.3044,
        radius_km=69_911, day_hours=9.925, tilt=3.13, gravity=23.1, temp_c=-110,
        description="The largest planet: more than twice as massive as all the others combined. Its cloud bands "
                    "and the Great Red Spot, a storm wider than Earth, are visible in small telescopes.",
    ),
    BodyInfo(
        id="saturn", name="Saturn", type="Gas giant", color="#e8d39a",
        a=9.53667, period=10_759.22, L0=49.9543, node=113.6624, incl=2.4859,
        radius_km=58_232, day_hours=10.656, tilt=26.73, gravity=9.0, temp_c=-140, rings=True,
        description="Famous for its bright rings of ice and rock, which are hundreds of thousands of kilometres "
                    "wide but mostly only tens of metres thick. Saturn is less dense than water.",
    ),
    BodyInfo(
        id="uranus", name="Uranus", type="Ice giant", color="#9fe3ea",
        a=19.18916, period=30_688.5, L0=313.2381, node=74.0170, incl=0.7726,
        radius_km=25_362, day_hours=17.24, tilt=97.77, retrograde=True, gravity=8.7, temp_c=-195,
        description="An ice giant tipped on its side, probably by an ancient collision. Each pole gets about "
                    "42 years of continuous sunlight followed by 42 years of darkness.",
    ),
    BodyInfo(
        id="neptune", name="Neptune", type="Ice giant", color="#4b70dd",
        a=30.06992, period=60_182, L0=-55.1200, node=131.7841, incl=1.7700,
        radius_km=24_622, day_hours=16.11, tilt=28.32, gravity=11.0, temp_c=-200,
        description="The most distant planet, a deep-blue ice giant with the fastest winds measured in the "
                    "Solar System (over 2,000 km/h). It was found by mathematics before it was seen.",
    ),
]

MOON = BodyInfo(
    id="moon", name="Moon", type="Natural satellite of Earth", color="#bdbdbd", parent="earth",
    distance_km=384_400, period=27.3217, L0=218.316, incl=5.145,
    radius_km=1737.4, day_hours=655.7, tilt=6.68, gravity=1.6, temp_c=-20,
    description="Earth's only natural satellite. It is tidally locked, so the same side always faces us, "
                "and its gravity drives most of the ocean tides.",
)

ALL_BODIES = [SUN, *PLANETS, MOON]
BY_ID = {b.id: b for b in ALL_BODIES}

# Simulation speed steps: (label, simulated days per real second).
SPEEDS = [
    ("Real time", 1 / 86_400),
    ("1 hour / s", 1 / 24),
    ("1 day / s", 1),
    ("1 week / s", 7),
    ("1 month / s", 30.44),
    ("3 months / s", 91.31),
    ("1 year / s", 365.25),
]
DEFAULT_SPEED_INDEX = 3


# ------------------------------------------------------------------ facts --
def _num(value: float, digits: int = 0) -> str:
    return f"{value:,.{digits}f}"


def _period(days: float) -> str:
    return f"{_num(days, 1)} days" if days < 730 else f"{_num(days / 365.256, 1)} years"


def _day(hours: float) -> str:
    return f"{_num(hours, 1)} hours" if hours < 48 else f"{_num(hours / 24, 1)} Earth days"


def facts_for(d: BodyInfo) -> list[tuple[str, str]]:
    """Rows for the info panel, as (label, value) pairs."""
    rows = [("Diameter", f"{_num(d.radius_km * 2)} km")]
    if d.a is not None:
        rows.append(("Distance from Sun", f"{_num(d.a * AU_KM / 1e6, 1)} million km"))
        rows.append(("Semi-major axis", f"{_num(d.a, 2)} AU"))
    if d.distance_km is not None:
        rows.append(("Distance from Earth", f"{_num(d.distance_km)} km"))
    if d.period is not None:
        rows.append(("Orbital period", _period(d.period)))
    rows.append(("Rotation (equator)" if d.id == "sun" else "Length of day",
                 _day(d.day_hours) + (" (retrograde)" if d.retrograde else "")))
    rows.append(("Axial tilt", f"{_num(d.tilt, 2)}°"))
    if d.incl is not None:
        rows.append(("Orbital inclination", f"{_num(d.incl, 2)}°"))
    rows.append(("Surface gravity", f"{_num(d.gravity, 1)} m/s²"))
    rows.append(("Surface temperature" if d.id == "sun" else "Mean temperature", f"{_num(d.temp_c)} °C"))
    return rows
