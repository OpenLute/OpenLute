"""Bowl halves: pure predictions, structure, shell shape, internal features, fit,
and sweeps.

Run: python3 -m unittest discover -s tests
"""
import math
import unittest
from types import SimpleNamespace

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
import Part
from openlute.bowl import _ensure_up
from openlute.document import build, set_params
from openlute.params import bowl_expected, reference_values, widths_for

DIMENSIONAL = {"Distance", "DistanceX", "DistanceY", "Radius", "Diameter", "Angle"}
V = App.Vector
HALVES = ("BowlBottom", "BowlTop")
ENVELOPE = "BowlEnvelope"
WALL2D = "BowlWall2D"
BOARD = ("SoundboardBottom", "SoundboardTop")
BRACE_BODIES = ("BottomBrace1", "BottomBrace2", "BottomBrace3", "BottomBrace4",
                "TopBrace1", "TopBrace2")
CONNECTOR = "SoundboardConnector"
BAR_BODIES = ("BowlBars", "BowlLugs", "BowlTopBar")


def solid(test, body):
    """The body's shape is one valid solid; return it."""
    test.assertTrue(body.Shape.isValid(), body.Name)
    test.assertEqual(len(body.Shape.Solids), 1, body.Name)
    return body.Shape


def check_sketches(test, body):
    """Every sketch in the body (or the sketch itself): fully constrained, every
    dim bound to an expression."""
    sketches = ([body] if body.TypeId == "Sketcher::SketchObject" else
                [o for o in body.Group if o.TypeId == "Sketcher::SketchObject"])
    for sk in sketches:
        with test.subTest(sketch=sk.Name):
            test.assertTrue(sk.FullyConstrained, sk.Name)
            bound = {path for path, _ in sk.ExpressionEngine}
            for c in sk.Constraints:
                if c.Type in DIMENSIONAL:
                    test.assertIn(".Constraints." + c.Name, bound, (sk.Name, c.Name))


def check_half_extents(test, p, tip_cut=None):
    """Bottom spans x 0 → split_x, Top split_x − tab_from → tip_x (the lap joint's
    tongue and crown tab reach behind the split); rims at z 0, y-symmetric. The neck
    passage cuts into Top's tip, so its XMax is only bounded by tip_x, and within
    `tip_cut` of it when given (0.15 short at the reference: our neck stands 0.16 above
    the reference neck; at body_width x0.9 the tip lies inside the passage)."""
    e = bowl_expected(p)
    for name, x_lo, x_hi in (("BowlBottom", 0.0, e["split_x"]),
                             ("BowlTop", e["split_x"] - p["bowl_tab_from"],
                              e["tip_x"])):
        with test.subTest(body=name):
            bb = test.doc.getObject(name).Shape.optimalBoundingBox()
            test.assertAlmostEqual(bb.XMin, x_lo, delta=0.01)
            if name == "BowlTop":
                test.assertLessEqual(bb.XMax, x_hi + 0.01)
                if tip_cut is not None:
                    test.assertGreater(bb.XMax, x_hi - tip_cut)
            else:
                test.assertAlmostEqual(bb.XMax, x_hi, delta=0.01)
            test.assertAlmostEqual(bb.ZMin, 0.0, delta=1e-6)
            test.assertAlmostEqual(bb.YMin, -bb.YMax, delta=0.01)


def zs(shape, x):
    """Sorted end z values of the edges of shape.common(line), for the line
    (x, 0, 0) → (x, 0, 200): two per wall/bar crossing along it."""
    line = Part.makeLine(V(x, 0, 0), V(x, 0, 200))
    return sorted(v.Point.z for e in shape.common(line).Edges for v in e.Vertexes)


def radii(shape, x):
    """(inner, outer) where the line (x, 0, 0) → (x, 0, 200) crosses the shell."""
    z = zs(shape, x)
    return z[0], z[-1]


def half_width(shape, x):
    """YMax of the section of the soundboard half by the plane x."""
    return max(v.Point.y for w in shape.slice(V(1, 0, 0), x) for v in w.Vertexes)


def check_radii(test, p, xs):
    """At each x the bowl's outer radius equals the soundboard's half-width there;
    at x 150 outer − inner equals bowl_wall."""
    e = bowl_expected(p)
    for x in xs:
        with test.subTest(x=x):
            body = "BowlBottom" if x < e["split_x"] else "BowlTop"
            inner, outer = radii(test.doc.getObject(body).Shape, x)
            board = ("SoundboardBottom" if x < p["soundboard_split_x"]
                     else "SoundboardTop")
            test.assertAlmostEqual(outer,
                                   half_width(test.doc.getObject(board).Shape, x),
                                   delta=0.01)
            if x == 150:
                test.assertAlmostEqual(outer - inner, e["wall"], delta=0.01)


def check_end_block(test, p):
    """Top solid from z 0 to the outer surface past block_x (up to the neck socket,
    which starts at x 411.81), hollow before it."""
    e = bowl_expected(p)
    top = test.doc.getObject("BowlTop").Shape
    for x in (e["block_x"] + 0.5, 405.0):
        with test.subTest(x=x):
            inner, outer = radii(top, x)
            test.assertAlmostEqual(inner, 0.0, delta=1e-3)
            test.assertGreater(outer, 0.0)
    inner, _ = radii(top, e["block_x"] - 0.5)
    test.assertGreater(inner, 50.0)

# BottomBrace3's tail end runs into the solid bowl tail (x 2 → 3.04), as in the
# reference (1.648 there, 1.541 here)
TAIL_OVERLAP = 2.0

def check_bars(test, doc, p):
    """Wall-to-wall cross bars (docs/bowl-spec.md): at a bar-centre x the z line
    meets the bar first, at bowl_bar_z over its thickness; at x 150 and around
    the Bowl-Top bar only the wall is met (2 z values)."""
    bottom = doc.getObject("BowlBottom").Shape
    top = doc.getObject("BowlTop").Shape
    for x in (p["bowl_bar1_x"] + 7, p["bowl_bar2_x"] + 7):
        with test.subTest(body="BowlBottom", x=x):
            z = zs(bottom, x)
            test.assertAlmostEqual(z[0], p["bowl_bar_z"], delta=1e-3)
            test.assertAlmostEqual(z[1], p["bowl_bar_z"] + p["bowl_bar_t"],
                                   delta=1e-3)
    with test.subTest(body="BowlBottom", x=150.0):
        test.assertEqual(len(zs(bottom, 150.0)), 2)
    x = p["bowl_split_x"] + p["bowl_top_bar_from"] + 1.5
    with test.subTest(body="BowlTop", x=x):
        z = zs(top, x)
        test.assertAlmostEqual(z[0], p["bowl_bar_z"], delta=1e-3)
        test.assertAlmostEqual(z[1], p["bowl_bar_z"] + p["bowl_top_bar_t"],
                               delta=1e-3)
    for x in (p["bowl_split_x"] + 0.5, p["bowl_split_x"] + 4.5):
        with test.subTest(body="BowlTop", x=x):
            test.assertEqual(len(zs(top, x)), 2)


def check_lugs(test, doc, p, tol):
    """Bowl-Bot wall lugs (docs/bowl-spec.md): radial thickness past the wall at
    z 4 around bowl_lug_x, tapering with the r 4 rounded ends; none outside the
    lug's z range. t = hypot(y_o, z) − bowl_wall − hypot(y_i, z) on the line
    (x, y, z) → (x, y ± 100, z), both sides (y absolute); 0 without a lug."""
    bottom = doc.getObject("BowlBottom").Shape
    c, wall = p["bowl_lug_x"], p["bowl_wall"]

    def t(x, z, y0):
        line = Part.LineSegment(V(x, y0, z), V(x, y0 + 100.0, z)).toShape()
        ys = [abs(v.Point.y) for e in bottom.common(line).Edges
              for v in e.Vertexes]
        return math.hypot(max(ys), z) - wall - math.hypot(min(ys), z)

    for y0 in (100.0, -200.0):
        side = "+" if y0 > 0 else "-"
        for x, want in ((c - 5.75, 0.41), (c - 5, 1.19), (c - 4, 1.74),
                        (c, 2.00), (c + 5, 1.14), (c + 5.75, 0.39)):
            with test.subTest(x=round(x, 2), z=4.0, side=side):
                test.assertAlmostEqual(t(x, 4.0, y0), want, delta=tol)
        for x in (c - 6.2, c + 6.2):
            with test.subTest(x=round(x, 2), z=4.0, side=side):
                test.assertLess(t(x, 4.0, y0), 0.05)
        for z in (0.5, 8.0):
            with test.subTest(x=c, z=z, side=side):
                test.assertAlmostEqual(t(c, z, y0), 0.0, delta=0.03)


def check_fit(test):
    """The halves touch with no overlap; clear the braces and connector; sit on
    the soundboard at z 0 (the Neck and Fretboard fit is in check_socket)."""
    shapes = {n: test.doc.getObject(n).Shape
              for n in HALVES + BOARD + BRACE_BODIES + (CONNECTOR,)}
    test.assertLess(shapes["BowlBottom"].common(shapes["BowlTop"]).Volume, 0.01)
    test.assertAlmostEqual(shapes["BowlBottom"].distToShape(shapes["BowlTop"])[0],
                           0.0, delta=1e-6)
    for half in HALVES:
        for other in BOARD + BRACE_BODIES + (CONNECTOR,):
            with test.subTest(half=half, other=other):
                limit = TAIL_OVERLAP if (half, other) == ("BowlBottom",
                                                          "BottomBrace3") else 0.01
                test.assertLess(shapes[half].common(shapes[other]).Volume, limit)
        test.assertAlmostEqual(shapes[half].distToShape(shapes["SoundboardTop"])[0],
                               0.0, delta=1e-6)
    test.assertAlmostEqual(
        shapes["BowlBottom"].distToShape(shapes["SoundboardBottom"])[0], 0.0,
        delta=1e-6)


def check_doubler_lens(test, doc, p, tol):
    """Radial doubler thickness at z 32 vs the reference Bowl-Top (docs/bowl-spec.md);
    x values are bowl_split_x-relative, so the strip follows the split."""
    top = doc.getObject("BowlTop").Shape
    for dx, want in ((-11.4, 0.0), (-8.5, 0.78), (1.5, 1.79), (11.5, 0.55),
                     (13.4, 0.0)):
        x = p["bowl_split_x"] + dx
        with test.subTest(x=x):
            line = Part.LineSegment(V(x, 100, 32), V(x, 200, 32)).toShape()
            ys = sorted(v.Point.y for e in top.common(line).Edges for v in e.Vertexes)
            t = math.hypot(ys[-1], 32) - 3 - math.hypot(ys[0], 32)
            test.assertAlmostEqual(t, want, delta=tol)


def check_joint(test, doc, p):
    """Lap joint at S = bowl_split_x: tongue in the notch with the 0.2 clearance gap,
    crown tab, thickened wall, halves meeting. Points checked at S 217 and 230."""
    s = p["bowl_split_x"]
    bottom = doc.getObject("BowlBottom").Shape
    top = doc.getObject("BowlTop").Shape

    def in_(shape, pt):
        return shape.isInside(pt, 1e-6, True)

    def side(x, z):
        """Wall points at (x, z), 1.5 in from BowlBottom's outer radius there, both
        sides (for x < S the bottom has its crown there)."""
        r = radii(bottom, x)[1] - 1.5
        y = math.sqrt(r * r - z * z)
        return (V(x, y, z), V(x, -y, z))

    # tongue in the notch, the clearance gap, and the notch/tongue ends
    # (S - 17.5 / S - 17.3)
    for x, z, in_bot, in_top in ((s - 9, 32.0, False, True),
                                 (s - 0.5, 24.0, True, False),
                                 (s - 0.5, 24.64, False, False),
                                 (s - 17.6, 32.0, True, False),
                                 (s - 17.4, 32.0, False, False),
                                 (s - 17.2, 32.0, False, True)):
        for pt in side(x, z):
            with test.subTest(x=round(x, 2), z=z, side="-" if pt.y < 0 else "+"):
                test.assertEqual(in_(bottom, pt), in_bot, pt)
                test.assertEqual(in_(top, pt), in_top, pt)

    # crown tab: 2 thick against Bowl-Bot's inner surface, cut at |y| 60; past its
    # end (S + 17.3) Bowl-Top's crown is back to one wall
    r_in = radii(bottom, s - 7)[0]
    for z, in_bot, in_top in ((r_in - 1.0, False, True), (r_in + 1.0, True, False)):
        with test.subTest(z=round(z, 2)):
            pt = V(s - 7, 0, z)
            test.assertEqual(in_(bottom, pt), in_bot, pt)
            test.assertEqual(in_(top, pt), in_top, pt)
    for y, want in ((p["bowl_tab_half"] + 1.0, False), (p["bowl_tab_half"] - 1.0, True)):
        with test.subTest(y=y):
            line = Part.makeLine(V(s - 7, y, 0), V(s - 7, y, 200))
            test.assertEqual(bool(top.common(line).Edges), want, y)
    for dx, want in ((10.0, 5.0), (20.0, p["bowl_wall"])):
        with test.subTest(dx=dx):
            inner, outer = radii(top, s + dx)
            test.assertAlmostEqual(outer - inner, want, delta=0.1)

    test.assertLess(bottom.common(top).Volume, 0.01)
    test.assertAlmostEqual(bottom.distToShape(top)[0], 0.0, delta=1e-6)


def ends(shape, a, b, axis):
    """Sorted `axis` coordinates of the vertices of
    shape.common(Part.LineSegment(a, b).toShape())."""
    common = shape.common(Part.LineSegment(a, b).toShape())
    return sorted(getattr(v.Point, axis) for e in common.Edges for v in e.Vertexes)


def flank_y(p, tag, x):
    """Socket flank y at x on the "pos"/"neg" side: the neck's dovetail flank line,
    offset out by bowl_neck_clear_flank square to it."""
    r = p["dovetail_shoulder_radius"]
    ys = p["dovetail_half_shoulder_" + tag]
    hh = p["dovetail_half_heel"]
    cx = p["dovetail_shoulder_cx"] - math.sqrt(r * r - ys * ys)
    k = (ys - hh) / (cx - p["neck_heel_x"])
    return (hh + k * (x - p["neck_heel_x"])
            + p["bowl_neck_clear_flank"] * math.sqrt(1.0 + k * k))


def check_socket(test, doc, p):
    """Neck socket in Bowl-Top (docs/bowl-spec.md): flat roof on the heel top, back
    wall and flanks at their clears, dovetail pins keeping the rim, the passage cut
    through with its roof on the neck, and no overlap with Neck or Fretboard."""
    top = doc.getObject("BowlTop").Shape
    neck = doc.getObject("Neck").Shape
    hx = p["neck_heel_x"]
    xm = hx + 8.0
    roof = p["neck_base_z"] + p["neck_height_heel"] + p["bowl_neck_clear_roof"]
    for y in (0.0, flank_y(p, "pos", xm) - 3.0):
        with test.subTest(check="roof", y=round(y, 3)):
            test.assertAlmostEqual(
                ends(top, V(xm, y, -1.0), V(xm, y, 60.0), "z")[0],
                roof, delta=1e-3)
    with test.subTest(check="back wall"):
        test.assertAlmostEqual(
            ends(top, V(hx - 10.0, 0.0, 15.0), V(hx + 5.0, 0.0, 15.0), "x")[-1],
            hx - p["bowl_neck_clear_back"], delta=1e-3)
    with test.subTest(check="flank +Y"):
        test.assertAlmostEqual(
            ends(top, V(xm, 0.0, 15.0), V(xm, 60.0, 15.0), "y")[0],
            flank_y(p, "pos", xm), delta=1e-3)
    with test.subTest(check="flank -Y"):
        test.assertAlmostEqual(
            ends(top, V(xm, 0.0, 15.0), V(xm, -60.0, 15.0), "y")[-1],
            -flank_y(p, "neg", xm), delta=1e-3)
    with test.subTest(check="pins"):
        pin = V(hx + 12.0, flank_y(p, "pos", hx + 12.0) + 2.0, 0.2)
        test.assertTrue(top.isInside(pin, 1e-6, True), pin)
    for x in (p["dovetail_shoulder_x"] + 4.0, p["soundboard_end_x"] + 3.0):
        with test.subTest(check="passage", x=round(x, 2)):
            test.assertAlmostEqual(
                ends(top, V(x, 0.0, -1.0), V(x, 0.0, 60.0), "z")[0],
                ends(neck, V(x, 0.0, -1.0), V(x, 0.0, 60.0), "z")[-1],
                delta=1e-3)
    for other in ("Neck", "Fretboard"):
        with test.subTest(other=other):
            test.assertLess(top.common(doc.getObject(other).Shape).Volume, 0.01)


def check_tab_edges(test, doc, p):
    """Crown tab side edges radial (docs/bowl-spec.md): at the tab face's radius
    + 0.5 the edge is at y = r · bowl_tab_half / r_in, r_in = face radius +
    bowl_tab_t; material 0.2 inside it, none 0.2 outside (a cut at the plane
    |y| = bowl_tab_half would leave material there)."""
    top = doc.getObject("BowlTop").Shape
    for dx in (-12.0, 15.0):
        x = p["bowl_split_x"] + dx
        face = ends(top, V(x, 0.0, 0.0), V(x, 0.0, 200.0), "z")[0]
        r_in, r = face + p["bowl_tab_t"], face + 0.5
        sin_t = p["bowl_tab_half"] / r_in
        cos_t = math.sqrt(1.0 - sin_t * sin_t)
        for sgn in (1, -1):
            for dy, inside in ((-0.2, True), (0.2, False)):
                pt = V(x, sgn * (r * sin_t + dy), r * cos_t)
                with test.subTest(x=x, side=sgn, dy=dy):
                    test.assertEqual(top.isInside(pt, 1e-6, True), inside, pt)


class RevolutionSide(unittest.TestCase):
    """`_ensure_up` flips a revolution only if it really lies below z 0."""

    def flipped(self, z, bbox_z_min):
        obj = SimpleNamespace(Reversed=False, Shape=SimpleNamespace(
            Solids=[SimpleNamespace(CenterOfMass=V(200, 0, z))],
            optimalBoundingBox=lambda *_: SimpleNamespace(ZMin=bbox_z_min)))
        _ensure_up(obj, SimpleNamespace(recompute=lambda: None))
        return obj.Reversed

    def test_padded_bounding_box_does_not_flip_an_upright_bowl(self):
        # OpenCASCADE 7.8 gives ZMin −0.99 for a bowl that starts at z 0.
        self.assertFalse(self.flipped(60.0, -0.99))

    def test_bowl_below_the_soundboard_is_flipped(self):
        self.assertTrue(self.flipped(-60.0, -145.7))


class BowlMath(unittest.TestCase):
    """Pure functions against the numbers in docs/bowl-spec.md."""

    def test_bowl_expected(self):
        e = bowl_expected(reference_values())
        self.assertAlmostEqual(e["tip_x"], 442.77, delta=1e-6)
        self.assertAlmostEqual(e["split_x"], 217.0, delta=1e-6)
        self.assertAlmostEqual(e["block_x"], 399.79, delta=1e-6)
        self.assertAlmostEqual(e["wall"], 3.0, delta=1e-6)


class BowlBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="Bowl")
        cls.p = reference_values()

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_body_structure(self):
        for name in HALVES:
            with self.subTest(body=name):
                body = self.doc.getObject(name)
                solid(self, body)
                check_sketches(self, body)
                self.assertEqual([f for f in body.Group if f.Visibility], [body.Tip])
                self.assertLess(len(body.Group), 30)
        env = self.doc.getObject(ENVELOPE)
        self.assertFalse(env.Visibility)
        self.assertEqual([o.Name for o in env.Group if o.Visibility], [])
        self.assertFalse(self.doc.getObject(WALL2D).Visibility)
        check_sketches(self, env)

    def test_half_extents(self):
        check_half_extents(self, self.p, tip_cut=0.2)

    def test_radii(self):
        check_radii(self, self.p, (20, 150, 300, 399))

    def test_end_block(self):
        check_end_block(self, self.p)

    def test_nothing_touched(self):
        stale = [o.Name for o in self.doc.Objects
                 if "Touched" in o.State or "Invalid" in o.State]
        self.assertEqual(stale, [])

    def test_helper_bodies(self):
        """The bar/lug helper bodies are hidden like the envelope, with no visible
        feature; each is valid solids (BowlBars 2: one per bar; BowlLugs 2: one
        per side; BowlTopBar 1) with constrained sketches."""
        counts = {"BowlBars": 2, "BowlLugs": 2, "BowlTopBar": 1}
        for name in BAR_BODIES:
            with self.subTest(body=name):
                body = self.doc.getObject(name)
                self.assertFalse(body.Visibility)
                self.assertEqual([o.Name for o in body.Group if o.Visibility],
                                 [])
                self.assertTrue(body.Shape.isValid(), name)
                self.assertEqual(len(body.Shape.Solids), counts[name], name)
                check_sketches(self, body)

    def test_bars(self):
        check_bars(self, self.doc, self.p)

    def test_lugs(self):
        check_lugs(self, self.doc, self.p, 0.06)

    def test_bar2_clears_connector(self):
        """Bar 2 sits 2 above the connector's top (docs/bowl-spec.md), so no
        overlap at the reference. Not checked in the sweeps: there the fixed-
        width connector and braces reach the narrower wall (parameter work)."""
        common = (self.doc.getObject("BowlBottom").Shape
                  .common(self.doc.getObject(CONNECTOR).Shape))
        self.assertLess(common.Volume, 0.01)

    def test_doubler_lens(self):
        check_doubler_lens(self, self.doc, self.p, 0.06)

    def test_joint(self):
        check_joint(self, self.doc, self.p)

    def test_fit(self):
        check_fit(self)

    def test_tab_edges(self):
        check_tab_edges(self, self.doc, self.p)

    def test_neck_socket(self):
        check_socket(self, self.doc, self.p)

    def test_socket_structure(self):
        """Socket helpers: BowlNeckTool hidden like the envelope (no visible
        feature, one valid solid); the socket sketches constrained; Bowl-Top's Tip
        is NeckCut."""
        tool = self.doc.getObject("BowlNeckTool")
        self.assertFalse(tool.Visibility)
        self.assertEqual([o.Name for o in tool.Group if o.Visibility], [])
        self.assertTrue(tool.Shape.isValid(), tool.Name)
        self.assertEqual(len(tool.Shape.Solids), 1, tool.Name)
        for name in ("SocketShape", "SocketFloorShape"):
            with self.subTest(body=name):
                check_sketches(self, self.doc.getObject(name))
        self.assertEqual(self.doc.getObject("BowlTop").Tip.Name, "NeckCut")


class BowlSweep(unittest.TestCase):
    """Parameter changes: the halves rebuild cleanly and track the soundboard."""

    @classmethod
    def setUpClass(cls):
        cls.doc = build(name="BowlSweep")

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_each_sweep(self):
        ref = reference_values()
        sweeps = [
            {"body_width": ref["body_width"] * 0.9},
            {"body_width": ref["body_width"] * 1.05},
            {"bowl_split_offset": 30.0},
            # the neck widths are derived since step 5 part 2: reach them by margin
            widths_for(ref, neck_width_heel=ref["neck_width_heel"] * 0.9),
            widths_for(ref, neck_width_heel=ref["neck_width_heel"] * 1.1),
        ]
        for ov in sweeps:
            with self.subTest(**ov):
                set_params(self.doc, ov)
                try:
                    p = reference_values(overrides=ov)
                    for bname in HALVES:
                        solid(self, self.doc.getObject(bname))
                    check_half_extents(self, p)
                    check_radii(self, p, (150,))
                    self.assertLess(
                        self.doc.getObject(HALVES[0]).Shape
                        .common(self.doc.getObject(HALVES[1]).Shape).Volume, 0.01)
                    check_joint(self, self.doc, p)
                    check_doubler_lens(self, self.doc, p, 0.1)
                    check_bars(self, self.doc, p)
                    check_lugs(self, self.doc, p, 0.1)
                    check_socket(self, self.doc, p)
                finally:
                    set_params(self.doc, {a: ref[a] for a in ov})


if __name__ == "__main__":
    unittest.main()
