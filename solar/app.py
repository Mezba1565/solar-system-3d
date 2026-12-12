"""The desktop app: scene, simulation clock, camera, picking, labels and user interface."""
from __future__ import annotations

import math
import textwrap
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from panda3d.core import ColorBlendAttrib, Filename, Point3, Point4, SamplerState, TransparencyAttrib
from ursina import Button, Entity, Quad, Text, Texture, Ursina, Vec2, Vec3, application, camera, color, mouse, scene, window
from ursina.shaders.unlit_shader import unlit_shader

from . import data, meshes, orbits
from .shaders import sunlit_shader

ROOT = Path(__file__).resolve().parent.parent
TEXTURES = ROOT / "assets" / "textures"
ICON = ROOT / "assets" / "icon.ico"
SCREENSHOT_DIR = ROOT / "screenshots"

OVERVIEW_POSITION = Vec3(0, 115, -235)
OVERVIEW_TARGET = Vec3(0, 0, 0)
VERTICAL_FOV = 50
MIN_DISTANCE, MAX_DISTANCE = 5, 1400
MOON_LABEL_MAX_DISTANCE = 70     # hide "Moon" when zoomed out, where it would overlap "Earth"
CLICK_TOLERANCE_PX = 14

ACCENT = color.hex("#6cb4ff")
PANEL = color.rgba(0.05, 0.06, 0.09, 0.80)
BUTTON = color.rgba(1, 1, 1, 0.07)
BUTTON_HOVER = color.rgba(1, 1, 1, 0.16)
BUTTON_ACTIVE = color.rgba(0.42, 0.70, 1.0, 0.35)
MUTED = color.rgba(0.70, 0.72, 0.78, 1)

HELP = ("Left-drag: rotate   Right-drag: pan   Scroll: zoom   Click a planet: fly to it   "
        "Space: pause   0-8: select   O: orbits   L: labels   +/-: speed   Esc: overview   "
        "F11: full screen   F12: screenshot")


@dataclass
class Options:
    body: str | None = None
    start_days: float | None = None
    speed_index: int = data.DEFAULT_SPEED_INDEX
    paused: bool = False
    labels: bool = True
    orbits: bool = True
    fullscreen: bool = False
    size: tuple[int, int] | None = None
    screenshot: Path | None = None
    headless: bool = False          # offscreen buffer without a mouse (screenshots and tests)


@dataclass(eq=False)
class Body:
    info: data.BodyInfo
    key: str | None
    radius: float
    view_distance: float
    anchor: Entity
    spin: Entity
    tilt: Entity | None = None
    clouds: Entity | None = None
    label: Button | None = None
    nav_button: Button | None = None
    extra: dict = field(default_factory=dict)


def load_texture(name: str, repeat_u: bool = True) -> Texture:
    path = TEXTURES / name
    if not path.is_file():
        raise SystemExit(f"Missing texture: {path}\nRun:  python tools/make_textures.py")
    tex = Texture(path)
    t = tex._texture
    t.set_minfilter(SamplerState.FT_linear_mipmap_linear)
    t.set_magfilter(SamplerState.FT_linear)
    t.set_anisotropic_degree(4)
    t.set_wrap_u(SamplerState.WM_repeat if repeat_u else SamplerState.WM_clamp)
    t.set_wrap_v(SamplerState.WM_clamp)
    return tex


def make_transparent(entity: Entity, additive: bool = False) -> None:
    entity.set_transparency(TransparencyAttrib.M_alpha)
    entity.set_depth_write(False)
    if additive:
        entity.set_attrib(ColorBlendAttrib.make(ColorBlendAttrib.M_add, ColorBlendAttrib.O_incoming_alpha,
                                                ColorBlendAttrib.O_one))


def ease_in_out_cubic(t: float) -> float:
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


# =============================================================================
class SolarSystem(Entity):
    """Owns the scene and runs every frame (Ursina calls update() and input())."""

    def __init__(self, options: Options):
        super().__init__()
        self.options = options
        self.headless = options.headless or options.screenshot is not None
        self.sim_days = options.start_days if options.start_days is not None else orbits.days_since_j2000()
        self.speed_index = options.speed_index
        self.paused = options.paused
        self.labels_on = options.labels
        self.orbits_on = options.orbits
        self.selected: Body | None = None
        self.bodies: list[Body] = []
        self.orbit_lines: list[Entity] = []

        # Camera state (an orbit camera around `target`), flights and follow mode.
        self.cam_pos = Vec3(OVERVIEW_POSITION)
        self.target = Vec3(OVERVIEW_TARGET)
        self.min_distance = MIN_DISTANCE
        self.flight: dict | None = None
        self.follow: dict | None = None
        self.drag: str | None = None
        self.drag_start = Vec2(0, 0)
        self.drag_moved = 0.0
        self.last_mouse = Vec2(0, 0)
        self.spin_velocity = Vec2(0, 0)    # rotation inertia after a drag (rad/s)
        self.aspect = None
        self.last_date_text = ""
        self.toast_until = 0.0
        self.frames = 0

        build_start = time.perf_counter()
        self.build_scene()
        self.build_ui()
        print(f"Scene built in {(time.perf_counter() - build_start) * 1000:.0f} ms")

        self.set_speed(self.speed_index)
        self.set_paused(self.paused)
        self.set_orbits(self.orbits_on)
        self.set_labels(self.labels_on)
        self.update_bodies(0)
        self.apply_camera()
        if options.body:
            self.select(self.body_by_id(options.body), instant=True)

    # ------------------------------------------------------------- scene --
    def build_scene(self) -> None:
        window.color = color.black
        camera.clip_plane_near = 0.1
        camera.clip_plane_far = 6000

        # The Sun: unlit (it is the light source), with an additive glow that always faces the camera.
        sun_anchor = Entity()
        sun_spin = Entity(parent=sun_anchor, model=meshes.uv_sphere(), texture=load_texture("sun.jpg"),
                          scale=orbits.SUN_RADIUS, shader=unlit_shader)
        glow = Entity(parent=sun_anchor, model="quad", texture=load_texture("sun_glow.png", repeat_u=False),
                      scale=orbits.SUN_RADIUS * 6, billboard=True, color=color.rgba(1, 0.85, 0.63, 1),
                      shader=unlit_shader)
        make_transparent(glow, additive=True)
        sun = Body(data.SUN, "0", orbits.SUN_RADIUS, orbits.SUN_RADIUS * 4.5, sun_anchor, sun_spin)
        self.bodies.append(sun)

        for index, info in enumerate(data.PLANETS, start=1):
            self.bodies.append(self.make_planet(info, str(index)))
        earth = self.body_by_id("earth")
        moon = self.make_moon(earth)
        self.bodies.insert(self.bodies.index(earth) + 1, moon)   # list the Moon right after Earth

        self.belt = Entity(model=meshes.asteroid_belt(), color=color.hex("#8a8178"), shader=sunlit_shader)
        self.stars = Entity(model=meshes.starfield(), shader=unlit_shader)

    def make_planet(self, info: data.BodyInfo, key: str) -> Body:
        radius = orbits.body_radius(info.radius_km)
        orbit_color = color.hex(info.color)
        line = Entity(model=meshes.line_loop(orbits.orbit_path(info)),
                      color=color.rgba(orbit_color.r, orbit_color.g, orbit_color.b, 0.32), shader=unlit_shader)
        make_transparent(line)
        self.orbit_lines.append(line)

        anchor = Entity()
        # Axial tilt: the north pole leans towards ecliptic longitude 90° (+z), which gives
        # Earth the right seasons (northern summer in June).
        tilt = Entity(parent=anchor, rotation_x=info.tilt)
        spin = Entity(parent=tilt, model=meshes.uv_sphere(), texture=load_texture(f"{info.id}.jpg"),
                      scale=radius, shader=sunlit_shader)
        body = Body(info, key, radius, radius * 7 + 3 if info.rings else radius * 5 + 3, anchor, spin, tilt)

        if info.id == "earth":
            body.clouds = Entity(parent=tilt, model=meshes.uv_sphere(), texture=load_texture("earth_clouds.png"),
                                 scale=radius * 1.015, shader=sunlit_shader)
            make_transparent(body.clouds)
        if info.rings:
            rings = Entity(parent=tilt, model=meshes.ring(radius * orbits.RING_INNER, radius * orbits.RING_OUTER),
                           texture=load_texture("saturn_rings.png", repeat_u=False),
                           color=color.rgba(0.85, 0.85, 0.85, 1), shader=unlit_shader, double_sided=True)
            make_transparent(rings)
        return body

    def make_moon(self, earth: Body) -> Body:
        line = Entity(parent=earth.anchor, model=meshes.line_loop(orbits.moon_path()),
                      color=color.rgba(0.74, 0.74, 0.74, 0.25), shader=unlit_shader)
        make_transparent(line)
        self.orbit_lines.append(line)
        anchor = Entity()
        spin = Entity(parent=anchor, model=meshes.uv_sphere(48, 24), texture=load_texture("moon.jpg"),
                      scale=orbits.MOON_RADIUS, shader=sunlit_shader)
        return Body(data.MOON, None, orbits.MOON_RADIUS, 4, anchor, spin, extra={"earth": earth})

    def body_by_id(self, body_id: str) -> Body:
        for b in self.bodies:
            if b.info.id == body_id:
                return b
        raise KeyError(body_id)

    # ------------------------------------------------------------- update --
    def update_bodies(self, dt: float) -> None:
        days = self.sim_days
        rate = 0 if self.paused else data.SPEEDS[self.speed_index][1]
        for b in self.bodies:
            if b.info.a is not None:
                b.anchor.position = orbits.planet_position(b.info, days)
        moon = self.body_by_id("moon")
        earth = moon.extra["earth"]
        moon.anchor.position = earth.anchor.position + Vec3(*orbits.moon_offset(days))
        moon.spin.look_at(earth.anchor)                     # tidally locked: one face towards Earth
        self.belt.rotation_y = -(days / orbits.BELT_PERIOD_DAYS) * 360

        for b in self.bodies:
            if b is moon:
                continue
            rad_per_second = rate * (24 / b.info.day_hours) * math.tau
            step = math.degrees(min(rad_per_second, orbits.MAX_SPIN)) * dt
            b.spin.rotation_y -= step                       # anticlockwise seen from the north pole
            if b.clouds:
                b.clouds.rotation_y -= step * 1.08

    def update(self) -> None:
        dt = min(getattr(time, "dt", 0.016), 0.1)           # clamp so a stall doesn't make the planets jump
        if self.options.screenshot:
            dt = 0.0                                         # a screenshot shows exactly the requested date
        if not self.paused:
            self.sim_days = orbits.clamp_days(self.sim_days + dt * data.SPEEDS[self.speed_index][1])
        if window.aspect_ratio != self.aspect:
            self.layout()
        self.update_bodies(dt)
        self.update_camera(dt)
        self.update_labels()
        text = orbits.format_date(self.sim_days)
        if text != self.last_date_text:
            self.date_text.text = text
            self.last_date_text = text
        if self.toast.enabled and time.time() > self.toast_until:
            self.toast.enabled = False

        self.frames += 1
        if self.options.screenshot and self.frames == 4:
            self.save_screenshot(self.options.screenshot)
            application.quit()

    # ------------------------------------------------------------- camera --
    def apply_camera(self) -> None:
        camera.position = self.cam_pos
        camera.look_at(self.target)

    def select(self, body: Body, instant: bool = False) -> None:
        self.selected = body
        self.show_info(body)
        for b in self.bodies:
            b.nav_button.color = BUTTON_ACTIVE if b is body else BUTTON
            b.label.color = color.rgba(0.42, 0.70, 1.0, 0.85) if b is body else color.rgba(0.04, 0.05, 0.08, 0.6)

        # Keep the current viewing direction, but always look a little from above.
        direction = self.cam_pos - self.target
        direction = direction.normalized() if direction.length() > 1e-6 else Vec3(0, 0.4, -1).normalized()
        if direction.y < 0.25:
            direction = Vec3(direction.x, 0.25, direction.z).normalized()
        if body.info.rings and body.tilt:
            # Lean towards the ring plane's normal so the rings are seen open, not edge-on.
            direction = (direction + body.tilt.up * 1.2).normalized()
        self.min_distance = body.radius * 1.5 + 0.3
        if instant:
            self.target = Vec3(body.anchor.world_position)
            self.cam_pos = self.target + direction * body.view_distance
            self.flight = None
            self.follow = {"body": body, "last": Vec3(self.target)}
            self.apply_camera()
        else:
            self.follow = None
            self.flight = {"t": 0.0, "duration": 1.4, "body": body, "dir": direction, "distance": body.view_distance,
                           "from_pos": Vec3(self.cam_pos), "from_target": Vec3(self.target)}

    def overview(self) -> None:
        self.selected = None
        self.info.enabled = False
        for b in self.bodies:
            b.nav_button.color = BUTTON
            b.label.color = color.rgba(0.04, 0.05, 0.08, 0.6)
        self.min_distance = MIN_DISTANCE
        self.follow = None
        self.flight = {"t": 0.0, "duration": 1.6, "body": None,
                       "from_pos": Vec3(self.cam_pos), "from_target": Vec3(self.target)}

    def update_camera(self, dt: float) -> None:
        if self.flight:
            f = self.flight
            f["t"] = min(1.0, f["t"] + dt / f["duration"])
            e = ease_in_out_cubic(f["t"])
            if f["body"]:
                to_target = Vec3(f["body"].anchor.world_position)
                to_pos = to_target + f["dir"] * f["distance"]
            else:
                to_target, to_pos = OVERVIEW_TARGET, OVERVIEW_POSITION
            self.target = f["from_target"] + (to_target - f["from_target"]) * e
            self.cam_pos = f["from_pos"] + (to_pos - f["from_pos"]) * e
            if f["t"] >= 1:
                self.follow = {"body": f["body"], "last": Vec3(to_target)} if f["body"] else None
                self.flight = None
        elif self.follow:
            # Move camera and target by however far the body moved, so you can still orbit
            # and zoom around it while it travels along its orbit.
            now = Vec3(self.follow["body"].anchor.world_position)
            delta = now - self.follow["last"]
            self.cam_pos += delta
            self.target += delta
            self.follow["last"] = now

        # Mouse: rotate (left), pan (right); keep a little inertia after a rotation drag.
        mouse_pos = Vec2(0, 0) if self.headless else Vec2(mouse.x, mouse.y)
        if self.drag:
            delta = mouse_pos - self.last_mouse
            self.drag_moved += delta.length()
            if self.drag == "rotate" and self.drag_moved * window.size[1] > 3:
                self.rotate(delta.x * math.tau, delta.y * math.tau)
                if dt > 0:
                    self.spin_velocity = Vec2(delta.x * math.tau / dt, delta.y * math.tau / dt)
            elif self.drag == "pan":
                self.pan(delta.x, delta.y)
        elif self.spin_velocity.length() > 1e-3:
            self.rotate(self.spin_velocity.x * dt, self.spin_velocity.y * dt)
            self.spin_velocity *= math.exp(-dt * 7)
        self.last_mouse = mouse_pos
        self.apply_camera()

    def rotate(self, d_yaw: float, d_pitch: float) -> None:
        offset = self.cam_pos - self.target
        r = offset.length()
        if r < 1e-6:
            return
        yaw = math.atan2(offset.x, offset.z) + d_yaw
        polar = math.acos(max(-1.0, min(1.0, offset.y / r))) + d_pitch
        polar = max(0.02, min(math.pi - 0.02, polar))
        self.cam_pos = self.target + Vec3(r * math.sin(polar) * math.sin(yaw), r * math.cos(polar),
                                          r * math.sin(polar) * math.cos(yaw))

    def zoom(self, factor: float) -> None:
        offset = self.cam_pos - self.target
        r = max(self.min_distance, min(MAX_DISTANCE, offset.length() * factor))
        self.cam_pos = self.target + offset.normalized() * r

    def pan(self, dx: float, dy: float) -> None:
        distance = (self.cam_pos - self.target).length()
        world_per_ui = 2 * distance * math.tan(math.radians(VERTICAL_FOV) / 2)
        move = camera.right * (-dx * world_per_ui) + camera.up * (-dy * world_per_ui)
        self.cam_pos += move
        self.target += move
        self.follow = None   # panning lets go of the body

    # ----------------------------------------------- projection & picking --
    def project(self, body: Body):
        """Screen position (UI units) and on-screen radius of a body, or None if it is behind the camera."""
        p = camera.getRelativePoint(body.anchor, Point3(0, 0, 0))
        clip = camera.lens.getProjectionMat().xform(Point4(p.x, p.y, p.z, 1))
        if clip.w <= 0.01:
            return None
        ndc_x, ndc_y = clip.x / clip.w, clip.y / clip.w
        half_tan = math.tan(math.radians(camera.lens.get_vfov()) / 2)
        screen_radius = 0.5 * body.radius / (clip.w * half_tan)   # clip.w is the depth in front of the camera
        return Vec2(ndc_x * window.aspect_ratio / 2, ndc_y / 2), screen_radius, p.length()

    def pick(self, at: Vec2) -> Body | None:
        tolerance = CLICK_TOLERANCE_PX / window.size[1]
        best, best_score = None, float("inf")
        for b in self.bodies:
            projected = self.project(b)
            if not projected:
                continue
            pos, radius, _ = projected
            score = (pos - at).length() - radius
            if score < tolerance and score < best_score:
                best, best_score = b, score
        return best

    def update_labels(self) -> None:
        earth = self.body_by_id("earth")
        moon_near = (camera.world_position - earth.anchor.world_position).length() < MOON_LABEL_MAX_DISTANCE
        for b in self.bodies:
            projected = self.project(b) if self.labels_on else None
            visible = projected is not None and (b.info.id != "moon" or moon_near)
            if visible:
                pos, radius, _ = projected
                visible = abs(pos.x) < window.aspect_ratio / 2 + 0.1 and abs(pos.y) < 0.6
            b.label.enabled = visible
            if visible:
                b.label.position = (pos.x, pos.y + min(radius, 0.4) + 0.022, 0.5)

    # ---------------------------------------------------------------- UI --
    def button(self, parent, text, x, y, w, h=0.036, on_click=None, text_size=0.78) -> Button:
        return Button(parent=parent, text=text, text_size=text_size, position=(x + w / 2, y - h / 2, -0.01),
                      scale=(w, h), radius=0.25, color=BUTTON, highlight_color=BUTTON_HOVER,
                      pressed_color=BUTTON_ACTIVE, on_click=on_click)

    @staticmethod
    def panel(parent, w, h) -> Entity:
        return Entity(parent=parent, model=Quad(radius=0.012 / h, aspect=w / h), color=PANEL, origin=(-0.5, 0.5),
                      scale=(w, h), z=0.05, collider="box")

    def build_ui(self) -> None:
        # HUD: date, play/pause, speed, toggles.
        self.hud = Entity(parent=camera.ui)
        self.panel(self.hud, 0.44, 0.165)
        Text(parent=self.hud, text="3D SOLAR SYSTEM", position=(0.02, -0.018, -0.01), origin=(-0.5, 0.5),
             scale=0.7, color=MUTED)
        self.date_text = Text(parent=self.hud, text="", position=(0.02, -0.042, -0.01), origin=(-0.5, 0.5),
                              scale=1.05)
        y = -0.083
        self.play_button = self.button(self.hud, "Pause", 0.02, y, 0.1, on_click=self.toggle_pause)
        self.button(self.hud, "-", 0.13, y, 0.04, on_click=lambda: self.set_speed(self.speed_index - 1), text_size=1)
        self.speed_text = Text(parent=self.hud, text="", position=(0.255, y - 0.018, -0.01), origin=(0, 0), scale=0.85)
        self.button(self.hud, "+", 0.38, y, 0.04, on_click=lambda: self.set_speed(self.speed_index + 1), text_size=1)
        y = -0.125
        self.orbits_button = self.button(self.hud, "", 0.02, y, 0.1, on_click=lambda: self.set_orbits(not self.orbits_on))
        self.labels_button = self.button(self.hud, "", 0.13, y, 0.1, on_click=lambda: self.set_labels(not self.labels_on))
        self.button(self.hud, "Today", 0.24, y, 0.08, on_click=self.today)
        self.button(self.hud, "Overview", 0.33, y, 0.09, on_click=self.overview)

        # Body list.
        self.nav = Entity(parent=camera.ui)
        bw, bh, gap = 0.2, 0.031, 0.006
        self.panel(self.nav, bw + 0.03, len(self.bodies) * (bh + gap) + 0.024)
        for i, b in enumerate(self.bodies):
            indent = 0.018 if b.info.parent else 0.0
            y = -0.012 - i * (bh + gap)
            w = bw - indent
            btn = self.button(self.nav, b.info.name, 0.015 + indent, y, w, bh, on_click=lambda b=b: self.select(b),
                              text_size=0.78)
            btn.text_entity.origin = (-0.5, 0)
            btn.text_entity.x = -0.5 + 0.034 / w
            Entity(parent=self.nav, model="circle", color=color.hex(b.info.color), scale=0.013,
                   position=(0.015 + indent + 0.016, y - bh / 2, -0.02))
            if b.key is not None:
                Text(parent=self.nav, text=b.key, origin=(0.5, 0), position=(0.015 + bw - 0.012, y - bh / 2, -0.02),
                     scale=0.7, color=MUTED)
            b.nav_button = btn

        # Info panel for the selected body.
        self.info = Entity(parent=camera.ui, enabled=False)
        self.info_w = 0.47
        self.info_bg = self.panel(self.info, self.info_w, 0.5)
        self.info_name = Text(parent=self.info, position=(0.025, -0.022, -0.01), origin=(-0.5, 0.5), scale=1.7)
        self.info_type = Text(parent=self.info, position=(0.025, -0.07, -0.01), origin=(-0.5, 0.5), scale=0.8,
                              color=ACCENT)
        self.info_desc = Text(parent=self.info, position=(0.025, -0.102, -0.01), origin=(-0.5, 0.5), scale=0.78,
                              color=color.rgba(0.88, 0.89, 0.92, 1), line_height=1.1)
        self.fact_rows = []
        for _ in range(10):
            label = Text(parent=self.info, origin=(-0.5, 0.5), scale=0.78, color=MUTED)
            value = Text(parent=self.info, origin=(-0.5, 0.5), scale=0.78)
            self.fact_rows.append((label, value))
        self.button(self.info, "x", self.info_w - 0.05, -0.015, 0.034, 0.034, on_click=self.overview, text_size=0.9)

        # Labels next to each body (clickable).
        for b in self.bodies:
            small = b.info.parent is not None
            b.label = Button(parent=camera.ui, text=b.info.name, text_size=0.68 if small else 0.75, radius=0.5,
                             color=color.rgba(0.04, 0.05, 0.08, 0.6), highlight_color=color.rgba(0.2, 0.3, 0.45, 0.9),
                             pressed_color=BUTTON_ACTIVE, on_click=lambda b=b: self.select(b))
            b.label.fit_to_text(radius=0.5, padding=Vec2(0.022, 0.012))
            b.label.z = 0.5

        self.help_text = Text(parent=camera.ui, text=HELP, origin=(0, -0.5), scale=0.62, color=color.rgba(0.7, 0.72, 0.78, 0.8))
        self.toast = Text(parent=camera.ui, text="", origin=(0, -0.5), scale=0.9, enabled=False)
        self.layout()

    def layout(self) -> None:
        """Pin the panels to the window corners (called again when the window changes shape)."""
        self.aspect = window.aspect_ratio
        camera.fov = math.degrees(2 * math.atan(math.tan(math.radians(VERTICAL_FOV) / 2) * self.aspect))
        left, right = -self.aspect / 2, self.aspect / 2
        self.hud.position = (left + 0.02, 0.48)
        self.nav.position = (left + 0.02, 0.48 - 0.165 - 0.018)
        self.info.position = (right - 0.02 - self.info_w, 0.48)
        self.help_text.position = (0, -0.49)
        self.toast.position = (0, -0.45)

    def show_info(self, body: Body) -> None:
        info = body.info
        self.info_name.text = info.name
        self.info_type.text = info.type
        lines = textwrap.wrap(info.description, width=46)
        self.info_desc.text = "\n".join(lines)
        y = -0.102 - len(lines) * 0.0215 - 0.016
        facts = data.facts_for(info)
        for i, (label, value) in enumerate(self.fact_rows):
            if i < len(facts):
                label.text, value.text = facts[i]
                label.position = (0.025, y, -0.01)
                value.position = (0.215, y, -0.01)
                label.enabled = value.enabled = True
                y -= 0.027
            else:
                label.enabled = value.enabled = False
        height = -y + 0.012
        self.info_bg.model = Quad(radius=0.012 / height, aspect=self.info_w / height)
        self.info_bg.origin = (-0.5, 0.5)    # a new model loses the corner anchor, so set it again
        self.info_bg.scale = (self.info_w, height)
        self.info_bg.collider = "box"          # so clicks on the panel don't reach the 3D view
        self.info.enabled = True

    # ----------------------------------------------------------- actions --
    def toggle_pause(self) -> None:
        self.set_paused(not self.paused)

    def set_paused(self, paused: bool) -> None:
        self.paused = paused
        self.play_button.text = "Play" if paused else "Pause"

    def set_speed(self, index: int) -> None:
        self.speed_index = max(0, min(len(data.SPEEDS) - 1, index))
        self.speed_text.text = data.SPEEDS[self.speed_index][0]

    def set_orbits(self, on: bool) -> None:
        self.orbits_on = on
        for line in self.orbit_lines:
            line.enabled = on
        self.orbits_button.text = f"Orbits: {'on' if on else 'off'}"

    def set_labels(self, on: bool) -> None:
        self.labels_on = on
        self.labels_button.text = f"Labels: {'on' if on else 'off'}"

    def today(self) -> None:
        self.sim_days = orbits.days_since_j2000()

    def save_screenshot(self, path: Path | None = None) -> Path:
        if path is None:
            SCREENSHOT_DIR.mkdir(exist_ok=True)
            path = SCREENSHOT_DIR / f"solar-system-{datetime.now():%Y%m%d-%H%M%S}.png"
        base = application.base
        base.graphicsEngine.renderFrame()
        base.win.saveScreenshot(Filename.fromOsSpecific(str(path)))
        return path

    # ------------------------------------------------------------- input --
    def ui_under_mouse(self) -> bool:
        if self.headless:
            return False
        hovered = mouse.hovered_entity
        return hovered is not None and hovered.has_ancestor(camera.ui)

    def input(self, key: str) -> None:
        if key == "left mouse down" and not self.ui_under_mouse():
            self.drag, self.drag_moved = "rotate", 0.0
            self.drag_start = Vec2(0, 0) if self.headless else Vec2(mouse.x, mouse.y)
            self.spin_velocity = Vec2(0, 0)
        elif key == "right mouse down" and not self.ui_under_mouse():
            self.drag, self.drag_moved = "pan", 0.0
        elif key == "left mouse up":
            if self.drag == "rotate" and self.drag_moved * window.size[1] < 5 and not self.headless:
                body = self.pick(self.drag_start)
                if body:
                    self.select(body)
            self.drag = None
        elif key == "right mouse up":
            self.drag = None
        elif key == "scroll up" and not self.ui_under_mouse():
            self.zoom(0.88)
        elif key == "scroll down" and not self.ui_under_mouse():
            self.zoom(1 / 0.88)
        elif key == "space":
            self.toggle_pause()
        elif key == "escape":
            self.overview()
        elif key in "012345678" and len(key) == 1:
            body = next((b for b in self.bodies if b.key == key), None)
            if body:
                self.select(body)
        elif key == "o":
            self.set_orbits(not self.orbits_on)
        elif key == "l":
            self.set_labels(not self.labels_on)
        elif key in ("+", "=", "plus", "kp_add"):
            self.set_speed(self.speed_index + 1)
        elif key in ("-", "minus", "kp_subtract"):
            self.set_speed(self.speed_index - 1)
        elif key == "f11":
            window.fullscreen = not window.fullscreen
        elif key == "f12":
            path = self.save_screenshot()
            self.toast.text = f"Screenshot saved: {path.relative_to(ROOT).as_posix()}"
            self.toast.enabled = True
            self.toast_until = time.time() + 2.5


# =============================================================================
def run(options: Options) -> None:
    offscreen = options.screenshot is not None
    kwargs = dict(title="3D Solar System", borderless=False, development_mode=False,
                  fullscreen=options.fullscreen and not offscreen, vsync=True)
    if offscreen:
        kwargs["window_type"] = "offscreen"
        kwargs["size"] = options.size or (1600, 900)
    else:
        kwargs["icon"] = str(ICON)
        if options.size:
            kwargs["size"] = options.size
    app = Ursina(**kwargs)
    if offscreen:
        window.update_aspect_ratio()   # an offscreen buffer gets no resize event, which normally sizes the UI layer
    for name in ("fps_counter", "entity_counter", "collider_counter", "exit_button", "cog_button"):
        widget = getattr(window, name, None)
        if widget is not None:
            widget.enabled = False
    SolarSystem(options)
    app.run()
