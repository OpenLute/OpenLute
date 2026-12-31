"""Every preset builds clean (variants plan step 6 part 3).

tests/test_presets.py checks the preset files and `validate` without FreeCAD;
this builds each preset other than R7 (the reference, built by every other
test) and runs the whole-instrument checks. Checked first on real builds
2026-11-13: all clean; the travel presets' tail overlap is 2.06 mm³ (the
allowance is 2.5, see openlute/checks.py). Every printed part also fits the
default bed (variants plan step 7).
"""
import unittest

from openlute import fc  # noqa: F401  # puts FreeCAD on the import path
import FreeCAD as App
import Part

from openlute.checks import structural_problems
from openlute.document import PRINTED_PARTS, build, recompute_failures, shape_triangles
from openlute.params import dowel_holes, reference_values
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
                finally:
                    App.closeDocument(doc.Name)


if __name__ == "__main__":
    unittest.main()
