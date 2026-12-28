"""Whole-instrument structural check over fixed parameter combinations.

Plan step 1 (docs/variants-plan.md): each part's tests only check the parts it
mates with, so couplings between others go unnoticed. These build the whole
instrument and run openlute.checks.structural_problems over all printed
bodies at once.
"""
import unittest

from openlute import fc  # noqa: F401  # puts FreeCAD on the import path
import FreeCAD as App

from openlute.checks import structural_problems
from openlute.document import build, set_params
from openlute.params import reference_values, strings_for, widths_for

_REF = reference_values()
_WIDTHS = ("neck_width_heel", "neck_width_end", "pegbox_width")


def _set(**values):
    """A set written in the pre-step-5 params: neck_length, bridge_x and the widths
    are derived now, so convert them to string, margin and ratio overrides that
    build the same geometry. Widths a set leaves out keep the OL-R1 value."""
    neck_length = values.pop("neck_length", _REF["neck_length"])
    bridge_x = values.pop("bridge_x", _REF["bridge_x"])
    widths = {k: values.pop(k, _REF[k]) for k in _WIDTHS}
    values.update(strings_for(_REF, neck_length, bridge_x))
    values.update(widths_for(reference_values(overrides=values), **widths))
    return values


# Fixed multi-parameter sets, each within the individually tested ranges.
# Every set passes when built fresh with build(values).
SETS = [
    ("small", _set(body_width=262.44, neck_length=214.74,
                   neck_width_heel=70.209, neck_width_end=57.753,
                   pegbox_width=51.048, nut_course_pitch=8.208, bridge_x=43.029)),
    ("large", _set(body_width=306.18, neck_length=262.46,
                   neck_width_heel=85.811, neck_width_end=70.587,
                   pegbox_width=62.392,
                   nut_course_pitch=10.032, bridge_x=52.591)),
    ("wide_body_narrow_neck", _set(body_width=306.18, neck_width_heel=70.209,
                                   neck_width_end=57.753, nut_course_pitch=8.208,
                                   soundboard_split_x_ratio=180.0 / 433.11,
                                   bridge_x=52.591, bowl_split_offset=50.0,
                                   rose_x_ratio=270.0 / 433.11)),
    ("narrow_body_wide_neck", _set(body_width=262.44, neck_width_heel=85.811,
                                   neck_width_end=70.587,
                                   soundboard_split_x_ratio=190.0 / 433.11,
                                   bridge_x=43.029, pegbox_depth=22.0)),
]


class CombinationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build()

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_reference(self):
        self.assertEqual(structural_problems(self.doc), [])

    def test_combinations(self):
        ref = reference_values()
        for name, values in SETS:
            with self.subTest(set=name):
                try:
                    set_params(self.doc, values)
                    self.assertEqual(structural_problems(self.doc), [])
                finally:
                    set_params(self.doc, {a: ref[a] for a in values})

    def test_detects_overlap(self):
        # The known-bad case since step 4 part 2 made the splits relative: the bowl
        # split follows the soundboard split, so a gap under ~17 mm collides the
        # bowl halves (step 1 scan, docs/param-limits.md: offset 12 overlaps
        # BowlBottom into BowlTop by ~54 mm³).
        try:
            set_params(self.doc, {"bowl_split_offset": 12.0})
            problems = structural_problems(self.doc)
        finally:
            set_params(self.doc, {"bowl_split_offset": 17.0})
        self.assertTrue(
            any(p.startswith("overlap BowlBottom BowlTop") for p in problems),
            "expected an overlap BowlBottom BowlTop entry, got %r" % (problems,))


if __name__ == "__main__":
    unittest.main()
