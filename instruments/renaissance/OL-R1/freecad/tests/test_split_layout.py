"""Split layout for the travel presets on 220 × 220 beds (tasks/print-2-split.md).

The split build is compared with the same preset unsplit at the same joint (x 192):
the pieces reassemble to it apart from the stated joint features.

Run: python3 -m unittest tests.test_split_layout
"""
import json
import os
import tempfile
import unittest

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
import Part
from openlute import document
from openlute.build import main as build_main
from openlute.checks import structural_problems
from openlute.params import reference_values, soundboard_seam
from openlute.presets import resolve
from openlute.printability import bed_problems
from openlute.stl import read_stl

V = App.Vector
PRESET = "R7-travel"  # the tighter bridge clearance (5.38) of the two travel presets
BED = (220.0, 220.0, 250.0)
PIECES = {"Bottom": ("SoundboardBottomMain", "SoundboardBottomStrip"),
          "Top": ("SoundboardTopMain", "SoundboardTopStrip")}
HALVES = {"Bottom": ("BowlBottomBass", "BowlBottomTreble"),
          "Top": ("BowlTopBass", "BowlTopTreble")}
BARS = {"Bottom": "BowlBars", "Top": "BowlTopBar"}

_docs = {}


def setUpModule():
    split = resolve(PRESET, layout="split")
    _docs["split"] = document.build(split, "Split")
    # The same body and joint position in the full layout.
    _docs["full"] = document.build(dict(split, split_layout=0), "Unsplit")
    _docs["values"] = reference_values(overrides=split)


def tearDownModule():
    for key in ("split", "full"):
        if key in _docs:
            App.closeDocument(_docs[key].Name)


# Bounding boxes below use optimalBoundingBox(False): BedFit meshes the shapes, and
# with a mesh present the default reads the triangulation, loose by up to its deflection.


def _box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


class PartsList(unittest.TestCase):
    def test_full_layout_parts_are_unchanged(self):
        values = reference_values(overrides=resolve(PRESET))
        self.assertEqual(document.parts_for(values), document.PARTS)
        self.assertEqual(document.printed_parts(values), document.PRINTED_PARTS)

    def test_split_layout_names_replace_the_halves_in_place(self):
        names = document.printed_parts(_docs["values"])
        self.assertNotIn("SoundboardBottom", names)
        self.assertNotIn("SoundboardTop", names)
        i = names.index("SoundboardBottomMain")
        self.assertEqual(names[i:i + 4], PIECES["Bottom"] + PIECES["Top"])
        for half in ("Bottom", "Top"):
            self.assertNotIn("Bowl" + half, names)
            i = names.index(HALVES[half][0])
            self.assertEqual(tuple(names[i:i + 2]), HALVES[half])
        self.assertEqual(names[names.index("BowlTopTreble") + 1], "NeckBlock")
        self.assertEqual(len(names), len(document.PRINTED_PARTS) + 5)

    def test_split_layout_has_no_cross_bars(self):
        names = [n for n, _ in document.parts_for(_docs["values"])]
        self.assertNotIn("BowlBars", names)
        self.assertNotIn("BowlTopBar", names)
        self.assertIsNone(_docs["split"].getObject("BowlBars"))
        self.assertIsNone(_docs["split"].getObject("BowlTopBar"))


class SeamCheck(unittest.TestCase):
    def test_travel_clearances(self):
        bridge, rose = soundboard_seam(_docs["values"])
        self.assertAlmostEqual(bridge, 5.378, places=3)
        self.assertAlmostEqual(rose, 12.61, places=2)

    def test_full_layout_has_no_seam(self):
        self.assertIsNone(soundboard_seam(dict(_docs["values"], split_layout=0)))

    def test_too_close_raises(self):
        p = _docs["values"]
        for change in ({"bridge_treble_end_y": p["soundboard_seam_y"] - 4.9},
                       {"rose_diameter": 2 * (p["soundboard_seam_y"] - 11.9)}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                soundboard_seam(dict(p, **change))


class SoundboardSeam(unittest.TestCase):
    """Each soundboard half cut at y = seam into Main and Strip with a half-lap."""

    @classmethod
    def setUpClass(cls):
        v = _docs["values"]
        cls.v = v
        cls.seam, cls.lap = v["soundboard_seam_y"], v["soundboard_lap_width"]
        cls.z, cls.c = v["soundboard_lap_z"], v["soundboard_lap_clearance"]
        cls.t = v["soundboard_thickness"]

    def shapes(self, half):
        main, strip = (_docs["split"].getObject(n).Shape for n in PIECES[half])
        whole = _docs["full"].getObject("Soundboard" + half).Shape
        return main, strip, whole

    def test_pieces_are_single_valid_solids(self):
        for half, names in PIECES.items():
            for name in names:
                shape = _docs["split"].getObject(name).Shape
                with self.subTest(name):
                    self.assertTrue(shape.isValid())
                    self.assertEqual(len(shape.Solids), 1)

    def test_seam_edges(self):
        for half in PIECES:
            main, strip, _ = self.shapes(half)
            with self.subTest(half):
                self.assertAlmostEqual(main.optimalBoundingBox(False).YMax,
                                       self.seam + self.lap, places=3)
                self.assertAlmostEqual(strip.optimalBoundingBox(False).YMin,
                                       self.seam + self.c, places=3)

    def test_lap_layers(self):
        # In the lap, Main is only z 0 → lap_z (the tongue) and Strip only
        # lap_z − clearance → −thickness (the playing layer).
        for half in PIECES:
            main, strip, _ = self.shapes(half)
            y0, y1 = self.seam + self.c + 0.5, self.seam + self.lap - 0.5
            m = main.common(_box(-50, 500, y0, y1, -5, 5)).optimalBoundingBox(False)
            s = strip.common(_box(-50, 500, y0, y1, -5, 5)).optimalBoundingBox(False)
            with self.subTest(half):
                self.assertAlmostEqual(m.ZMax, 0, places=3)
                self.assertAlmostEqual(m.ZMin, self.z, places=3)
                self.assertAlmostEqual(s.ZMax, self.z - self.c, places=3)
                self.assertAlmostEqual(s.ZMin, -self.t, places=3)

    def test_pieces_do_not_overlap(self):
        for half in PIECES:
            main, strip, _ = self.shapes(half)
            self.assertLess(main.common(strip).Volume, 0.01, half)

    def test_reassembly_loses_only_the_lap_clearance(self):
        # The clearance gaps: playing layer at the seam, the lap faces' z gap, and
        # the tongue's end face.
        s, l, z, c, t = self.seam, self.lap, self.z, self.c, self.t
        gaps = [_box(-50, 500, s, s + c, -t, z), _box(-50, 500, s + c, s + l, z - c, z),
                _box(-50, 500, s + l, s + l + c, z - c, 0)]
        # Compared as small boolean differences: Volume on these large B-spline
        # solids is only good to about 1 mm³, which hides a 0.2 mm feature.
        for half in PIECES:
            main, strip, whole = self.shapes(half)
            pieces = main.fuse(strip)
            expected = sum(whole.common(g).Volume for g in gaps)
            with self.subTest(half):
                self.assertGreater(expected, 250)  # about 1.7 mm² × a 180 mm chord
                self.assertAlmostEqual(whole.cut(pieces).Volume, expected, delta=0.05)
                self.assertLess(pieces.cut(whole).Volume, 0.01)

    def test_main_is_unchanged_below_the_seam(self):
        # The bridge (bottom) and the rose (top) are whole on Main.
        below = _box(-50, 500, -200, self.seam, -50, 50)
        for half in PIECES:
            main, _, whole = self.shapes(half)
            with self.subTest(half):
                self.assertLess(whole.common(below).cut(main).Volume, 0.01)
                self.assertLess(main.common(below).cut(whole).Volume, 0.01)
        main, _, whole = self.shapes("Bottom")
        self.assertAlmostEqual(main.optimalBoundingBox(False).ZMin,
                               whole.optimalBoundingBox(False).ZMin, places=3)  # bridge top

    def test_structural_check_is_clean(self):
        self.assertEqual(structural_problems(_docs["split"]), [])

    def test_soundboard_pieces_fit_220(self):
        points = {}
        for names in PIECES.values():
            for name in names:
                tris = document.shape_triangles(_docs["split"].getObject(name).Shape)
                points[name] = [tuple(p) for p in tris.reshape(-1, 3).tolist()]
        self.assertEqual(bed_problems(points, BED, 3.0), [])


class BowlSeam(unittest.TestCase):
    """The centreline seam (tasks/print-2-split.md decisions 4 and 5): each bowl
    half cut at y 0, no cross bars, and the Bass half carrying the seam doubler."""

    def shapes(self, half):
        doc = _docs["split"]
        bass, treble = (doc.getObject(n).Shape for n in HALVES[half])
        return bass, treble, _docs["full"].getObject("Bowl" + half).Shape

    def doubler(self, half):
        doc = _docs["split"]
        own, lap = (doc.getObject("Bowl%sSeam%s" % (half, k)).Shape for k in ("Own", "Lap"))
        return own.fuse(lap)

    def test_halves_are_single_valid_solids(self):
        for half in HALVES:
            for shape in self.shapes(half)[:2]:
                self.assertTrue(shape.isValid())
                self.assertEqual(len(shape.Solids), 1)

    def test_seam_is_on_the_centreline(self):
        # (volumes, not bounding boxes: those of these B-spline faces are loose)
        w = _docs["values"]["bowl_seam_doubler_w"]
        for half in HALVES:
            bass, treble, _ = self.shapes(half)
            self.assertLess(treble.common(_box(-10, 500, -200, 0, -10, 200)).Volume, 0.01)
            self.assertLess(bass.common(_box(-10, 500, w, 200, -10, 200)).Volume, 0.01)
            # the Bass half's own shell stops at y 0: past it there is only doubler
            past = bass.common(_box(-10, 500, 0, 200, -10, 200))
            self.assertGreater(past.Volume, 1000.0)
            self.assertAlmostEqual(past.cut(self.doubler(half)).Volume, 0.0, delta=0.01)

    def test_halves_do_not_overlap(self):
        for half in HALVES:
            bass, treble, _ = self.shapes(half)
            self.assertLess(bass.common(treble).Volume, 0.01)

    def test_doubler_clears_the_treble_half(self):
        # the Lap strip stands off the Treble half's inner wall and end block (the
        # Own strip only meets the Treble half's cut face at y 0)
        c = _docs["values"]["bowl_seam_clearance"]
        for half in HALVES:
            treble = self.shapes(half)[1]
            lap = _docs["split"].getObject("Bowl%sSeamLap" % half).Shape
            self.assertAlmostEqual(lap.distToShape(treble)[0], c, places=2)

    def test_reassembly_differs_only_by_bars_doubler_and_spigot(self):
        full, split = _docs["full"], _docs["split"]
        for half in HALVES:
            bass, treble, whole = self.shapes(half)
            pieces = bass.fuse(treble)
            added = self.doubler(half)
            if half == "Top":
                pieces = pieces.fuse(split.getObject("NeckBlock").Shape)
                added = added.fuse(split.getObject("NeckBlockSpigot").Shape)
            # gained: exactly the doubler (and the neck block's spigot); fused
            # volumes this size carry about 0.07 of noise
            self.assertAlmostEqual(pieces.cut(whole).Volume,
                                   added.cut(whole).Volume, delta=0.2)
            # lost: only cross bar, all of it but the ends sunk in the wall (R7-travel
            # bottom: 545 of 23776 mm³ stays)
            bars = full.getObject(BARS[half]).Shape
            lost = whole.cut(pieces)
            self.assertLess(lost.cut(bars).Volume, 0.05)
            self.assertGreater(lost.Volume, 0.95 * whole.common(bars).Volume)

    def test_doubler_skips_the_crown_tab_and_spigot(self):
        v = _docs["values"]
        tab = (v["bowl_split_x"] - v["bowl_tab_from"], v["bowl_split_x"] + v["bowl_tab_to"])
        bottom = self.doubler("Bottom").optimalBoundingBox(False)
        top = self.doubler("Top").optimalBoundingBox(False)
        self.assertAlmostEqual(bottom.XMin, v["bowl_seam_doubler_from_x"], places=2)
        self.assertLess(bottom.XMax, tab[0])
        self.assertGreater(top.XMin, tab[1])
        # ... and the neck block's spigot
        self.assertLess(top.XMax, v["bowl_block_x"] - v["neck_block_spigot_len"])

    def test_bowl_halves_fit_220(self):
        points = {}
        for names in HALVES.values():
            for name in names:
                tris = document.shape_triangles(_docs["split"].getObject(name).Shape)
                points[name] = [tuple(p) for p in tris.reshape(-1, 3).tolist()]
        self.assertEqual(bed_problems(points, BED, 3.0), [])


class NeckBlock(unittest.TestCase):
    """The separate neck block (tasks/print-2-split.md decision 5): Bowl-Top's end
    from bowl_block_x with the whole socket, and a spigot the halves slide over."""

    @classmethod
    def setUpClass(cls):
        doc, v = _docs["split"], _docs["values"]
        cls.v = v
        cls.block = doc.getObject("NeckBlock").Shape
        cls.halves = [doc.getObject(n).Shape for n in HALVES["Top"]]
        cls.whole = _docs["full"].getObject("BowlTop").Shape
        x, tip = v["bowl_block_x"], v["soundboard_end_x"] + v["bowl_tip_run"] + 10
        cls.end = _box(x, tip, -200, 200, -10, 200)     # x ≥ bowl_block_x
        cls.back = _box(-10, x, -200, 200, -10, 200)    # x < bowl_block_x

    def test_single_valid_solid(self):
        self.assertTrue(self.block.isValid())
        self.assertEqual(len(self.block.Solids), 1)

    def test_halves_end_at_the_block(self):
        for half in self.halves:
            self.assertLess(half.common(self.end).Volume, 0.01)

    def test_block_is_the_whole_end_with_its_socket(self):
        end = self.whole.common(self.end)
        mine = self.block.common(self.end)
        self.assertLess(end.cut(mine).Volume, 0.05)
        self.assertLess(mine.cut(end).Volume, 0.05)

    def test_spigot(self):
        v = self.v
        spigot = self.block.common(self.back)
        bb = spigot.optimalBoundingBox(False)
        self.assertAlmostEqual(bb.XMin, v["bowl_block_x"] - v["neck_block_spigot_len"],
                               places=2)
        # a half-sleeve over the full width (it reaches the soundboard plane)
        self.assertLess(bb.ZMin, 0.01)
        self.assertLess(spigot.common(self.whole).Volume, 0.01)  # all inside the bowl
        for half in self.halves:
            self.assertLess(half.common(self.block).Volume, 0.01)
            # the halves butt the block's back face and slide over the spigot
            # with neck_block_clearance
            gap = _box(-10, v["bowl_block_x"] - 0.01, -200, 200, -10, 200)
            self.assertAlmostEqual(self.block.common(gap).distToShape(half)[0],
                                   v["neck_block_clearance"], places=2)


def _points(shapes):
    """{name: [(x, y, z), ...]} of each shape's mesh vertices, for bed_problems."""
    return {name: [tuple(p) for p in document.shape_triangles(shape).reshape(-1, 3).tolist()]
            for name, shape in shapes.items()}


class BedFit(unittest.TestCase):
    """Every printed part of R7-travel's split layout fits a 220 × 220 × 250 bed at
    the default 3 mm margin (R6-travel: SplitBuild, through the CLI)."""

    def test_every_part_fits_220_at_3mm(self):
        doc = _docs["split"]
        shapes = {n: doc.getObject(n).Shape for n in document.printed_parts(_docs["values"])}
        points = _points(shapes)
        self.assertEqual(bed_problems(points, BED, 3.0), [])
        # 5 mm is reported, not required (task decision); measured: every part fits.
        self.assertIsInstance(bed_problems(points, BED, 5.0), list)


class SplitBuild(unittest.TestCase):
    """One R6-travel `--layout split` build on a 220 × 220 × 250 bed, through the CLI."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = cls.tmp.name
        cls.status = build_main(["--preset", "R6-travel", "--layout", "split",
                                 "--bed", "220x220x250", "--out", cls.out])
        cls.values = reference_values(overrides=resolve("R6-travel", layout="split"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_exit_status_is_zero(self):
        # 0, not 3: every printed part fits the bed at the default 3 mm margin
        self.assertEqual(self.status, 0)

    def test_files_are_the_split_parts(self):
        files = {f for f in os.listdir(self.out) if not f.startswith(".")}
        expected = {"R6-travel.FCStd", "R6-travel.json"}
        expected |= {"R6-travel_%s.stl" % part
                     for part in document.printed_parts(self.values)}
        self.assertEqual(files, expected)
        for part in ("SoundboardBottomMain", "SoundboardBottomStrip", "SoundboardTopMain",
                     "SoundboardTopStrip", "BowlBottomBass", "BowlBottomTreble",
                     "BowlTopBass", "BowlTopTreble", "NeckBlock"):
            self.assertIn("R6-travel_%s.stl" % part, files)
        for part in ("SoundboardBottom", "SoundboardTop", "BowlBottom", "BowlTop"):
            self.assertNotIn("R6-travel_%s.stl" % part, files)

    def test_json_records_the_layout(self):
        with open(os.path.join(self.out, "R6-travel.json")) as f:
            data = json.load(f)
        self.assertEqual(data["layout"], "split")
        self.assertEqual(data["overrides"]["split_layout"], 1)

    def test_5mm_margin_is_reported(self):
        points = {}
        for part in document.printed_parts(self.values):
            tris = read_stl(os.path.join(self.out, "R6-travel_%s.stl" % part))
            points[part] = [tuple(p) for p in tris.reshape(-1, 3).tolist()]
        # reported, not required; measured: every part fits
        self.assertIsInstance(bed_problems(points, BED, 5.0), list)


if __name__ == "__main__":
    unittest.main()
