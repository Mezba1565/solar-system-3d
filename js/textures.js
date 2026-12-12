// Procedural textures: every planet surface is painted into a <canvas> at start-up,
// so the project needs no image files. Each texture is an equirectangular map
// (longitude across, latitude down). Each pixel samples 3D noise at its point on a
// unit sphere, so there is no seam at the date line and no pinching at the poles.

import * as THREE from 'three';

const TAU = Math.PI * 2;

// ---------------------------------------------------------------- noise ----

/** Small, fast, seeded PRNG (mulberry32). */
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** 3D value noise with smooth interpolation plus fractal Brownian motion (fbm). */
class ValueNoise3D {
  constructor(seed = 1) {
    const rand = mulberry32(seed);
    const p = new Uint8Array(256);
    for (let i = 0; i < 256; i++) p[i] = i;
    for (let i = 255; i > 0; i--) {
      const j = Math.floor(rand() * (i + 1));
      [p[i], p[j]] = [p[j], p[i]];
    }
    this.perm = new Uint8Array(512);
    for (let i = 0; i < 512; i++) this.perm[i] = p[i & 255];
    this.values = new Float32Array(256);
    for (let i = 0; i < 256; i++) this.values[i] = rand();
  }

  lattice(x, y, z) {
    const P = this.perm;
    return this.values[P[P[P[x & 255] + (y & 255)] + (z & 255)]];
  }

  /** Smooth noise in [0, 1]. */
  noise(x, y, z) {
    const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
    const xf = x - xi, yf = y - yi, zf = z - zi;
    const u = xf * xf * (3 - 2 * xf);
    const v = yf * yf * (3 - 2 * yf);
    const w = zf * zf * (3 - 2 * zf);

    const a = this.lattice(xi, yi, zi), b = this.lattice(xi + 1, yi, zi);
    const c = this.lattice(xi, yi + 1, zi), d = this.lattice(xi + 1, yi + 1, zi);
    const e = this.lattice(xi, yi, zi + 1), f = this.lattice(xi + 1, yi, zi + 1);
    const g = this.lattice(xi, yi + 1, zi + 1), h = this.lattice(xi + 1, yi + 1, zi + 1);

    const x1 = a + (b - a) * u, x2 = c + (d - c) * u;
    const x3 = e + (f - e) * u, x4 = g + (h - g) * u;
    const y1 = x1 + (x2 - x1) * v, y2 = x3 + (x4 - x3) * v;
    return y1 + (y2 - y1) * w;
  }

  /** Fractal noise: several octaves of noise added together, in [0, 1]. */
  fbm(x, y, z, octaves = 5) {
    let sum = 0, amp = 0.5, freq = 1, norm = 0;
    for (let i = 0; i < octaves; i++) {
      sum += amp * this.noise(x * freq, y * freq, z * freq);
      norm += amp;
      amp *= 0.5;
      freq *= 2.03;
    }
    return sum / norm;
  }
}

// --------------------------------------------------------------- colour ----

const clamp01 = (t) => (t < 0 ? 0 : t > 1 ? 1 : t);
const smooth = (e0, e1, t) => {
  const k = clamp01((t - e0) / (e1 - e0));
  return k * k * (3 - 2 * k);
};
/** Wrap an angle difference into [-π, π]. */
const wrapAngle = (a) => ((((a + Math.PI) % TAU) + TAU) % TAU) - Math.PI;

/** Colour ramp: stops = [[position, [r, g, b]], ...] sorted by position. */
function ramp(stops, t, out) {
  if (t <= stops[0][0]) return setRGB(out, stops[0][1]);
  for (let i = 1; i < stops.length; i++) {
    if (t <= stops[i][0]) {
      const [p0, c0] = stops[i - 1];
      const [p1, c1] = stops[i];
      const k = (t - p0) / (p1 - p0);
      out[0] = c0[0] + (c1[0] - c0[0]) * k;
      out[1] = c0[1] + (c1[1] - c0[1]) * k;
      out[2] = c0[2] + (c1[2] - c0[2]) * k;
      return out;
    }
  }
  return setRGB(out, stops[stops.length - 1][1]);
}

function setRGB(out, c) {
  out[0] = c[0]; out[1] = c[1]; out[2] = c[2];
  return out;
}

/** Blend colour c into out by amount k (0..1). */
function mixInto(out, c, k) {
  out[0] += (c[0] - out[0]) * k;
  out[1] += (c[1] - out[1]) * k;
  out[2] += (c[2] - out[2]) * k;
}

// -------------------------------------------------------------- painter ----

/**
 * Paint an equirectangular texture. `fn(x, y, z, lat, lon, out)` receives the
 * point on the unit sphere and writes [r, g, b, a] (0..255) into `out`.
 */
function paintSphere(width, height, fn) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  const image = ctx.createImageData(width, height);
  const data = image.data;
  const out = [0, 0, 0, 255];

  for (let j = 0; j < height; j++) {
    const lat = (0.5 - (j + 0.5) / height) * Math.PI;
    const cosLat = Math.cos(lat), sinLat = Math.sin(lat);
    for (let i = 0; i < width; i++) {
      const lon = ((i + 0.5) / width) * TAU;
      out[3] = 255;
      fn(cosLat * Math.cos(lon), sinLat, cosLat * Math.sin(lon), lat, lon, out);
      const k = (j * width + i) * 4;
      data[k] = out[0];
      data[k + 1] = out[1];
      data[k + 2] = out[2];
      data[k + 3] = out[3];
    }
  }
  ctx.putImageData(image, 0, 0);
  return toTexture(canvas);
}

function toTexture(canvas) {
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

// ------------------------------------------------------------- surfaces ----

const painters = {
  sun() {
    const n = new ValueNoise3D(7);
    return paintSphere(512, 256, (x, y, z, lat, lon, out) => {
      const t = n.fbm(x * 6, y * 6, z * 6, 5) * 0.7 + n.fbm(x * 22, y * 22, z * 22, 2) * 0.3;
      ramp([[0.32, [240, 110, 20]], [0.5, [255, 175, 55]], [0.68, [255, 228, 140]]], t, out);
    });
  },

  mercury() {
    const n = new ValueNoise3D(11);
    return paintSphere(512, 256, (x, y, z, lat, lon, out) => {
      const base = n.fbm(x * 3 + 5, y * 3, z * 3, 5);
      const ridges = 1 - Math.abs(n.noise(x * 14, y * 14, z * 14) * 2 - 1);
      ramp([[0.3, [72, 68, 64]], [0.55, [140, 134, 126]], [0.8, [204, 198, 190]]], base * 0.85 + ridges * 0.2 - 0.05, out);
    });
  },

  venus() {
    const n = new ValueNoise3D(23);
    return paintSphere(512, 256, (x, y, z, lat, lon, out) => {
      const warp = n.fbm(x * 3, y * 3, z * 3, 3) * 1.5;
      const t = n.fbm(x * 1.5 + warp, y * 5, z * 1.5, 5);
      ramp([[0.3, [168, 118, 58]], [0.5, [214, 170, 100]], [0.7, [242, 218, 164]]], t, out);
    });
  },

  earth() {
    const n = new ValueNoise3D(3);
    const SEA = 0.52;
    return paintSphere(1024, 512, (x, y, z, lat, lon, out) => {
      const h = n.fbm(x * 1.8 + 10, y * 1.8, z * 1.8, 6);
      const absLat = Math.abs(lat);
      if (h < SEA) {
        ramp([[0.3, [8, 28, 78]], [SEA, [28, 88, 152]]], h, out);
      } else {
        ramp([[SEA, [64, 118, 52]], [0.6, [92, 124, 58]], [0.68, [128, 108, 78]], [0.76, [205, 205, 205]]], h, out);
        // Deserts are most common around ±25° latitude.
        const dry = n.fbm(x * 4 + 3, y * 4, z * 4, 3);
        const band = 1 - clamp01(Math.abs(absLat - 0.42) / 0.25);
        mixInto(out, [208, 178, 122], smooth(0.48, 0.6, dry) * band * 0.85);
      }
      const ice = smooth(1.17, 1.27, absLat + (n.noise(x * 6, y * 6, z * 6) - 0.5) * 0.25);
      mixInto(out, [238, 243, 248], ice);
    });
  },

  earthClouds() {
    const n = new ValueNoise3D(31);
    return paintSphere(1024, 512, (x, y, z, lat, lon, out) => {
      const c = n.fbm(x * 2.5, y * 5, z * 2.5, 5);
      out[0] = out[1] = out[2] = 255;
      out[3] = smooth(0.5, 0.72, c) * 235;
    });
  },

  mars() {
    const n = new ValueNoise3D(41);
    return paintSphere(512, 256, (x, y, z, lat, lon, out) => {
      const t = n.fbm(x * 2.2, y * 2.2, z * 2.2, 6);
      ramp([[0.3, [112, 46, 22]], [0.5, [182, 88, 46]], [0.7, [218, 142, 92]]], t, out);
      const dark = n.fbm(x * 1.2 + 3, y * 1.2, z * 1.2, 4);
      mixInto(out, [82, 42, 30], smooth(0.5, 0.62, dark) * 0.55);
      const ice = smooth(1.28, 1.38, Math.abs(lat) + (n.noise(x * 5, y * 5, z * 5) - 0.5) * 0.15);
      mixInto(out, [236, 230, 224], ice);
    });
  },

  jupiter() {
    const n = new ValueNoise3D(53);
    return paintSphere(1024, 512, (x, y, z, lat, lon, out) => {
      const turb = (n.fbm(x * 3, y * 3, z * 3, 4) - 0.5) * 0.35;
      // A slow sine inside the fast one makes the belts and zones different widths.
      const band = Math.sin((lat + turb * 0.4) * 20 + Math.sin(lat * 6) * 1.6) * 0.5 + 0.5;
      const fine = n.fbm(x * 6, y * 30, z * 6, 3);
      ramp([[0.15, [160, 112, 80]], [0.4, [204, 166, 126]], [0.65, [230, 212, 184]], [0.9, [244, 236, 222]]],
        band * 0.65 + fine * 0.35, out);
      // The Great Red Spot, about 22° south.
      const e = (wrapAngle(lon - 4.2) / 0.28) ** 2 + ((lat + 0.38) / 0.1) ** 2;
      mixInto(out, [192, 96, 66], (1 - smooth(0.6, 1.0, e)) * 0.9);
    });
  },

  saturn() {
    const n = new ValueNoise3D(61);
    return paintSphere(1024, 512, (x, y, z, lat, lon, out) => {
      const turb = (n.fbm(x * 2, y * 2, z * 2, 3) - 0.5) * 0.2;
      const band = Math.sin((lat + turb * 0.3) * 16) * 0.5 + 0.5;
      const fine = n.fbm(x * 4, y * 24, z * 4, 3);
      ramp([[0.1, [176, 146, 96]], [0.5, [216, 190, 140]], [0.9, [240, 226, 182]]], band * 0.6 + fine * 0.4, out);
    });
  },

  uranus() {
    const n = new ValueNoise3D(71);
    return paintSphere(512, 256, (x, y, z, lat, lon, out) => {
      const t = n.fbm(x * 2, y * 10, z * 2, 3) * 0.5 + (Math.sin(lat * 8) * 0.5 + 0.5) * 0.15 + 0.2;
      ramp([[0.3, [140, 204, 214]], [0.7, [186, 236, 240]]], t, out);
    });
  },

  neptune() {
    const n = new ValueNoise3D(83);
    return paintSphere(512, 256, (x, y, z, lat, lon, out) => {
      const turb = (n.fbm(x * 3, y * 3, z * 3, 4) - 0.5) * 0.3;
      const band = Math.sin((lat + turb) * 12) * 0.5 + 0.5;
      ramp([[0.2, [34, 58, 158]], [0.6, [60, 100, 210]], [0.95, [122, 162, 240]]],
        band * 0.5 + n.fbm(x * 5, y * 20, z * 5, 3) * 0.5, out);
      // A "Great Dark Spot" like the one Voyager 2 saw in 1989.
      const e = (wrapAngle(lon - 1.0) / 0.25) ** 2 + ((lat + 0.35) / 0.1) ** 2;
      mixInto(out, [24, 34, 100], (1 - smooth(0.5, 1.0, e)) * 0.8);
    });
  },

  moon() {
    const n = new ValueNoise3D(97);
    return paintSphere(512, 256, (x, y, z, lat, lon, out) => {
      ramp([[0.3, [96, 96, 96]], [0.7, [192, 192, 186]]], n.fbm(x * 3, y * 3, z * 3, 5), out);
      const maria = smooth(0.52, 0.58, n.fbm(x * 1.3 + 7, y * 1.3, z * 1.3, 4));
      mixInto(out, [70, 70, 72], maria * 0.6);
    });
  },
};

/** Texture for a body id (sun, mercury, …, moon, earthClouds). */
export function surfaceTexture(id) {
  const painter = painters[id];
  if (!painter) throw new Error(`No texture painter for "${id}"`);
  return painter();
}

/**
 * Saturn's rings as a 1-pixel-high strip: u = 0 at the inner edge, u = 1 at the outer edge.
 * innerR / outerR are in Saturn radii. The bands roughly follow the real C, B, A and F rings.
 */
export function saturnRingTexture(innerR, outerR) {
  const width = 1024;
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = 1;
  const ctx = canvas.getContext('2d');
  const image = ctx.createImageData(width, 1);
  const n = new ValueNoise3D(5);

  for (let i = 0; i < width; i++) {
    const r = innerR + (i / (width - 1)) * (outerR - innerR);
    let alpha;
    if (r < 1.53) alpha = 0.22;          // C ring (faint)
    else if (r < 1.95) alpha = 0.92;     // B ring (brightest)
    else if (r < 2.03) alpha = 0.06;     // Cassini Division
    else if (r < 2.205) alpha = 0.72;    // A ring
    else if (r < 2.215) alpha = 0.1;     // Encke Gap
    else if (r < 2.27) alpha = 0.66;     // A ring (outer part)
    else if (r < 2.32) alpha = 0.0;
    else if (r < 2.335) alpha = 0.45;    // F ring
    else alpha = 0.0;

    const grain = n.noise(i * 0.35, 0.5, 0.5);
    alpha *= 0.75 + 0.25 * grain;
    const shade = 0.82 + 0.18 * n.noise(i * 0.08, 3.1, 1.7);
    const k = i * 4;
    image.data[k] = 214 * shade;
    image.data[k + 1] = 192 * shade;
    image.data[k + 2] = 150 * shade;
    image.data[k + 3] = alpha * 255;
  }
  ctx.putImageData(image, 0, 0);
  return toTexture(canvas);
}

/** Soft radial gradient for the Sun's glow sprite. */
export function glowTexture() {
  const size = 256;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  const g = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  g.addColorStop(0.0, 'rgba(255, 236, 190, 1)');
  g.addColorStop(0.18, 'rgba(255, 196, 110, 0.75)');
  g.addColorStop(0.45, 'rgba(255, 150, 50, 0.18)');
  g.addColorStop(1.0, 'rgba(255, 120, 0, 0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, size, size);
  return toTexture(canvas);
}
