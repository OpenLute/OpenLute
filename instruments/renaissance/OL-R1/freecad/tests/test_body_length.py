"""body_length as a parameter (variants plan step 3, docs/variants-plan.md).

The body length was OL-R1's fixed 433.11 mm, tail tip to the soundboard's
straight end. Making it a parameter stretches the B-spline outline (step 2
kept the pole ratios, which are ratios of `soundboard_end_x`) and moves
`neck_heel_x` and `fretboard_start_x`; the neck, pegbox, fretboard, nut and the
bowl's neck socket already follow those by spreadsheet expression.

Checked on real builds 2026-11-07: `structural_problems` is empty at body
length 424.45, 441.77 and 454.77. At 411.45 the top braces hit BowlTop and at
476.42 BowlBottom has 0 solids; both are step 4 (fixed brace and split
positions), not this step, so they stay outside these tests.
"""
import unittest
from unittest import mock

from openlute import fc  # noqa: F401  # puts FreeCAD on the import path
import FreeCAD as App

from openlute.checks import structural_problems
import openlute.document
from openlute.document import HIDDEN_BODIES, build, recompute_failures, set_params
from openlute.params import param_names, reference_values

REFERENCE = 433.11
LENGTHS = (424.45, 441.77, 454.77)

# Where each printed body's bounding box must move when body_length moves by d:
# the neck side follows the body joint, the tail end stays at X 0.
FOLLOW_XMIN = ("Neck", "Fretboard", "Nut")
FOLLOW_XMAX = ("Pegbox", "SoundboardTop")
TAIL_XMIN = ("BowlBottom", "SoundboardBottom")

_AXES = ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax")


def _printed_bodies(doc):
    """The printed bodies, as checks.structural_problems walks them."""
    return [b for b in doc.findObjects("PartDesign::Body")
            if b.Name not in HIDDEN_BODIES]


def _boxes(doc):
    """{name: (XMin, XMax, YMin, YMax, ZMin, ZMax)} of each printed body."""
    return {b.Name: tuple(getattr(b.Shape.BoundBox, a) for a in _AXES)
            for b in _printed_bodies(doc)}


def _volumes(doc):
    """{name: Shape.Volume} of each printed body."""
    return {b.Name: b.Shape.Volume for b in _printed_bodies(doc)}


class PureDerivationTest(unittest.TestCase):
    """Row derivation without any build."""

    def test_reference(self):
        p = reference_values()
        self.assertAlmostEqual(p["fretboard_start_x"], REFERENCE, delta=1e-9)
        self.assertAlmostEqual(p["soundboard_end_x"], REFERENCE, delta=1e-9)
        self.assertAlmostEqual(p["neck_heel_x"], 412.2, delta=1e-9)

    def test_override(self):
        p = reference_values(overrides={"body_length": 441.77})
        self.assertAlmostEqual(p["fretboard_start_x"], 441.77, delta=1e-9)
        self.assertAlmostEqual(p["soundboard_end_x"], 441.77, delta=1e-9)
        self.assertAlmostEqual(p["neck_heel_x"], 420.86, delta=1e-9)

    def test_kinds(self):
        names = param_names()
        self.assertIn("body_length", names)
        self.assertNotIn("neck_heel_x", names)
        self.assertNotIn("fretboard_start_x", names)


class BodyLengthBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build()
        cls.ref_boxes = _boxes(cls.doc)

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_lengths(self):
        for length in LENGTHS:
            with self.subTest(body_length=length):
                try:
                    set_params(self.doc, {"body_length": length})
                    self.assertEqual(structural_problems(self.doc), [])
                    d = length - REFERENCE
                    boxes = _boxes(self.doc)
                    for name in FOLLOW_XMIN:
                        self.assertAlmostEqual(
                            boxes[name][0], self.ref_boxes[name][0] + d,
                            delta=0.05, msg="%s XMin at %s" % (name, length))
                    for name in FOLLOW_XMAX:
                        self.assertAlmostEqual(
                            boxes[name][1], self.ref_boxes[name][1] + d,
                            delta=0.05, msg="%s XMax at %s" % (name, length))
                    for name in TAIL_XMIN:
                        self.assertAlmostEqual(
                            boxes[name][0], self.ref_boxes[name][0],
                            delta=0.05, msg="%s XMin at %s" % (name, length))
                finally:
                    set_params(self.doc, {"body_length": REFERENCE})

    def test_recompute_versus_fresh_build(self):
        """set_params on a built document must match a fresh build of the same
        values: the sheet formulas and the builders agree."""
        length = 441.77
        fresh = None
        try:
            set_params(self.doc, {"body_length": length})
            edited_boxes, edited_vols = _boxes(self.doc), _volumes(self.doc)
            fresh = build({"body_length": length}, name="BodyLengthFresh")
            built_boxes, built_vols = _boxes(fresh), _volumes(fresh)
            self.assertEqual(sorted(edited_boxes), sorted(built_boxes))
            for name in sorted(edited_boxes):
                self.assertAlmostEqual(
                    edited_vols[name], built_vols[name],
                    delta=0.001 * max(abs(edited_vols[name]), abs(built_vols[name])),
                    msg="volume of %s" % name)
                for i, axis in enumerate(_AXES):
                    self.assertAlmostEqual(
                        edited_boxes[name][i], built_boxes[name][i],
                        delta=0.05, msg="%s %s" % (name, axis))
        finally:
            if fresh is not None:
                App.closeDocument(fresh.Name)
            set_params(self.doc, {"body_length": REFERENCE})

    def test_large_jump_round_trip(self):
        """A ×1.3 jump and back must restore the reference solids. Before the
        bridge sketches were anchored at bridge_x, the ~130 mm jump let the solver
        put the tail arc's end on the circle's far crossing, SoundboardBottom came
        back invalid with 3 solids, and every later step of tools/param_limits.py
        failed (found 2026-11-11)."""
        ref_vols = _volumes(self.doc)
        try:
            set_params(self.doc, {"body_length": REFERENCE * 1.3})
        finally:
            set_params(self.doc, {"body_length": REFERENCE})
        self.assertEqual(structural_problems(self.doc), [])
        sb = self.doc.getObject("SoundboardBottom").Shape
        self.assertTrue(sb.isValid())
        self.assertEqual(len(sb.Solids), 1)
        vols = _volumes(self.doc)
        for name in sorted(ref_vols):
            self.assertAlmostEqual(vols[name], ref_vols[name],
                                   delta=0.001 * abs(ref_vols[name]), msg=name)

    def test_shrink_path_keeps_the_bowl_tip_solved(self):
        """×0.95 then ×0.92 through set_params must give the fresh ×0.92 bowl.
        With a fixed bowl_tip_run the tip arc straightened at about ×0.93 and
        flipped; the solver couldn't pass through, BowlCurve stayed at the ×0.95
        length and the bowl ran 13 mm into the neck (found 2026-11-13)."""
        short = 398.46
        try:
            set_params(self.doc, {"body_length": REFERENCE * 0.95})
            set_params(self.doc, {"body_length": short})
            self.assertEqual(recompute_failures(self.doc), [])
            self.assertEqual(structural_problems(self.doc), [])
            tip_x = short * (1 + 9.66 / 433.11)
            self.assertAlmostEqual(
                self.doc.getObject("BowlCurve").Shape.BoundBox.XMax, tip_x,
                delta=0.01)
        finally:
            set_params(self.doc, {"body_length": REFERENCE})

    def test_failed_recompute_is_rejected_and_rolled_back(self):
        """A feature left Invalid makes set_params raise and restore the cells."""
        with mock.patch.object(openlute.document, "recompute_failures",
                               side_effect=[["BowlCurve"], []]):
            with self.assertRaises(ValueError) as ctx:
                set_params(self.doc, {"body_length": 441.77})
        self.assertIn("BowlCurve", str(ctx.exception))
        sheet = self.doc.getObject("Params")
        self.assertAlmostEqual(
            float(sheet.get(sheet.getCellFromAlias("body_length"))), REFERENCE)
        self.assertEqual(recompute_failures(self.doc), [])


if __name__ == "__main__":
    unittest.main()
