import unittest
from aurixose.automation import DesktopCursorController


class DesktopCursorV17Tests(unittest.TestCase):
    def test_screen_point_accounts_for_window_chrome_and_dpi(self):
        bounds = {"x": 100, "y": 50, "width": 200, "height": 40}
        metrics = {"screenX": 20, "screenY": 30, "outerHeight": 900,
                   "innerHeight": 800, "devicePixelRatio": 1.5}
        self.assertEqual(DesktopCursorController.screen_point(bounds, metrics), (330, 300))

    def test_screen_point_defaults_to_one_to_one_dpi(self):
        bounds = {"x": 10, "y": 20, "width": 20, "height": 10}
        metrics = {"screenX": 0, "screenY": 0, "outerHeight": 100,
                   "innerHeight": 100}
        self.assertEqual(DesktopCursorController.screen_point(bounds, metrics), (20, 25))

    def test_invalid_dpi_is_clamped(self):
        bounds = {"x": 10, "y": 10, "width": 10, "height": 10}
        metrics = {"screenX": 0, "screenY": 0, "outerHeight": 100,
                   "innerHeight": 100, "devicePixelRatio": 20}
        self.assertEqual(DesktopCursorController.screen_point(bounds, metrics), (60, 60))


if __name__ == "__main__":
    unittest.main()
