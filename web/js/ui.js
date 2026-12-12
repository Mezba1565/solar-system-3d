// HUD, body list, info panel and keyboard shortcuts. Holds no 3D code:
// main.js passes in callbacks, and this module only touches the DOM.

import { AU_KM } from './data.js';

export const SPEEDS = [
  { label: 'Real time', daysPerSecond: 1 / 86_400 },
  { label: '1 hour / s', daysPerSecond: 1 / 24 },
  { label: '1 day / s', daysPerSecond: 1 },
  { label: '1 week / s', daysPerSecond: 7 },
  { label: '1 month / s', daysPerSecond: 30.44 },
  { label: '3 months / s', daysPerSecond: 91.31 },
  { label: '1 year / s', daysPerSecond: 365.25 },
];
export const DEFAULT_SPEED_INDEX = 3;

const $ = (id) => document.getElementById(id);

/**
 * @param {Array} bodies  [{ data, key? }] in the order they should be listed
 * @param {object} on     callbacks: select(body), overview(), today(), togglePause(),
 *                        speed(index), orbits(bool), labels(bool)
 */
export function createUI(bodies, on) {
  const el = {
    date: $('sim-date'),
    play: $('btn-play'),
    speed: $('speed'),
    speedLabel: $('speed-label'),
    orbits: $('tg-orbits'),
    labels: $('tg-labels'),
    nav: $('bodies'),
    info: $('info'),
    name: $('info-name'),
    type: $('info-type'),
    desc: $('info-desc'),
    facts: $('info-facts'),
  };

  el.speed.max = String(SPEEDS.length - 1);

  // Body list
  const navButtons = new Map();
  for (const body of bodies) {
    const btn = document.createElement('button');
    btn.type = 'button';
    if (body.data.parent) btn.classList.add('moon');

    const dot = document.createElement('span');
    dot.className = 'dot';
    dot.style.background = body.data.color;
    btn.append(dot, body.data.name);
    if (body.key !== undefined) {
      const key = document.createElement('span');
      key.className = 'key';
      key.textContent = body.key;
      btn.append(key);
    }
    btn.addEventListener('click', () => on.select(body));
    el.nav.append(btn);
    navButtons.set(body, btn);
  }

  // Controls
  el.play.addEventListener('click', () => on.togglePause());
  el.speed.addEventListener('input', () => on.speed(Number(el.speed.value)));
  el.orbits.addEventListener('change', () => on.orbits(el.orbits.checked));
  el.labels.addEventListener('change', () => on.labels(el.labels.checked));
  $('btn-today').addEventListener('click', () => on.today());
  $('btn-overview').addEventListener('click', () => on.overview());
  $('info-close').addEventListener('click', () => on.overview());

  // Keyboard shortcuts
  window.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const onControl = e.target instanceof HTMLButtonElement || e.target instanceof HTMLInputElement;
    if (e.key === ' ' && !onControl) {
      e.preventDefault();
      on.togglePause();
    } else if (e.key === 'Escape') {
      on.overview();
    } else if (/^[0-9]$/.test(e.key)) {
      const body = bodies.find((b) => String(b.key) === e.key);
      if (body) on.select(body);
    } else if (e.key === 'o' || e.key === 'O') {
      el.orbits.checked = !el.orbits.checked;
      on.orbits(el.orbits.checked);
    } else if (e.key === 'l' || e.key === 'L') {
      el.labels.checked = !el.labels.checked;
      on.labels(el.labels.checked);
    } else if (e.key === '+' || e.key === '=') {
      on.speed(Math.min(SPEEDS.length - 1, Number(el.speed.value) + 1));
    } else if (e.key === '-' || e.key === '_') {
      on.speed(Math.max(0, Number(el.speed.value) - 1));
    }
  });

  let lastDateText = '';

  return {
    setPaused(paused) {
      el.play.textContent = paused ? '▶' : '❚❚';
      el.play.setAttribute('aria-label', paused ? 'Play' : 'Pause');
    },

    setSpeed(index) {
      el.speed.value = String(index);
      el.speedLabel.textContent = SPEEDS[index].label;
    },

    setDate(date) {
      const iso = date.toISOString();
      const text = `${iso.slice(0, 10)}  ${iso.slice(11, 16)} UTC`;
      if (text !== lastDateText) {
        el.date.textContent = text;
        lastDateText = text;
      }
    },

    setActive(body) {
      for (const [b, btn] of navButtons) btn.classList.toggle('active', b === body);
    },

    showInfo(body) {
      const d = body.data;
      el.name.textContent = d.name;
      el.type.textContent = d.type;
      el.desc.textContent = d.description;
      el.facts.replaceChildren();
      for (const [label, value] of factsFor(d)) {
        const dt = document.createElement('dt');
        dt.textContent = label;
        const dd = document.createElement('dd');
        dd.textContent = value;
        el.facts.append(dt, dd);
      }
      el.info.classList.remove('hidden');
    },

    hideInfo() {
      el.info.classList.add('hidden');
    },
  };
}

// ------------------------------------------------------------- formatting --

function num(value, digits = 0) {
  return value
    .toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
    .replace('-', '−');
}

function formatPeriod(days) {
  return days < 730 ? `${num(days, 1)} days` : `${num(days / 365.256, 1)} years`;
}

function formatDay(hours) {
  return hours < 48 ? `${num(hours, 1)} hours` : `${num(hours / 24, 1)} Earth days`;
}

function factsFor(d) {
  const rows = [['Diameter', `${num(d.radiusKm * 2)} km`]];
  if (d.a !== undefined) rows.push(['Distance from Sun', `${num((d.a * AU_KM) / 1e6, 1)} million km`]);
  if (d.a !== undefined) rows.push(['Semi-major axis', `${num(d.a, 2)} AU`]);
  if (d.distanceKm !== undefined) rows.push(['Distance from Earth', `${num(d.distanceKm)} km`]);
  if (d.period !== undefined) rows.push(['Orbital period', formatPeriod(d.period)]);
  rows.push([d.id === 'sun' ? 'Rotation (equator)' : 'Length of day', formatDay(d.dayHours) + (d.retrograde ? ' (retrograde)' : '')]);
  rows.push(['Axial tilt', `${num(d.tilt, 2)}°`]);
  if (d.incl !== undefined) rows.push(['Orbital inclination', `${num(d.incl, 2)}°`]);
  rows.push(['Surface gravity', `${num(d.gravity, 1)} m/s²`]);
  rows.push([d.id === 'sun' ? 'Surface temperature' : 'Mean temperature', `${num(d.tempC)} °C`]);
  return rows;
}
