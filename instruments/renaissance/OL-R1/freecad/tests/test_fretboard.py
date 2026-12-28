"""Fingerboard builder: structure, dimensions, joint with the neck, and sweeps.

Run: python3 -m unittest discover -s tests
"""
import os
import unittest

import numpy as np

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
from openlute.document import build, set_params, shape_triangles
from openlute.measure import deviation
from openlute.params import (fretboard_expected, nut_strings, reference_values, strings_for,
                             widths_for)
from openlute.stl import read_stl, volume

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_STL = os.path.join(ROOT, "reference/OpenLute/instruments/renaissance/OL-R1/7-course",
                       "printable/OL_R1_Fret-Board.stl")

DIMENSIONAL = {"Distance", "DistanceX", "DistanceY", "Radius", "Diameter", "Angle"}
SWEEP_PARAMS = ["neck_length", "neck_width_heel", "neck_width_end"]


def bounds(tris):
    pts = tris.reshape(-1, 3)
    return pts.min(0), pts.max(0)


def check(test, shape, p):
    """Valid single solid whose tessellated bbox matches `fretboard_expected(p)`."""
    test.assertTrue(shape.isValid())
    test.assertEqual(len(shape.Solids), 1)
    e = fretboard_expected(p)
    lo, hi = bounds(shape_triangles(shape))
    np.testing.assert_allclose(
        [lo[0], hi[0], lo[2], hi[2], hi[1], -lo[1]],
        [e["start_x"], e["end_x"], e["bottom_z"], e["top_z"], e["half_start"],
         e["half_start"]], atol=0.02)


@unittest.skipUnless(os.path.exists(REF_STL), "reference clone missing")
class FretboardReference(unittest.TestCase):
    """Reference build against the pinned OL_R1_Fret-Board.stl."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="FretboardStl")
        cls.shape = cls.doc.getObject("Fretboard").Shape
        cls.ref = read_stl(REF_STL)

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_volume_matches_reference(self):
        self.assertAlmostEqual(self.shape.Volume / volume(self.ref), 1, delta=0.003)

    def test_surface_deviation(self):
        r = deviation(shape_triangles(self.shape), self.ref, n=3000)
        for side in ("model_to_ref", "ref_to_model"):
            self.assertLess(r[side]["max"], 0.1, side)


class FretboardBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="FretboardRef")
        cls.body = cls.doc.getObject("Fretboard")
        cls.shape = cls.body.Shape

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_single_valid_solid(self):
        self.assertTrue(self.shape.isValid())
        self.assertEqual(len(self.shape.Solids), 1)

    def test_sketches_fully_constrained_and_bound(self):
        sketches = [o for o in self.body.Group
                    if o.TypeId == "Sketcher::SketchObject"]
        self.assertEqual(len(sketches), 2)
        for sk in sketches:
            self.assertTrue(sk.FullyConstrained, sk.Name)
            bound = {path for path, _ in sk.ExpressionEngine}
            for c in sk.Constraints:
                if c.Type in DIMENSIONAL:
                    self.assertIn(".Constraints." + c.Name, bound, (sk.Name, c.Name))

    def test_only_tip_visible(self):
        self.assertEqual([f for f in self.body.Group if f.Visibility], [self.body.Tip])

    def test_feature_count(self):
        self.assertLess(len(self.body.Group), 30)

    def test_bbox(self):
        check(self, self.shape, reference_values())

    def test_half_widths_match_reference(self):
        e = fretboard_expected(reference_values())
        np.testing.assert_allclose([e["half_start"], e["half_end"]],
                                   [38.27, 31.38], atol=0.01)

    def test_joint_with_neck(self):
        self.assertLess(self.doc.getObject("Neck").Shape.common(self.shape).Volume, 0.01)
        sheet = self.doc.getObject("Params")
        neck_base_z = float(sheet.get(sheet.getCellFromAlias("neck_base_z")))
        self.assertAlmostEqual(self.shape.BoundBox.ZMax, neck_base_z, delta=1e-6)


class FretboardSweep(unittest.TestCase):
    """Neck parameters at ±10%: rebuilds cleanly and moves as predicted."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="FretboardSweep")

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_each_param_plus_minus_10(self):
        ref = reference_values()
        for name in SWEEP_PARAMS:
            for f in (0.9, 1.1):
                with self.subTest(name=name, factor=f):
                    # all three are derived since step 5: reach them through the
                    # strings and the neck margins
                    if name == "neck_length":
                        ov = strings_for(ref, ref[name] * f, ref["bridge_x"])
                    else:
                        ov = widths_for(ref, **{name: ref[name] * f})
                    p = reference_values(overrides=ov)
                    try:
                        nut_strings(p)
                    except ValueError:
                        with self.assertRaises(ValueError):
                            set_params(self.doc, ov)
                        sheet = self.doc.getObject("Params")
                        self.assertAlmostEqual(
                            float(sheet.get(sheet.getCellFromAlias(name))),
                            ref[name], delta=1e-9)
                        continue
                    set_params(self.doc, ov)
                    try:
                        shape = self.doc.getObject("Fretboard").Shape
                        check(self, shape, p)
                        self.assertLess(
                            self.doc.getObject("Neck").Shape.common(shape).Volume, 0.01)
                    finally:
                        set_params(self.doc, {a: ref[a] for a in ov})


if __name__ == "__main__":
    unittest.main()
