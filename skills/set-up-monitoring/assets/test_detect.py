"""Run with: python3 -m unittest test_detect"""
import unittest

from detect import detect

CONFIG = {"direction": "up", "baseline_readings": 720, "minimum_readings": 48, "sigma_floor": 0.01}
NORMAL = [1.0, 1.2] * 60  # mean 1.1, sigma about 0.1
QUIET = [1.0, 1.2, 1.0, 1.2, 1.0, 1.2, 1.0]


def tier(*recent, **changes):
    return detect(NORMAL + list(recent), {**CONFIG, **changes})[0]


class DetectTest(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(tier(*QUIET, 1.1), 0)

    def test_one_two_and_three_sigma(self):
        self.assertEqual(tier(*QUIET, 1.22), 1)
        self.assertEqual(tier(*QUIET, 1.35), 2)
        self.assertEqual(tier(*QUIET, 1.6), 3)

    def test_drift_beyond_one_sigma(self):
        self.assertEqual(tier(1.0, 1.0, 1.0, 1.25, 1.25, 1.25, 1.25, 1.1), 2)

    def test_drift_on_one_side(self):
        self.assertEqual(tier(*[1.13] * 8), 2)

    def test_low_is_bad(self):
        self.assertEqual(tier(*QUIET, 0.5, direction="down"), 3)
        self.assertEqual(tier(*QUIET, 0.5), 0)

    def test_flat_metric_uses_the_floor(self):
        self.assertEqual(detect([0.0] * 107 + [0.005], CONFIG)[0], 0)

    def test_too_little_history(self):
        self.assertEqual(detect([1.0] * 20 + [99.0], CONFIG)[0], 0)


if __name__ == "__main__":
    unittest.main()
