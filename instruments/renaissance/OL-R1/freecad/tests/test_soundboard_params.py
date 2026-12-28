"""Tests for the soundboard parameter rows and helpers (no geometry)."""
import unittest

from openlute import document  # imports FreeCAD via openlute.fc
from openlute.params import bridge_holes, reference_values, rose_span, soundboard_expected

import FreeCAD as App


class TestBridgeHoles(unittest.TestCase):
    def test_reference_holes(self):
        holes = bridge_holes(reference_values())
        self.assertEqual(len(holes), 13)
        want = (39.622, 30.455, 25.455, 16.288, 11.288, 2.122, -2.878, -12.045,
                -17.045, -26.212, -31.212, -40.378, -45.378)
        for (y, _), y_want in zip(holes, want):
            self.assertAlmostEqual(y, y_want, delta=0.002)
        self.assertAlmostEqual(holes[0][1], -6.186, delta=0.01)   # at y 39.622
        self.assertAlmostEqual(holes[-1][1], -6.483, delta=0.01)  # at y -45.378

    def test_centred_offset(self):
        p = reference_values()
        p["bridge_string_offset"] = 0.0
        holes = bridge_holes(p)
        half_span = 3 * p["bridge_course_pitch"]  # (courses - 1) * pitch / 2 = 42.5001
        self.assertAlmostEqual(holes[0][0], half_span, delta=1e-6)
        self.assertAlmostEqual(holes[-1][0], -half_span, delta=1e-6)

    def test_six_courses(self):
        p = reference_values()
        p["courses"] = 6
        self.assertEqual(len(bridge_holes(p)), 11)

    def test_wider_pitch_lengthens_the_bridge(self):
        # step 5 part 2: the bridge length follows the holes, the end margins hold
        ref = reference_values()
        pitch = ref["bridge_course_pitch"] * 1.1
        p = reference_values(overrides={"bridge_course_pitch": pitch})
        self.assertEqual(len(bridge_holes(p)), 13)
        self.assertAlmostEqual(p["bridge_length"], 6 * pitch + 15.0, delta=1e-3)
        self.assertAlmostEqual(p["bridge_y"], ref["bridge_y"], delta=1e-9)

    def test_end_margin_too_small(self):
        p = reference_values(overrides={"bridge_end_bass": 1.5})
        with self.assertRaises(ValueError) as cm:
            bridge_holes(p)
        self.assertIn("bridge_course_pitch", str(cm.exception))

    def test_pitch_narrower(self):
        p = reference_values()
        p["bridge_course_pitch"] *= 0.9
        self.assertEqual(len(bridge_holes(p)), 13)


class TestSoundboardExpected(unittest.TestCase):
    def test_reference(self):
        e = soundboard_expected(reference_values())
        self.assertAlmostEqual(e["end_x"], 433.11, delta=1e-6)
        self.assertAlmostEqual(e["split_x"], 200.0, delta=1e-6)
        self.assertAlmostEqual(e["half"], 145.8, delta=1e-6)
        self.assertAlmostEqual(e["face_z"], -2.5, delta=1e-6)


class TestRoseSpan(unittest.TestCase):
    def test_reference(self):
        lo, hi = rose_span(reference_values())
        self.assertAlmostEqual(lo, 260.0 - 84.777 / 2, places=6)
        self.assertAlmostEqual(hi, 260.0 + 84.777 / 2, places=6)

    def test_too_close_to_joint_or_end(self):
        for ov in ({"rose_x_ratio": 245.0 / 433.11}, {"rose_x_ratio": 387.0 / 433.11},
                   {"soundboard_split_x_ratio": 215.0 / 433.11},
                   {"rose_diameter": 120.0}):
            with self.subTest(ov=ov), self.assertRaises(ValueError):
                rose_span(reference_values(overrides=ov))

    def test_just_fits(self):
        rose_span(reference_values(overrides={"rose_x_ratio": 247.4 / 433.11}))


class TestDocumentSoundboard(unittest.TestCase):
    def test_bridge_rows_and_set_params_guard(self):
        doc = document.build()
        try:
            sheet = doc.getObject("Params")
            value = float(sheet.get(sheet.getCellFromAlias("bridge_treble_y")))
            self.assertAlmostEqual(value, 39.622, delta=0.001)
            value = float(sheet.get(sheet.getCellFromAlias("bridge_tail_radius")))
            self.assertAlmostEqual(value, 14.51, delta=0.01)
            value = float(sheet.get(sheet.getCellFromAlias("bridge_height_bass")))
            self.assertAlmostEqual(value, 7.0, delta=1e-6)
            with self.assertRaises(ValueError):
                document.set_params(doc, {"bridge_end_bass": 1.5})
            value = float(sheet.get(sheet.getCellFromAlias("bridge_end_bass")))
            self.assertAlmostEqual(value, reference_values()["bridge_end_bass"], delta=1e-9)
            document.check_params(doc)  # a fresh build validates
        finally:
            App.closeDocument(doc.Name)


if __name__ == "__main__":
    unittest.main()
