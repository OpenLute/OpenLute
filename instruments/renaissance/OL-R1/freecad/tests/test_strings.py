"""String length, frets to body and courses set the neck, nut, pegbox and bridge
(variants plan step 5; tasks/strings-1-length.md, strings-2-widths.md)."""
import math
import unittest

from openlute import fc  # noqa: F401  # puts FreeCAD on the import path
import FreeCAD as App
import Part

from openlute.document import build, set_params
from openlute.params import (param_names, reference_values, string_spread, strings_for,
                             widths_for)


def _fret_x(p, n):
    """X of fret `n` (12-TET) for the strings in `p`."""
    return p["string_nut_x"] - p["string_length"] * (1 - 2 ** (-n / 12))


class PureTest(unittest.TestCase):
    def test_reference_unchanged(self):
        p = reference_values()
        self.assertAlmostEqual(p["string_length"], 596.32, delta=1e-9)
        self.assertAlmostEqual(p["frets_to_body"], 7.719, delta=5e-4)
        self.assertAlmostEqual(p["neck_length"], 238.6, delta=1e-9)
        self.assertAlmostEqual(p["bridge_x"], 47.81, delta=1e-9)
        # strings leave the nut at the slot-floor apex, the bridge at the hole mouths
        nut_back = p["neck_heel_x"] + p["neck_length"] - p["nut_length"]
        self.assertAlmostEqual(p["string_nut_x"], nut_back + p["nut_slot_dx"], delta=1e-9)
        self.assertAlmostEqual(p["string_bridge_x"], p["bridge_x"] + 3.5, delta=1e-9)

    def test_body_joins_at_frets_to_body(self):
        for frets in (7.0, 8.0, 9.0):
            with self.subTest(frets_to_body=frets):
                p = reference_values(overrides={"frets_to_body": frets})
                self.assertAlmostEqual(_fret_x(p, frets), p["body_length"], delta=1e-9)
                self.assertAlmostEqual(p["string_nut_x"] - p["string_bridge_x"],
                                       p["string_length"], delta=1e-9)

    def test_fret_8_lengthens_the_neck(self):
        ref = reference_values()
        p = reference_values(overrides={"frets_to_body": 8.0})
        # fret 8 is 220.7 from the OL-R1 nut, against 214.52 to the body joint
        grow = ref["string_length"] * (1 - 2 ** (-8 / 12)) - 214.52
        self.assertAlmostEqual(p["neck_length"] - ref["neck_length"], grow, delta=1e-9)
        # the joint stays put, so the nut and the bridge both move toward the neck
        self.assertAlmostEqual(p["bridge_x"] - ref["bridge_x"], grow, delta=1e-9)

    def test_strings_for_round_trips(self):
        ref = reference_values()
        for neck_length, bridge_x in ((214.74, 43.029), (262.46, 52.591), (238.6, 47.81)):
            with self.subTest(neck_length=neck_length, bridge_x=bridge_x):
                p = reference_values(overrides=strings_for(ref, neck_length, bridge_x))
                self.assertAlmostEqual(p["neck_length"], neck_length, delta=1e-9)
                self.assertAlmostEqual(p["bridge_x"], bridge_x, delta=1e-9)

    def test_kinds(self):
        names = param_names()
        self.assertIn("string_length", names)
        self.assertIn("frets_to_body", names)
        self.assertNotIn("neck_length", names)
        self.assertNotIn("bridge_x", names)

    def test_pow_matches_freecad_semantics(self):
        # the sheet formula uses pow(a, b); a Python ^ would be XOR
        p = reference_values(overrides={"frets_to_body": 12.0})
        self.assertAlmostEqual(p["string_nut_x"] - p["body_length"],
                               p["string_length"] / 2, delta=1e-9)
        self.assertTrue(math.isfinite(p["bridge_x"]))


class WidthsTest(unittest.TestCase):
    """Part 2: the neck, pegbox and bridge widths follow the string fan."""

    def test_reference_unchanged(self):
        p = reference_values()
        for alias, want in (("neck_width_heel", 78.01), ("neck_width_end", 64.17),
                            ("pegbox_width", 56.72), ("bridge_length", 100.0),
                            ("bridge_y", -0.378), ("bridge_channel_length", 90.0)):
            self.assertAlmostEqual(p[alias], want, delta=1e-9, msg=alias)

    def test_spread_is_linear_between_bridge_and_nut(self):
        p = reference_values()
        self.assertAlmostEqual(string_spread(p, p["string_bridge_x"]), 6 * 14.1667,
                               delta=1e-9)
        self.assertAlmostEqual(string_spread(p, p["string_nut_x"]), 6 * 9.12, delta=1e-9)

    def test_courses_widen_everything(self):
        ref = reference_values()
        for courses in (6, 8):
            with self.subTest(courses=courses):
                p = reference_values(overrides={"courses": courses})
                n = courses - 7
                for x_alias, w_alias in (("neck_heel_x", "neck_width_heel"),
                                         ("neck_end_x", "neck_width_end")):
                    # the margin holds; the fan between the pitches adds n courses
                    t = (ref[x_alias] - ref["string_bridge_x"]) / ref["string_length"]
                    grow = n * (14.1667 + (9.12 - 14.1667) * t)
                    self.assertAlmostEqual(p[w_alias] - ref[w_alias], grow, delta=1e-9,
                                           msg=w_alias)
                # the ratio holds, but never below OL-R1's width (the pegs barely fit)
                self.assertAlmostEqual(p["pegbox_width"],
                                       max(p["neck_width_end"] * 56.72 / 64.17, 56.72),
                                       delta=1e-9)
                self.assertAlmostEqual(p["bridge_length"] - 100.0, n * 14.1667, delta=1e-9)
                self.assertAlmostEqual(p["bridge_y"], -0.378, delta=1e-9)

    def test_dovetail_keeps_its_share_of_the_neck(self):
        for courses, scale in ((7, 1.0), (6, None), (8, None)):
            with self.subTest(courses=courses):
                p = reference_values(overrides={"courses": courses})
                scale = scale or p["neck_width_heel"] / 78.01
                for alias, ref in (("dovetail_half_heel", 37.93),
                                   ("dovetail_half_shoulder_pos", 18.44),
                                   ("dovetail_half_shoulder_neg", 20.19)):
                    self.assertAlmostEqual(p[alias], ref * scale, delta=1e-9, msg=alias)
                self.assertLess(p["dovetail_half_heel"], p["neck_half_heel"])

    def test_body_end_follows_only_a_wider_neck(self):
        for overrides, want in (({}, 0.0), ({"courses": 6}, 0.0), ({"courses": 8}, 5.47),
                                ({"body_width": 267.0}, 3.24)):
            with self.subTest(**overrides):
                p = reference_values(overrides=overrides)
                self.assertAlmostEqual(p["body_end_widen"], want, delta=0.01)
                self.assertAlmostEqual(p["bowl_tip_r"], p["soundboard_half"] * 0.198354
                                       + p["body_end_widen"], delta=1e-9)

    def test_pegbox_floor(self):
        self.assertAlmostEqual(reference_values(overrides={"courses": 6})["pegbox_width"],
                               56.72, delta=1e-9)
        p = reference_values(overrides={"courses": 8})
        self.assertAlmostEqual(p["pegbox_width"], p["neck_width_end"] * 56.72 / 64.17,
                               delta=1e-9)
        self.assertGreater(p["pegbox_width"], 56.72)

    def test_widths_for_round_trips(self):
        ref = reference_values()
        p = reference_values(overrides=widths_for(ref, 70.209, 57.753, 51.048))
        for alias, want in (("neck_width_heel", 70.209), ("neck_width_end", 57.753),
                            ("pegbox_width", 51.048)):
            self.assertAlmostEqual(p[alias], want, delta=1e-9, msg=alias)

    def test_kinds(self):
        names = param_names()
        for alias in ("neck_margin_heel", "neck_margin_end", "pegbox_width_ratio",
                      "bridge_end_treble", "bridge_end_bass", "pegbox_min_width"):
            self.assertIn(alias, names)
        for alias in ("neck_width_heel", "neck_width_end", "pegbox_width", "bridge_y",
                      "bridge_length"):
            self.assertNotIn(alias, names)


class BuildTest(unittest.TestCase):
    """The sheet derives the same positions, and the parts move to them."""

    CASES = ({"string_length": 580.0}, {"frets_to_body": 8.0},
             {"string_length": 610.0, "frets_to_body": 7.0})

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="Strings")

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def _bridge_bounds(self, p):
        """X extent of SoundboardBottom below the playing face: the bridge."""
        shape = self.doc.getObject("SoundboardBottom").Shape
        box = Part.makeBox(p["soundboard_split_x"], 400, 20,
                           App.Vector(0, -200, p["soundboard_face_z"] - 20.1))
        bb = shape.common(box).BoundBox
        return bb.XMin, bb.XMax

    def test_cases(self):
        ref = reference_values()
        sheet = self.doc.getObject("Params")
        # the cut just below the face clips the tapered wings, so compare shifts
        ref_lo, ref_hi = self._bridge_bounds(ref)
        for ov in self.CASES:
            with self.subTest(**ov):
                p = reference_values(overrides=ov)
                try:
                    set_params(self.doc, ov)
                    for alias in ("string_nut_x", "neck_length", "bridge_x"):
                        self.assertAlmostEqual(
                            float(sheet.get(sheet.getCellFromAlias(alias))), p[alias],
                            delta=1e-6, msg=alias)
                    front = p["neck_heel_x"] + p["neck_length"]
                    for name in ("Nut", "Pegbox"):
                        self.assertAlmostEqual(
                            self.doc.getObject(name).Shape.BoundBox.XMax, front,
                            delta=0.05, msg=name)
                    lo, hi = self._bridge_bounds(p)
                    shift = p["bridge_x"] - ref["bridge_x"]
                    self.assertAlmostEqual(lo, ref_lo + shift, delta=0.05)
                    self.assertAlmostEqual(hi, ref_hi + shift, delta=0.05)
                finally:
                    set_params(self.doc, {a: ref[a] for a in ov})


class CoursesTest(unittest.TestCase):
    """Parts 2 and 3: whole instruments at 6 and 8 courses build clean, with the nut,
    pegbox and bridge widths and the pegbox height changed as predicted."""

    COURSES = (6, 8)

    @classmethod
    def setUpClass(cls):
        cls.ref_doc = build(name="Strings7")
        cls.docs = {c: build({"courses": c}, name="Strings%d" % c) for c in cls.COURSES}

    @classmethod
    def tearDownClass(cls):
        for doc in (cls.ref_doc, *cls.docs.values()):
            App.closeDocument(doc.Name)

    @staticmethod
    def _sizes(doc, p):
        """Y extents of the nut, the pegbox and the bridge (below the playing face),
        and the pegbox's Z extent."""
        out = {}
        for name in ("Nut", "Pegbox"):
            bb = doc.getObject(name).Shape.BoundBox
            out[name] = bb.YMax - bb.YMin
        out["pegbox height"] = doc.getObject("Pegbox").Shape.BoundBox.ZLength
        box = Part.makeBox(p["soundboard_split_x"], 400, 20,
                           App.Vector(0, -200, p["soundboard_face_z"] - 20.1))
        bb = doc.getObject("SoundboardBottom").Shape.common(box).BoundBox
        out["bridge"] = bb.YMax - bb.YMin
        return out

    def test_clean(self):
        from openlute.checks import structural_problems
        for courses, doc in self.docs.items():
            with self.subTest(courses=courses):
                self.assertEqual(structural_problems(doc), [])

    def test_sizes_change_as_predicted(self):
        def neck_width(q, x):
            # the neck envelope, linear from the heel face to the end face and beyond
            t = (x - q["neck_heel_x"]) / (q["neck_end_x"] - q["neck_heel_x"])
            return q["neck_width_heel"] + (q["neck_width_end"] - q["neck_width_heel"]) * t

        ref = reference_values()
        before = self._sizes(self.ref_doc, ref)
        # the nut is the envelope's width at its back face, 15 past the end face
        nut_x = ref["neck_heel_x"] + ref["neck_length"] - ref["nut_length"]
        for courses, doc in self.docs.items():
            p = reference_values(overrides={"courses": courses})
            after = self._sizes(doc, p)
            grow = {"Nut": neck_width(p, nut_x) - neck_width(ref, nut_x),
                    "Pegbox": p["pegbox_width"] - ref["pegbox_width"],
                    "pegbox height": p["pegbox_length"] - ref["pegbox_length"],
                    "bridge": p["bridge_length"] - ref["bridge_length"]}
            for name, want in grow.items():
                with self.subTest(courses=courses, size=name):
                    self.assertAlmostEqual(after[name] - before[name], want, delta=0.02)

if __name__ == "__main__":
    unittest.main()
