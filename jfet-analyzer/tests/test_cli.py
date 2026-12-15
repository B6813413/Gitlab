import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args):
    return subprocess.run(
        [sys.executable, "jfet_cli.py", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


class TestCLI(unittest.TestCase):
    def test_transfer_output_has_units_and_idss(self):
        p = run("transfer", "--idss", "8", "--vp", "-4")
        self.assertEqual(p.returncode, 0)
        self.assertIn("VGS (V)", p.stdout)
        self.assertIn("ID (mA)", p.stdout)
        self.assertIn("8.000", p.stdout)

    def test_bias_valid_then_warning(self):
        good = run(
            "bias", "--vdd", "15", "--rd", "2", "--rs", "1",
            "--idss", "8", "--vp", "-4",
        )
        self.assertEqual(good.returncode, 0)
        self.assertIn("IDQ     = 2.000 mA", good.stdout)
        self.assertIn("VGSQ    = -2.000 V", good.stdout)
        self.assertIn("VDSQ    = 9.000 V", good.stdout)
        self.assertIn("valid", good.stdout)

        bad = run(
            "bias", "--vdd", "6", "--rd", "2", "--rs", "1",
            "--idss", "8", "--vp", "-4",
        )
        self.assertEqual(bad.returncode, 0)
        self.assertIn("WARNING - model not applicable", bad.stdout)

    def test_invalid_input_exits_nonzero(self):
        p = run("transfer", "--idss", "8", "--vp", "2")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("VP must be < 0", p.stderr)

    def test_verify_reports_all_pass(self):
        p = run("verify")
        self.assertEqual(p.returncode, 0)
        self.assertIn("6/6 cases PASS", p.stdout)

    def test_non_finite_input_exits_nonzero(self):
        p = run("transfer", "--idss", "nan", "--vp", "-4")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("finite", p.stderr)


if __name__ == "__main__":
    unittest.main()
