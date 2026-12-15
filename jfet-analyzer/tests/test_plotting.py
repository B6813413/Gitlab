import os
import tempfile
import unittest

from src.plotting import save_transfer_plot, XLABEL, YLABEL


class TestPlotting(unittest.TestCase):
    def test_axis_labels_and_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "curve.png")
            fig = save_transfer_plot(
                [(-4.0, 0.0), (-2.0, 2.0), (0.0, 8.0)], path
            )
            self.assertEqual(fig.axes[0].get_xlabel(), XLABEL)
            self.assertEqual(fig.axes[0].get_ylabel(), YLABEL)
            self.assertTrue(os.path.getsize(path) > 0)


if __name__ == "__main__":
    unittest.main()
