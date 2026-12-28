"""Pegbox builder: structure, faces, joint with the neck, and parameter sweeps.

Run: python3 -m unittest discover -s tests
"""
import os
import unittest

import numpy as np

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
from openlute.document import build, set_params, shape_triangles
from openlute.measure import deviation_in_box
from openlute.params import (PEGBOX_ROWS, peg_holes, pegbox_expected,
                             reference_values, strings_for)
from openlute.stl import read_stl, volume

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_STL = os.path.join(ROOT, "reference/OpenLute/instruments/renaissance/OL-R1/7-course",
                       "printable/OL_R1_Pegbox.stl")
Y = (-40, 40)
# (zone, box, tolerance): 0.1 on the flat plate, block and cap; 0.5 on the walls and
# fins (side profiles fitted from sections).
PLATE_ZONE = ("face plate", ((638.9, 651), Y, (23.5, 188.5)), 0.1)
ZONES = [
    ("bottom block", ((630, 651), Y, (5.9, 23.0)), 0.1),
    ("cap", ((630, 651), Y, (189.05, 191.1)), 0.1),
    ("walls and fins", ((630.7, 638.7), Y, (23.1, 188.9)), 0.5),
]

DIMENSIONAL = {"Distance", "DistanceX", "DistanceY", "Radius", "Diameter", "Angle"}


def bounds(tris):
    pts = tris.reshape(-1, 3)
    return pts.min(0), pts.max(0)


def cyl_centres(shape, radius, axis):
    """Centres of the cylindrical faces of `radius` with an axis along `axis`.

    Returns (y, z) tuples for an x-axis, (x, y) tuples for a z-axis.
    """
    out = []
    for face in shape.Faces:
        s = face.Surface
        if s.TypeId != "Part::GeomCylinder" or abs(s.Radius - radius) > 1e-6:
            continue
        if abs(getattr(s.Axis, axis)) < 1 - 1e-9:
            continue
        c = s.Center
        out.append((c.x, c.y) if axis == "z" else (c.y, c.z))
    return out


class PegboxBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="PegboxRef")
        cls.body = cls.doc.getObject("Pegbox")
        cls.shape = cls.body.Shape

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_single_valid_solid(self):
        self.assertTrue(self.shape.isValid())
        self.assertEqual(len(self.shape.Solids), 1)

    def test_sketches_fully_constrained_and_bound(self):
        sketches = [o for o in self.doc.getObject("Pegbox").Group
                    if o.TypeId == "Sketcher::SketchObject"]
        self.assertEqual(len(sketches), 9)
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
        lo, hi = bounds(shape_triangles(self.shape))
        e = pegbox_expected(reference_values())
        np.testing.assert_allclose(
            [lo[0], hi[0], lo[2], hi[2], hi[1], -lo[1]],
            [e["back_x"], e["front_x"], e["bottom_z"], e["top_z"], e["half_bottom"],
             e["half_bottom"]], atol=0.05)
        np.testing.assert_allclose([lo[0], hi[0]], [630.81, 650.81], atol=0.05)

    def test_peg_hole_faces(self):
        holes = peg_holes(reference_values())
        centres = sorted(cyl_centres(self.shape, 5.0, "x"))
        self.assertEqual(len(centres), 13)
        np.testing.assert_allclose(centres, sorted(holes), atol=0.01)

    def test_shaft_and_dowels(self):
        v = reference_values()
        shafts = cyl_centres(self.shape, 3.5, "z")
        self.assertEqual(len(shafts), 1)
        np.testing.assert_allclose(shafts[0],
                                   [v["pegbox_back_x"] + v["shaft_dx"], 0.0], atol=0.05)
        dowels = sorted(cyl_centres(self.shape, 3.5, "x"))
        self.assertEqual(len(dowels), 2)
        want = sorted([(-v["dowel_y"], v["dowel_z"]), (v["dowel_y"], v["dowel_z"])])
        np.testing.assert_allclose(dowels, want, atol=0.01)

    def test_joint_with_neck(self):
        vol = self.doc.getObject("Neck").Shape.common(self.shape).Volume
        self.assertLess(vol, 0.01)

    def test_joint_alignment(self):
        sheet = self.doc.getObject("Params")
        lo, _ = bounds(shape_triangles(self.shape))
        self.assertAlmostEqual(float(sheet.get(sheet.getCellFromAlias("neck_end_x"))),
                               lo[0], delta=1e-6)
        self.assertAlmostEqual(float(sheet.get(sheet.getCellFromAlias("tongue_top_z"))),
                               lo[2], delta=1e-6)


class PegboxReference(unittest.TestCase):
    """Reference build against the pinned OL_R1_Pegbox.stl."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="PegboxStl")
        cls.shape = cls.doc.getObject("Pegbox").Shape
        cls.tris = shape_triangles(cls.shape)
        cls.ref = read_stl(REF_STL) if os.path.exists(REF_STL) else None

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    @unittest.skipUnless(os.path.exists(REF_STL), "reference clone missing")
    def test_volume_matches_reference(self):
        self.assertAlmostEqual(self.shape.Volume / volume(self.ref), 1, delta=0.005)

    def _check_zone(self, box, tol):
        r = deviation_in_box(self.tris, self.ref, box, n=3000)
        for side in ("model_to_ref", "ref_to_model"):
            self.assertIsNotNone(r[side], side)
            self.assertLess(r[side]["max"], tol, side)

    @unittest.skipUnless(os.path.exists(REF_STL), "reference clone missing")
    def test_surface_deviation_per_zone(self):
        for zone, box, tol in ZONES:
            with self.subTest(zone=zone, box=box):
                self._check_zone(box, tol)

    # Accepted gap: the reference's +Y holes step 23.176 per pair (z 47.88 + k * 23.176),
    # the -Y holes 23.31. The spec keeps one common pitch (decision 2026-10-31), so the
    # +Y holes drift up to 0.63 high by hole 11 and this zone stays over 0.1.
    @unittest.expectedFailure
    @unittest.skipUnless(os.path.exists(REF_STL), "reference clone missing")
    def test_face_plate_deviation(self):
        self._check_zone(*PLATE_ZONE[1:])


class PegboxSweep(unittest.TestCase):
    """Each pegbox parameter at ±10%: rebuilds cleanly and moves as predicted."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="PegboxSweep")

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def check(self, p):
        shape = self.doc.getObject("Pegbox").Shape
        self.assertTrue(shape.isValid())
        self.assertEqual(len(shape.Solids), 1)
        e = pegbox_expected(p)
        lo, hi = bounds(shape_triangles(shape))
        np.testing.assert_allclose(
            [lo[0], hi[0], lo[2], hi[2], hi[1], -lo[1]],
            [e["back_x"], e["front_x"], e["bottom_z"], e["top_z"], e["half_bottom"],
             e["half_bottom"]], atol=0.05)
        holes = peg_holes(p)
        np.testing.assert_allclose(sorted(cyl_centres(shape, 5.0, "x")),
                                   sorted(holes), atol=0.01)
        self.assertLess(self.doc.getObject("Neck").Shape.common(shape).Volume, 0.01)

    def test_reference(self):
        self.check(reference_values())

    def test_each_param_plus_minus_10(self):
        ref = reference_values()
        for name in [alias for alias, _, kind, _ in PEGBOX_ROWS if kind == "param"]:
            for f in (0.9, 1.1):
                with self.subTest(name=name, factor=f):
                    # re-derived: pegbox_width follows pegbox_width_ratio; drop the
                    # OL-R1 floor so ratio ×0.9 still reaches a narrower box (51.05)
                    ov = {name: ref[name] * f}
                    if name == "pegbox_width_ratio":
                        ov["pegbox_min_width"] = 0.0
                    p = reference_values(overrides=ov)
                    try:
                        peg_holes(p)
                    except ValueError:
                        with self.assertRaises(ValueError):
                            peg_holes(p)
                        continue
                    set_params(self.doc, ov)
                    try:
                        self.check(p)
                    finally:
                        set_params(self.doc, {a: ref[a] for a in ov})

    def test_neck_length_moves_pegbox(self):
        ref = reference_values()
        for f in (0.9, 1.1):
            with self.subTest(factor=f):
                # neck_length is derived since step 5: reach it through the strings
                ov = strings_for(ref, ref["neck_length"] * f, ref["bridge_x"])
                p = reference_values(overrides=ov)
                set_params(self.doc, ov)
                try:
                    shape = self.doc.getObject("Pegbox").Shape
                    lo, hi = bounds(shape_triangles(shape))
                    e = pegbox_expected(p)
                    np.testing.assert_allclose([lo[0], hi[0]],
                                               [e["back_x"], e["front_x"]], atol=0.05)
                    self.assertAlmostEqual(e["front_x"],
                                           ref["neck_heel_x"] + ref["neck_length"] * f,
                                           delta=1e-9)
                    self.assertLess(self.doc.getObject("Neck").Shape.common(shape).Volume,
                                    0.01)
                finally:
                    set_params(self.doc, {a: ref[a] for a in ov})


class CoursesBuild(unittest.TestCase):
    """`courses` is a build-time row: hole counts follow it, set_params rejects it."""

    def setUp(self):
        self.docs = []

    def tearDown(self):
        for name in self.docs:
            try:
                App.closeDocument(name)
            except ValueError:
                pass

    def hole_count(self, doc):
        return len(cyl_centres(doc.getObject("Pegbox").Shape, 5.0, "x"))

    def test_courses_6(self):
        doc = build({"courses": 6}, name="PegboxC6")
        self.docs.append(doc.Name)
        self.assertEqual(self.hole_count(doc), 11)

    def test_courses_8(self):
        # since step 5 the neck, nut and bridge widen with the courses (part 2) and
        # the pegbox lengthens to fit the pegs (part 3)
        doc = build({"courses": 8}, name="PegboxC8")
        self.docs.append(doc.Name)
        self.assertEqual(self.hole_count(doc), 15)
        p = reference_values(overrides={"courses": 8})
        shape = doc.getObject("Pegbox").Shape
        self.assertAlmostEqual(shape.BoundBox.ZMax, p["pegbox_top_z"], delta=0.05)
        self.assertTrue(shape.isValid())
        self.assertEqual(len(shape.Solids), 1)

    def test_set_params_rejects_courses(self):
        doc = build(name="PegboxSP")
        self.docs.append(doc.Name)
        with self.assertRaises(ValueError):
            set_params(doc, {"courses": 6})


if __name__ == "__main__":
    unittest.main()
