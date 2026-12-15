import unittest

from src.self_bias import solve_self_bias, validate_bias_params


class TestSelfBias(unittest.TestCase):
    def test_j4_q_point_units(self):
        r = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(r["vgsq_v"], -2.0, places=6)
        self.assertAlmostEqual(r["vdsq_v"], 9.0, places=6)
        self.assertTrue(r["saturation_ok"])
        self.assertEqual(r["status"], "valid")

    def test_j4_physical_root_and_not_second_root(self):
        r = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
        self.assertGreaterEqual(r["vgsq_v"], -4.0)
        self.assertLessEqual(r["vgsq_v"], 0.0)
        self.assertNotAlmostEqual(r["idq_ma"], 8.0, places=3)

    def test_j5_low_vdd_warning(self):
        r = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(r["vdsq_v"], 0.0, places=6)
        self.assertAlmostEqual(r["vds_min_v"], 2.0, places=6)
        self.assertFalse(r["saturation_ok"])
        self.assertTrue(r["status"].startswith("WARNING"))

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            solve_self_bias(0.0, 2.0, 1.0, 8.0, -4.0)
        with self.assertRaises(ValueError):
            solve_self_bias(15.0, 2.0, 0.0, 8.0, -4.0)
        with self.assertRaises(ValueError):
            validate_bias_params(15.0, -1.0, 1.0, 8.0, -4.0)

    def test_non_finite_bias_inputs_rejected(self):
        with self.assertRaises(ValueError):
            solve_self_bias(float("nan"), 2.0, 1.0, 8.0, -4.0)
        with self.assertRaises(ValueError):
            solve_self_bias(15.0, 2.0, float("inf"), 8.0, -4.0)


if __name__ == "__main__":
    unittest.main()
