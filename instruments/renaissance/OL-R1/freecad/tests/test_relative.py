"""Positions as fractions of the body (variants plan step 4, parts 1 and 2).

Brace positions and lengths were fixed mm values, so a body size change left
them behind and they hit the bowl (body width ×0.9, body length ×0.95). The user
chose (2026-11-08) to store them as `<name>_ratio` params with the mm aliases
derived, so the whole instrument follows a body size change. The OL-R1 values
must not change.

Part 2 does the same for the soundboard split, the rose and Bowl-Bot bar 1, and
anchors Bowl-Top's solid end block to the body end (`bowl_block_inset`). One
exception, deliberately: the bowl split keeps a fixed 17 mm gap ahead of the
soundboard split instead of a fraction, because the step 1 scan
(docs/param-limits.md) shows the bowl halves collide under ~17 mm and a
fraction would shrink the gap on a smaller body.

Known failures at other body lengths, checked 2026-11-08 with fresh builds:
body length ×1.1 (476.42) now builds clean — part 2 fixed the bowl failure —
but body length ×0.9 (389.8) gave "overlap BottomBrace3 BowlBottom 2.209",
just over the then 2.0 tail allowance. The brace tail is meant to run into the
bowl tail and the overlap grows smoothly as the body shrinks, so step 6
(2026-11-13) raised `checks.structural_problems`' allowance to 2.5 for the
small presets; test_short_fresh_build covers it.

Body width ×1.1 (320.76) used to fail only through set_params ("overlap BowlBottom
BowlTop 21054.8"): five symmetric pocket depths in openlute/bowl.py (the Window
pockets of BowlBars/BowlTopBar, BowlLugs and BowlDoublers, plus Notch and Trim) were
set from the build-time width with no expression, so they stayed too short when the
width grew. Found with tools/recompute_diff.py; test_wide_recompute
is the regression test.
"""
import unittest

from openlute import fc  # noqa: F401  # puts FreeCAD on the import path
import FreeCAD as App

from openlute.checks import structural_problems
from openlute.document import build, set_params
from openlute.params import BRACES, param_names, reference_values

# Today's mm values, before this change: (x, y, length) per brace.
BRACE_MM = {
    "bottom_brace1": (141.5, 0.0, 260.0),
    "bottom_brace2": (111.5, 0.0, 260.0),
    "bottom_brace3": (52.0, 0.0, 100.0),
    "bottom_brace4": (58.575, -66.635, 70.0),
    "top_brace1": (323.5, 0.0, 190.0),
    "top_brace2": (366.5, 0.0, 150.0),
}


class RelativeParams(unittest.TestCase):
    """Pure (no build): the derived mm rows come back at today's values and
    follow body size changes."""

    def test_reference_unchanged(self):
        p = reference_values()
        for b, (x, y, length) in BRACE_MM.items():
            with self.subTest(brace=b):
                self.assertAlmostEqual(p[b + "_x"], x, delta=1e-9)
                self.assertAlmostEqual(p[b + "_y"], y, delta=1e-9)
                self.assertAlmostEqual(p[b + "_length"], length, delta=1e-9)
        self.assertAlmostEqual(p["connector_length"], 250.0, delta=1e-9)
        # part 2: split positions, rose and bowl features, at today's mm values
        for alias, value in (("soundboard_split_x", 200.0), ("bowl_split_x", 217.0),
                             ("rose_x", 260.0), ("bowl_block_x", 399.79),
                             ("bowl_bar1_x", 85.0)):
            with self.subTest(alias=alias):
                self.assertAlmostEqual(p[alias], value, delta=1e-9)

    def test_body_width_scaling(self):
        p = reference_values(overrides={"body_width": 262.44})
        self.assertAlmostEqual(p["bottom_brace1_length"], 234.0, delta=1e-9)
        self.assertAlmostEqual(p["bottom_brace4_y"], -66.635 * 0.9, delta=1e-9)

    def test_body_length_scaling(self):
        # 411.45 is the plan step 3 boundary (about ×0.95, but ×0.95 of 433.11
        # is 411.4545), so the expected x follows it exactly.
        p = reference_values(overrides={"body_length": 411.45})
        self.assertAlmostEqual(p["top_brace2_x"], 366.5 * 411.45 / 433.11,
                               delta=1e-9)

    def test_splits_rose_bowl_length_scaling(self):
        # part 2: the soundboard split, rose and bar 1 scale with body_length;
        # the bowl split keeps the fixed 17 mm gap; the end block follows the end
        p = reference_values(overrides={"body_length": 476.42})
        k = 476.42 / 433.11
        self.assertAlmostEqual(p["soundboard_split_x"], 200.0 * k, delta=1e-9)
        self.assertAlmostEqual(p["rose_x"], 260.0 * k, delta=1e-9)
        self.assertAlmostEqual(p["bowl_bar1_x"], 85.0 * k, delta=1e-9)
        self.assertAlmostEqual(p["bowl_split_x"], p["soundboard_split_x"] + 17.0,
                               delta=1e-9)
        self.assertAlmostEqual(p["bowl_block_x"], 476.42 - 33.32, delta=1e-9)

    def test_ratio_rows_are_params(self):
        names = param_names()
        for b in BRACES:
            for suffix in ("_x_ratio", "_y_ratio", "_length_ratio"):
                with self.subTest(alias=b + suffix):
                    self.assertIn(b + suffix, names)
                    self.assertNotIn(b + suffix[:-len("_ratio")], names)
        self.assertIn("connector_length_ratio", names)
        self.assertNotIn("connector_length", names)
        for alias in ("soundboard_split_x_ratio", "rose_x_ratio", "bowl_split_offset"):
            with self.subTest(alias=alias):
                self.assertIn(alias, names)
        for alias in ("soundboard_split_x", "rose_x", "bowl_split_x"):
            with self.subTest(alias=alias):
                self.assertNotIn(alias, names)


class RelativeBuild(unittest.TestCase):
    """Body size changes: the whole instrument stays structurally clean."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="RelativeBuild")

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_body_size_changes(self):
        for overrides in ({"body_width": 262.44}, {"body_width": 267.1},
                          {"body_length": 411.45}):
            with self.subTest(**overrides):
                set_params(self.doc, overrides)
                try:
                    self.assertEqual(structural_problems(self.doc), [])
                finally:
                    set_params(self.doc, {"body_width": 291.6,
                                          "body_length": 433.11})

    def test_wide_fresh_build(self):
        doc = build({"body_width": 320.76}, name="RelativeWide")
        try:
            self.assertEqual(structural_problems(doc), [])
        finally:
            App.closeDocument(doc.Name)

    def test_long_fresh_build(self):
        # body length ×1.1; clean since part 2 made the splits, rose and bowl
        # positions follow the body.
        doc = build({"body_length": 476.42}, name="RelativeLong")
        try:
            self.assertEqual(structural_problems(doc), [])
        finally:
            App.closeDocument(doc.Name)

    def test_short_fresh_build(self):
        # body length ×0.9, below the small presets' ×0.92: the tail overlap
        # (2.21) used to exceed the old 2.0 allowance.
        doc = build({"body_length": 389.8}, name="RelativeShort")
        try:
            self.assertEqual(structural_problems(doc), [])
            self.assertGreater(structural_problems(doc, tail_overlap=2.0), [])
        finally:
            App.closeDocument(doc.Name)

    def test_wide_recompute(self):
        # Regression: the bowl's symmetric pocket depths must follow body_width.
        set_params(self.doc, {"body_width": 320.76})
        try:
            self.assertEqual(structural_problems(self.doc), [])
        finally:
            set_params(self.doc, {"body_width": 291.6})


if __name__ == "__main__":
    unittest.main()
