import unittest

from src.jfet_model import (
    transfer_current,
    transfer_region,
    transfer_curve,
    validate_transfer_params,
)


class TestTransfer(unittest.TestCase):
    def test_j1_vgs_zero_is_idss(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, 0.0), 8.0, places=6)

    def test_j2_at_vp_is_cutoff(self):
        self.assertEqual(transfer_current(8.0, -4.0, -4.0), 0.0)
        self.assertEqual(transfer_region(-4.0, -4.0), "cutoff")

    def test_j3_vgs_minus_two(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, -2.0), 2.0, places=6)
        self.assertEqual(transfer_region(-4.0, -2.0), "shockley")

    def test_below_vp_is_cutoff(self):
        self.assertEqual(transfer_current(8.0, -4.0, -5.0), 0.0)

    def test_positive_vgs_rejected(self):
        with self.assertRaises(ValueError):
            transfer_current(8.0, -4.0, 0.5)

    def test_positive_vp_rejected(self):
        with self.assertRaises(ValueError):
            validate_transfer_params(8.0, 2.0)

    def test_nonpositive_idss_rejected(self):
        with self.assertRaises(ValueError):
            validate_transfer_params(0.0, -4.0)

    def test_curve_endpoints_and_length(self):
        curve = transfer_curve(8.0, -4.0, points=41)
        self.assertEqual(len(curve), 41)
        self.assertEqual(curve[0][0], -4.0)
        self.assertEqual(curve[-1][0], 0.0)
        self.assertAlmostEqual(curve[-1][1], 8.0, places=6)

    def test_non_finite_inputs_rejected(self):
        with self.assertRaises(ValueError):
            validate_transfer_params(float("nan"), -4.0)
        with self.assertRaises(ValueError):
            validate_transfer_params(8.0, float("inf"))
        with self.assertRaises(ValueError):
            transfer_current(8.0, -4.0, float("nan"))


if __name__ == "__main__":
    unittest.main()
