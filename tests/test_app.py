"""Smoke test of the real app, rendered offscreen (no window opens).

Drives the same methods the mouse and keyboard use: selecting bodies, flights, follow mode,
overview, picking, labels, toggles, speed, zoom, rotation and the F12 screenshot.

    python -m unittest discover tests
"""
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    from ursina import Ursina, Vec3, application, window
except ImportError:  # pragma: no cover
    Ursina = None


@unittest.skipIf(Ursina is None, "ursina is not installed")
class AppSmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from solar import app as solar_app
        from solar.orbits import days_since_j2000
        cls.mod = solar_app
        cls.app = Ursina(window_type="offscreen", size=(1280, 720), development_mode=False, fullscreen=False)
        window.update_aspect_ratio()
        cls.ss = solar_app.SolarSystem(solar_app.Options(headless=True, paused=True, start_days=days_since_j2000()))
        cls.step(3)

    @staticmethod
    def step(frames=1):
        for _ in range(frames):
            application.base.taskMgr.step()

    def finish_flight(self):
        self.ss.update_camera(5.0)
        self.ss.update_camera(0.0)

    def body(self, body_id):
        return self.ss.body_by_id(body_id)

    # ------------------------------------------------------------------ tests --
    def test_scene_has_every_body(self):
        ids = [b.info.id for b in self.ss.bodies]
        self.assertEqual(ids, ["sun", "mercury", "venus", "earth", "moon", "mars", "jupiter", "saturn", "uranus", "neptune"])
        for b in self.ss.bodies:
            self.assertIsNotNone(b.label)
            self.assertIsNotNone(b.nav_button)
        self.assertEqual(len(self.ss.orbit_lines), 9)   # 8 planets + the Moon

    def test_number_keys_fly_to_each_body(self):
        for key, body_id in [("0", "sun"), ("1", "mercury"), ("3", "earth"), ("5", "jupiter"), ("6", "saturn"), ("8", "neptune")]:
            self.ss.input(key)
            self.finish_flight()
            b = self.body(body_id)
            self.assertIs(self.ss.selected, b)
            self.assertTrue(self.ss.info.enabled)
            self.assertEqual(self.ss.info_name.text, b.info.name)
            self.assertLess((self.ss.target - Vec3(b.anchor.world_position)).length(), 1e-3)
            self.assertAlmostEqual((self.ss.cam_pos - self.ss.target).length(), b.view_distance, places=3)

    def test_follow_mode_tracks_the_planet(self):
        self.ss.select(self.body("earth"), instant=True)
        before = (self.ss.cam_pos - self.ss.target).length()
        self.ss.sim_days += 30
        self.ss.update_bodies(0)
        self.ss.update_camera(0.016)
        earth = Vec3(self.body("earth").anchor.world_position)
        self.assertLess((self.ss.target - earth).length(), 1e-3)
        self.assertAlmostEqual((self.ss.cam_pos - self.ss.target).length(), before, places=3)

    def test_escape_returns_to_overview(self):
        self.ss.input("4")
        self.finish_flight()
        self.ss.input("escape")
        self.finish_flight()
        self.assertIsNone(self.ss.selected)
        self.assertFalse(self.ss.info.enabled)
        self.assertLess((self.ss.cam_pos - self.mod.OVERVIEW_POSITION).length(), 1e-3)

    def test_clicking_a_planet_on_screen_picks_it(self):
        self.ss.overview()
        self.finish_flight()
        for body_id in ("sun", "jupiter", "saturn", "uranus", "neptune"):
            b = self.body(body_id)
            pos, _, _ = self.ss.project(b)
            self.assertIs(self.ss.pick(pos), b, body_id)
        self.assertIsNone(self.ss.pick(self.mod.Vec2(0.85, -0.45)))   # empty sky

    def test_labels_and_moon_label_rule(self):
        self.ss.set_labels(True)
        self.ss.overview()
        self.finish_flight()
        self.ss.update_labels()
        self.assertTrue(self.body("saturn").label.enabled)
        self.assertFalse(self.body("moon").label.enabled)        # too far away: would overlap "Earth"
        self.ss.select(self.body("moon"), instant=True)
        self.ss.update_labels()
        self.assertTrue(self.body("moon").label.enabled)
        self.ss.input("l")
        self.ss.update_labels()
        self.assertFalse(any(b.label.enabled for b in self.ss.bodies))
        self.ss.input("l")

    def test_toggles_pause_and_speed(self):
        self.ss.input("o")
        self.assertFalse(any(line.enabled for line in self.ss.orbit_lines))
        self.ss.input("o")
        self.assertTrue(all(line.enabled for line in self.ss.orbit_lines))

        paused = self.ss.paused
        self.ss.input("space")
        self.assertEqual(self.ss.paused, not paused)
        self.assertEqual(self.ss.play_button.text, "Play" if self.ss.paused else "Pause")
        self.ss.input("space")

        for _ in range(10):
            self.ss.input("+")
        self.assertEqual(self.ss.speed_index, 6)
        self.assertEqual(self.ss.speed_text.text, "1 year / s")
        for _ in range(10):
            self.ss.input("-")
        self.assertEqual(self.ss.speed_index, 0)
        self.ss.set_speed(3)

    def test_time_advances_at_the_chosen_speed(self):
        self.ss.set_paused(False)
        self.ss.set_speed(2)                 # 1 day per second
        start = self.ss.sim_days
        time.dt = 0.05
        self.ss.update()
        self.assertAlmostEqual(self.ss.sim_days - start, 0.05, places=6)
        self.ss.set_paused(True)
        self.ss.update()
        self.assertAlmostEqual(self.ss.sim_days - start, 0.05, places=6)
        self.ss.set_speed(3)

    def test_zoom_and_rotate_limits(self):
        self.ss.overview()
        self.finish_flight()
        self.ss.zoom(1e-6)
        self.assertAlmostEqual((self.ss.cam_pos - self.ss.target).length(), self.mod.MIN_DISTANCE, places=4)
        self.ss.zoom(1e6)
        self.assertAlmostEqual((self.ss.cam_pos - self.ss.target).length(), self.mod.MAX_DISTANCE, places=2)
        self.ss.rotate(1.0, -10)              # try to go over the pole
        offset = self.ss.cam_pos - self.ss.target
        self.assertLess(offset.y / offset.length(), 1.0)
        self.assertGreater(offset.y / offset.length(), 0.99)

    def test_f12_saves_a_screenshot(self):
        before = set(self.mod.SCREENSHOT_DIR.glob("*.png")) if self.mod.SCREENSHOT_DIR.exists() else set()
        self.ss.input("f12")
        new = set(self.mod.SCREENSHOT_DIR.glob("*.png")) - before
        try:
            self.assertEqual(len(new), 1)
            self.assertGreater(next(iter(new)).stat().st_size, 10_000)
            self.assertTrue(self.ss.toast.enabled)
        finally:
            for f in new:
                f.unlink()
            if self.mod.SCREENSHOT_DIR.exists() and not any(self.mod.SCREENSHOT_DIR.iterdir()):
                self.mod.SCREENSHOT_DIR.rmdir()

    def test_frames_render_without_errors(self):
        self.step(10)


if __name__ == "__main__":
    unittest.main()
