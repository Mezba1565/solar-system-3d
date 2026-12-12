// Entry point: builds the scene, runs the simulation clock and drives the camera.

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import { SUN, PLANETS, MOON } from './data.js';
import { surfaceTexture, saturnRingTexture, glowTexture } from './textures.js';
import { createUI, SPEEDS, DEFAULT_SPEED_INDEX } from './ui.js';

const DEG = Math.PI / 180;
const TAU = Math.PI * 2;
const MS_PER_DAY = 86_400_000;
const J2000_MS = Date.UTC(2000, 0, 1, 12, 0, 0);

// ---- Visual scale -----------------------------------------------------------
// At true scale the planets would be invisible specks, so distances are
// compressed with a square root and radii with a power curve (Earth = 1 unit).
const SUN_RADIUS = 6;
const orbitRadius = (au) => 12 + 28 * Math.sqrt(au);
const bodyRadius = (km) => Math.pow(km / 6371, 0.55);
const MOON_ORBIT_RADIUS = 2.6;
const RING_INNER = 1.24; // Saturn radii
const RING_OUTER = 2.34;
const BELT_PERIOD_DAYS = Math.pow(2.7, 1.5) * 365.25; // Kepler's third law at 2.7 AU
const MAX_SPIN = 2.5; // rad/s: cap on the on-screen spin so fast speeds don't strobe

const OVERVIEW = {
  position: new THREE.Vector3(0, 115, 235),
  target: new THREE.Vector3(0, 0, 0),
};

const loadingBox = document.getElementById('loading');
const loadingText = document.getElementById('loading-text');
// Wait for the next painted frame, or 100 ms if rAF is paused (e.g. the tab is in the background).
const nextFrame = () => new Promise((resolve) => {
  requestAnimationFrame(() => setTimeout(resolve, 0));
  setTimeout(resolve, 100);
});
async function status(text) {
  loadingText.textContent = text;
  await nextFrame(); // let the browser paint the message before the next heavy step
}

// ---- Renderer, camera, controls ---------------------------------------------
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true });
} catch (err) {
  window.__solarFail('WebGL is not available in this browser, so the 3D scene cannot be drawn.');
  throw err;
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
document.getElementById('app').append(renderer.domElement);

const labelRenderer = new CSS2DRenderer();
labelRenderer.setSize(window.innerWidth, window.innerHeight);
labelRenderer.domElement.className = 'label-layer';
document.body.append(labelRenderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 6000);
camera.position.copy(OVERVIEW.position);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.minDistance = 5;
controls.maxDistance = 1400;
controls.target.copy(OVERVIEW.target);

scene.add(new THREE.AmbientLight(0xffffff, 0.35));
scene.add(new THREE.PointLight(0xfff2dd, 3.4, 0, 0)); // the Sun; decay 0 so outer planets stay lit

// ---- Scene objects ----------------------------------------------------------
/** Everything that can be selected: { data, key?, object, radius, viewDistance, label, ... } */
const bodies = [];
const orbitLines = [];
const labels = [];

function makeLabel(text, small = false) {
  const div = document.createElement('div');
  div.className = small ? 'label small' : 'label';
  div.textContent = text;
  const label = new CSS2DObject(div);
  labels.push(label);
  return label;
}

function registerBody(body) {
  body.label.element.addEventListener('click', () => select(body));
  bodies.push(body);
  return body;
}

function makeOrbitLine(radius, color, opacity = 0.32) {
  const points = [];
  for (let i = 0; i < 256; i++) {
    const t = (i / 256) * TAU;
    points.push(new THREE.Vector3(radius * Math.cos(t), 0, -radius * Math.sin(t)));
  }
  const line = new THREE.LineLoop(
    new THREE.BufferGeometry().setFromPoints(points),
    new THREE.LineBasicMaterial({ color, transparent: true, opacity, depthWrite: false }),
  );
  orbitLines.push(line);
  return line;
}

function createSun() {
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(SUN_RADIUS, 64, 32),
    new THREE.MeshBasicMaterial({ map: surfaceTexture('sun') }),
  );
  scene.add(mesh);

  const glow = new THREE.Sprite(new THREE.SpriteMaterial({
    map: glowTexture(),
    color: 0xffd9a0,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  }));
  glow.scale.setScalar(SUN_RADIUS * 6);
  scene.add(glow);

  const label = makeLabel(SUN.name);
  label.position.set(0, SUN_RADIUS + 1.6, 0);
  scene.add(label);

  return registerBody({
    data: SUN, key: 0, object: mesh, spinMesh: mesh, label,
    radius: SUN_RADIUS, viewDistance: SUN_RADIUS * 4.5,
  });
}

function createPlanet(p, key) {
  // The orbit plane is turned by the longitude of the ascending node (Y) and
  // then tipped by the inclination (X); the Euler order makes that sequence.
  const orbitEuler = new THREE.Euler(p.incl * DEG, p.node * DEG, 0, 'YXZ');
  const orbitR = orbitRadius(p.a);
  const orbitGroup = new THREE.Group();
  orbitGroup.rotation.copy(orbitEuler);
  orbitGroup.add(makeOrbitLine(orbitR, p.color));
  scene.add(orbitGroup);

  // anchor = the planet's centre. It is a direct child of the scene so the
  // spin axis direction does not depend on the orbit's orientation.
  const anchor = new THREE.Group();
  scene.add(anchor);

  // Axial tilt: the north pole leans towards ecliptic longitude 90° (-Z),
  // which gives Earth the correct seasons (northern summer in June).
  const tiltGroup = new THREE.Group();
  tiltGroup.rotation.x = -p.tilt * DEG;
  anchor.add(tiltGroup);

  const radius = bodyRadius(p.radiusKm);
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(radius, 64, 32),
    new THREE.MeshStandardMaterial({ map: surfaceTexture(p.id), roughness: 0.92, metalness: 0 }),
  );
  tiltGroup.add(mesh);

  let clouds = null;
  if (p.id === 'earth') {
    clouds = new THREE.Mesh(
      new THREE.SphereGeometry(radius * 1.015, 64, 32),
      new THREE.MeshStandardMaterial({ map: surfaceTexture('earthClouds'), transparent: true, depthWrite: false, roughness: 1 }),
    );
    tiltGroup.add(clouds);
  }

  if (p.rings) {
    const inner = radius * RING_INNER;
    const outer = radius * RING_OUTER;
    const geometry = new THREE.RingGeometry(inner, outer, 160, 1);
    // RingGeometry has planar UVs; remap them so u runs from the inner to the outer edge.
    const pos = geometry.attributes.position;
    const uv = geometry.attributes.uv;
    const v = new THREE.Vector3();
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i);
      uv.setXY(i, (v.length() - inner) / (outer - inner), 0.5);
    }
    const ring = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({
      map: saturnRingTexture(RING_INNER, RING_OUTER),
      color: 0xd8d8d8,
      side: THREE.DoubleSide,
      transparent: true,
      depthWrite: false,
    }));
    ring.rotation.x = -Math.PI / 2; // into the planet's equatorial plane
    tiltGroup.add(ring);
  }

  const label = makeLabel(p.name);
  label.position.set(0, radius + 0.9, 0);
  anchor.add(label);

  return registerBody({
    data: p, key, object: anchor, spinMesh: mesh, clouds, label, tiltGroup,
    radius,
    viewDistance: p.rings ? radius * 7 + 3 : radius * 5 + 3,
    orbitR, orbitEuler,
  });
}

function createMoon(earth) {
  const orbit = new THREE.Group();
  orbit.rotation.x = MOON.incl * DEG;
  earth.object.add(orbit);
  orbit.add(makeOrbitLine(MOON_ORBIT_RADIUS, MOON.color, 0.25));

  const radius = 0.36;
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(radius, 48, 24),
    new THREE.MeshStandardMaterial({ map: surfaceTexture('moon'), roughness: 1, metalness: 0 }),
  );
  orbit.add(mesh);

  const label = makeLabel(MOON.name, true);
  label.position.set(0, radius + 0.45, 0);
  mesh.add(label);

  return registerBody({
    data: MOON, object: mesh, label, radius, viewDistance: 4,
    moonMesh: mesh,
  });
}

function createAsteroidBelt(count = 1600) {
  const belt = new THREE.InstancedMesh(
    new THREE.IcosahedronGeometry(0.12, 0),
    new THREE.MeshStandardMaterial({ color: 0x8a8178, roughness: 1, flatShading: true }),
    count,
  );
  const matrix = new THREE.Matrix4();
  const position = new THREE.Vector3();
  const rotation = new THREE.Quaternion();
  const scale = new THREE.Vector3();
  const euler = new THREE.Euler();
  for (let i = 0; i < count; i++) {
    const r = orbitRadius(2.15 + Math.random() * 1.15);
    const angle = Math.random() * TAU;
    position.set(r * Math.cos(angle), (Math.random() - 0.5) * 2.2, -r * Math.sin(angle));
    rotation.setFromEuler(euler.set(Math.random() * TAU, Math.random() * TAU, Math.random() * TAU));
    const k = 0.35 + Math.random() * 1.1;
    scale.set(k, k * (0.6 + Math.random() * 0.5), k);
    belt.setMatrixAt(i, matrix.compose(position, rotation, scale));
  }
  belt.frustumCulled = false;
  scene.add(belt);
  return belt;
}

function createStars(count = 7000) {
  const positions = new Float32Array(count * 3);
  const colors = new Float32Array(count * 3);
  const color = new THREE.Color();
  for (let i = 0; i < count; i++) {
    const u = Math.random() * 2 - 1; // uniform direction on a sphere
    const phi = Math.random() * TAU;
    const s = Math.sqrt(1 - u * u);
    const r = 1800 + Math.random() * 1200;
    positions.set([r * s * Math.cos(phi), r * u, r * s * Math.sin(phi)], i * 3);
    color.setHSL(Math.random() < 0.7 ? 0.6 : 0.1, 0.4 * Math.random(), 0.6 + Math.random() * 0.35);
    colors.set([color.r, color.g, color.b], i * 3);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  scene.add(new THREE.Points(geometry, new THREE.PointsMaterial({
    size: 1.6, sizeAttenuation: false, vertexColors: true, transparent: true, opacity: 0.9, depthWrite: false,
  })));
}

// ---- Build (textures are painted on the CPU, so show progress) ---------------
const buildStart = performance.now();
await status('Painting the Sun…');
createSun();
const planetBodies = [];
for (const [i, p] of PLANETS.entries()) {
  await status(`Painting ${p.name}…`);
  planetBodies.push(createPlanet(p, i + 1));
}
await status('Adding the Moon, asteroid belt and stars…');
const earth = planetBodies.find((b) => b.data.id === 'earth');
const moon = createMoon(earth);
const belt = createAsteroidBelt();
createStars();

// List order for the UI: the Moon right after Earth.
bodies.splice(bodies.indexOf(moon), 1);
bodies.splice(bodies.indexOf(earth) + 1, 0, moon);
console.info(`Scene built in ${Math.round(performance.now() - buildStart)} ms`);

// ---- Simulation state --------------------------------------------------------
const state = {
  simDays: (Date.now() - J2000_MS) / MS_PER_DAY, // days since J2000, starting now
  speedIndex: DEFAULT_SPEED_INDEX,
  paused: false,
  selected: null,
  labelsOn: true,
};
const MOON_LABEL_MAX_DISTANCE = 70; // hide "Moon" when zoomed out, where it would overlap "Earth"

function updateBodies(dt) {
  const days = state.simDays;
  const rate = state.paused ? 0 : SPEEDS[state.speedIndex].daysPerSecond;

  // Circular orbits: mean longitude grows linearly with time (L = L0 + n·t).
  for (const b of planetBodies) {
    const p = b.data;
    const u = (p.L0 + (360 / p.period) * days - p.node) * DEG; // angle from the ascending node
    b.object.position.set(b.orbitR * Math.cos(u), 0, -b.orbitR * Math.sin(u)).applyEuler(b.orbitEuler);
  }

  const moonAngle = (MOON.L0 + (360 / MOON.period) * days) * DEG;
  moon.moonMesh.position.set(MOON_ORBIT_RADIUS * Math.cos(moonAngle), 0, -MOON_ORBIT_RADIUS * Math.sin(moonAngle));
  moon.moonMesh.rotation.y = moonAngle; // tidally locked: one face always towards Earth

  belt.rotation.y = (days / BELT_PERIOD_DAYS) * TAU;

  for (const b of bodies) {
    if (!b.spinMesh) continue;
    const radPerSecond = rate * (24 / b.data.dayHours) * TAU;
    b.spinMesh.rotation.y += Math.min(radPerSecond, MAX_SPIN) * dt;
    if (b.clouds) b.clouds.rotation.y += Math.min(radPerSecond * 1.08, MAX_SPIN * 1.08) * dt;
  }
}

// ---- Camera: fly to a body, then follow it ----------------------------------
let flight = null; // { t, duration, fromPos, fromTarget, body|null, dir, distance }
let follow = null; // { body, last }
const tmpA = new THREE.Vector3();
const tmpB = new THREE.Vector3();
const easeInOutCubic = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

function select(body, { instant = false } = {}) {
  state.selected = body;
  ui.showInfo(body);
  ui.setActive(body);
  for (const b of bodies) b.label.element.classList.toggle('selected', b === body);

  // Keep the current viewing direction but make sure we look a little from above.
  const dir = camera.position.clone().sub(controls.target);
  if (dir.lengthSq() < 1e-6) dir.set(0, 0.4, 1);
  dir.normalize();
  if (dir.y < 0.25) {
    dir.y = 0.25;
    dir.normalize();
  }
  if (body.tiltGroup && body.data.rings) {
    // Lean the view towards the ring plane's normal so the rings are seen open, not edge-on.
    const ringNormal = new THREE.Vector3(0, 1, 0).applyQuaternion(body.tiltGroup.getWorldQuaternion(new THREE.Quaternion()));
    dir.addScaledVector(ringNormal, 1.2).normalize();
  }
  controls.minDistance = body.radius * 1.5 + 0.3;
  if (instant) {
    const target = body.object.getWorldPosition(new THREE.Vector3());
    controls.target.copy(target);
    camera.position.copy(target).addScaledVector(dir, body.viewDistance);
    flight = null;
    follow = { body, last: target };
  } else {
    follow = null;
    flight = {
      t: 0, duration: 1.4, body, dir, distance: body.viewDistance,
      fromPos: camera.position.clone(), fromTarget: controls.target.clone(),
    };
  }
  history.replaceState(null, '', `#${body.data.id}`);
}

function overview() {
  state.selected = null;
  ui.hideInfo();
  ui.setActive(null);
  for (const b of bodies) b.label.element.classList.remove('selected');
  controls.minDistance = 5;
  follow = null;
  flight = { t: 0, duration: 1.6, body: null, fromPos: camera.position.clone(), fromTarget: controls.target.clone() };
  history.replaceState(null, '', location.pathname + location.search);
}

function updateCamera(dt) {
  if (flight) {
    flight.t = Math.min(1, flight.t + dt / flight.duration);
    const e = easeInOutCubic(flight.t);
    let toTarget, toPos;
    if (flight.body) {
      toTarget = flight.body.object.getWorldPosition(tmpA);
      toPos = tmpB.copy(toTarget).addScaledVector(flight.dir, flight.distance);
    } else {
      toTarget = OVERVIEW.target;
      toPos = OVERVIEW.position;
    }
    controls.target.lerpVectors(flight.fromTarget, toTarget, e);
    camera.position.lerpVectors(flight.fromPos, toPos, e);
    if (flight.t >= 1) {
      follow = flight.body ? { body: flight.body, last: toTarget.clone() } : null;
      flight = null;
    }
  } else if (follow) {
    // Move camera and target by however far the body moved this frame, so the
    // user can still orbit and zoom around it while it travels along its orbit.
    const now = follow.body.object.getWorldPosition(tmpA);
    tmpB.subVectors(now, follow.last);
    camera.position.add(tmpB);
    controls.target.add(tmpB);
    follow.last.copy(now);
  }
}

// ---- Picking: nearest body on screen (small planets are easy to click) ------
function pick(clientX, clientY) {
  const rect = renderer.domElement.getBoundingClientRect();
  const focal = rect.height / 2 / Math.tan((camera.fov * DEG) / 2);
  let best = null;
  let bestScore = Infinity;
  for (const b of bodies) {
    const world = b.object.getWorldPosition(tmpA);
    const distance = world.distanceTo(camera.position);
    const ndc = tmpB.copy(world).project(camera);
    if (ndc.z < -1 || ndc.z > 1) continue; // behind the camera
    const sx = rect.left + ((ndc.x + 1) / 2) * rect.width;
    const sy = rect.top + ((1 - ndc.y) / 2) * rect.height;
    const score = Math.hypot(sx - clientX, sy - clientY) - (b.radius / distance) * focal;
    if (score < 14 && score < bestScore) {
      best = b;
      bestScore = score;
    }
  }
  return best;
}

let pointerDown = null;
renderer.domElement.addEventListener('pointerdown', (e) => {
  pointerDown = { x: e.clientX, y: e.clientY };
});
renderer.domElement.addEventListener('pointerup', (e) => {
  if (!pointerDown || e.button !== 0) return;
  const moved = Math.hypot(e.clientX - pointerDown.x, e.clientY - pointerDown.y);
  pointerDown = null;
  if (moved < 5) {
    const body = pick(e.clientX, e.clientY);
    if (body) select(body);
  }
});
renderer.domElement.addEventListener('pointermove', (e) => {
  if (e.buttons === 0) renderer.domElement.style.cursor = pick(e.clientX, e.clientY) ? 'pointer' : '';
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  labelRenderer.setSize(window.innerWidth, window.innerHeight);
});

// ---- UI wiring --------------------------------------------------------------
const ui = createUI(bodies, {
  select,
  overview,
  today() {
    state.simDays = (Date.now() - J2000_MS) / MS_PER_DAY;
  },
  togglePause() {
    state.paused = !state.paused;
    ui.setPaused(state.paused);
  },
  speed(index) {
    state.speedIndex = index;
    ui.setSpeed(index);
  },
  orbits(visible) {
    for (const line of orbitLines) line.visible = visible;
  },
  labels(visible) {
    state.labelsOn = visible;
    for (const label of labels) label.visible = visible;
  },
});
ui.setSpeed(state.speedIndex);
ui.setPaused(false);

// ---- Main loop --------------------------------------------------------------
const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.1); // clamp so a background tab doesn't jump
  if (!state.paused) state.simDays += dt * SPEEDS[state.speedIndex].daysPerSecond;

  updateBodies(dt);
  updateCamera(dt);
  controls.update();
  moon.label.visible = state.labelsOn &&
    camera.position.distanceTo(earth.object.position) < MOON_LABEL_MAX_DISTANCE;
  renderer.render(scene, camera);
  labelRenderer.render(scene, camera);
  ui.setDate(new Date(J2000_MS + state.simDays * MS_PER_DAY));
});

// Deep link: index.html#mars opens with Mars selected.
updateBodies(0); // put every body at its position for today before the first frame
const fromHash = bodies.find((b) => `#${b.data.id}` === location.hash);
if (fromHash) select(fromHash, { instant: true });

window.__solarStarted = true;
loadingBox.classList.add('done');
