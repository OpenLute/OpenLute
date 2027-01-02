"""Tests for the pegbox parameter rows and helpers (no geometry)."""
import unittest

from openlute import document  # imports FreeCAD via openlute.fc
from openlute.params import (bowl_behind_neck, dowel_holes, param_names, peg_holes, pegbox_expected,
                             reference_values, strings_for)
from openlute.presets import resolve, validate

import FreeCAD as App


class TestPegHoles(unittest.TestCase):
    def test_reference_holes(self):
        holes = peg_holes(reference_values())
        self.assertEqual(len(holes), 13)
        y0, z0 = holes[0]
        self.assertAlmostEqual(z0, 36.18, delta=1e-9)
        self.assertAlmostEqual(y0, -17.00, delta=0.01)
        y12, z12 = holes[12]
        self.assertAlmostEqual(z12, 176.04, delta=1e-6)
        for i, (y, _) in enumerate(holes):
            self.assertEqual(y < 0, i % 2 == 0, "hole %d is on the wrong side" % i)

    def test_six_courses(self):
        p = reference_values()
        p["courses"] = 6
        self.assertEqual(len(peg_holes(p)), 11)

    def test_pegbox_length_follows_courses(self):
        # since step 5 part 3 the pegbox is exactly as long as the pegs need
        for courses, length in ((6, 161.69), (7, 185.0), (8, 208.31)):
            with self.subTest(courses=courses):
                p = reference_values(overrides={"courses": courses})
                self.assertAlmostEqual(p["pegbox_length"], length, delta=0.005)
                holes = peg_holes(p)
                self.assertEqual(len(holes), 2 * courses - 1)
                self.assertAlmostEqual(p["pegbox_top_z"] - holes[-1][1],
                                       p["peg_hole_top_margin"], delta=1e-9)
        self.assertEqual(reference_values()["pegbox_length"], 185.0)


class TestDowelHoles(unittest.TestCase):
    def test_every_7_and_8_course_preset_keeps_the_reference_height(self):
        for name in ("R7", "R7-slim", "R7-travel", "R8"):
            with self.subTest(preset=name):
                p = reference_values(overrides=resolve(name))
                self.assertEqual(dowel_holes(p), [(-8.67, 14.17), (8.67, 14.17)])

    def test_thin_neck_lowers_them_with_its_back(self):
        p = reference_values(overrides=resolve("R6-travel"))
        self.assertAlmostEqual(p["dowel_z"], 11.06, delta=0.005)
        self.assertAlmostEqual(p["neck_height_end"] - p["dowel_z"], 7.8, delta=1e-9)
        dowel_holes(p)

    def test_too_thin_a_neck_is_refused(self):
        thin = {"courses": 6, "nut_course_pitch": 8.0}
        with self.assertRaisesRegex(ValueError, "too thin for the dowels"):
            dowel_holes(reference_values(overrides=thin))
        self.assertIn("too thin for the dowels", " ".join(validate(thin, limits={})))


class TestBowlBehindNeck(unittest.TestCase):
    def test_every_preset_passes(self):
        for name in ("R7", "R8", "R7-slim", "R6-travel", "R7-travel"):
            with self.subTest(preset=name):
                p = reference_values(overrides=resolve(name))
                self.assertGreater(bowl_behind_neck(p), 6.0)

    def test_matches_measured_builds(self):
        """Measured in FreeCAD as the thinnest of `bowl_around_neck`
        (tests/test_presets_build.py) 16.75 to 18.75 behind the body's end."""
        for overrides, measured in (
                ({}, 7.68),
                ({"body_width": 240}, 4.81),
                ({"body_width": 233.28}, 4.42),
                ({"body_length": 563.04}, 4.36),
                ({"bridge_course_pitch": 21.25}, 5.18),
                ({"courses": 8, "body_length": 500, "body_width": 330}, 6.41)):
            with self.subTest(overrides=overrides):
                p = reference_values(overrides=overrides)
                self.assertAlmostEqual(bowl_behind_neck(p), measured, delta=0.2)

    def test_wide_neck_in_a_narrow_body_is_refused(self):
        # 1.9 when built: FreeCAD finds nothing broken or overlapping
        thin = {"courses": 8, "nut_course_pitch": 10.5, "bridge_course_pitch": 16.0,
                "body_width": 240}
        with self.assertRaisesRegex(ValueError, "behind the neck's dovetail"):
            bowl_behind_neck(reference_values(overrides=thin))
        self.assertIn("behind the neck's dovetail", " ".join(validate(thin, limits={})))
        self.assertEqual(validate(dict(thin, body_width=291.6)), [])


class TestPegboxExpected(unittest.TestCase):
    def test_reference(self):
        e = pegbox_expected(reference_values())
        self.assertAlmostEqual(e["back_x"], 630.81, delta=0.01)
        self.assertAlmostEqual(e["front_x"], 650.81, delta=0.01)
        self.assertAlmostEqual(e["bottom_z"], 6.0, delta=1e-6)
        self.assertAlmostEqual(e["top_z"], 191.0, delta=1e-6)
        self.assertAlmostEqual(e["half_bottom"], 28.36, delta=0.01)
        self.assertAlmostEqual(e["half_top"], 20.0, delta=0.01)


class TestReferenceValues(unittest.TestCase):
    def test_overrides_reach_derived_rows(self):
        # build() hands these values to the builders; derived rows must see overrides.
        # neck_length is derived since step 5: reach 250 through the strings
        ref = reference_values()
        p = reference_values(overrides=dict(strings_for(ref, 250, ref["bridge_x"]),
                                            peg_hole_pitch=12.0))
        self.assertAlmostEqual(p["pegbox_top_z"], 6 + 30.18 + 12 * 12.0 + 14.96, places=9)
        self.assertAlmostEqual(p["pegbox_back_x"], 412.2 + 250 - 20, places=9)


class TestParamNames(unittest.TestCase):
    def test_courses_is_not_a_param(self):
        self.assertNotIn("courses", param_names())
        self.assertNotIn("pegbox_length", param_names())


class TestDocumentParams(unittest.TestCase):
    def test_pegbox_top_z_in_sheet(self):
        doc = document.build()
        try:
            sheet = doc.getObject("Params")
            value = float(sheet.get(sheet.getCellFromAlias("pegbox_top_z")))
            self.assertAlmostEqual(value, 191.0, delta=1e-6)
            with self.assertRaises(ValueError) as cm:
                document.set_params(doc, {"courses": 6})
            self.assertIn("build(", str(cm.exception))
        finally:
            App.closeDocument(doc.Name)

    def test_build_override_courses(self):
        doc = document.build({"courses": 6})
        try:
            sheet = doc.getObject("Params")
            self.assertEqual(int(float(sheet.get(sheet.getCellFromAlias("courses")))), 6)
        finally:
            App.closeDocument(doc.Name)


if __name__ == "__main__":
    unittest.main()
