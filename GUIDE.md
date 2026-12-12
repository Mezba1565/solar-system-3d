# Guide: how the 3D Solar System was built, and how to use it offline

This guide has two parts. **Part 1** explains how the project was made: the tools, the structure, the
main steps and why things were done that way. **Part 2** is a step-by-step guide to installing, running
and using the app on a computer with no internet connection.

> **DIU course:** CSE-411 / CSE-412 — *Computer Graphics*, Daffodil International University.
> This project was rebuilt in 2026 with AI assistance.

Contents

- [Part 1: How it was built](#part-1-how-it-was-built)
  - [Tools](#tools)
  - [Structure](#structure)
  - [Main steps](#main-steps)
  - [Design choices](#design-choices)
- [Part 2: Install, run and use it offline](#part-2-install-run-and-use-it-offline)
  - [Step 1: Get the project](#step-1-get-the-project)
  - [Step 2: Install Python](#step-2-install-python)
  - [Step 3: Install the app's packages](#step-3-install-the-apps-packages)
  - [Step 4: Start the app](#step-4-start-the-app)
  - [Step 5: Use it](#step-5-use-it)
  - [Step 6 (optional): The browser version](#step-6-optional-the-browser-version)
  - [Troubleshooting](#troubleshooting)
  - [Changing the project](#changing-the-project)

---

## Part 1: How it was built

### Tools

| Tool | Used for |
| --- | --- |
| **Python 3** (tested with 3.14 on Windows 11) | The language of the desktop app, the texture painter and the tests. |
| **[Ursina](https://www.ursinaengine.org/) 8.3** | A small Python game engine: window, camera, entities, input, text and buttons. |
| **[Panda3D](https://www.panda3d.org/) 1.10** | The 3D engine under Ursina. It draws with OpenGL and comes as a normal `pip` package with no compiler needed. |
| **GLSL** (OpenGL Shading Language) | One short shader that lights the planets from the Sun. |
| **NumPy and Pillow** | Painting the planet textures and saving them as image files (development only). |
| **unittest** (Python standard library) | Tests for the orbit maths and for the app's controls. |
| **Three.js r170**, HTML, CSS, JavaScript | The first, browser-based version, still kept in `web/`. |
| **Git and GitHub** | Version control and hosting of the source code. |

### Structure

```
solar-system-3d/
├── solar_system.py        # entry point: reads the command-line options, then starts the app
├── solar/
│   ├── data.py            # facts and orbital elements for the Sun, 8 planets and the Moon
│   ├── orbits.py          # date handling, orbit positions, scale functions
│   ├── meshes.py          # sphere, ring, orbit lines, asteroid belt and starfield, built in code
│   ├── shaders.py         # the GLSL "lit by the Sun" shader
│   └── app.py             # the scene, camera, picking, labels, on-screen panels and input
├── assets/textures/       # finished planet textures (JPG/PNG) and assets/icon.ico
├── tools/make_textures.py # paints the textures (only needed to change them)
├── tests/                 # test_orbits.py (maths) and test_app.py (the real app, no window)
├── web/                   # the browser version, with three.js stored in web/vendor/three/
├── docs/                  # screenshots for the README
├── setup.bat, run.bat     # one-click install and start on Windows
└── requirements.txt       # the one package to install: ursina (it brings Panda3D)
```

The code is split so that each file has one job. `data.py` and `orbits.py` do not use the 3D engine
at all, so they can be tested quickly and reused in other programs. Only `app.py`, `meshes.py` and
`shaders.py` depend on Ursina.

### Main steps

1. **Browser version first.** The project started as a web page with Three.js (now in `web/`). That
   version settled the features: real orbit timing, the fly-to and follow camera, the info panel,
   labels, time controls and keyboard shortcuts.
2. **Choosing a desktop engine.** To run with no browser and no internet, the app was rebuilt in
   Python with Ursina. Python was already the language used for the course tools, and Ursina installs
   with a single `pip` command on Windows, macOS and Linux.
3. **Porting the data and maths.** The planet facts and the orbit formulas were moved from JavaScript
   to `solar/data.py` and `solar/orbits.py`. Three.js uses right-handed coordinates and Ursina uses
   left-handed ones, so every position is mirrored on the z axis (`(x, y, z)` becomes `(x, y, −z)`).
   This keeps the planets moving anticlockwise when seen from above, as they do in reality.
4. **Baking the textures.** The browser version paints every planet with 3D noise each time the page
   loads. For the desktop app the same painters were ported to NumPy, with the same random seeds, in
   `tools/make_textures.py`. They run once and save image files into `assets/textures/`. The app
   just loads those files, so it starts fast and does not need NumPy.
5. **Building the meshes.** `meshes.py` creates the geometry in code: a 64 × 32 UV sphere with
   normals, a flat ring for Saturn, line loops for the orbits, 1,600 small octahedra for the asteroid
   belt and 7,000 coloured points for the stars.
6. **Lighting.** A small GLSL shader (`shaders.py`) works out, for every pixel, how much it faces the
   Sun (Lambert shading), plus a little ambient light so the night side is not pure black. The Sun,
   its glow, the rings and the orbit lines are drawn without lighting.
7. **The scene graph.** Each planet is a chain of three entities: an *anchor* that moves along the
   orbit, a *tilt* entity for the axial tilt, and the spinning sphere. Earth's clouds and Saturn's
   rings hang off the same chain. The Moon's orbit is attached to Earth's anchor, so it travels with
   Earth.
8. **The camera.** A spherical "orbit" camera with zoom, pan and a little inertia. Selecting a body
   starts a smooth flight (cubic ease-in-out), then a follow mode moves the camera along with the
   planet.
9. **Picking and labels.** Each body's centre is projected onto the screen with the camera's
   projection matrix. A click selects the body whose projected disc (plus a 14-pixel margin) is
   nearest, so even tiny planets are easy to hit. The same projection places the name labels.
10. **User interface.** Ursina's `Text` and `Button` give the top-left panel (date, pause, speed,
    toggles), the list of bodies, the info panel and the help line. The layout is recalculated when
    the window changes shape.
11. **Command-line options and screenshots.** `solar_system.py` accepts a start body, date, speed
    and window options. `--screenshot` renders one frame into an offscreen buffer, saves it and exits.
    That was used to check every view and to make the README pictures.
12. **Testing.** `tests/test_orbits.py` checks the maths against real events, for example Earth's
    position at the March 2026 equinox and the Moon at the 12 August 2026 solar eclipse.
    `tests/test_app.py` starts the real app without a window and presses its controls: number keys,
    Escape, clicks on planets, zoom limits, toggles, speed and F12.
13. **Offline browser version.** three.js was copied into `web/vendor/three/` and the page's import
    map was pointed at those files, so the web version needs no internet either.

### Design choices

| Choice | Why |
| --- | --- |
| **Ursina / Panda3D** rather than Unity, Godot or Electron | Installs with `pip`, no large editor to download, and the whole project stays readable Python. Electron would still be a browser inside a window. |
| **Circular orbits** with each planet's real period, inclination and starting angle | Simple enough to explain in a lab report and accurate to a few degrees, which is plenty for a visual model. Elliptical orbits are listed as an extension in the README. |
| **Compressed scale**: distance `12 + 28·√a`, radius `(r / r_Earth)^0.55` | At true scale the planets would be smaller than a pixel. The square root keeps the inner planets apart while Neptune still fits on screen. |
| **Textures baked to files** | Painting them takes about 25 seconds in NumPy. Baking once keeps start-up quick, and anyone can replace a file with a real NASA map without touching the code. |
| **Own shader** instead of Ursina's built-in lights | The light must come from the Sun's position at the centre, not from one fixed direction, so each planet is lit on the side that faces the Sun. |
| **Screen-space picking** instead of 3D colliders | Small, far planets stay clickable, and the rule is the same as in the browser version. |
| **Time step clamped to 0.1 s per frame** | If the computer stalls for a moment, the planets do not jump. |
| **Everything offline** | No fonts, maps or libraries are fetched at run time. The only internet step is the one-time `pip install`, and even that can be done from a USB stick (see Step 3). |

---

## Part 2: Install, run and use it offline

You need a Windows, macOS or Linux computer with a graphics card that supports OpenGL 3 (almost any
computer from the last ten years). The examples use Windows; on macOS or Linux, use the commands
marked *any system*.

### Step 1: Get the project

Choose one:

- **With Git:** `git clone https://github.com/Mezba1565/solar-system-3d.git`
- **Without Git:** on the GitHub page click **Code → Download ZIP**, then unzip it.
- **No internet on the target computer:** do either of the above on a computer that is online, then
  copy the folder over with a USB stick.

### Step 2: Install Python

1. Install **Python 3.12 or newer** (Ursina 8.3 does not install on older versions) from [python.org](https://www.python.org/downloads/). For a
   computer with no internet, download the installer on another computer and copy it over.
2. On Windows, tick **"Add python.exe to PATH"** on the first screen of the installer.
3. Check it: open a terminal (PowerShell on Windows) and run `python --version`.

### Step 3: Install the app's packages

This is done **once**. It installs Ursina and Panda3D (about 80 MB) into a private folder called
`.venv` inside the project, so nothing else on the computer is changed.

**Option A: the computer is online for a few minutes.**

- *Windows:* double-click **`setup.bat`** in the project folder and wait for "Done".
- *Any system:*

  ```bash
  cd solar-system-3d
  python -m venv .venv
  # Windows:      .venv\Scripts\activate
  # macOS/Linux:  source .venv/bin/activate
  pip install -r requirements.txt
  ```

**Option B: the computer never goes online.**

1. On an online computer with the **same operating system and the same Python version**, open a
   terminal in the project folder and run:

   ```bash
   pip download -r requirements.txt -d wheels
   ```

   This saves the packages as files into a new `wheels` folder.
2. Copy the whole project folder, including `wheels`, to the offline computer.
3. *Windows:* double-click **`setup.bat`**. It sees the `wheels` folder and installs from it without
   using the internet.
   *Any system:* create and activate `.venv` as in Option A, then run
   `pip install --no-index --find-links wheels -r requirements.txt`.

### Step 4: Start the app

- *Windows:* double-click **`run.bat`**.
- *Any system:* activate `.venv` (see Step 3), then run `python solar_system.py`.

A window titled **3D Solar System** opens, showing today's positions of the planets. You can switch
Wi-Fi off: the app never uses the network.

Start options (add them after `run.bat` or after `python solar_system.py`):

| Example | What it does |
| --- | --- |
| `saturn` | Start zoomed in on Saturn (also `sun`, `mercury`, `venus`, `earth`, `moon`, `mars`, `jupiter`, `uranus`, `neptune`). |
| `--date 2026-08-12` | Start on another date (UTC). `"2026-08-12 17:37"` also sets the time. |
| `--speed 6` | Start at 1 year per second (0 = real time … 6 = 1 year/s; the default is 3 = 1 week/s). |
| `--paused` | Start with time stopped. |
| `--no-labels`, `--no-orbits` | Hide the names or the orbit lines. |
| `--fullscreen`, `--size 1280x720` | Full screen, or a set window size. |
| `--screenshot mars.png` | Save one picture and exit, without opening a window. |
| `--help` | List all options. |

For example, `run.bat earth --date "2026-08-12 17:37" --paused` shows Earth and the Moon at the
moment of the 2026 total solar eclipse.

### Step 5: Use it

**Look around**

- **Left-drag** to rotate, **right-drag** to pan, **scroll** to zoom.
- Press **Esc** or click **Overview** to return to the view of the whole system.

**Visit a planet**

- Click the planet itself, its name label, or its button in the list on the left.
- Or press a number: **0** for the Sun, **1–8** for Mercury to Neptune. The Moon is in the list under
  Earth.
- The camera flies there and then follows the planet along its orbit. The panel on the right shows
  its facts. Close it with its **x** button or press **Esc**.

**Control time**

- **Space** or the **Pause / Play** button stops and starts time.
- **+** and **−** (or the buttons) change the speed, from real time up to 1 year per second.
- **Today** jumps back to the current date and time. The date is always shown at the top left.

**Other keys**

| Key | Action |
| --- | --- |
| `O` | Show or hide the orbit lines |
| `L` | Show or hide the name labels |
| `F11` | Full screen on or off |
| `F12` | Save a screenshot into the `screenshots` folder |

**Ideas for a lab demo or report**

- Set the speed to 1 year per second and watch Mercury lap the outer planets.
- Run `run.bat earth --date "2026-08-12 17:37" --paused`: the Moon sits between Earth and the Sun (a
  solar eclipse). Compare it with `--date "2026-03-03 11:38"` (a lunar eclipse, the Moon behind Earth).
- Fly to Uranus and notice that it spins on its side (98° tilt).
- Use F12 screenshots in your report.

### Step 6 (optional): The browser version

The original Three.js version is in `web/`. It also works with no internet, because three.js is stored
in `web/vendor/three/`.

1. Open a terminal in the project folder.
2. Run `python web/serve.py`. It needs no extra packages.
3. Your browser opens `http://127.0.0.1:8000`. That address is your own computer, not the internet.
4. Press **Ctrl+C** in the terminal to stop it.

A simple double-click on `web/index.html` does **not** work, because browsers block JavaScript
modules on `file://` pages. `serve.py` is there for that reason.

### Troubleshooting

| Problem | What to do |
| --- | --- |
| `setup.bat` says *Python 3 was not found* | Install Python (Step 2) with "Add python.exe to PATH" ticked, then run `setup.bat` again. |
| *No matching distribution found for ursina==8.3.0* | Your Python is older than 3.12. Install a newer Python, delete the `.venv` folder and run `setup.bat` again. |
| `run.bat` says *The app is not installed yet* | Run `setup.bat` first (Step 3). |
| *No module named 'ursina'* | The `.venv` is not active. Use `run.bat`, or activate `.venv` before `python solar_system.py`. |
| *No matching distribution found* when installing from `wheels` | The wheels were downloaded with a different Python version or operating system. Download them again on a matching computer. |
| The window is black or shows shader errors | Update the graphics driver. On a very old computer the card may not support OpenGL 3. |
| The window is too large or too small | Use `--size 1280x720`, or press F11 for full screen. |
| `web/serve.py` says the address is in use | Another program uses port 8000. Run `python web/serve.py 9000`. |

### Changing the project

- **Run the tests** after a change (no window opens): `python -m unittest discover tests`
- **Repaint the textures:** install the development packages with `pip install -r requirements-dev.txt`,
  then run `python tools/make_textures.py`. To repaint only some, name them, for example
  `python tools/make_textures.py earth mars`.
- **Use real photos:** replace a file in `assets/textures/` with an equirectangular map (twice as wide
  as it is tall) and keep the same file name.
- **Add a moon or planet:** add a `BodyInfo` in `solar/data.py`, then copy how `solar/app.py` builds the
  Moon.
- More ideas are in the README under *Develop it further*.
