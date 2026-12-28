"""Tests for openlute.measure: closest-point distances and surface deviation.

All geometry is built in-place; no files or FreeCAD are involved.
"""

import math
import unittest

import numpy as np

from openlute import measure


def unit_cube(offset=(0.0, 0.0, 0.0)):
    """The 12 triangles of the unit cube at [0, 1]^3 + offset."""
    lo = np.asarray(offset, dtype=float)
    corners = np.array([[x, y, z] for x in (0.0, 1.0)
                        for y in (0.0, 1.0) for z in (0.0, 1.0)]) + lo
    # (a, b, c, d) -> the two triangles of the quad a, b, c, d.
    faces = [(0, 1, 3, 2), (4, 6, 7, 5),  # x = 0, x = 1
             (0, 2, 6, 4), (1, 5, 7, 3),  # y = 0, y = 1
             (0, 4, 5, 1), (2, 3, 7, 6)]  # z = 0, z = 1
    tris = []
    for a, b, c, d in faces:
        tris.append([corners[a], corners[b], corners[c]])
        tris.append([corners[a], corners[c], corners[d]])
    return np.array(tris)


def naive_distances(points, triangles):
    """Reference: one point/triangle pair at a time (Ericson 5.1.5)."""
    out = np.empty(len(points))
    for i, p in enumerate(points):
        best = math.inf
        for tri in triangles:
            a, b, c = tri
            ab, ac, ap = b - a, c - a, p - a
            d1 = float(ab @ ap)
            d2 = float(ac @ ap)
            bp = p - b
            d3 = float(ab @ bp)
            d4 = float(ac @ bp)
            cp = p - c
            d5 = float(ab @ cp)
            d6 = float(ac @ cp)
            if d1 <= 0.0 and d2 <= 0.0:
                q = a
            elif d3 >= 0.0 and d4 <= d3:
                q = b
            elif d1 * d4 - d3 * d2 <= 0.0 and d1 >= 0.0 and d3 <= 0.0:
                q = a + d1 / (d1 - d3) * ab
            elif d6 >= 0.0 and d5 <= d6:
                q = c
            elif d2 * d5 - d6 * d1 <= 0.0 and d2 >= 0.0 and d6 <= 0.0:
                q = a + d2 / (d2 - d6) * ac
            elif d3 * d6 - d5 * d4 <= 0.0 and d4 >= d3 and d5 >= d6:
                t = (d4 - d3) / ((d4 - d3) + (d5 - d6))
                q = b + t * (c - b)
            else:
                den = float(ab @ ab) * float(ac @ ac) - float(ab @ ac) ** 2
                u = (d1 * float(ac @ ac) - d2 * float(ab @ ac)) / den
                v = (d2 * float(ab @ ab) - d1 * float(ab @ ac)) / den
                q = a + u * ab + v * ac
            best = min(best, float(np.linalg.norm(p - q)))
        out[i] = best
    return out


class PointTriangleDistance(unittest.TestCase):
    def setUp(self):
        self.tri = np.array([[[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]])

    def test_face_edge_vertex_and_on(self):
        pts = np.array([[0.2, 0.2, 0.5], [0.2, 0.2, 2.0],
                        [0.5, -1.0, 0.0], [-1.0, -1.0, 0.0], [0.3, 0.3, 0.0]])
        got = measure.point_triangle_distance(pts, self.tri)
        want = [0.5, 2.0, 1.0, math.sqrt(2.0), 0.0]
        np.testing.assert_allclose(got, want, atol=1e-12)

    def test_degenerate_collinear(self):
        tri = np.array([[[-1.0, 0.0, 0.0], [0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]])
        pts = np.array([[0.0, 2.0, 0.0], [3.0, 0.0, 0.0], [-2.0, 0.0, 0.0],
                        [0.5, 0.0, 0.0]])
        got = measure.point_triangle_distance(pts, tri)
        self.assertTrue(np.all(np.isfinite(got)))
        np.testing.assert_allclose(got, [2.0, 2.0, 1.0, 0.0], atol=1e-12)

    def test_degenerate_point_triangle(self):
        tri = np.array([[[1.0, 2.0, 3.0]] * 3])
        got = measure.point_triangle_distance(np.array([[1.0, 2.0, 3.0], [1.0, 2.0, 6.0]]), tri)
        np.testing.assert_allclose(got, [0.0, 3.0], atol=1e-12)

    def test_matches_naive_random(self):
        rng = np.random.default_rng(7)
        pts = rng.uniform(-1.0, 1.0, size=(60, 3))
        tris = rng.uniform(-1.0, 1.0, size=(40, 3, 3))
        got = measure.point_triangle_distance(pts, tris)
        np.testing.assert_allclose(got, naive_distances(pts, tris), rtol=1e-9)

    def test_chunking_matches_naive_subset(self):
        rng = np.random.default_rng(11)
        tris = rng.uniform(-1.0, 1.0, size=(2000, 3, 3))
        pts = rng.uniform(-1.0, 1.0, size=(3000, 3))
        got = measure.point_triangle_distance(pts, tris)
        # Near-zero distances make a pure relative tolerance meaningless here.
        np.testing.assert_allclose(got[:50], naive_distances(pts[:50], tris), atol=1e-9)


class SampleSurface(unittest.TestCase):
    def test_area_weighted_and_on_surface(self):
        # Big right triangle area 100, small one area 0.5 (ratio 0.995 / 0.005).
        tris = np.array([[[0.0, 0.0, 0.0], [20.0, 0.0, 0.0], [0.0, 10.0, 0.0]],
                         [[1.0, 0.0, 1.0], [2.0, 0.0, 1.0], [1.0, 0.0, 2.0]]])
        pts = measure.sample_surface(tris, 20000, seed=3)
        small = pts[:, 2] > 0.5
        self.assertLess(abs(small.mean() - 0.005), 0.03)
        d = measure.point_triangle_distance(pts, tris)
        self.assertLess(d.max(), 1e-9)

    def test_deterministic_per_seed(self):
        tris = np.array([[[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]])
        a = measure.sample_surface(tris, 500, seed=5)
        np.testing.assert_array_equal(a, measure.sample_surface(tris, 500, seed=5))
        self.assertFalse(np.array_equal(a, measure.sample_surface(tris, 500, seed=6)))


class Deviation(unittest.TestCase):
    def test_translated_cube(self):
        cube = unit_cube()
        shifted = unit_cube((0.1, 0.0, 0.0))
        res = measure.deviation(cube, shifted, n=5000, seed=1)
        self.assertAlmostEqual(res["max"], 0.1, delta=1e-6)
        for key in ("model_to_ref", "ref_to_model"):
            self.assertAlmostEqual(res[key]["max"], 0.1, delta=1e-6)
            for stat in ("max", "p95", "rms", "mean"):
                self.assertIsInstance(res[key][stat], float)
            self.assertLessEqual(res[key]["mean"], res[key]["rms"])
            self.assertLessEqual(res[key]["p95"], res[key]["max"])
            self.assertLess(res[key]["mean"], 0.1)

    def test_identical_cube(self):
        cube = unit_cube()
        res = measure.deviation(cube, cube, n=2000, seed=2)
        self.assertLess(res["max"], 1e-9)


class DeviationInBox(unittest.TestCase):
    def test_half_box_matches_manual_filter(self):
        cube = unit_cube()
        shifted = unit_cube((0.1, 0.0, 0.0))
        box = ((-5.0, 0.5), (-5.0, 5.0), (-5.0, 5.0))  # keeps roughly half
        res = measure.deviation_in_box(cube, shifted, box, n=2000, seed=4)
        pts = measure.sample_surface(cube, 2000, seed=4)
        keep = pts[:, 0] <= 0.5
        self.assertTrue(keep.any())
        d = measure.point_triangle_distance(pts[keep], shifted)
        self.assertAlmostEqual(res["model_to_ref"]["max"], float(d.max()), delta=1e-12)
        self.assertAlmostEqual(res["model_to_ref"]["p95"], float(np.percentile(d, 95)), delta=1e-12)
        self.assertAlmostEqual(res["model_to_ref"]["mean"], float(d.mean()), delta=1e-12)
        self.assertLess(res["max"], 0.100001)

    def test_box_outside_both_shapes(self):
        cube = unit_cube()
        shifted = unit_cube((0.1, 0.0, 0.0))
        box = ((10.0, 12.0), (10.0, 12.0), (10.0, 12.0))
        res = measure.deviation_in_box(cube, shifted, box, n=500, seed=8)
        self.assertIsNone(res["model_to_ref"])
        self.assertIsNone(res["ref_to_model"])
        self.assertIsNone(res["max"])

    def test_crop_keeps_near_triangles(self):
        # A far-away decoy must be cropped without changing distances under the margin,
        # and cropping must never hide a deviation: beyond the margin it overstates.
        cube = unit_cube()
        decoy = unit_cube((50.0, 0.0, 0.0))
        both = np.concatenate([unit_cube((0.1, 0.0, 0.0)), decoy])
        box = ((-0.5, 0.5), (-0.5, 1.5), (-0.5, 1.5))
        self.assertEqual(len(measure.crop_triangles(both, np.full(3, -1.5),
                                                    np.full(3, 1.5))), len(decoy))
        cropped = measure.deviation_in_box(cube, both, box, n=2000, seed=4)
        full = measure.deviation_in_box(cube, both, box, n=2000, seed=4, margin=100.0)
        self.assertAlmostEqual(cropped["model_to_ref"]["max"], full["model_to_ref"]["max"],
                               delta=1e-12)
        far = unit_cube((3.0, 0.0, 0.0))
        r = measure.deviation_in_box(cube, far, box, n=2000, seed=4, margin=0.5)
        r_full = measure.deviation_in_box(cube, far, box, n=2000, seed=4, margin=100.0)
        self.assertGreaterEqual(r["model_to_ref"]["max"], r_full["model_to_ref"]["max"])


if __name__ == "__main__":
    unittest.main()
