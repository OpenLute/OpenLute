"""Tests for reference_values override handling (pure Python, no FreeCAD)."""
import unittest

from openlute.params import ROWS, reference_values


class TestReferenceValuesOverrides(unittest.TestCase):
    def test_derived_override_raises(self):
        # neck_length is derived since step 5; it used to be dropped silently, so
        # sweeps over it tested the reference instead.
        with self.assertRaisesRegex(ValueError, "neck_length is derived"):
            reference_values(overrides={"neck_length": 300.0})

    def test_unknown_override_raises(self):
        with self.assertRaisesRegex(ValueError, "no_such_row is not a parameter"):
            reference_values(overrides={"no_such_row": 1.0})

    def test_every_derived_row_rejected(self):
        for alias, _, kind, _ in ROWS:
            if kind == "derived":
                with self.subTest(alias=alias), self.assertRaises(ValueError):
                    reference_values(overrides={alias: 1.0})

    def test_input_overrides_apply(self):
        ref = reference_values()
        for alias, _, kind, _ in ROWS:
            if kind in ("param", "build", "const"):
                p = reference_values(overrides={alias: ref[alias]})
                self.assertEqual(p[alias], ref[alias])
        p = reference_values(overrides={"body_length": 441.77})
        self.assertAlmostEqual(p["neck_heel_x"], 441.77 - ref["neck_heel_inset"])


if __name__ == "__main__":
    unittest.main()
