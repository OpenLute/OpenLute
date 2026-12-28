"""openlute.printability: the bed fit check, pure Python (variants plan step 7)."""
import unittest

from openlute.printability import (DEFAULT_BED, DEFAULT_MARGIN, bed_problems,
                                   best_footprint, hull)


def box(x, y, z):
    return [(px, py, pz) for px in (0, x) for py in (0, y) for pz in (0, z)]


def strip(length, width, degrees=0):
    """A length × width × 1 box, as built rotated by `degrees` about Z."""
    import math
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(x * c - y * s, x * s + y * c, z) for x, y, z in box(length, width, 1)]


class Hull(unittest.TestCase):
    def test_interior_points_dropped(self):
        pts = [(0, 0), (4, 0), (4, 4), (0, 4), (2, 2), (1, 3), (2, 0)]
        self.assertEqual(sorted(hull(pts)), [(0, 0), (0, 4), (4, 0), (4, 4)])


class BedFit(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual((DEFAULT_BED, DEFAULT_MARGIN), ((305.0, 305.0, 280.0), 3.0))

    def test_reference_bowl_size_fits(self):
        # R7's BowlTop measured on its triangles: 243.0 × 288.4 × 143.2.
        self.assertEqual(bed_problems({"BowlTop": box(243.0, 288.4, 143.2)}), [])

    def test_long_strip_fits_only_diagonally(self):
        # 400 × 20 is longer than 299, but at 45° it needs (400 + 20) / √2 = 297.
        fits, w, d, degrees = best_footprint(
            [p[:2] for p in strip(400, 20)], (299, 299))
        self.assertTrue(fits)
        self.assertLessEqual(max(w, d), 299)
        self.assertNotEqual(degrees % 90, 0)
        self.assertEqual(bed_problems({"Strip": strip(400, 20)}), [])

    def test_a_part_built_rotated_is_turned_back(self):
        self.assertEqual(bed_problems({"S": strip(290, 30, degrees=37)}), [])

    def test_too_wide_any_way(self):
        problems = bed_problems({"Wide": box(300, 300, 10), "Small": box(10, 10, 10)})
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("Wide doesn't fit the bed"))

    def test_too_tall(self):
        self.assertEqual(bed_problems({"T": box(10, 10, 277)}), [])
        problems = bed_problems({"T": box(10, 10, 278)})
        self.assertEqual(len(problems), 1)
        self.assertIn("× 278.0 mm", problems[0])

    def test_margin_and_bed_arguments(self):
        part = {"P": box(300, 200, 10)}   # no rotation helps a box this wide
        self.assertNotEqual(bed_problems(part), [])
        self.assertEqual(bed_problems(part, margin=2.0), [])
        self.assertEqual(bed_problems(part, bed=(400, 400, 400)), [])


if __name__ == "__main__":
    unittest.main()
