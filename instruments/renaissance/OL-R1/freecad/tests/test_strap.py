"""Strap handle: structure, probes, sweeps, bowl clearance, and the pinned STL.

Run: python3 -m unittest discover -s tests
"""
import os
import unittest

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
from openlute.document import build, set_params, shape_triangles
from openlute.measure import deviation
from openlute.params import param_names, reference_values
from openlute.stl import read_stl, volume

DIMENSIONAL = {"Distance", "DistanceX", "DistanceY", "Radius", "Diameter", "Angle"}
V = App.Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_STL = os.path.join(ROOT, "reference/OpenLute/instruments/renaissance/OL-R1/7-course",
                       "printable", "OL_R1_Strap Handle.stl")
SKETCHES = {"StrapHandle": ["TopShape", "SideShape"],
            "StrapSlotTool": ["SlotTopShape", "SlotEndShape"]}
# The STEP solid (docs/strap-spec.md); our build matches it to 0.0001.
STEP_VOLUME = 5180.77
# Flat back at x 0, as upstream; the bowl tail curves away behind it. 0.518 to the
# STEP bowl; ours is within the bowl's 0.25 STL deviation of it.
BOWL_GAP = 0.469


def expected(p):
    """BREP bbox (x_lo, x_hi, y_lo, y_hi, z_lo, z_hi) and (point, inside) probes."""
    L, W, H, c = (p["strap_length"], p["strap_half_width"], p["strap_half_height"],
                  p["strap_z"])
    t = p["strap_plate_t"]
    pw, ph = p["strap_post_half_w"], p["strap_post_half_h"]
    xs = -(p["strap_slot_near"] + p["strap_slot_far"]) / 2  # middle of the slot
    sh = p["strap_slot_half_h"]
    probes = [(V(-t / 2, 0, c), True),                      # back plate
              (V(-t / 2, W - 0.5, c), True),
              (V(-t / 2, 0, c + H - 0.5), True),
              (V(-(p["strap_slot_far"] + L) / 2, 0, c), True),  # post beyond the slot
              (V(xs, 0, c), False),                          # slot
              (V(xs, 0, c + (sh + ph) / 2), True),           # post above the slot
              (V(xs, 0, c - (sh + ph) / 2), True),           # and below
              (V(xs, (pw + W) / 2, c), False),               # beside the post
              (V(xs, 0, c + (ph + H) / 2), False),
              (V(0.5, 0, c), False)]                         # behind the back
    return (-L, 0, -W, W, c - H, c + H), probes


def set_cells(doc, values):
    """Write Params cells directly: the strap sizes are consts, not set_params
    parameters, but they still drive the geometry."""
    sheet = doc.getObject("Params")
    for alias, value in values.items():
        sheet.set(sheet.getCellFromAlias(alias), str(value))
    doc.recompute()


def check_strap(test, doc, p):
    shape = doc.getObject("StrapHandle").Shape
    test.assertTrue(shape.isValid())
    test.assertEqual(len(shape.Solids), 1)
    want, probes = expected(p)
    bb = shape.optimalBoundingBox()
    for got, w in zip((bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax), want):
        test.assertAlmostEqual(got, w, delta=1e-3)  # optimal bbox on the rounds
    for pt, inside in probes:
        test.assertEqual(shape.isInside(pt, 1e-6, True), inside, pt)


class StrapBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="Strap")
        cls.p = reference_values()

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_structure(self):
        for name, sketches in SKETCHES.items():
            body = self.doc.getObject(name)
            for sk_name in sketches:
                with self.subTest(sketch=sk_name):
                    sk = self.doc.getObject(sk_name)
                    self.assertIn(sk, body.Group)
                    self.assertTrue(sk.FullyConstrained, sk_name)
                    bound = {path for path, _ in sk.ExpressionEngine}
                    for c in sk.Constraints:
                        if c.Type in DIMENSIONAL:
                            self.assertIn(".Constraints." + c.Name, bound,
                                          (sk_name, c.Name))
        handle = self.doc.getObject("StrapHandle")
        self.assertEqual(handle.Tip.Name, "Slot")
        self.assertEqual([f for f in handle.Group if f.Visibility], [handle.Tip])
        tool = self.doc.getObject("StrapSlotTool")
        self.assertFalse(tool.Visibility)
        self.assertEqual([o.Name for o in tool.Group if o.Visibility], [])

    def test_shape(self):
        check_strap(self, self.doc, self.p)
        self.assertAlmostEqual(self.doc.getObject("StrapHandle").Shape.Volume,
                               STEP_VOLUME, delta=0.1)

    def test_bowl(self):
        strap = self.doc.getObject("StrapHandle").Shape
        bowl = self.doc.getObject("BowlBottom").Shape
        self.assertAlmostEqual(strap.distToShape(bowl)[0], BOWL_GAP, delta=0.01)

    def test_sweeps(self):
        ref = self.p
        sweeps = [("strap_z", 30.0), ("strap_z", 45.0), ("strap_half_width", 12.0),
                  ("strap_half_height", 22.0), ("strap_length", 16.0),
                  ("strap_neck_r", 2.0), ("strap_slot_far", 11.0),
                  ("strap_slot_half_h", 12.0)]
        for name, value in sweeps:
            with self.subTest(param=name, value=value):
                setter = set_params if name in param_names() else set_cells
                setter(self.doc, {name: value})
                try:
                    check_strap(self, self.doc,
                                reference_values(overrides={name: value}))
                finally:
                    setter(self.doc, {name: ref[name]})

    @unittest.skipUnless(os.path.exists(REF_STL), "reference clone missing")
    def test_reference_stl(self):
        ref = read_stl(REF_STL)
        shape = self.doc.getObject("StrapHandle").Shape
        self.assertAlmostEqual(shape.Volume / volume(ref), 1, delta=0.001)
        self.assertLess(deviation(shape_triangles(shape), ref, n=20000)["max"], 0.05)


if __name__ == "__main__":
    unittest.main()
