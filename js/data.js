// Physical and orbital data for the bodies in the scene.
//
// Orbital elements are the J2000 mean elements from E. M. Standish,
// "Keplerian Elements for Approximate Positions of the Major Planets" (NASA/JPL).
// Physical values are rounded from the NASA Planetary Fact Sheet.
//
//   a        semi-major axis [AU]
//   period   sidereal orbital period [days]
//   L0       mean longitude at J2000 (2000-01-01 12:00 TT) [deg]
//   node     longitude of the ascending node [deg]
//   incl     orbital inclination to the ecliptic [deg]
//   radiusKm mean radius [km]
//   dayHours sidereal rotation period [hours] (absolute value; see `retrograde`)
//   tilt     axial tilt / obliquity [deg] (values > 90 mean the planet spins backwards)

export const AU_KM = 149_597_870.7;

export const SUN = {
  id: 'sun',
  name: 'Sun',
  type: 'G-type main-sequence star',
  color: '#ffb347',
  radiusKm: 695_700,
  dayHours: 609.12,
  tilt: 7.25,
  gravity: 274,
  tempC: 5500,
  description:
    'A hot ball of hydrogen and helium that holds 99.8% of the Solar System\'s mass. ' +
    'Nuclear fusion in its core turns about 4 million tonnes of matter into energy every second.',
};

export const PLANETS = [
  {
    id: 'mercury', name: 'Mercury', type: 'Terrestrial planet', color: '#a8a29a',
    a: 0.38710, period: 87.969, L0: 252.2503, node: 48.3308, incl: 7.0050,
    radiusKm: 2439.7, dayHours: 1407.6, tilt: 0.03, gravity: 3.7, tempC: 167,
    description:
      'The smallest planet and the closest to the Sun. It has almost no atmosphere, so its cratered ' +
      'surface swings from about 430 °C in the day to −180 °C at night.',
  },
  {
    id: 'venus', name: 'Venus', type: 'Terrestrial planet', color: '#e3c07b',
    a: 0.72333, period: 224.701, L0: 181.9791, node: 76.6799, incl: 3.3947,
    radiusKm: 6051.8, dayHours: 5832.5, tilt: 177.4, retrograde: true, gravity: 8.9, tempC: 464,
    description:
      'Almost Earth\'s twin in size, but wrapped in thick carbon-dioxide clouds. A runaway greenhouse ' +
      'effect makes it the hottest planet, and it rotates slowly backwards.',
  },
  {
    id: 'earth', name: 'Earth', type: 'Terrestrial planet', color: '#4f8fe0',
    a: 1.00000, period: 365.256, L0: 100.4646, node: -11.2606, incl: 0.0000,
    radiusKm: 6371.0, dayHours: 23.934, tilt: 23.44, gravity: 9.8, tempC: 15,
    description:
      'Our home: the only world known to have liquid water on its surface and life. ' +
      'Its axial tilt of 23.4° gives us the seasons.',
  },
  {
    id: 'mars', name: 'Mars', type: 'Terrestrial planet', color: '#d1603d',
    a: 1.52368, period: 686.980, L0: -4.5534, node: 49.5596, incl: 1.8497,
    radiusKm: 3389.5, dayHours: 24.623, tilt: 25.19, gravity: 3.7, tempC: -65,
    description:
      'A cold desert world coloured by iron-oxide dust. It has polar ice caps, the tallest volcano ' +
      'in the Solar System (Olympus Mons) and the vast Valles Marineris canyon.',
  },
  {
    id: 'jupiter', name: 'Jupiter', type: 'Gas giant', color: '#d8b48a',
    a: 5.20288, period: 4332.59, L0: 34.3964, node: 100.4739, incl: 1.3044,
    radiusKm: 69_911, dayHours: 9.925, tilt: 3.13, gravity: 23.1, tempC: -110,
    description:
      'The largest planet: more than twice as massive as all the others combined. Its cloud bands ' +
      'and the Great Red Spot, a storm wider than Earth, are visible in small telescopes.',
  },
  {
    id: 'saturn', name: 'Saturn', type: 'Gas giant', color: '#e8d39a',
    a: 9.53667, period: 10_759.22, L0: 49.9543, node: 113.6624, incl: 2.4859,
    radiusKm: 58_232, dayHours: 10.656, tilt: 26.73, gravity: 9.0, tempC: -140, rings: true,
    description:
      'Famous for its bright rings of ice and rock, which are hundreds of thousands of kilometres ' +
      'wide but mostly only tens of metres thick. Saturn is less dense than water.',
  },
  {
    id: 'uranus', name: 'Uranus', type: 'Ice giant', color: '#9fe3ea',
    a: 19.18916, period: 30_688.5, L0: 313.2381, node: 74.0170, incl: 0.7726,
    radiusKm: 25_362, dayHours: 17.24, tilt: 97.77, retrograde: true, gravity: 8.7, tempC: -195,
    description:
      'An ice giant tipped on its side, probably by an ancient collision. Each pole gets about ' +
      '42 years of continuous sunlight followed by 42 years of darkness.',
  },
  {
    id: 'neptune', name: 'Neptune', type: 'Ice giant', color: '#4b70dd',
    a: 30.06992, period: 60_182, L0: -55.1200, node: 131.7841, incl: 1.7700,
    radiusKm: 24_622, dayHours: 16.11, tilt: 28.32, gravity: 11.0, tempC: -200,
    description:
      'The most distant planet, a deep-blue ice giant with the fastest winds measured in the ' +
      'Solar System (over 2,000 km/h). It was found by mathematics before it was seen.',
  },
];

export const MOON = {
  id: 'moon', name: 'Moon', type: 'Natural satellite of Earth', color: '#bdbdbd', parent: 'earth',
  distanceKm: 384_400, period: 27.3217, L0: 218.316, incl: 5.145,
  radiusKm: 1737.4, dayHours: 655.7, tilt: 6.68, gravity: 1.6, tempC: -20,
  description:
    'Earth\'s only natural satellite. It is tidally locked, so the same side always faces us, ' +
    'and its gravity drives most of the ocean tides.',
};
