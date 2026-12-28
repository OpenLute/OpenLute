"""Neck builder against the pinned reference STL, plus parameter sweeps.

Run: python3 -m unittest discover -s tests
"""
import os
import unittest

import numpy as np

from openlute.document import build, set_params, shape_triangles
from openlute.measure import deviation_in_box
from openlute.params import (NECK_ROWS, neck_expected, nut_strings, param_names,
                             reference_values)
from openlute.stl import read_stl, volume

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_STL = os.path.join(ROOT, "reference/OpenLute/instruments/renaissance/OL-R1/7-course",
                       "printable/OL_R1_Neck.stl")
Y = (-50, 50)
# (zone, box, tolerance) from the spec's acceptance rules: 0.3 on curves, 0.1 on
# flat/joint faces, 0.5 on "~" features.
ZONES = [
    ("heel + dovetail", ((411, 429), Y, (0, 40)), 0.3),
    ("envelope", ((429, 630.5), (-50, -13), (0.5, 40)), 0.3),
    ("envelope", ((429, 630.5), (13, 50), (0.5, 40)), 0.3),
    ("back above dowels", ((429, 630.5), (-13, 13), (20, 40)), 0.3),
    ("base", ((411, 651), Y, (0, 0.45)), 0.1),
    ("end face", ((630.5, 631.1), Y, (6.05, 40)), 0.1),
    ("dowel bores", ((605, 631.1), (-13, 13), (9, 20)), 0.1),
    ("tongue", ((631.1, 651), Y, (0, 6.05)), 0.5),
]
DIMENSIONAL = {"Distance", "DistanceX", "DistanceY", "Radius", "Diameter", "Angle"}


def bounds(tris):
    pts = tris.reshape(-1, 3)
    return pts.min(0), pts.max(0)


class ReferenceBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="NeckRef")
        cls.shape = cls.doc.getObject("Neck").Shape
        cls.tris = shape_triangles(cls.shape)
        cls.ref = read_stl(REF_STL) if os.path.exists(REF_STL) else None

    def test_single_valid_solid(self):
        self.assertTrue(self.shape.isValid())
        self.assertEqual(len(self.shape.Solids), 1)

    def test_sketches_fully_constrained_and_bound(self):
        sketches = [o for o in self.doc.getObject("Neck").Group
                    if o.TypeId == "Sketcher::SketchObject"]
        self.assertEqual(len(sketches), 6)
        for sk in sketches:
            self.assertTrue(sk.FullyConstrained, sk.Name)
            bound = {path for path, _ in sk.ExpressionEngine}
            for c in sk.Constraints:
                if c.Type in DIMENSIONAL:
                    self.assertIn(".Constraints." + c.Name, bound, (sk.Name, c.Name))

    def test_only_tip_visible(self):
        body = self.doc.getObject("Neck")
        self.assertEqual([f for f in body.Group if f.Visibility], [body.Tip])

    def test_feature_count(self):
        self.assertLess(len(self.doc.getObject("Neck").Group), 30)

    @unittest.skipUnless(os.path.exists(REF_STL), "reference clone missing")
    def test_volume_matches_reference(self):
        self.assertAlmostEqual(self.shape.Volume / volume(self.ref), 1, delta=0.005)

    @unittest.skipUnless(os.path.exists(REF_STL), "reference clone missing")
    def test_bbox_matches_reference(self):
        lo, hi = bounds(self.tris)
        rlo, rhi = bounds(self.ref)
        # Flat faces (ends, base) tight; curved extremes allow for the mesh chord.
        np.testing.assert_allclose([lo[0], hi[0], lo[2]], [rlo[0], rhi[0], rlo[2]], atol=0.1)
        np.testing.assert_allclose([lo[1], hi[1], hi[2]], [rlo[1], rhi[1], rhi[2]], atol=0.3)

    @unittest.skipUnless(os.path.exists(REF_STL), "reference clone missing")
    def test_surface_deviation_per_zone(self):
        for zone, box, tol in ZONES:
            with self.subTest(zone=zone, box=box):
                r = deviation_in_box(self.tris, self.ref, box, n=3000)
                for side in ("model_to_ref", "ref_to_model"):
                    self.assertIsNotNone(r[side], side)
                    self.assertLess(r[side]["max"], tol, side)


class ParameterSweep(unittest.TestCase):
    """Each editable parameter at ±10%: rebuilds cleanly and moves as predicted."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="NeckSweep")

    def check(self, p):
        shape = self.doc.getObject("Neck").Shape
        self.assertTrue(shape.isValid())
        self.assertEqual(len(shape.Solids), 1)
        e = neck_expected(p)
        lo, hi = bounds(shape_triangles(shape))
        np.testing.assert_allclose(
            [lo[0], hi[0], lo[2], hi[2], hi[1], -lo[1]],
            [e["heel_x"], e["front_x"], e["base_z"], e["top_z_heel"], e["max_half"],
             e["max_half"]], atol=0.05)

    def test_reference(self):
        self.check(reference_values())  # all parts' rows; the neck reads its own

    def test_each_param_plus_minus_10(self):
        ref = reference_values()
        for name in param_names(NECK_ROWS):
            for f in (0.9, 1.1):
                with self.subTest(name=name, factor=f):
                    p = reference_values(overrides={name: ref[name] * f})
                    try:
                        nut_strings(p)
                    except ValueError:
                        with self.assertRaises(ValueError):
                            set_params(self.doc, {name: p[name]})
                        sheet = self.doc.getObject("Params")
                        self.assertAlmostEqual(
                            float(sheet.get(sheet.getCellFromAlias(name))),
                            ref[name], delta=1e-9)
                        continue
                    set_params(self.doc, {name: p[name]})
                    try:
                        self.check(p)
                    finally:
                        set_params(self.doc, {name: ref[name]})


if __name__ == "__main__":
    unittest.main()
