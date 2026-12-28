"""Nut builder: structure, slots, joints, sweeps, and the pinned reference STL.

Run: python3 -m unittest discover -s tests
"""
import os
import unittest

import numpy as np

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
from openlute.document import build, set_params, shape_triangles
from openlute.measure import deviation_in_box
from openlute.params import (nut_expected, nut_strings, reference_values, strings_for,
                             widths_for)
from openlute.stl import read_stl, volume

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_STL = os.path.join(ROOT, "reference/OpenLute/instruments/renaissance/OL-R1/7-course",
                       "printable/OL_R1_Nut.stl")
DIMENSIONAL = {"Distance", "DistanceX", "DistanceY", "Radius", "Diameter", "Angle"}


def bounds(tris):
    pts = tris.reshape(-1, 3)
    return pts.min(0), pts.max(0)


def probe(shape, p, y):
    """Material at the slot probe height (just under the nut top) at `y`."""
    e = nut_expected(p)
    pt = App.Vector(e["back_x"] + p["nut_slot_dx"], y, e["top_z"] + 0.2)
    return shape.isInside(pt, 1e-6, True)


def slot_count(shape, p):
    """Gaps in the material along Y at the probe height, scanned in 0.05 steps."""
    half = nut_expected(p)["half_back"] - 0.1
    ys = np.arange(-half, half, 0.05)
    inside = [probe(shape, p, y) for y in ys]
    return sum(1 for a, b in zip(inside, inside[1:]) if a and not b)


def check(test, doc, p):
    """Valid single solid; bbox, slots and joints as `p` predicts."""
    shape = doc.getObject("Nut").Shape
    test.assertTrue(shape.isValid())
    test.assertEqual(len(shape.Solids), 1)
    e = nut_expected(p)
    lo, hi = bounds(shape_triangles(shape))
    np.testing.assert_allclose(
        [lo[0], hi[0], lo[2], hi[2], hi[1], -lo[1]],
        [e["back_x"], e["front_x"], e["top_z"], e["base_z"], e["half_back"],
         e["half_back"]], atol=0.02)
    ys = nut_strings(p)
    for y, nxt in zip(ys, ys[1:] + [None]):
        test.assertFalse(probe(shape, p, y), "slot at %.2f" % y)
        if nxt is not None and y - nxt > 2:
            test.assertTrue(probe(shape, p, y - 1.0), "land below %.2f" % y)
    test.assertEqual(slot_count(shape, p), len(ys))
    fret = doc.getObject("Fretboard").Shape
    test.assertLess(fret.common(shape).Volume, 0.01)
    test.assertAlmostEqual(shape.BoundBox.ZMax, p["fretboard_bottom_z"], delta=1e-6)
    test.assertAlmostEqual(shape.BoundBox.XMax, p["pegbox_front_x"], delta=1e-6)


class NutBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="NutRef")
        cls.body = cls.doc.getObject("Nut")
        cls.shape = cls.body.Shape

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_reference_build(self):
        check(self, self.doc, reference_values())

    def test_sketches_fully_constrained_and_bound(self):
        sketches = [o for o in self.body.Group if o.TypeId == "Sketcher::SketchObject"]
        self.assertEqual(len(sketches), 4)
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


@unittest.skipUnless(os.path.exists(REF_STL), "reference clone missing")
class NutReference(unittest.TestCase):
    """Reference build against the pinned OL_R1_Nut.stl."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="NutStl")
        cls.shape = cls.doc.getObject("Nut").Shape
        cls.tris = shape_triangles(cls.shape)
        cls.ref = read_stl(REF_STL)

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_volume_matches_reference(self):
        # The reference slots flare about 0.4 at the top; ours are straight.
        self.assertAlmostEqual(self.shape.Volume / volume(self.ref), 1, delta=0.015)

    def _check_box(self, box, tol):
        r = deviation_in_box(self.tris, self.ref, box, n=3000)
        for side in ("model_to_ref", "ref_to_model"):
            self.assertIsNotNone(r[side], side)
            self.assertLess(r[side]["max"], tol, side)

    def test_deviation_between_slots(self):
        ys = nut_strings(reference_values())
        for hi, lo in zip(ys, ys[1:]):
            if hi - lo > 4:
                box = ((645.7, 650.9), (lo + 1.5, hi - 1.5), (-4.6, -2.4))
                with self.subTest(band=box[1]):
                    self._check_box(box, 0.15)

    def test_deviation_whole_part(self):
        self._check_box(((645, 652), (-32, 32), (-5, -2)), 0.5)


class NutSweep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="NutSweep")

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_cases(self):
        ref = reference_values()
        # neck_length is derived since step 5: reach it through the strings
        cases = [{"nut_course_pitch": ref["nut_course_pitch"] * 0.9},
                 {"nut_pair_gap": ref["nut_pair_gap"] * 0.9},
                 {"nut_pair_gap": ref["nut_pair_gap"] * 1.1},
                 {"nut_string_offset": 0.0},
                 strings_for(ref, ref["neck_length"] * 0.9, ref["bridge_x"]),
                 strings_for(ref, ref["neck_length"] * 1.1, ref["bridge_x"]),
                 widths_for(ref, neck_width_end=ref["neck_width_end"] * 1.1),
                 # the nut widens with the pitch since step 5 part 2
                 {"nut_course_pitch": ref["nut_course_pitch"] * 1.1}]
        for ov in cases:
            with self.subTest(**ov):
                set_params(self.doc, ov)
                try:
                    check(self, self.doc, reference_values(overrides=ov))
                finally:
                    set_params(self.doc, {a: ref[a] for a in ov})

    def test_margin_too_small_is_refused(self):
        # since step 5 part 2 a wider pitch widens the nut, so only a too-small
        # neck margin puts the outer slots against the nut sides
        ref = reference_values()
        with self.assertRaisesRegex(ValueError, "nut_course_pitch"):
            set_params(self.doc, {"neck_margin_end": 4.0})
        sheet = self.doc.getObject("Params")
        self.assertAlmostEqual(float(sheet.get(sheet.getCellFromAlias("neck_margin_end"))),
                               ref["neck_margin_end"], delta=1e-9)


class NutCourses(unittest.TestCase):
    def test_courses_6(self):
        doc = build({"courses": 6}, name="NutC6")
        try:
            check(self, doc, reference_values(overrides={"courses": 6}))
        finally:
            App.closeDocument(doc.Name)

    def test_courses_8_fit_at_reference_pitch(self):
        # refused before step 5 part 2, when the neck width was fixed
        ys = nut_strings(reference_values(overrides={"courses": 8}))
        self.assertEqual(len(ys), 15)


if __name__ == "__main__":
    unittest.main()
