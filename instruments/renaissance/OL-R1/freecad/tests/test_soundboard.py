"""Soundboard halves: structure, dimensions, and the joint between the two plates.

Run: python3 -m unittest discover -s tests
"""
import os
import unittest

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
import Part
from openlute.document import build, set_params, shape_triangles
from openlute.measure import deviation_in_box
from openlute.params import (bridge_holes, reference_values, rose_span, soundboard_expected,
                             strings_for)
from openlute.soundboard import OUTLINE_KNOTS, OUTLINE_MULTS, OUTLINE_POLES, load_rose
from openlute.stl import read_stl, volume

V = App.Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_DIR = os.path.join(ROOT, "reference/OpenLute/instruments/renaissance/OL-R1/7-course",
                       "printable")
REF_BOT = os.path.join(REF_DIR, "OL_R1_SndBrd-Bot.stl")
REF_TOP = os.path.join(REF_DIR, "OL_R1_SndBrd-Top.stl")
ROSE_TOL = 0.1  # measured 0.040 (traced outlines; STL chord error on the hole walls)

DIMENSIONAL = {"Distance", "DistanceX", "DistanceY", "Radius", "Diameter", "Angle"}


def outline_half_width(e, x_lo, x_hi):
    """Widest |y| of the +Y outline spline, scaled by `e`, between x_lo and x_hi.

    The fitted spline peaks just under soundboard_half (y ratio 0.99923), and the
    top half's widest point is its joint edge, so neither half spans ±half exactly.
    The last two poles move out by `e["widen"]`, where the neck is wider than the end.
    """
    poles = [(x * e["end_x"], y * e["half"]) for x, y in OUTLINE_POLES]
    poles[-2:] = [(x, y + e["widen"]) for x, y in poles[-2:]]
    curve = Part.BSplineCurve()
    curve.buildFromPolesMultsKnots([V(x, y, 0) for x, y in poles],
                                   OUTLINE_MULTS, OUTLINE_KNOTS, False, 3)
    box = Part.makeBox(x_hi - x_lo, 2 * e["half"], 1, V(x_lo, 0, -0.5))
    return Part.Edge(curve).common(box).optimalBoundingBox().YMax


def expected_outline(p):
    """`soundboard_expected` plus `widen`, computed by hand (not from the sheet): how
    far the neck's half-width at the body's end, plus a 0.09 lip, passes the end's."""
    e = soundboard_expected(p)
    t = (e["end_x"] - p["neck_heel_x"]) / (p["neck_end_x"] - p["neck_heel_x"])
    neck = ((1 - t) * p["neck_width_heel"] + t * p["neck_width_end"]) / 2
    e["widen"] = max(0.0, neck + 0.09 - OUTLINE_POLES[-1][1] * e["half"])
    return e


def hole_centres(shape, radius=0.9):
    """(y, z) of every cylindrical face of `radius` with its axis along X, sorted."""
    return sorted((f.Surface.Center.y, f.Surface.Center.z) for f in shape.Faces
                  if isinstance(f.Surface, Part.Cylinder)
                  and abs(f.Surface.Radius - radius) < 1e-6
                  and abs(abs(f.Surface.Axis.x) - 1) < 1e-6)


class SoundboardHalves(unittest.TestCase):
    """Both printed halves: each one valid plate, butt-joined at soundboard_split_x."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="Soundboard")
        cls.bodies = [cls.doc.getObject(n) for n in
                      ("SoundboardBottom", "SoundboardTop")]

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_single_valid_solid(self):
        for body in self.bodies:
            self.assertTrue(body.Shape.isValid(), body.Name)
            self.assertEqual(len(body.Shape.Solids), 1, body.Name)

    def test_sketches_fully_constrained_and_bound(self):
        # bottom: outline, trim, two bridge profiles, channel, string holes, end round;
        # top: outline, trim, rose
        counts = {"SoundboardBottom": 7, "SoundboardTop": 3}
        for body in self.bodies:
            sketches = [o for o in body.Group
                        if o.TypeId == "Sketcher::SketchObject"]
            self.assertEqual(len(sketches), counts[body.Name], body.Name)
            for sk in sketches:
                self.assertTrue(sk.FullyConstrained, sk.Name)
                bound = {path for path, _ in sk.ExpressionEngine}
                for c in sk.Constraints:
                    if c.Type in DIMENSIONAL:
                        self.assertIn(".Constraints." + c.Name, bound, (sk.Name, c.Name))

    def test_only_tip_visible(self):
        for body in self.bodies:
            self.assertEqual([f for f in body.Group if f.Visibility], [body.Tip])

    def test_feature_count(self):
        for body in self.bodies:
            self.assertLess(len(body.Group), 30, body.Name)

    def test_bbox(self):
        v = reference_values()
        e = expected_outline(v)
        # the bass end's round drops the bridge's highest corner: its top peaks
        # where the round ends, one end radius in along the slope (to 1e-3)
        z_bridge = (v["soundboard_face_z"] - v["bridge_height_bass"]
                    + v["bridge_height_slope"] * v["bridge_end_radius"])
        spans = {"SoundboardBottom": (0.0, e["split_x"], z_bridge, 1e-3),
                 "SoundboardTop": (e["split_x"], e["end_x"], e["face_z"], 1e-6)}
        for body in self.bodies:
            x_lo, x_hi, z_lo, z_tol = spans[body.Name]
            bb = body.Shape.optimalBoundingBox()
            self.assertAlmostEqual(bb.XMin, x_lo, delta=1e-6, msg=body.Name)
            self.assertAlmostEqual(bb.XMax, x_hi, delta=1e-6, msg=body.Name)
            self.assertAlmostEqual(bb.ZMin, z_lo, delta=z_tol, msg=body.Name)
            self.assertAlmostEqual(bb.ZMax, 0.0, delta=1e-6, msg=body.Name)
            half = outline_half_width(e, x_lo, x_hi)
            self.assertAlmostEqual(bb.YMax, half, delta=0.01, msg=body.Name)
            self.assertAlmostEqual(bb.YMin, -half, delta=0.01, msg=body.Name)

    def test_half_widths(self):
        # Regression: the spec once expected both halves to span ±soundboard_half.
        e = expected_outline(reference_values())
        self.assertAlmostEqual(outline_half_width(e, 0, e["split_x"]), 145.688, delta=0.01)
        self.assertAlmostEqual(outline_half_width(e, e["split_x"], e["end_x"]), 144.40,
                               delta=0.01)

    def test_joint(self):
        bottom = self.bodies[0].Shape
        top = self.bodies[1].Shape
        self.assertLess(top.common(bottom).Volume, 0.01)
        self.assertGreaterEqual(len(top.section(bottom).Edges), 1)

    def test_joints_with_neck_and_fretboard(self):
        for part in ("Neck", "Fretboard"):
            other = self.doc.getObject(part).Shape
            for body in self.bodies:
                self.assertLess(body.Shape.common(other).Volume, 0.01, (part, body.Name))

    def test_sweep_plate(self):
        v = reference_values()
        names = ("SoundboardBottom", "SoundboardTop", "Neck", "Fretboard")
        for alias in ("body_width", "soundboard_split_x_ratio"):
            # split ×1.1 (220) would put the joint through the rose: see test_rose_fit
            for k in ((0.9, 1.1) if alias == "body_width" else (0.9, 1.05)):
                ov = {alias: v[alias] * k}
                try:
                    set_params(self.doc, ov)
                    e = expected_outline(reference_values(overrides=ov))
                    bottom, top, neck, fret = (self.doc.getObject(n).Shape for n in names)
                    for shape, x_lo, x_hi in ((bottom, 0, e["split_x"]),
                                              (top, e["split_x"], e["end_x"])):
                        self.assertTrue(shape.isValid(), ov)
                        self.assertEqual(len(shape.Solids), 1, ov)
                        bb = shape.optimalBoundingBox()
                        self.assertAlmostEqual(bb.XMin, x_lo, delta=1e-6, msg=ov)
                        self.assertAlmostEqual(bb.XMax, x_hi, delta=1e-6, msg=ov)
                        self.assertAlmostEqual(bb.ZMax, 0, delta=1e-6, msg=ov)
                        self.assertAlmostEqual(-bb.YMin, outline_half_width(e, x_lo, x_hi),
                                               delta=1e-3, msg=ov)
                    self.assertAlmostEqual(top.optimalBoundingBox().ZMin, e["face_z"],
                                           delta=1e-6, msg=ov)
                    self.assertLess(top.common(bottom).Volume, 0.01, ov)
                    self.assertGreaterEqual(len(top.section(bottom).Edges), 1, ov)
                    for other in (neck, fret):
                        self.assertLess(bottom.common(other).Volume, 0.01, ov)
                        self.assertLess(top.common(other).Volume, 0.01, ov)
                finally:
                    set_params(self.doc, {alias: v[alias]})

    def rose_holes(self):
        """Bounding boxes of the holes in the top half's playing face (z 0)."""
        top = self.bodies[1].Shape
        face = next(f for f in top.Faces if isinstance(f.Surface, Part.Plane)
                    and f.BoundBox.ZLength < 1e-6 and abs(f.BoundBox.ZMax) < 1e-6)
        # tight boxes: Wire.BoundBox can include B-spline control points
        return [w.optimalBoundingBox() for w in face.Wires if not w.isSame(face.OuterWire)]

    def test_rose(self):
        v = reference_values()
        boxes = self.rose_holes()
        self.assertEqual(len(boxes), len(load_rose()["holes"]))
        self.assertEqual(len(boxes), 52)
        lo, hi = rose_span(v)
        # the reference pattern spans x 218.382 → 301.569 (STEP, tight boxes), inside
        # its circle
        self.assertAlmostEqual(min(b.XMin for b in boxes), 218.382, delta=0.01)
        self.assertAlmostEqual(max(b.XMax for b in boxes), 301.569, delta=0.01)
        self.assertGreater(min(b.XMin for b in boxes), lo - 1e-6)
        self.assertLess(max(b.XMax for b in boxes), hi + 1e-6)
        self.assertLess(max(max(abs(b.YMin), abs(b.YMax)) for b in boxes),
                        v["rose_diameter"] / 2)

    def test_sweep_rose_x(self):
        v = reference_values()
        x0 = min(b.XMin for b in self.rose_holes())
        vol = self.bodies[1].Shape.Volume
        try:
            set_params(self.doc, {"rose_x_ratio": (v["rose_x"] + 10) / 433.11})
            self.assertTrue(self.bodies[1].Shape.isValid())
            self.assertAlmostEqual(min(b.XMin for b in self.rose_holes()), x0 + 10,
                                   delta=1e-3)
            self.assertAlmostEqual(self.bodies[1].Shape.Volume, vol, delta=0.1)
        finally:
            set_params(self.doc, {"rose_x_ratio": v["rose_x_ratio"]})

    def test_rose_fit(self):
        # the rose must stay 5 clear of the joint and the straight end; set_params
        # refuses and rolls the sheet back otherwise
        v = reference_values()
        sheet = self.doc.getObject("Params")
        for ov in ({"rose_x_ratio": 240.0 / 433.11},
                   {"soundboard_split_x_ratio": v["soundboard_split_x_ratio"] * 1.1}):
            alias = next(iter(ov))
            with self.subTest(ov=ov):
                with self.assertRaises(ValueError):
                    set_params(self.doc, ov)
                self.assertAlmostEqual(float(sheet.get(sheet.getCellFromAlias(alias))),
                                       v[alias], places=6)
        with self.assertRaises(ValueError):
            rose_span(reference_values(overrides={"rose_x_ratio": 400.0 / 433.11}))

    def test_bass_end_round(self):
        # the bass end's top edge is rounded R bridge_end_radius; the treble end is square
        v = reference_values()
        shape = self.bodies[0].Shape
        face, x = v["soundboard_face_z"], v["bridge_x"]
        zb = face - v["bridge_height_bass"]
        zt = face - v["bridge_height_treble"]
        yb, yt = v["bridge_bass_y"], v["bridge_treble_end_y"]
        self.assertFalse(shape.isInside(V(x, yb + 0.3, zb + 0.3), 1e-6, True))
        self.assertTrue(shape.isInside(V(x, yb + 0.3, zb + 2.3), 1e-6, True))
        self.assertTrue(shape.isInside(V(x, yb + 2.3, zb + 0.3), 1e-6, True))
        self.assertTrue(shape.isInside(V(x, yt - 0.3, zt + 0.3), 1e-6, True))

    def test_bridge_bbox(self):
        # the bridge solid alone: the body's material below the playing face
        v = reference_values()
        x_lo = v["bridge_tail_x"] - v["bridge_tail_run"]
        x_hi = v["bridge_neck_x"] + v["bridge_neck_run"]
        y_lo, y_hi = v["bridge_bass_y"], v["bridge_treble_end_y"]
        z_lo = v["soundboard_face_z"] - v["bridge_height_bass"]
        box = Part.makeBox(x_hi - x_lo + 1, y_hi - y_lo + 1,
                           v["soundboard_face_z"] - z_lo + 0.5,
                           V(x_lo - 0.5, y_lo - 0.5, z_lo - 0.5))
        bb = self.bodies[0].Shape.common(box).optimalBoundingBox()
        for got, want in ((bb.XMin, x_lo), (bb.XMax, x_hi), (bb.YMin, y_lo),
                          (bb.YMax, y_hi), (bb.ZMin, z_lo)):
            self.assertAlmostEqual(got, want, delta=0.01)

    def test_string_holes(self):
        holes = hole_centres(self.bodies[0].Shape)
        self.assertEqual(len(holes), 13)
        for (y0, z0), (y1, z1) in zip(holes, sorted(bridge_holes(reference_values()))):
            self.assertAlmostEqual(y0, y1, delta=0.01)
            self.assertAlmostEqual(z0, z1, delta=0.01)

    def test_sweep_bridge(self):
        v = reference_values()
        bottom = self.doc.getObject("SoundboardBottom")
        # bridge_x is derived since step 5: reach it through the strings
        cases = [strings_for(v, v["neck_length"], v["bridge_x"] * 0.9),
                 strings_for(v, v["neck_length"], v["bridge_x"] * 1.1),
                 {"bridge_course_pitch": v["bridge_course_pitch"] * 0.9},
                 {"bridge_pair_gap": v["bridge_pair_gap"] * 0.9},
                 {"bridge_pair_gap": v["bridge_pair_gap"] * 1.1},
                 # bridge_y is derived since step 5 part 2: equal end margins centre
                 # the block on the strings
                 {"bridge_string_offset": 0.0, "bridge_end_treble": 7.4999,
                  "bridge_end_bass": 7.4999},
                 # the bridge lengthens with the pitch since part 2
                 {"bridge_course_pitch": v["bridge_course_pitch"] * 1.1}]
        for ov in cases:
            try:
                set_params(self.doc, ov)
                self.assertTrue(bottom.Shape.isValid(), ov)
                self.assertEqual(len(bottom.Shape.Solids), 1, ov)
                model = hole_centres(bottom.Shape)
                want = sorted(bridge_holes(reference_values(overrides=ov)))
                self.assertEqual(len(model), len(want), ov)
                for (y0, z0), (y1, z1) in zip(model, want):
                    self.assertAlmostEqual(y0, y1, delta=0.01, msg=ov)
                    self.assertAlmostEqual(z0, z1, delta=0.01, msg=ov)
            finally:
                set_params(self.doc, {a: v[a] for a in ov})
        # a too-small end margin puts the outer hole against the bridge end
        with self.assertRaises(ValueError):
            set_params(self.doc, {"bridge_end_bass": 1.5})
        sheet = self.doc.getObject("Params")
        self.assertAlmostEqual(
            float(sheet.get(sheet.getCellFromAlias("bridge_course_pitch"))),
            v["bridge_course_pitch"], places=6)

    def test_courses_6(self):
        doc = build({"courses": 6}, name="SoundboardC6")
        try:
            self.assertEqual(len(hole_centres(doc.getObject("SoundboardBottom").Shape)), 11)
        finally:
            App.closeDocument(doc.Name)


@unittest.skipUnless(os.path.exists(REF_BOT) and os.path.exists(REF_TOP),
                     "reference clone missing")
class SoundboardReference(unittest.TestCase):
    """Reference build against the pinned OL_R1_SndBrd-Bot/Top.stl."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="SoundboardStl")
        cls.bottom = cls.doc.getObject("SoundboardBottom").Shape
        cls.top = cls.doc.getObject("SoundboardTop").Shape
        # the rose's B-spline walls tessellate to 818k triangles at 0.01 and 222k at
        # 0.02; the coarser mesh adds at most 0.02 and keeps the zone checks fast
        cls.tris = {"bottom": shape_triangles(cls.bottom),
                    "top": shape_triangles(cls.top, 0.02)}
        cls.ref = {"bottom": read_stl(REF_BOT), "top": read_stl(REF_TOP)}

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_volume_bottom(self):
        self.assertAlmostEqual(self.bottom.Volume / volume(self.ref["bottom"]), 1,
                               delta=0.005)

    def test_volume_top(self):
        want = volume(self.ref["top"])
        self.assertAlmostEqual(self.top.Volume / want, 1, delta=0.003)

    def _check_box(self, half, box, tol, n=20000):
        r = deviation_in_box(self.tris[half], self.ref[half], box, n=n)
        for side in ("model_to_ref", "ref_to_model"):
            self.assertIsNotNone(r[side], (half, box, side))
            self.assertLess(r[side]["max"], tol, (half, box, side))

    def test_deviation_plate(self):
        # whole plate minus the bridge x (37, 57) × y (−51, 50.5) and the rose
        # x (215, 305) × |y| < 45
        z = (-2.6, 0.1)
        boxes = [("bottom", ((-1, 37), (-150, 150), z)),
                 ("bottom", ((57, 201), (-150, 150), z)),
                 ("bottom", ((37, 57), (50.5, 150), z)),
                 ("bottom", ((37, 57), (-150, -51), z)),
                 ("top", ((199, 215), (-150, 150), z)),
                 ("top", ((305, 435), (-150, 150), z)),
                 ("top", ((215, 305), (45, 150), z)),
                 ("top", ((215, 305), (-150, -45), z))]
        for half, box in boxes:
            with self.subTest(half=half, box=box):
                self._check_box(half, box, 0.3)

    def test_deviation_block_between_holes(self):
        # The reference holes flare slightly at their mouths (up to 0.15 within
        # 1.03 of the axis), so the 0.1 check runs on bands clear of the holes.
        ys = sorted(y for y, _ in bridge_holes(reference_values()))
        edges = [-50.5] + [y for y0 in ys for y in (y0 - 1.2, y0 + 1.2)] + [49.7]
        for lo, hi in zip(edges[::2], edges[1::2]):
            with self.subTest(band=(lo, hi)):
                self._check_box("bottom", ((44.2, 51.4), (lo, hi), (-9.6, -2.6)), 0.1,
                                n=60000)

    def test_deviation_rose(self):
        # a 3 × 3 grid: cropping each box's triangles keeps the dense rose mesh fast
        for x0 in (215, 245, 275):
            for y0 in (-45, -15, 15):
                with self.subTest(x=x0, y=y0):
                    self._check_box("top", ((x0, x0 + 30), (y0, y0 + 30), (-2.6, 0.1)),
                                    ROSE_TOL, n=60000)

    def test_deviation_bridge(self):
        for name, box, tol in (
                ("block", ((44.2, 51.4), (-50.5, 49.7), (-9.6, -2.6)), 0.2),
                ("tail wing", ((37.2, 44.3), (-50.5, 49.7), (-4.4, -2.55)), 0.1),
                ("neck ramp", ((51.3, 56.4), (-50.5, 49.7), (-4.1, -2.55)), 0.15)):
            with self.subTest(zone=name):
                self._check_box("bottom", box, tol)


if __name__ == "__main__":
    unittest.main()
