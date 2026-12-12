# 3D Solar System (offline desktop app)

An interactive 3D model of the Solar System that runs **in its own window on your computer, with no internet connection and no browser**. It is written in Python with the [Ursina](https://www.ursinaengine.org/) engine (built on Panda3D). The planets move along their orbits at their real relative speeds, starting from their approximate positions **today**. You can speed time up or slow it down, click any planet to fly to it and follow it, and read key facts about each body.

![Overview of the 3D Solar System desktop app: the Sun, planets, orbits and asteroid belt](docs/screenshot.png)

| Earth and the Moon | Saturn | Jupiter |
| --- | --- | --- |
| ![Earth with clouds, ice caps and the Moon](docs/screenshot-earth.png) | ![Saturn with its ring system](docs/screenshot-saturn.png) | ![Jupiter's cloud bands and Great Red Spot](docs/screenshot-jupiter.png) |

> **DIU course:** CSE-411 / CSE-412 — *Computer Graphics* (theory and lab), Daffodil International University.
> This project was rebuilt in 2026 with AI assistance.

**Full guide: [GUIDE.md](GUIDE.md)**. It explains how the project was built (tools, structure, main steps, design choices) and gives a step-by-step guide to installing, running and using it offline.

The repository also keeps the original **browser version** (Three.js) in [`web/`](web/). It now runs offline as well, because three.js is stored in the repository. See [Browser version](#browser-version-threejs).

## Features

- **Sun, 8 planets and the Moon**, with Saturn's rings, Earth's cloud layer, an asteroid belt of 1,600 rocks and a 7,000-star sky.
- **Real orbital timing.** Each planet uses its real orbital period, orbital inclination and J2000 mean longitude, so the layout matches the real sky for the simulated date (circular-orbit approximation). The Moon is in the right phase: on 12 August 2026 it sits between Earth and the Sun.
- **Correct seasons and spin.** Axial tilts and rotation periods are included, Venus and Uranus spin "backwards", and the Moon always shows the same face to Earth.
- **Time controls:** real time up to 1 year per second, pause, and a *Today* button.
- **Camera:** orbit, zoom and pan with inertia. Click a planet (or its label, or its button in the list) to fly there smoothly and follow it along its orbit.
- **Info panel** with diameter, distance, orbital period, day length, tilt, gravity and temperature.
- **Keyboard shortcuts**, full screen (`F11`) and screenshots (`F12`).
- **Command-line options** to start on any planet or date, for demos or lab reports.
- **No downloads at run time.** All textures are in `assets/`. They were painted by a script in this repository, so there are no third-party images to licence.

## Install (once)

You need **Windows, macOS or Linux** with **Python 3.12 or newer** (Ursina 8.3 needs it) ([python.org](https://www.python.org/downloads/); on Windows tick *Add python.exe to PATH*) and a graphics card with OpenGL 3, which almost any computer from the last ten years has.

**Windows, easiest:** download or clone the repository, then double-click **`setup.bat`**. It creates a private Python environment in `.venv` and installs the requirements into it (about 80 MB, mostly Panda3D). This is the only step that needs the internet.

**Any system, by hand:**

```bash
git clone https://github.com/Mezba1565/solar-system-3d.git
cd solar-system-3d
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
```

### Installing on a computer with no internet at all

On any computer that is online and has the **same Python version and operating system**, download the packages into a `wheels` folder inside the project:

```bash
pip download -r requirements.txt -d wheels
```

Copy the whole project folder (with `wheels/`) to the offline computer by USB, then run `setup.bat`. When a `wheels` folder is present, the script installs from it with `pip install --no-index --find-links wheels -r requirements.txt`, so it never contacts the internet. You can run that command yourself on macOS or Linux.

## Run

**Windows:** double-click **`run.bat`**.

**Any system:** with the environment active, run

```bash
python solar_system.py
```

You can do this with Wi-Fi switched off: the app never uses the network.

### Command-line options

```bash
python solar_system.py saturn                    # start zoomed in on Saturn
python solar_system.py --date 2026-08-12 earth   # the day of the total solar eclipse
python solar_system.py --speed 6 --fullscreen    # 1 year per second, full screen
python solar_system.py mars --screenshot mars.png --size 1920x1080   # save one image and exit
python solar_system.py --help
```

| Option | Meaning |
| --- | --- |
| `BODY` | Start on `sun`, `mercury`, `venus`, `earth`, `moon`, `mars`, `jupiter`, `saturn`, `uranus` or `neptune`. |
| `--date YYYY-MM-DD` | Start date in UTC (also `"YYYY-MM-DD HH:MM"`). The default is now. |
| `--speed 0-6` | 0 real time, 1 hour/s, 2 day/s, 3 week/s (default), 4 month/s, 5 three months/s, 6 year/s. |
| `--paused`, `--no-labels`, `--no-orbits` | Start with time paused, or with labels or orbit lines hidden. |
| `--fullscreen`, `--size WxH` | Window mode and size. |
| `--screenshot FILE.png` | Render one frame without opening a window, save it and exit. |

On Windows the same options work with `run.bat`, for example `run.bat saturn --speed 6`.

### Controls

| Input | Action |
| --- | --- |
| Left-drag | Rotate the view |
| Right-drag | Pan |
| Scroll wheel | Zoom |
| Click a planet, its label or its button | Fly to it and follow it |
| `0` / `1`–`8` | Sun / Mercury … Neptune |
| `Esc` | Back to the overview |
| `Space` | Pause or play |
| `+` / `-` | Faster / slower |
| `O` / `L` | Show or hide orbits / labels |
| `F11` | Full screen |
| `F12` | Save a screenshot to `screenshots/` |

## Project structure

```
solar-system-3d/
├── solar_system.py        # start here: command-line options, then opens the window
├── solar/
│   ├── app.py             # scene, camera (fly-to, follow, inertia), picking, labels, HUD, input
│   ├── orbits.py          # dates, orbit maths, scale functions
│   ├── data.py            # orbital elements and physical facts for every body
│   ├── meshes.py          # UV sphere, ring, orbit lines, asteroid belt, starfield
│   └── shaders.py         # GLSL day/night shader lit from the Sun
├── assets/
│   ├── textures/          # planet, cloud, ring and glow textures (made by tools/make_textures.py)
│   └── icon.ico
├── tools/make_textures.py # paints the textures with seeded 3D noise (needs numpy)
├── tests/                 # unit tests for the maths, plus an offscreen test of the real app
├── web/                   # browser version (Three.js), also offline
├── setup.bat, run.bat     # Windows one-click install and start
├── requirements.txt       # ursina (pulls in Panda3D)
└── requirements-dev.txt   # + numpy, for the texture tool
```

## How it works

| Topic | Implementation |
| --- | --- |
| Scene graph | Each planet is an `anchor` entity (position) holding a `tilt` entity (axial tilt), which holds the spinning sphere, plus the rings and clouds. The Moon's orbit is a child of Earth's anchor, so it travels with Earth. |
| Orbits | Circular orbits. Mean longitude `L = L0 + (360°/period) · t`, with `t` in days since J2000. Each orbit plane is rotated by the ascending node, then by the inclination. |
| Scale | True scale would make the planets invisible, so distances are compressed with `12 + 28·√a` (a in AU) and radii with `(r / r_Earth)^0.55`. |
| Meshes | Built in code: a 64 × 32 UV sphere with normals, a flat ring with radial texture coordinates, octahedron "rocks" for the belt and a point cloud for the stars. |
| Lighting | A small GLSL shader computes Lambert shading from the Sun's position for every pixel, with a little ambient light for the night side. The Sun, its additive glow sprite, the rings and the orbit lines are unlit. |
| Textures | Equirectangular maps painted offline by `tools/make_textures.py` from seeded 3D value noise on the unit sphere, so there are no seams or polar pinching. They use the same algorithm and seeds as the browser version. |
| Picking | Screen space: each body is projected to the screen with the camera's projection matrix and the click is compared with its projected radius plus a 14 px margin, so tiny planets are still easy to hit. |
| Camera | Spherical orbit camera with damping, eased fly-to (cubic in-out), then a follow mode that moves the camera and its target by the body's movement each frame. |

### Link to the Computer Graphics course

This project uses several topics from CSE-411/412 in a real program:

- 3D **transformations** and hierarchical modelling (translate, rotate and scale through a scene graph)
- **viewing and projection** (perspective camera, world → clip → screen mapping, used for picking and labels)
- **illumination and shading** (a hand-written Lambert shader, ambient light, unlit emissive objects, additive blending)
- **polygon meshes** (sphere tessellation, normals, triangle winding and back-face culling)
- **texture mapping** (UV mapping on spheres, remapped UVs on the ring) and **procedural texture generation**
- **animation** with a frame-rate-independent simulation clock, and easing curves for the camera

## Develop it further

Ideas, roughly from easiest to hardest:

1. **Real texture maps.** Replace the files in `assets/textures/` with public-domain NASA/USGS maps (equirectangular, 2:1). No code change is needed if you keep the file names.
2. **More bodies.** Add Jupiter's Galilean moons, Titan, Pluto or a comet. Add a `BodyInfo` in `solar/data.py`, then copy how `SolarSystem` builds the Moon in `solar/app.py`.
3. **Elliptical orbits.** Add eccentricity and the argument of perihelion to `data.py` and solve Kepler's equation `M = E − e·sin E` with Newton's method in `orbits.py`. The tests in `tests/test_orbits.py` will show the accuracy improve.
4. **True-scale toggle.** Animate `orbit_radius` and `body_radius` between compressed and real scale.
5. **Shadows and eclipses.** Render a shadow map from the Sun, or test in the shader whether the Moon blocks the Sun.
6. **Spacecraft.** Add a probe such as Voyager 1 or a Mars mission that flies along a path between two planets, with its own label and info panel.
7. **A single .exe.** Package the app for friends who do not have Python, with Panda3D's own [`build_apps`](https://docs.panda3d.org/1.10/python/distribution/index) tool or [PyInstaller](https://pyinstaller.org/). Remember to include the `assets` folder.

Run the tests after a change (they open no window):

```bash
python -m unittest discover tests
```

To repaint the textures, install `requirements-dev.txt` and run `python tools/make_textures.py`.

## Browser version (Three.js)

The first version of this project is a web page built with Three.js r170. It has the same features and also works on phones and tablets.

![The browser version showing Saturn](docs/web-screenshot.png)

It is fully offline: three.js is stored in `web/vendor/three/` (MIT licence) and the page loads nothing from the internet. Browsers block JavaScript modules on `file://` pages, so serve the folder with the small included server:

```bash
python web/serve.py
```

This opens <http://127.0.0.1:8000> in your browser. The address is your own computer, not the internet. Use `python web/serve.py 9000` for another port, or `--no-browser` to skip opening a browser. `index.html#saturn` opens with Saturn selected. The code is in `web/js/` (`main.js` scene and camera, `data.js` facts, `textures.js` procedural textures, `ui.js` controls).

## Data sources and credits

- Orbital elements: E. M. Standish, *Keplerian Elements for Approximate Positions of the Major Planets*, NASA JPL Solar System Dynamics.
- Physical data: NASA Goddard *Planetary Fact Sheet* (values rounded).
- [Ursina](https://www.ursinaengine.org/) (MIT) and [Panda3D](https://www.panda3d.org/) (BSD) for the desktop app; [Three.js](https://threejs.org/) (MIT) for the browser version.

Positions are approximate (circular orbits, no perturbations). The model is good for learning and visualising, not for navigation or astronomy work.

## License

[MIT](LICENSE) © 2026 Mezba1565. The bundled three.js keeps its own MIT licence in [`web/vendor/three/LICENSE`](web/vendor/three/LICENSE).
