"""openlute/outline.py and tools/fit_outline.py: the pure outline maths.
No FreeCAD anywhere."""
import importlib.util
import math
import os
import unittest

import numpy as np

from openlute.outline import OUTLINE_POLES, bspline_point, reference_outline
from openlute.params import reference_values

TOOL = os.path.join(os.path.dirname(__file__), os.pardir, "tools",
                    "fit_outline.py")


def load_tool():
    # A name other than "fit_outline", so the module doesn't run main().
    spec = importlib.util.spec_from_file_location("fit_outline_under_test", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = load_tool()


class BSpline(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(bspline_point(0.0), (0.0, 0.0))
        self.assertEqual(bspline_point(1.0), tuple(OUTLINE_POLES[-1]))

    def test_interior_matches_freecad(self):
        # checked with FreeCAD's B-spline, to 6 decimals
        for u, want in ((0.25, (0.090277, 0.867304)),
                        (0.50, (0.423631, 0.995250)),
                        (0.75, (0.721886, 0.813870))):
            p = bspline_point(u)
            self.assertAlmostEqual(p[0], want[0], delta=1e-5)
            self.assertAlmostEqual(p[1], want[1], delta=1e-5)

    def test_convex_hull(self):
        # a clamped B-spline stays inside the hull of its poles
        ys = [p[1] for p in
              (bspline_point(u) for u in np.linspace(0.0, 1.0, 501))]
        self.assertLessEqual(max(ys), max(p[1] for p in OUTLINE_POLES) + 1e-12)


class ReferenceOutline(unittest.TestCase):
    def test_shape(self):
        pts = reference_outline(1.0, 1.0)
        self.assertEqual(pts.shape, (2001, 2))
        i = pts[:, 1].argmax()
        self.assertAlmostEqual(pts[i, 1], 0.99923, delta=1e-4)
        self.assertAlmostEqual(pts[i, 0], 0.33827, delta=2e-3)

    def test_scaling(self):
        unit = reference_outline(1.0, 1.0)
        scaled = reference_outline(433.11, 145.8)
        self.assertTrue(np.allclose(scaled, unit * np.array([433.11, 145.8])))

    def test_widened_end(self):
        """`widen` moves the end out and keeps its slope and the rest of the body."""
        plain = reference_outline(433.11, 145.8)
        wide = reference_outline(433.11, 145.8, widen=6.0)
        slope = lambda p: (p[-1, 1] - p[-2, 1]) / (p[-1, 0] - p[-2, 0])
        self.assertTrue(np.allclose(plain[:, 0], wide[:, 0]))
        shift = wide[:, 1] - plain[:, 1]
        self.assertAlmostEqual(shift[-1], 6.0, delta=1e-9)
        self.assertAlmostEqual(slope(wide), slope(plain), delta=2e-3)
        self.assertGreaterEqual(np.diff(shift).min(), -1e-9)  # grows towards the neck
        self.assertLess(shift[plain[:, 0] < 200.0].max(), 0.1)
        self.assertLess(np.diff(wide[plain[:, 0] > 200.0, 1]).max(), 0)  # no bulge

    def test_end_ratio_matches_params(self):
        """params.py repeats the last pole's ratio in `body_end_widen`."""
        p = reference_values(overrides={"courses": 8})
        neck = p["neck_half_heel"] - p["neck_taper"] * (p["body_length"] - p["neck_heel_x"])
        end = reference_outline(p["soundboard_end_x"], p["soundboard_half"],
                                widen=p["body_end_widen"])[-1, 1]
        self.assertAlmostEqual(end, neck + p["body_end_lip"], delta=1e-9)


class ArcChain(unittest.TestCase):
    # fit A starting values: W 300, L 487.5, Rb 675, Rs 93.75, Rside 450
    def setUp(self):
        self.arcs = tool.arc_chain(300.0, 487.5, 675.0, 93.75, 450.0)

    def test_chain_closes(self):
        self.assertEqual(len(self.arcs), 3)
        for a, b in zip(self.arcs, self.arcs[1:]):
            gap = np.hypot(a.end[0] - b.start[0], a.end[1] - b.start[1])
            self.assertLess(gap, 1e-9)

    def test_neighbours_are_tangent(self):
        for a, b in zip(self.arcs, self.arcs[1:]):
            big, small = (a, b) if a.radius > b.radius else (b, a)
            d = np.hypot(a.centre[0] - b.centre[0], a.centre[1] - b.centre[1])
            self.assertLess(abs(d - (big.radius - small.radius)), 1e-9)

    def test_side_arc_reaches_the_end(self):
        end = self.arcs[-1].end
        self.assertAlmostEqual(end[0], 487.5, delta=1e-9)
        self.assertAlmostEqual(end[1], 0.0, delta=1e-9)
        c = self.arcs[-1].centre
        r = self.arcs[-1].radius
        self.assertAlmostEqual(math.hypot(end[0] - c[0], end[1] - c[1]), r,
                               delta=1e-9)

    def test_with_shoulder(self):
        arcs = tool.arc_chain(300.0, 487.5, 675.0, 93.75, 450.0, 150.0, 20.0)
        self.assertEqual(len(arcs), 4)
        for a, b in zip(arcs, arcs[1:]):
            gap = np.hypot(a.end[0] - b.start[0], a.end[1] - b.start[1])
            self.assertLess(gap, 1e-9)
        end = arcs[-1].end
        self.assertAlmostEqual(end[0], 487.5 - 20.0, delta=1e-9)
        self.assertAlmostEqual(end[1], 0.0, delta=1e-9)

    def test_impossible_chain_raises_value_error(self):
        # the small circle can't be bigger than the bottom one
        with self.assertRaises(ValueError):
            tool.arc_chain(300.0, 487.5, 50.0, 93.75, 450.0)


class NelderMead(unittest.TestCase):
    def test_rosenbrock_free_minimum(self):
        f = lambda v: (v[0] - 1.0) ** 2 + 10.0 * (v[1] + 2.0) ** 2
        x, fx = tool.nelder_mead(f, np.array([0.0, 0.0]), np.array([1.0, 1.0]))
        self.assertAlmostEqual(x[0], 1.0, delta=1e-4)
        self.assertAlmostEqual(x[1], -2.0, delta=1e-4)
        self.assertLess(fx, 1e-7)


if __name__ == "__main__":
    unittest.main()
