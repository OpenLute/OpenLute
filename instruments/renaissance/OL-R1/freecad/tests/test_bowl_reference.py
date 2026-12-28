"""Bowl halves against the pinned STLs, and their clearances to the mating parts.

Run: python3 -m unittest discover -s tests
"""
import os
import unittest

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
from openlute.document import build, shape_triangles
from openlute.measure import deviation
from openlute.stl import read_stl, volume

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_DIR = os.path.join(ROOT, "reference/OpenLute/instruments/renaissance/OL-R1/7-course",
                       "printable")
# body name → (reference STL, deviation limit). The STLs are coarse (14480 / 9320
# triangles) and the bowl is curved, so faceting sets the floor: BowlBottom 0.245
# (outer profile near x 105), BowlTop 0.268 (crown tab end face, x 234.3).
REFS = {"BowlBottom": ("OL_R1_Bowl-Bot.stl", 0.26),
        "BowlTop": ("OL_R1_Bowl-Top.stl", 0.28)}
VOL_TOL = 0.01  # faceting again: ours is 0.45% / 0.62% over the STL
DEV_SAMPLES = 30000
# (half, other) → closest distance at the reference (docs/bowl-spec.md)
CLEARANCES = {("BowlBottom", "BottomBrace1"): 12.661,
              ("BowlBottom", "BottomBrace2"): 10.198,
              ("BowlBottom", "BottomBrace4"): 6.276,
              ("BowlBottom", "SoundboardConnector"): 2.0,
              ("BowlTop", "TopBrace1"): 12.855,
              ("BowlTop", "TopBrace2"): 8.063,
              ("BowlTop", "Fretboard"): 0.078}
# BowlTop stays 7.98 clear of SoundboardBottom: it starts behind the soundboard
# split only under Bowl-Bot's crown.
TOUCHING = (("BowlBottom", "SoundboardBottom"), ("BowlBottom", "SoundboardTop"),
            ("BowlTop", "SoundboardTop"), ("BowlTop", "Neck"),
            ("BowlBottom", "BowlTop"))


@unittest.skipUnless(all(os.path.exists(os.path.join(REF_DIR, f))
                         for f, _ in REFS.values()), "reference clone missing")
class BowlReference(unittest.TestCase):
    """Reference build against the two pinned bowl STLs."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="BowlStl")
        cls.ref = {name: read_stl(os.path.join(REF_DIR, f))
                   for name, (f, _) in REFS.items()}

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_volume(self):
        for name, ref in self.ref.items():
            with self.subTest(name):
                got = self.doc.getObject(name).Shape.Volume
                self.assertAlmostEqual(got / volume(ref), 1, delta=VOL_TOL)

    def test_deviation(self):
        for name, ref in self.ref.items():
            with self.subTest(name):
                tris = shape_triangles(self.doc.getObject(name).Shape)
                self.assertLess(deviation(tris, ref, n=DEV_SAMPLES)["max"],
                                REFS[name][1])


class BowlClearances(unittest.TestCase):
    """Closest distances from the halves to the braces, connector and fretboard
    as in the reference, and contact with the soundboard, the Neck and each other."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="BowlFits")

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def dist(self, a, b):
        return self.doc.getObject(a).Shape.distToShape(self.doc.getObject(b).Shape)[0]

    def test_clearances(self):
        for (half, other), want in CLEARANCES.items():
            with self.subTest(half=half, other=other):
                self.assertAlmostEqual(self.dist(half, other), want, delta=0.05)

    def test_touching(self):
        for a, b in TOUCHING:
            with self.subTest(a=a, b=b):
                self.assertAlmostEqual(self.dist(a, b), 0.0, delta=1e-6)


if __name__ == "__main__":
    unittest.main()
