"""tools/compare_step_stl.py: STEP boxes must be tight, not padded by control points."""
import importlib.util
import os
import unittest

from openlute import fc  # noqa: F401  (adds FreeCAD to sys.path)
import FreeCAD as App
import Part

V = App.Vector

TOOL = os.path.join(os.path.dirname(__file__), os.pardir, "tools", "compare_step_stl.py")


def load_tool():
    # A name other than "compare_step_stl", so the module doesn't run main().
    spec = importlib.util.spec_from_file_location("compare_step_stl_under_test", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class StepSummary(unittest.TestCase):
    def test_bspline_box_is_tight(self):
        # Regression: Shape.BoundBox on B-spline faces includes control points, which
        # made the 2026-11-01 bowl STEPs look larger than the STLs.
        # A quadratic arch over x 0..10 peaking at y 10, its middle pole at y 20.
        arch = Part.BSplineCurve()
        arch.buildFromPoles([V(0, 0, 0), V(5, 20, 0), V(10, 0, 0)], False, 2)
        base = Part.LineSegment(V(10, 0, 0), V(0, 0, 0)).toShape()
        solid = Part.Face(Part.Wire([Part.Edge(arch), base])).extrude(V(0, 0, 1))
        self.assertGreater(solid.BoundBox.YMax, 11)  # the loose box this guards
        volume, box = load_tool().step_summary(solid)
        for got, want in ((box.XMin, 0), (box.XMax, 10), (box.YMin, 0),
                          (box.YMax, 10), (box.ZMin, 0), (box.ZMax, 1)):
            self.assertAlmostEqual(got, want, delta=1e-3)
        self.assertAlmostEqual(volume, 200 / 3, delta=1e-6)


if __name__ == "__main__":
    unittest.main()
