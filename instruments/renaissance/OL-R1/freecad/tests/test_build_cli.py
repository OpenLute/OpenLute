"""Tests for the build CLI and STL export (variants plan step 6 part 2)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

from openlute import document  # imports openlute.fc, then FreeCAD
from openlute.build import main as build_main, parse_args
from openlute.presets import load_preset, resolve
from openlute.stl import _RECORD, read_stl, volume, write_stl

import FreeCAD as App

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Unit tetrahedron at the origin, outward-oriented (right-hand rule).
_O, _A, _B, _C = (0., 0., 0.), (1., 0., 0.), (0., 1., 0.), (0., 0., 1.)
_TETRA = np.array([[_O, _B, _A], [_O, _A, _C], [_O, _C, _B], [_A, _B, _C]])


class StlRoundTrip(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "tetra.stl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_write_read_round_trip_volume_and_normals(self):
        write_stl(self.path, _TETRA)
        tris = read_stl(self.path)
        self.assertEqual(tris.shape, (4, 3, 3))
        np.testing.assert_allclose(tris, _TETRA, atol=1e-7)
        self.assertAlmostEqual(volume(tris), 1.0 / 6, delta=1e-6)
        normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        offsets = tris.mean(axis=1) - np.array([0.25, 0.25, 0.25])
        self.assertTrue(np.all(np.einsum("ij,ij->i", normals, offsets) > 0))

    def test_stored_normals_are_unit_and_degenerate_zero(self):
        tris = np.vstack([_TETRA, [[_O, _A, (2., 0., 0.)]]])  # last: degenerate
        write_stl(self.path, tris)
        with open(self.path, "rb") as f:
            data = f.read()
        self.assertEqual(len(data), 84 + 50 * 5)
        records = np.frombuffer(data, _RECORD, count=5, offset=84)
        normals = records["normal"].astype(float)
        np.testing.assert_allclose(np.linalg.norm(normals[:4], axis=1), 1.0,
                                   atol=1e-6)
        np.testing.assert_allclose(normals[4], np.zeros(3), atol=1e-9)
        self.assertTrue((records["attr"] == 0).all())
        np.testing.assert_allclose(records["v"].astype(float), tris, atol=1e-7)


class ParseArgs(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(parse_args(["--out", "d"]),
                         ("R7", {}, "d", (305.0, 305.0, 280.0), 3.0, "full",
                          0.01))

    def test_layout_choices(self):
        self.assertEqual(parse_args(["--layout", "split", "--out", "d"])[5], "split")
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            parse_args(["--layout", "halves", "--out", "d"])

    def test_bed_and_margin(self):
        args = parse_args(["--bed", "220x220X250", "--margin", "1.5", "--out", "d"])
        self.assertEqual(args[3:5], ((220.0, 220.0, 250.0), 1.5))
        for bad in ("220x220", "axbxc", "0x220x250"):
            with self.subTest(bed=bad), self.assertRaises(SystemExit), \
                    mock.patch("sys.stderr"):
                parse_args(["--bed", bad, "--out", "d"])

    def test_tolerance(self):
        args = parse_args(["--tolerance", "0.05", "--out", "d"])
        self.assertEqual(args[6], 0.05)
        for bad in ("0", "-1", "nan", "2", "fine"):
            with self.subTest(tolerance=bad), self.assertRaises(SystemExit), \
                    mock.patch("sys.stderr"):
                parse_args(["--tolerance", bad, "--out", "d"])

    def test_repeated_set_types(self):
        preset, sets, out, _, _, _, _ = parse_args(
            ["--preset", "R7", "--set", "courses=8",
             "--set", "body_width=150.5", "--set", "rose_diameter=wide",
             "--out", "d"])
        self.assertEqual((preset, out), ("R7", "d"))
        self.assertEqual(sets["courses"], 8)
        self.assertIsInstance(sets["courses"], int)
        self.assertEqual(sets["body_width"], 150.5)
        self.assertIsInstance(sets["body_width"], float)
        self.assertEqual(sets["rose_diameter"], "wide")


class ValidationRefusal(unittest.TestCase):
    def test_bad_courses_exits_2_writes_nothing(self):
        with tempfile.TemporaryDirectory() as out:
            proc = subprocess.run(
                [sys.executable, "-m", "openlute.build",
                 "--set", "courses=9", "--out", out],
                capture_output=True, text=True, cwd=REPO)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("courses", proc.stderr)
            self.assertEqual(os.listdir(out), [])

    def test_unknown_preset_exits_2_without_traceback(self):
        with tempfile.TemporaryDirectory() as out:
            proc = subprocess.run(
                [sys.executable, "-m", "openlute.build", "--preset", "nope",
                 "--out", out],
                capture_output=True, text=True, cwd=REPO)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("R7", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertEqual(os.listdir(out), [])

    def test_split_layout_on_a_full_size_preset_exits_2(self):
        # tasks/print-2-split.md: refused, naming the travel presets, until a
        # later task covers the full-size bodies.
        with tempfile.TemporaryDirectory() as out:
            proc = subprocess.run(
                [sys.executable, "-m", "openlute.build", "--preset", "R7",
                 "--layout", "split", "--out", out],
                capture_output=True, text=True, cwd=REPO)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("R6-travel and R7-travel", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertEqual(os.listdir(out), [])

    def test_split_layout_flag_cannot_be_set_directly(self):
        with tempfile.TemporaryDirectory() as out:
            proc = subprocess.run(
                [sys.executable, "-m", "openlute.build", "--preset", "R7-travel",
                 "--set", "split_layout=1", "--out", out],
                capture_output=True, text=True, cwd=REPO)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("--layout split", proc.stderr)
            self.assertEqual(os.listdir(out), [])


class SmallBed(unittest.TestCase):
    def test_parts_too_big_exit_3_with_files_written(self):
        with tempfile.TemporaryDirectory() as out:
            proc = subprocess.run(
                [sys.executable, "-m", "openlute.build", "--bed", "240x240x200",
                 "--out", out],
                capture_output=True, text=True, cwd=REPO)
            self.assertEqual(proc.returncode, 3, proc.stderr[-2000:])
            for part in ("BowlTop", "BowlBottom", "SoundboardTop"):
                self.assertIn("%s doesn't fit the bed" % part, proc.stderr)
            self.assertNotIn("Neck doesn't fit", proc.stderr)
            self.assertIn("R7_BowlTop.stl", os.listdir(out))


class RealBuild(unittest.TestCase):
    """One default (R7) build, run once for the class."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = cls.tmp.name
        cls.preset = load_preset("R7")
        cls.name = cls.preset["name"]
        cls.status = build_main(["--out", cls.out])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_exit_status_is_zero(self):
        self.assertEqual(self.status, 0)

    def test_files_are_exactly_fcstd_json_and_one_stl_per_printed_part(self):
        files = {f for f in os.listdir(self.out) if not f.startswith(".")}
        expected = {"%s.FCStd" % self.name, "%s.json" % self.name}
        expected |= {"%s_%s.stl" % (self.name, part)
                     for part in document.PRINTED_PARTS}
        self.assertEqual(files, expected)
        for part in document.HIDDEN_BODIES:
            self.assertNotIn("%s_%s.stl" % (self.name, part), files)

    def test_json_records_the_exact_inputs(self):
        with open(os.path.join(self.out, self.name + ".json")) as f:
            data = json.load(f)
        self.assertEqual(data["preset"], self.name)
        self.assertEqual(data["layout"], "full")
        self.assertEqual(data["overrides"], resolve(self.preset))

    def test_stl_volumes_match_shape_volumes(self):
        doc = App.openDocument(os.path.join(self.out, self.name + ".FCStd"))
        try:
            for part in document.PRINTED_PARTS:
                stl = os.path.join(self.out, "%s_%s.stl" % (self.name, part))
                got = volume(read_stl(stl))
                want = doc.getObject(part).Shape.Volume
                self.assertGreater(got, 0.0, "%s STL orientation" % part)
                self.assertAlmostEqual(got, want, delta=0.005 * want,
                                       msg=part)
        finally:
            App.closeDocument(doc.Name)


if __name__ == "__main__":
    unittest.main()
