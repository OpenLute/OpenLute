"""Do the printed parts fit the printer bed? (variants plan step 7)

Pure Python, no FreeCAD (web-ready rule): it takes each part's points, in
practice the vertices of the exported STL triangles. Don't use
`Shape.BoundBox` for this: it is loose until the shape has been tessellated
(R7's BowlTop reads 444 mm long straight after a build, 243 after).

A part may be placed rotated about Z, so its footprint is checked at every
whole degree from 0 to 179; its height is checked as built. Tessellation
points lie on the surface, so a curved face can bulge past them by at most the
tessellation tolerance (0.01 mm in document.shape_triangles), well inside the
margin.
"""
import math

DEFAULT_BED = (305.0, 305.0, 280.0)   # mm, X × Y × Z
DEFAULT_MARGIN = 3.0                  # mm kept clear on each side (and on top)


def hull(points_xy):
    """Convex hull of 2D points (Andrew's monotone chain), counter-clockwise."""
    pts = sorted(set(points_xy))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def footprint(points_xy, degrees):
    """(width, depth) of the points' axis-aligned box after rotating by `degrees`."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    xs = [x * c - y * s for x, y in points_xy]
    ys = [x * s + y * c for x, y in points_xy]
    return max(xs) - min(xs), max(ys) - min(ys)


def best_footprint(points_xy, usable_xy):
    """(fits, width, depth, degrees) for the best whole-degree Z rotation.

    The first rotation that fits `usable_xy` wins; if none fits, the one with the
    smallest overshoot past the usable size is reported.
    """
    pts = hull(points_xy)
    ux, uy = usable_xy
    best = None
    for degrees in range(180):
        w, d = footprint(pts, degrees)
        over = max(w - ux, 0.0) + max(d - uy, 0.0)
        if over == 0.0:
            return True, w, d, degrees
        if best is None or over < best[0]:
            best = (over, w, d, degrees)
    return (False,) + best[1:]


def bed_problems(parts, bed=DEFAULT_BED, margin=DEFAULT_MARGIN):
    """One line per part that doesn't fit; `parts` is {name: [(x, y, z), ...]}."""
    ux, uy, uz = bed[0] - 2 * margin, bed[1] - 2 * margin, bed[2] - margin
    problems = []
    for name, points in parts.items():
        zs = [p[2] for p in points]
        height = max(zs) - min(zs)
        fits, w, d, degrees = best_footprint([(p[0], p[1]) for p in points], (ux, uy))
        if fits and height <= uz:
            continue
        problems.append(
            "%s doesn't fit the bed: %.1f × %.1f × %.1f mm (best Z rotation %d°), "
            "usable %.1f × %.1f × %.1f (bed %g × %g × %g, margin %g)"
            % (name, w, d, height, degrees, ux, uy, uz,
               bed[0], bed[1], bed[2], margin))
    return problems
