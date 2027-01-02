"""Every preset builds clean (variants plan step 6 part 3).

tests/test_presets.py checks the preset files and `validate` without FreeCAD;
this builds each preset other than R7 (the reference, built by every other
test) and runs the whole-instrument checks. Checked first on real builds
2026-11-13: all clean; the travel presets' tail overlap is 2.06 mm³ (the
allowance is 2.5, see openlute/checks.py). Every printed part also fits the
default bed (variants plan step 7).
"""
import math
import unittest

from openlute import fc  # noqa: F401  # puts FreeCAD on the import path
import FreeCAD as App
import Part

from openlute.checks import structural_problems
from openlute.document import PRINTED_PARTS, build, recompute_failures, shape_triangles
from openlute.params import bowl_behind_neck, dowel_holes, reference_values
from openlute.presets import preset_names, resolve
from openlute.printability import bed_problems


def part_points(doc):
    """{printed part: tessellated vertices}, as the CLI measures them."""
    return {part: [tuple(v) for v in
                   shape_triangles(doc.getObject(part).Shape).reshape(-1, 3).tolist()]
            for part in PRINTED_PARTS}


def dowel_wall_missing(doc, p, part, wall):
    """Volume (mm³) that `part` lacks in a tube of thickness `wall` around its dowel
    bores: 0 if every bore has at least that much plastic around it."""
    x0, depth, sign = ((p["neck_end_x"], p["neck_dowel_depth"], -1) if part == "Neck"
                       else (p["pegbox_back_x"], p["pegbox_dowel_depth"], 1))
    r, missing = p["dowel_radius"], 0.0
    for y, z in dowel_holes(p):
        at = App.Vector(x0, y, z), App.Vector(sign, 0, 0)
        tube = Part.makeCylinder(r + wall, depth, *at).cut(Part.makeCylinder(r, depth, *at))
        missing += tube.cut(doc.getObject(part).Shape).Volume
    return missing


def bowl_around_neck(doc, p, back):
    """Thinnest plastic (mm) in Bowl-Top around the neck, `back` mm behind the body's
    end: measured square to the X axis, every 5 degrees from side to side."""
    x, top = p["soundboard_end_x"] - back, doc.getObject("BowlTop").Shape
    lengths = []
    for deg in range(10, 171, 5):
        out = App.Vector(0, math.cos(math.radians(deg)), math.sin(math.radians(deg)))
        a = App.Vector(x, 0, 1.0)
        lengths.append(top.common(Part.makeLine(a, a + out * 150)).Length)
    return min(lengths)


def thinnest_behind_neck(doc, p):
    """The thinnest the bowl gets behind the dovetail (mm); `bowl_behind_neck` estimates
    it without a build."""
    return min(bowl_around_neck(doc, p, 16.75 + i * 0.5) for i in range(5))


class PresetBuildTest(unittest.TestCase):
    def test_every_preset_builds_clean(self):
        names = [n for n in preset_names() if n != "R7"]
        self.assertEqual(sorted(names), ["R6-travel", "R7-slim", "R7-travel", "R8"])
        for name in names:
            with self.subTest(preset=name):
                doc = build(resolve(name), name="Preset_" + name.replace("-", "_"))
                try:
                    self.assertEqual(recompute_failures(doc), [])
                    self.assertEqual(structural_problems(doc), [])
                    self.assertEqual(bed_problems(part_points(doc)), [])
                    p = reference_values(overrides=resolve(name))
                    self.assertLess(dowel_wall_missing(doc, p, "Neck", 2.0), 0.01)
                    self.assertLess(dowel_wall_missing(doc, p, "Pegbox", 1.5), 0.01)
                    # OL-R1 has 6.5 around the passage and 8.9 behind the socket
                    self.assertGreater(bowl_around_neck(doc, p, 5.0), 6.0)
                    self.assertGreater(bowl_around_neck(doc, p, 20.5), 5.5)
                    self.assertAlmostEqual(thinnest_behind_neck(doc, p),
                                           bowl_behind_neck(p), delta=0.3)
                finally:
                    App.closeDocument(doc.Name)

    def test_widest_neck_on_a_short_body(self):
        """8 courses, wide spacing and the travel body: the neck is 14 mm per side
        wider than the plain outline's end."""
        overrides = resolve("R7-travel", {"courses": 8, "nut_course_pitch": 10.5,
                                          "bridge_course_pitch": 16.0})
        doc = build(overrides, name="WideNeck")
        try:
            self.assertEqual(recompute_failures(doc), [])
            self.assertEqual(structural_problems(doc), [])
            p = reference_values(overrides=overrides)
            self.assertGreater(p["body_end_widen"], 13.0)
            self.assertGreater(bowl_around_neck(doc, p, 5.0), 6.0)
            self.assertGreater(bowl_around_neck(doc, p, 20.5), 4.0)
            self.assertAlmostEqual(thinnest_behind_neck(doc, p), bowl_behind_neck(p),
                                   delta=0.3)
        finally:
            App.closeDocument(doc.Name)


if __name__ == "__main__":
    unittest.main()
