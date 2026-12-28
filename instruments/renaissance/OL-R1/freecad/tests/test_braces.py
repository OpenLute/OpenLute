"""Soundboard braces and connector: pure predictions, structure, joints, and sweeps.

Run: python3 -m unittest discover -s tests
"""
import unittest

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
import Part
from openlute.document import build, set_params
from openlute.params import (brace_corners, brace_volume, connector_expected,
                             reference_values)

DIMENSIONAL = {"Distance", "DistanceX", "DistanceY", "Radius", "Diameter", "Angle"}
BRACE_BODIES = [("BottomBrace1", "bottom_brace1"), ("BottomBrace2", "bottom_brace2"),
                ("BottomBrace3", "bottom_brace3"), ("BottomBrace4", "bottom_brace4"),
                ("TopBrace1", "top_brace1"), ("TopBrace2", "top_brace2")]
CONNECTOR = "SoundboardConnector"
BODIES = [b for b, _ in BRACE_BODIES] + [CONNECTOR]
V = App.Vector
HALVES = ("SoundboardBottom", "SoundboardTop")


def bbox_matches(test, shape, want, delta=1e-6):
    """BREP bbox equals (x_lo, x_hi, y_lo, y_hi, z_lo, z_hi) within delta."""
    bb = shape.optimalBoundingBox()
    for got, w in zip((bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax), want):
        test.assertAlmostEqual(got, w, delta=delta)


def solid(test, body):
    """The body's shape is one valid solid; return it."""
    test.assertTrue(body.Shape.isValid(), body.Name)
    test.assertEqual(len(body.Shape.Solids), 1, body.Name)
    return body.Shape


def check_brace(test, body, p, prefix):
    """Valid solid whose BREP bbox and volume match brace_corners / brace_volume."""
    shape = solid(test, body)
    cs = brace_corners(p, prefix)
    bbox_matches(test, shape, [min(c[0] for c in cs), max(c[0] for c in cs),
                               min(c[1] for c in cs), max(c[1] for c in cs),
                               0.0, p["brace_height"]])
    test.assertAlmostEqual(shape.Volume, brace_volume(p, prefix), delta=0.01)
    return shape


def check_connector(test, body, p):
    """Valid solid whose BREP bbox and volume match connector_expected."""
    shape = solid(test, body)
    e = connector_expected(p)
    bbox_matches(test, shape, [e["x_lo"], e["x_hi"], -e["half_length"],
                               e["half_length"], 0.0, e["height"]])
    test.assertAlmostEqual(shape.Volume, e["volume"], delta=0.01)
    return shape


def check_joints(test, doc, p):
    """Braces touch (never overlap) their half; no two of the seven bodies overlap."""
    shapes = {n: doc.getObject(n).Shape for n in BODIES + list(HALVES)}
    for name, prefix in BRACE_BODIES:
        with test.subTest(body=name):
            s = shapes[name]
            for half in HALVES:
                test.assertLess(s.common(shapes[half]).Volume, 0.01, half)
            sit = ("SoundboardBottom" if p[prefix + "_x"] < p["soundboard_split_x"]
                   else "SoundboardTop")
            test.assertAlmostEqual(s.distToShape(shapes[sit])[0], 0.0, delta=1e-6)
    with test.subTest(body=CONNECTOR):
        c = shapes[CONNECTOR]
        for half in HALVES:
            test.assertLess(c.common(shapes[half]).Volume, 0.01, half)
        test.assertAlmostEqual(c.distToShape(shapes["SoundboardBottom"])[0], 0.0,
                               delta=1e-6)
        # the step face lies in the joint plane, so it touches the top half along an
        # edge; past the joint the underside stands connector_step off the plate
        test.assertAlmostEqual(c.distToShape(shapes["SoundboardTop"])[0], 0.0,
                               delta=1e-6)
        x0 = p["soundboard_split_x"] + 0.01
        over_top = c.common(Part.makeBox(500, 500, 50, V(x0, -250, -25)))
        test.assertAlmostEqual(over_top.optimalBoundingBox().ZMin, p["connector_step"],
                               delta=1e-6)
    for i, a in enumerate(BODIES):
        for b in BODIES[i + 1:]:
            with test.subTest(pair=(a, b)):
                test.assertLess(shapes[a].common(shapes[b]).Volume, 0.01)


class BraceMath(unittest.TestCase):
    """Pure functions against the numbers in docs/braces-spec.md."""

    def test_bottom_brace4_base_corners(self):
        spec = sorted([(32.766, -90.323), (34.887, -92.444),
                       (82.263, -40.825), (84.385, -42.946)])
        got = sorted(brace_corners(reference_values(), "bottom_brace4"))
        self.assertEqual(len(got), 4)
        for (gx, gy), (sx, sy) in zip(got, spec):
            self.assertAlmostEqual(gx, sx, delta=0.01)
            self.assertAlmostEqual(gy, sy, delta=0.01)

    def test_brace_volumes(self):
        p = reference_values()
        spec = {"bottom_brace1": 6048.0, "bottom_brace2": 6048.0,
                "bottom_brace3": 2208.0, "bottom_brace4": 1488.0,
                "top_brace1": 4368.0, "top_brace2": 3408.0}
        for prefix, v in spec.items():
            with self.subTest(prefix=prefix):
                self.assertAlmostEqual(brace_volume(p, prefix), v, delta=0.01)

    def test_connector_expected(self):
        e = connector_expected(reference_values())
        self.assertAlmostEqual(e["volume"], 13825.0, delta=0.01)
        self.assertAlmostEqual(e["x_lo"], 196.5, delta=1e-9)
        self.assertAlmostEqual(e["x_hi"], 203.5, delta=1e-9)


class BraceBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="Braces")
        cls.p = reference_values()

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_body_structure(self):
        for name in BODIES:
            with self.subTest(body=name):
                body = self.doc.getObject(name)
                solid(self, body)
                sk = [o for o in body.Group
                      if o.TypeId == "Sketcher::SketchObject"]
                self.assertEqual(len(sk), 1, name)
                sk = sk[0]
                self.assertTrue(sk.FullyConstrained, sk.Name)
                bound = {path for path, _ in sk.ExpressionEngine}
                for c in sk.Constraints:
                    if c.Type in DIMENSIONAL:
                        self.assertIn(".Constraints." + c.Name, bound,
                                      (sk.Name, c.Name))
                self.assertEqual([f for f in body.Group if f.Visibility], [body.Tip])
                self.assertLess(len(body.Group), 30)

    def test_brace_bbox_and_volume(self):
        for name, prefix in BRACE_BODIES:
            with self.subTest(body=name):
                check_brace(self, self.doc.getObject(name), self.p, prefix)

    def test_connector_bbox_and_volume(self):
        check_connector(self, self.doc.getObject(CONNECTOR), self.p)

    def test_joints(self):
        check_joints(self, self.doc, self.p)


class BraceSweep(unittest.TestCase):
    """Parameter changes: rebuilds cleanly, dims and joints follow the pure functions."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="BracesSweep")

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_each_sweep(self):
        ref = reference_values()
        sweeps = [
            ("bottom_brace4_angle", 30.0),
            ("bottom_brace4_angle", 60.0),
            ("bottom_brace1_x_ratio", ref["bottom_brace1_x_ratio"] + 5 / 433.11),
            ("top_brace2_length_ratio", ref["top_brace2_length_ratio"] * 0.9),
            ("connector_length_ratio", ref["connector_length_ratio"] * 0.9),
            ("soundboard_split_x_ratio", ref["soundboard_split_x_ratio"] * 0.95),
        ]
        for name, value in sweeps:
            with self.subTest(param=name, value=value):
                set_params(self.doc, {name: value})
                try:
                    p = reference_values(overrides={name: value})
                    for bname, prefix in BRACE_BODIES:
                        check_brace(self, self.doc.getObject(bname), p, prefix)
                    check_connector(self, self.doc.getObject(CONNECTOR), p)
                    check_joints(self, self.doc, p)
                finally:
                    set_params(self.doc, {name: ref[name]})


if __name__ == "__main__":
    unittest.main()
