"""tools/parallel_suite.py: pure functions and one small end-to-end run.

No FreeCAD: the end-to-end run uses two throwaway test modules in a temp dir.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(__file__), os.pardir, "tools", "parallel_suite.py")
_spec = importlib.util.spec_from_file_location("parallel_suite_under_test", TOOL)
ps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ps)


def log(tail):
    return "test_a (m.T.test_a) ... ok\n\n" + "-" * 70 + "\n" + tail + "\n"


class ParseResultTest(unittest.TestCase):
    def test_ok(self):
        r = ps.parse_result(log("Ran 3 tests in 1.2s\n\nOK"), 0)
        self.assertTrue(r["ok"])
        self.assertEqual((r["tests"], r["failures"], r["errors"]), (3, 0, 0))

    def test_ok_with_expected_failure(self):
        r = ps.parse_result(log("Ran 5 tests in 1.2s\n\nOK (expected failures=1)"), 0)
        self.assertTrue(r["ok"])
        self.assertEqual((r["tests"], r["expected_failures"]), (5, 1))

    def test_failed_counts(self):
        r = ps.parse_result(
            log("Ran 9 tests in 1.2s\n\nFAILED (failures=2, errors=1, skipped=3)"), 1)
        self.assertFalse(r["ok"])
        self.assertEqual((r["tests"], r["failures"], r["errors"], r["skipped"]),
                         (9, 2, 1, 3))

    def test_crash_without_ran_line(self):
        r = ps.parse_result("test_a (m.T.test_a) ... ", -11)
        self.assertFalse(r["ok"])
        self.assertEqual((r["tests"], r["errors"]), (0, 1))

    def test_ok_line_with_nonzero_returncode(self):
        r = ps.parse_result(log("Ran 3 tests in 1.2s\n\nOK"), 1)
        self.assertFalse(r["ok"])
        self.assertGreaterEqual(r["errors"], 1)

    def test_last_ran_line_wins(self):
        text = log("Ran 1 test in 0.1s\n\nOK") + log("Ran 4 tests in 0.1s\n\nOK")
        self.assertEqual(ps.parse_result(text, 0)["tests"], 4)


class MergeTest(unittest.TestCase):
    def r(self, tests, ok=True, **counts):
        base = dict.fromkeys(ps._COUNT_KEYS, 0)
        base.update(tests=tests, ok=ok, **counts)
        return base

    def test_all_ok(self):
        total = ps.merge([self.r(2), self.r(3, expected_failures=1)])
        self.assertTrue(total["ok"])
        self.assertEqual((total["tests"], total["expected_failures"]), (5, 1))
        self.assertEqual(ps.summary(total), "OK (expected failures=1)")

    def test_one_failed_module(self):
        total = ps.merge([self.r(2), self.r(3, ok=False, failures=1),
                          self.r(4, ok=False, errors=2, skipped=1)])
        self.assertFalse(total["ok"])
        self.assertEqual((total["tests"], total["failures"], total["errors"],
                          total["skipped"]), (9, 1, 2, 1))
        self.assertEqual(ps.summary(total), "FAILED (failures=1, errors=2, skipped=1)")


class OrderTest(unittest.TestCase):
    def test_longest_first(self):
        self.assertEqual(ps.order(["test_build_cli", "test_bowl_reference", "test_nut"],
                                  ps.KNOWN_SECONDS),
                         ["test_bowl_reference", "test_nut", "test_build_cli"])

    def test_unknown_counts_as_default_and_ties_by_name(self):
        known = {"a": 200, "b": 50}
        self.assertEqual(ps.order(["z", "b", "y", "a"], known), ["a", "y", "z", "b"])


class CpuGroupsTest(unittest.TestCase):
    def test_shared_mode_pair(self):
        self.assertEqual(ps.cpu_groups([15, 14], 1, 2), [[14, 15]])

    def test_sixteen_cores_eight_workers(self):
        groups = ps.cpu_groups(range(16), 8, 2)
        self.assertEqual(len(groups), 8)
        flat = [c for g in groups for c in g]
        self.assertEqual(sorted(flat), list(range(16)))
        self.assertTrue(all(len(g) == 2 for g in groups))

    def test_too_many_workers(self):
        with self.assertRaises(ValueError):
            ps.cpu_groups([14, 15], 2, 2)

    def test_unpinned(self):
        self.assertEqual(ps.cpu_groups([0], 3, 0), [[], [], []])


class EndToEndTest(unittest.TestCase):
    def run_tool(self, *args):
        return subprocess.run([sys.executable, TOOL] + list(args),
                              capture_output=True, text=True, timeout=300)

    def test_pass_and_fail_modules(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests, logs = os.path.join(tmp, "t"), os.path.join(tmp, "logs")
            os.mkdir(tests)
            for name, body in (("test_pass", "self.assertTrue(True)"),
                               ("test_fail", "self.assertEqual(1, 2)")):
                with open(os.path.join(tests, name + ".py"), "w") as fh:
                    fh.write("import unittest\n\nclass T(unittest.TestCase):\n"
                             "    def test_it(self):\n        %s\n" % body)
            out = self.run_tool("--workers", "2", "--cores-per-worker", "0",
                                "--start-dir", tests, "--log-dir", logs)
            self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
            self.assertIn("Ran 2 tests", out.stdout)
            self.assertIn("FAILED (failures=1)", out.stdout)
            self.assertIn("FAIL: test_it", out.stdout)
            self.assertEqual(sorted(os.listdir(logs)), ["test_fail.log", "test_pass.log"])

            bad = self.run_tool("--start-dir", tests, "--modules", "test_nope")
            self.assertEqual(bad.returncode, 2)
            many = self.run_tool("--start-dir", tests, "--workers", "999")
            self.assertEqual(many.returncode, 2)


if __name__ == "__main__":
    unittest.main()
