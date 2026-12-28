"""Braces and connector against the pinned STLs, and the braces inside the outline.

Run: python3 -m unittest discover -s tests
"""
import os
import unittest

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
from openlute.document import build, set_params, shape_triangles
from openlute.measure import deviation
from openlute.params import BRACES, brace_corners, reference_values
from openlute.stl import read_stl, volume

V = App.Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_DIR = os.path.join(ROOT, "reference/OpenLute/instruments/renaissance/OL-R1/7-course",
                       "printable")
# body name → reference STL
REFS = {"BottomBrace1": "OL_R1_SndBrd-Bot-Brace1.stl",
        "BottomBrace2": "OL_R1_SndBrd-Bot-Brace2.stl",
        "BottomBrace3": "OL_R1_SndBrd-Bot-Brace3.stl",
        "BottomBrace4": "OL_R1_SndBrd-Bot-Brace4.stl",
        "TopBrace1": "OL_R1_SndBrd-Top-Brace1.stl",
        "TopBrace2": "OL_R1_SndBrd-Top-Brace2.stl",
        "SoundboardConnector": "OL_R1_SndBrd-Connector.stl"}
NAMES = dict(zip(BRACES, ("BottomBrace1", "BottomBrace2", "BottomBrace3",
                          "BottomBrace4", "TopBrace1", "TopBrace2")))
DEV_TOL = 0.02  # all faces planar: model and STL meshes are both exact


@unittest.skipUnless(all(os.path.exists(os.path.join(REF_DIR, f)) for f in REFS.values()),
                     "reference clone missing")
class BracesReference(unittest.TestCase):
    """Reference build against the seven pinned STLs."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="BracesStl")
        cls.ref = {name: read_stl(os.path.join(REF_DIR, f)) for name, f in REFS.items()}

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_volume(self):
        for name, ref in self.ref.items():
            with self.subTest(name):
                got = self.doc.getObject(name).Shape.Volume
                self.assertAlmostEqual(got / volume(ref), 1, delta=0.001)

    def test_deviation(self):
        for name, ref in self.ref.items():
            with self.subTest(name):
                tris = shape_triangles(self.doc.getObject(name).Shape)
                self.assertLess(deviation(tris, ref)["max"], DEV_TOL)


class BracesInsideOutline(unittest.TestCase):
    """Every brace's base corners sit on its soundboard half."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="BracesOutline")

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def check(self, p, label):
        for prefix in BRACES:
            half = "SoundboardBottom" if p[prefix + "_x"] < p["soundboard_split_x"] \
                else "SoundboardTop"
            plate = self.doc.getObject(half).Shape
            for x, y in brace_corners(p, prefix):
                with self.subTest(label, brace=prefix, corner=(x, y)):
                    # just under z 0, inside the plate (z −thickness → 0)
                    self.assertTrue(plate.isInside(V(x, y, -0.01), 1e-6, True))

    def test_reference(self):
        self.check(reference_values(), "reference")

    def test_narrow_body(self):
        ref = reference_values()
        narrow = {"body_width": ref["body_width"] * 0.9}
        try:
            set_params(self.doc, narrow)
            self.check(reference_values(overrides=narrow), "body_width × 0.9")
        finally:
            set_params(self.doc, {"body_width": ref["body_width"]})


if __name__ == "__main__":
    unittest.main()
