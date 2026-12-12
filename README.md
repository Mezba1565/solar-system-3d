# 3D Solar System (Three.js)

An interactive 3D model of the Solar System that runs in the browser. The planets move along their orbits at their real relative speeds, starting from their approximate positions **today**. You can speed time up or down, click any planet to fly to it and follow it, and read key facts about each body.

**Live demo:** <https://mezba1565.github.io/solar-system-3d/> (try [Saturn](https://mezba1565.github.io/solar-system-3d/#saturn) or [Earth](https://mezba1565.github.io/solar-system-3d/#earth)).

![Overview of the 3D Solar System: the Sun, planets, orbits and asteroid belt](docs/screenshot.png)

| Earth and the Moon | Saturn | Jupiter |
| --- | --- | --- |
| ![Earth with clouds, ice caps and the Moon](docs/screenshot-earth.png) | ![Saturn with its ring system](docs/screenshot-saturn.png) | ![Jupiter's cloud bands](docs/screenshot-jupiter.png) |

> **DIU course:** CSE-411 / CSE-412 — *Computer Graphics* (theory and lab), Daffodil International University.
> This project was rebuilt in 2026 with AI assistance.

## Features

- **Sun, 8 planets and the Moon**, with Saturn's rings, Earth's cloud layer, an asteroid belt and a starfield.
- **Real orbital timing.** Each planet uses its real orbital period, orbital inclination and J2000 mean longitude, so the layout on screen matches the real sky for the simulated date (circular-orbit approximation).
- **Correct seasons and spin.** Axial tilts and rotation periods are included, Venus and Uranus spin "backwards", and Earth's north pole leans towards the Sun in June.
- **Procedural textures.** Every planet surface is painted in code with 3D fractal noise at start-up, so there are **no image files** to download or licence.
- **Time controls:** real time up to 1 year per second, pause, and jump back to today.
- **Camera:** orbit, zoom and pan. Click a planet (or its label, or its button in the list) to fly there smoothly and follow it along its orbit.
- **Info panel** with diameter, distance, orbital period, day length, tilt, gravity and temperature.
- **Deep links:** `index.html#saturn` opens with Saturn selected.
- **Keyboard shortcuts:** `Space` pause · `0` Sun · `1`–`8` planets · `Esc` overview · `+`/`−` speed · `O` orbits · `L` labels.
- Responsive layout that also works on a phone or tablet.

## Run it locally

You need **Python 3** (any recent version) and a modern browser with WebGL. Node.js is **not** required.

```bash
git clone https://github.com/Mezba1565/solar-system-3d.git
cd solar-system-3d
python serve.py
```

The script serves the folder at <http://127.0.0.1:8000> (localhost) and opens your browser. Use `python serve.py 9000` to pick another port, or `--no-browser` to skip opening a browser.

> **Why not double-click `index.html`?** Browsers block JavaScript modules on `file://` pages. Any static server works: `python -m http.server`, the VS Code *Live Server* extension, and so on. `serve.py` also fixes a Windows problem where `.js` files are served with the wrong MIME type.

Three.js **r170** is loaded from the jsDelivr CDN through an [import map](https://developer.mozilla.org/en-US/docs/Web/HTML/Element/script/type/importmap), so the first load needs an internet connection.

### Offline use

To run without internet, download Three.js into the project and point the import map at it:

1. Create `vendor/three/`, then copy these files from the [`three@0.170.0` package](https://www.npmjs.com/package/three/v/0.170.0) (or from the CDN URLs in `index.html`) into it, keeping the same folder layout:
   - `build/three.module.js`
   - `examples/jsm/controls/OrbitControls.js`
   - `examples/jsm/renderers/CSS2DRenderer.js`
2. In `index.html`, change the import map to:
   ```json
   { "imports": { "three": "./vendor/three/build/three.module.js",
                  "three/addons/": "./vendor/three/examples/jsm/" } }
   ```

## Project structure

```
solar-system-3d/
├── index.html        # page layout, import map, start-up error messages
├── css/style.css     # HUD, panels, labels, responsive layout
├── js/
│   ├── main.js       # scene, bodies, simulation clock, camera fly-to/follow, picking
│   ├── data.js       # orbital elements and physical facts for every body
│   ├── textures.js   # procedural planet, ring and glow textures (3D value noise + fBm)
│   └── ui.js         # HUD controls, body list, info panel, keyboard shortcuts
├── serve.py          # tiny local web server (correct MIME types, opens the browser)
└── docs/             # screenshots used in this README
```

## How it works

| Topic | Implementation |
| --- | --- |
| Scene graph | Each planet is an `anchor` group (position) holding a `tilt` group (axial tilt), which holds the spinning mesh, plus rings and clouds. The Moon's orbit group is a child of Earth's anchor. |
| Orbits | Circular orbits. Mean longitude `L = L0 + (360°/period) · t`, with `t` in days since J2000. Each orbit plane is rotated by the ascending node, then the inclination (Euler order `YXZ`). |
| Scale | True scale would make the planets invisible, so distances are compressed with `12 + 28·√a` (a in AU) and radii with `(r / r_Earth)^0.55`. |
| Lighting | A `PointLight` at the Sun with no distance decay, low ambient light for the night side, and an additive glow sprite. The Sun uses an unlit material. |
| Textures | Equirectangular canvases. Each pixel samples seeded 3D value noise on the unit sphere, so there are no seams or polar pinching. Colour ramps give each planet its look (bands, storms, ice caps, continents). |
| Picking | Screen-space: each body is projected to the screen and the click is compared with its projected radius plus a 14 px margin, so tiny planets are still easy to hit. |
| Camera | Eased fly-to (cubic in-out). Then a follow mode moves the camera and the `OrbitControls` target by the body's movement each frame. |

### Link to the Computer Graphics course

This project uses several topics from CSE-411/412 in a real program:

- 3D **transformations** and hierarchical modelling (translate, rotate and scale through a scene graph)
- **viewing and projection** (perspective camera, world → NDC → screen mapping, used for picking)
- **illumination and shading** (point and ambient light, Lambert/PBR materials, unlit emissive objects)
- **texture mapping** (UV mapping on spheres and remapped UVs on the ring) and **procedural texture generation**
- **animation** with a frame-rate-independent simulation clock, and easing curves for the camera

## Develop it further

Ideas, roughly from easiest to hardest:

1. **Real texture maps.** Swap the procedural maps for public-domain NASA/USGS imagery: load it with `THREE.TextureLoader` in `createPlanet()`.
2. **More bodies.** Add Jupiter's Galilean moons, Titan, Pluto and the other dwarf planets, or Halley's Comet with a particle tail. Use `createMoon()` as a template.
3. **Elliptical orbits.** Add eccentricity and the argument of perihelion from `data.js` and solve Kepler's equation `M = E − e·sin E` with Newton's method each frame.
4. **True-scale toggle.** Animate the `orbitRadius` and `bodyRadius` functions between compressed and real scale.
5. **Post-processing.** Add an `EffectComposer` with `UnrealBloomPass` for a glowing Sun, and shadows for eclipses.
6. **Tooling.** Move to [Vite](https://vitejs.dev/) with `npm install three` to get bundling, hot reload and TypeScript.
7. **VR.** Three.js supports WebXR (`renderer.xr.enabled = true`) for a walk-through on a VR headset.
8. **Publish your fork.** It is a static site, so GitHub Pages hosts it as-is (that is how the live demo above runs): Settings → Pages → *Deploy from a branch* → `main` / root. The empty `.nojekyll` file tells Pages to serve the files without processing them.

## Data sources and credits

- Orbital elements: E. M. Standish, *Keplerian Elements for Approximate Positions of the Major Planets*, NASA JPL Solar System Dynamics.
- Physical data: NASA Goddard *Planetary Fact Sheet* (values rounded).
- [Three.js](https://threejs.org/) (MIT licence) for WebGL rendering, `OrbitControls` and `CSS2DRenderer`.

Positions are approximate (circular orbits, no perturbations). The model is good for learning and visualising, not for navigation or astronomy work.

## License

[MIT](LICENSE) © 2026 Mezba1565
