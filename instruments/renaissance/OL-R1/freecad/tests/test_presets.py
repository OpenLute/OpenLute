"""Preset layer tests (variants plan step 6 part 1).

Pure Python: no FreeCAD import, same as openlute.presets itself."""
import json
import tempfile
import unittest
from pathlib import Path

from openlute import presets
from openlute.params import reference_values


class PresetFiles(unittest.TestCase):
    def test_r7_is_listed_and_loads_case_insensitively(self):
        self.assertIn("R7", presets.preset_names())
        self.assertEqual(presets.load_preset("r7")["name"], "R7")

    def test_unknown_name_raises_naming_the_known_ones(self):
        with self.assertRaises(ValueError) as ctx:
            presets.load_preset("nope")
        self.assertIn("R7", str(ctx.exception))


    def test_old_name_loads_the_renamed_preset(self):
        # R6-/R7-small were renamed R6-/R7-travel; the old names must keep working.
        for old, new in (("R7-small", "R7-travel"), ("r6-SMALL", "R6-travel")):
            with self.subTest(name=old):
                self.assertEqual(presets.load_preset(old)["name"], new)
                self.assertEqual(presets.resolve(old), presets.resolve(new))
        self.assertEqual(presets.rename_note("R7-small"),
                         "preset R7-small was renamed R7-travel")
        self.assertIsNone(presets.rename_note("R7-travel"))

    def test_r7_travel_is_the_short_one(self):
        # R7-travel first named the full-length slim body (now R7-slim).
        self.assertEqual(presets.resolve("R7-travel")["string_length"], 550.0)
        self.assertNotIn("string_length", presets.resolve("R7-slim"))

    def test_renamed_targets_exist_and_old_names_are_free(self):
        current = {n.lower() for n in presets.preset_names()}
        for old, new in presets.RENAMED.items():
            self.assertEqual(old, old.lower())
            self.assertIn(new.lower(), current)
            self.assertNotIn(old, current)


class Resolve(unittest.TestCase):
    def test_r7_resolves_to_no_overrides(self):
        self.assertEqual(presets.resolve("R7"), {})

    def test_overrides_apply_on_top_of_an_empty_preset(self):
        self.assertEqual(presets.resolve("R7", {"courses": 8}), {"courses": 8})

    def test_later_override_beats_the_presets(self):
        preset = {"name": "T", "description": "", "overrides": {"courses": 6}}
        self.assertEqual(presets.resolve(preset, {"courses": 8}), {"courses": 8})

    def test_returns_a_new_dict(self):
        preset = {"name": "T", "description": "", "overrides": {"courses": 6}}
        merged = presets.resolve(preset)
        merged["courses"] = 8
        self.assertEqual(preset["overrides"], {"courses": 6})


class Validate(unittest.TestCase):
    def test_clean_value_sets_pass(self):
        self.assertEqual(presets.validate({}), [])
        self.assertEqual(presets.validate({"courses": 6}), [])
        self.assertEqual(presets.validate({"courses": 8}), [])

    def _only_problem(self, overrides):
        problems = presets.validate(overrides)
        self.assertEqual(len(problems), 1, overrides)
        return problems[0]

    def test_unknown_alias(self):
        msg = self._only_problem({"flux_capacitor": 1.0})
        self.assertTrue(msg.startswith("flux_capacitor:"), msg)

    def test_derived_row_is_not_overridable(self):
        msg = self._only_problem({"neck_length": 200.0})
        self.assertTrue(msg.startswith("neck_length:"), msg)

    def test_const_row_is_not_overridable(self):
        msg = self._only_problem({"neck_heel_inset": 10.0})
        self.assertTrue(msg.startswith("neck_heel_inset:"), msg)

    def test_non_numeric_value(self):
        msg = self._only_problem({"body_length": "abc"})
        self.assertTrue(msg.startswith("body_length:"), msg)

    def test_bool_value(self):
        msg = self._only_problem({"body_length": True})
        self.assertTrue(msg.startswith("body_length:"), msg)

    def test_nan_value(self):
        msg = self._only_problem({"body_length": float("nan")})
        self.assertTrue(msg.startswith("body_length:"), msg)

    def test_courses_must_be_a_whole_number_from_6_to_8(self):
        for courses in (5, 9, 7.5):
            msg = self._only_problem({"courses": courses})
            self.assertTrue(msg.startswith("courses:"), (courses, msg))

    def test_two_problems_are_reported_together(self):
        problems = presets.validate({"flux_capacitor": 1.0, "courses": 9})
        self.assertEqual(len(problems), 2)

    def test_failing_geometry_check_comes_through(self):
        # A 4 mm end margin narrows the neck past the nut's slot-wall rule.
        # No limits: 4.0 is also outside the tested range, which would stop
        # validate before the geometry checks.
        problems = presets.validate({"neck_margin_end": 4.0}, limits={})
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("nut", problems[0])

    def test_zero_string_length_reported_not_raised(self):
        # Divides by zero in the derived rows; validate must still not raise.
        problems = presets.validate({"string_length": 0}, limits={})
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("ZeroDivisionError", problems[0])


class TestedRanges(unittest.TestCase):
    """The range check, on a hand-made limits dict: the shipped
    docs/param-limits.json is a generated file, so tests must not read it."""

    LIMITS = {"body_width": (262.0, 306.0), "neck_length": (100.0, 400.0)}

    def test_inside_the_range_passes(self):
        self.assertEqual(presets.validate({"body_width": 280.0},
                                          limits=self.LIMITS), [])

    def test_exactly_on_the_bounds_passes(self):
        self.assertEqual(presets.validate({"body_width": 262.0},
                                          limits=self.LIMITS), [])
        self.assertEqual(presets.validate({"body_width": 306.0},
                                          limits=self.LIMITS), [])

    def test_below_and_above_get_one_message_naming_both_bounds(self):
        for value in (261.9, 306.1):
            problems = presets.validate({"body_width": value},
                                        limits=self.LIMITS)
            self.assertEqual(len(problems), 1, (value, problems))
            self.assertTrue(problems[0].startswith("body_width:"), problems[0])
            self.assertIn("262", problems[0])
            self.assertIn("306", problems[0])

    def test_limits_for_a_derived_alias_never_add_a_range_message(self):
        # neck_length is in the limits dict but is derived, not a param;
        # overriding it reports only the usual "derived" complaint.
        problems = presets.validate({"neck_length": 500.0},
                                    limits=self.LIMITS)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("derived", problems[0])

    def test_range_problem_stops_the_geometry_checks(self):
        # neck_margin_end 4.0 alone fails the nut check; paired with an
        # out-of-range body_width only the range message comes back.
        problems = presets.validate({"body_width": 200.0,
                                     "neck_margin_end": 4.0},
                                    limits=self.LIMITS)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith("body_width:"), problems[0])

    def test_empty_limits_behaves_as_before(self):
        problems = presets.validate({"neck_margin_end": 4.0}, limits={})
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("nut", problems[0])


class LoadLimits(unittest.TestCase):
    def test_missing_file_gives_no_limits(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(
                presets.load_limits(Path(d) / "absent.json"), {})

    def test_small_json_gives_the_last_ok_bounds(self):
        data = {
            "body_width": {
                "reference": 291.6,
                "down": {"last_ok": 276.9, "first_fail": 262.4,
                         "reason": "overlap"},
                "up": {"last_ok": 306.2, "first_fail": None, "reason": None},
            },
        }
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "limits.json"
            path.write_text(json.dumps(data))
            self.assertEqual(presets.load_limits(path),
                             {"body_width": (276.9, 306.2)})

    def test_reversed_bounds_are_ordered(self):
        # The pre-fix tool wrote down -0.2285 / up -0.5941 for a negative ratio.
        data = {"bottom_brace4_y_ratio": {
            "reference": -0.2539,
            "down": {"last_ok": -0.2285, "first_fail": None, "reason": None},
            "up": {"last_ok": -0.5941, "first_fail": -0.6347, "reason": "overlap"}}}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "limits.json"
            path.write_text(json.dumps(data))
            low, high = presets.load_limits(path)["bottom_brace4_y_ratio"]
        self.assertLess(low, high)
        self.assertEqual(presets.validate({"bottom_brace4_y_ratio": -0.2539},
                                          limits={"bottom_brace4_y_ratio": (low, high)}), [])


class Layouts(unittest.TestCase):
    """tasks/print-2-split.md: the split layout, travel presets only."""

    def test_full_layout_adds_nothing(self):
        for name in presets.preset_names():
            self.assertEqual(presets.resolve(name, layout="full"), presets.resolve(name),
                             name)

    def test_split_sets_the_flag_and_moves_the_joint_to_x_192(self):
        for name in ("R6-travel", "R7-travel", "r7-TRAVEL"):
            merged = presets.resolve(name, layout="split")
            self.assertEqual(merged["split_layout"], 1, name)
            p = reference_values(overrides=merged)
            self.assertAlmostEqual(p["soundboard_split_x"], 192.0, places=9)
            self.assertAlmostEqual(p["bowl_split_x"], 209.0, places=9)
            self.assertEqual(presets.validate(merged), [], name)

    def test_rose_clears_the_moved_joint_by_5_42(self):
        p = reference_values(overrides=presets.resolve("R7-travel", layout="split"))
        lo = p["rose_x"] - p["rose_diameter"] / 2
        self.assertAlmostEqual(lo - p["soundboard_split_x"], 5.42, places=2)

    def test_user_override_still_wins_over_the_layout(self):
        merged = presets.resolve("R7-travel", {"soundboard_split_x_ratio": 0.47},
                                 layout="split")
        self.assertEqual(merged["soundboard_split_x_ratio"], 0.47)

    def test_split_is_refused_for_other_presets(self):
        for name in presets.preset_names():
            if name in ("R6-travel", "R7-travel"):
                continue
            with self.subTest(preset=name), self.assertRaises(ValueError) as cm:
                presets.resolve(name, layout="split")
            self.assertIn("R6-travel and R7-travel", str(cm.exception))

    def test_unknown_layout_names_the_known_ones(self):
        with self.assertRaises(ValueError) as cm:
            presets.resolve("R7", layout="halves")
        self.assertIn("full, split", str(cm.exception))

    def test_split_layout_must_be_0_or_1(self):
        self.assertIn("split_layout: must be 0 or 1",
                      presets.validate({"split_layout": 2}, limits={}))


class EveryPresetFile(unittest.TestCase):
    def test_shape_and_buildability(self):
        for path in sorted(presets.PRESET_DIR.glob("*.json")):
            data = json.loads(path.read_text())
            self.assertEqual(set(data), {"name", "description", "overrides"},
                             str(path))
        for name in presets.preset_names():
            self.assertEqual(presets.validate(presets.resolve(name)), [], name)


if __name__ == "__main__":
    unittest.main()
