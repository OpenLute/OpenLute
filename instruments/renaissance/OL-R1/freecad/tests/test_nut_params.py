"""Tests for the nut parameter rows and helpers (no geometry)."""
import unittest

from openlute import document  # imports FreeCAD via openlute.fc
from openlute.params import course_y, nut_expected, nut_strings, reference_values

import FreeCAD as App


class TestNutStrings(unittest.TestCase):
    def test_reference_strings(self):
        ys = nut_strings(reference_values())
        self.assertEqual(len(ys), 13)
        self.assertAlmostEqual(ys[0], 27.88, delta=0.005)
        self.assertAlmostEqual(ys[-1], -26.84, delta=0.005)
        self.assertAlmostEqual(ys[1], 21.06, delta=0.005)
        self.assertAlmostEqual(ys[2], 18.76, delta=0.005)
        for j in range(1, len(ys)):
            want = 6.82 if j % 2 == 1 else 2.30
            self.assertAlmostEqual(ys[j - 1] - ys[j], want, delta=0.005,
                                   msg="gap %d" % j)

    def test_centred_offset(self):
        p = reference_values()
        p["nut_string_offset"] = 0.0
        ys = nut_strings(p)
        self.assertAlmostEqual(ys[0], 27.36, delta=1e-9)
        self.assertAlmostEqual(ys[-1], -27.36, delta=1e-9)

    def test_six_courses(self):
        p = reference_values()
        p["courses"] = 6
        self.assertEqual(len(nut_strings(p)), 11)

    def test_wider_pitch_widens_the_nut(self):
        # step 5 part 2: the neck widths follow the strings, so the margins hold
        ref = reference_values()
        p = reference_values(overrides={"nut_course_pitch": ref["nut_course_pitch"] * 1.1})
        self.assertEqual(len(nut_strings(p)), 13)
        self.assertAlmostEqual(
            nut_expected(p)["half_back"] - nut_expected(ref)["half_back"],
            (p["neck_width_end"] - ref["neck_width_end"]) / 2, delta=0.1)

    def test_margin_too_small(self):
        p = reference_values(overrides={"neck_margin_end": 4.0})
        with self.assertRaises(ValueError) as cm:
            nut_strings(p)
        self.assertIn("nut_course_pitch", str(cm.exception))

    def test_pitch_narrower(self):
        p = reference_values()
        p["nut_course_pitch"] *= 0.9
        self.assertEqual(len(nut_strings(p)), 13)


class TestNutExpected(unittest.TestCase):
    def test_reference(self):
        e = nut_expected(reference_values())
        self.assertAlmostEqual(e["back_x"], 645.81, delta=0.02)
        self.assertAlmostEqual(e["front_x"], 650.81, delta=0.02)
        self.assertAlmostEqual(e["base_z"], -2.5, delta=0.02)
        self.assertAlmostEqual(e["top_z"], -4.5, delta=0.02)
        self.assertAlmostEqual(e["half_back"], 30.54, delta=0.02)
        self.assertAlmostEqual(e["half_front"], 30.38, delta=0.02)


class TestCourseY(unittest.TestCase):
    def test_two_courses(self):
        ys = course_y(10, 5, 1, 2)
        self.assertEqual(len(ys), 3)
        for got, want in zip(ys, (10, 6, 5)):
            self.assertAlmostEqual(got, want, delta=1e-9)


class TestDocumentNut(unittest.TestCase):
    def test_nut_treble_y_and_set_params_guard(self):
        doc = document.build()
        try:
            sheet = doc.getObject("Params")
            value = float(sheet.get(sheet.getCellFromAlias("nut_treble_y")))
            self.assertAlmostEqual(value, 27.88, delta=1e-6)
            with self.assertRaises(ValueError):
                document.set_params(doc, {"neck_margin_end": 4.0})
            value = float(sheet.get(sheet.getCellFromAlias("neck_margin_end")))
            self.assertAlmostEqual(value, reference_values()["neck_margin_end"], delta=1e-9)
            document.check_params(doc)  # a fresh build validates
        finally:
            App.closeDocument(doc.Name)


if __name__ == "__main__":
    unittest.main()
