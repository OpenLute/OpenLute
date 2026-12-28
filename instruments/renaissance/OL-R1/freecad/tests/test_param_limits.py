"""tools/param_limits.py: the pure ladder and record parts, no build."""
import importlib.util
import json
import os
import unittest
from unittest import mock

TOOL = os.path.join(os.path.dirname(__file__), os.pardir, "tools", "param_limits.py")


def load_tool():
    # A name other than "param_limits", so the module doesn't run main().
    spec = importlib.util.spec_from_file_location("param_limits_under_test", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = load_tool()


class Ladder(unittest.TestCase):
    def test_angle_uses_degree_offsets(self):
        self.assertEqual(tool.ladder("top_brace1_angle", 10.0),
                         ([5.0, 0.0, -10.0, -35.0], [15.0, 20.0, 30.0, 55.0]))

    def test_y_and_offset_use_mm_offsets(self):
        expected = ([3.0, 0.0, -5.0, -15.0], [7.0, 10.0, 15.0, 25.0])
        self.assertEqual(tool.ladder("bridge_y", 5.0), expected)
        self.assertEqual(tool.ladder("nut_string_offset", 5.0), expected)

    def test_x_offsets_include_strap_z(self):
        expected = ([95.0, 90.0, 80.0, 60.0], [105.0, 110.0, 120.0, 140.0])
        self.assertEqual(tool.ladder("rose_x", 100.0), expected)
        self.assertEqual(tool.ladder("strap_z", 100.0), expected)

    def test_other_parameters_scale(self):
        self.assertEqual(tool.ladder("body_width", 2.0),
                         ([1.9, 1.8, 1.6, 1.4, 1.2, 1.0], [2.1, 2.2, 2.4, 2.6, 3.0, 4.0]))

    def test_negative_reference_down_means_smaller(self):
        # bottom_brace4's ratio is negative; the 2026-11-11 run recorded a
        # "down" bound above its "up" bound.
        down, up = tool.ladder("bridge_end_bass", -2.0)
        self.assertTrue(all(v < -2.0 for v in down), down)
        self.assertTrue(all(v > -2.0 for v in up), up)

    def test_y_ratio_uses_ratio_offsets_from_zero(self):
        # Braces on the centreline have ratio 0, which a factor ladder never leaves.
        down, up = tool.ladder("bottom_brace1_y_ratio", 0.0)
        self.assertEqual(up, [0.01, 0.03, 0.07, 0.14])
        self.assertEqual(down, [-0.01, -0.03, -0.07, -0.14])


class Record(unittest.TestCase):
    def test_first_step_fails_so_last_ok_is_reference(self):
        self.assertEqual(tool.record(10.0, [(9.0, "rejected: too wide")]),
                         {"last_ok": 10.0, "first_fail": 9.0,
                          "reason": "rejected: too wide"})

    def test_fails_midway_and_later_steps_are_ignored(self):
        steps = [(9.0, None), (8.0, "overlap Nut Fretboard 0.500"), (7.0, None)]
        self.assertEqual(tool.record(10.0, steps),
                         {"last_ok": 9.0, "first_fail": 8.0,
                          "reason": "overlap Nut Fretboard 0.500"})

    def test_whole_ladder_passes(self):
        self.assertEqual(tool.record(10.0, [(9.0, None), (8.0, None)]),
                         {"last_ok": 8.0, "first_fail": None, "reason": None})


class ScanRestore(unittest.TestCase):
    """scan rebuilds when the document stays broken after restoring the
    reference (mocked: no real build)."""

    def run_scan(self, broken_after_restore):
        from unittest import mock
        import openlute.document  # noqa: F401  (FreeCAD on the path)
        import openlute.checks  # noqa: F401
        state = {"value": 1.0, "poisoned": False}

        def set_params(doc, ov):
            (state["value"],) = ov.values()
            if state["value"] != 1.0:
                state["poisoned"] = broken_after_restore

        def problems(doc):
            if state["value"] > 1.25:
                return ["overlap A B 2.100", "overlap Neck BowlTop 9.000"]
            return ["invalid X"] if state["poisoned"] else []

        builds = []

        def build():
            state["poisoned"] = False
            builds.append(1)
            return mock.Mock(Name="Fresh")

        with mock.patch("openlute.document.set_params", set_params), \
                mock.patch("openlute.document.build", build), \
                mock.patch("openlute.checks.structural_problems", problems), \
                mock.patch("FreeCAD.closeDocument"):
            entry, _ = tool.scan(mock.Mock(Name="Doc"), "some_width", 1.0)
        return entry, len(builds)

    def test_clean_restore_keeps_the_document(self):
        entry, builds = self.run_scan(False)
        self.assertNotIn("restore_problems", entry)
        self.assertEqual(builds, 0)
        self.assertEqual(entry["up"]["first_fail"], 1.3)
        # Every problem is kept, not just the first in sort order.
        self.assertEqual(entry["up"]["reason"],
                         "overlap A B 2.100; overlap Neck BowlTop 9.000")

    def test_broken_restore_is_recorded_and_rebuilt(self):
        entry, builds = self.run_scan(True)
        self.assertEqual(entry["restore_problems"],
                         {"down": "invalid X", "up": "invalid X"})
        self.assertEqual(builds, 2)


class Shard(unittest.TestCase):
    ALIASES = ["a", "b", "c", "d", "e"]

    def test_every_alias_in_exactly_one_shard_order_kept(self):
        shards = [tool.shard(self.ALIASES, k, 3) for k in range(3)]
        self.assertEqual(shards, [["a", "d"], ["b", "e"], ["c"]])
        self.assertEqual(sorted(sum(shards, [])), self.ALIASES)

    def test_more_shards_than_aliases_gives_empty_shards(self):
        shards = [tool.shard(["a", "b"], k, 4) for k in range(4)]
        self.assertEqual(shards, [["a"], ["b"], [], []])

    def test_bad_k_n(self):
        for k, n in ((2, 2), (-1, 2), (0, 0)):
            with self.assertRaises(ValueError):
                tool.shard(self.ALIASES, k, n)

    def test_bad_shard_argument_exits_2(self):
        with self.assertRaises(SystemExit) as cm, mock.patch("sys.stderr"):
            tool.main(["--shard", "3/2"])
        self.assertEqual(cm.exception.code, 2)


class MergeParts(unittest.TestCase):
    A, B, C = {"down": 1}, {"down": 2}, {"down": 3}

    def test_in_order_regardless_of_part_order(self):
        merged = tool.merge_parts([{"c": self.C, "b": self.B}, {"a": self.A}],
                                  ["a", "b", "c"])
        self.assertEqual(list(merged), ["a", "b", "c"])
        self.assertEqual(merged["b"], self.B)

    def test_identical_duplicate_accepted(self):
        merged = tool.merge_parts([{"a": self.A, "b": self.B}, {"b": dict(self.B)}],
                                  ["a", "b"])
        self.assertEqual(merged, {"a": self.A, "b": self.B})

    def test_missing_alias(self):
        with self.assertRaisesRegex(ValueError, "in no part: c"):
            tool.merge_parts([{"a": self.A, "b": self.B}], ["a", "b", "c"])

    def test_conflicting_duplicate(self):
        with self.assertRaisesRegex(ValueError, "different entries: b"):
            tool.merge_parts([{"a": self.A, "b": self.B}, {"b": self.C}], ["a", "b"])

    def test_unexpected_alias(self):
        with self.assertRaisesRegex(ValueError, "not expected: z"):
            tool.merge_parts([{"a": self.A, "z": self.C}], ["a"])


class MergeCommand(unittest.TestCase):
    """`--merge` end to end on real alias names, without FreeCAD."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def path(self, name, data=None):
        p = os.path.join(self.tmp.name, name)
        if data is not None:
            with open(p, "w") as fh:
                json.dump(data, fh)
        return p

    def test_merge_writes_out_in_only_order(self):
        names = tool_param_names()[:3]
        p0 = self.path("p0.json", {names[2]: {"x": 2}, names[0]: {"x": 0}})
        p1 = self.path("p1.json", {names[1]: {"x": 1}})
        out = self.path("out.json")
        with mock.patch("sys.stdout"):
            code = tool.main(["--only", ",".join(names), "--merge", out, p0, p1])
        self.assertEqual(code, 0)
        with open(out) as fh:
            text = fh.read()
        self.assertTrue(text.endswith("}\n"))
        self.assertEqual(list(json.loads(text)), names)

    def test_refused_merge_doesnt_write_out(self):
        names = tool_param_names()[:2]
        p0 = self.path("p0.json", {names[0]: {"x": 0}})
        out = self.path("out.json")
        with mock.patch("sys.stderr"):
            code = tool.main(["--only", ",".join(names), "--merge", out, p0])
        self.assertEqual(code, 1)
        self.assertFalse(os.path.exists(out))


def tool_param_names():
    from openlute.params import param_names
    return param_names()


if __name__ == "__main__":
    unittest.main()
