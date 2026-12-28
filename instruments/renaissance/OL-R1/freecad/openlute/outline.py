"""The instrument outline, in pure Python (no FreeCAD import; web-ready rule).

The shape: one side of a symmetric clamped cubic B-spline, as (x, y) pole ratios,
plus a de Boor evaluation so the outline maths is usable outside FreeCAD
(docs/variants-plan.md, step 2).
"""
import numpy as np

# Outline shape: one side of a symmetric clamped cubic B-spline, as (x, y) pole
# ratios (x / soundboard_end_x, y / soundboard_half) from the tail tip (0, 0) to the
# straight end; fitted 2026-10-31 to the reference STL (max deviation 0.21 mm).
OUTLINE_POLES = [(0.0, 0.0), (0.0, 0.041763), (0.011685, 0.519609),
                 (0.067704, 0.992147), (0.416755, 1.009410), (0.685115, 0.953148),
                 (0.914033, 0.496488), (1.0, 0.263649)]
OUTLINE_KNOTS = [0, 0.089443, 0.252982, 0.464758, 0.715542, 1]
OUTLINE_MULTS = [4, 1, 1, 1, 1, 4]

DEGREE = 3
# The knot vector with multiplicities expanded: 8 poles, degree 3, 12 knots.
OUTLINE_KNOT_VECTOR = [k for k, m in zip(OUTLINE_KNOTS, OUTLINE_MULTS)
                       for _ in range(m)]


def bspline_point(u):
    """Point on the clamped cubic B-spline in ratio space at parameter u in 0..1,
    by de Boor's algorithm. (x, y) are ratios of end_x and half."""
    knots = OUTLINE_KNOT_VECTOR
    poles = OUTLINE_POLES
    if u <= knots[DEGREE]:            # clamped at the start
        return (float(poles[0][0]), float(poles[0][1]))
    if u >= knots[-DEGREE - 1]:       # clamped at the end
        return (float(poles[-1][0]), float(poles[-1][1]))
    # knot span: the largest s with knots[s] <= u < knots[s + 1]
    s = DEGREE
    while u >= knots[s + 1]:
        s += 1
    d = [list(poles[s - DEGREE + j]) for j in range(DEGREE + 1)]
    for r in range(1, DEGREE + 1):
        for j in range(DEGREE, r - 1, -1):
            den = knots[s + j + 1 - r] - knots[s + j - DEGREE]
            a = (u - knots[s + j - DEGREE]) / den if den != 0.0 else 0.0
            for k in (0, 1):
                d[j][k] = (1.0 - a) * d[j - 1][k] + a * d[j][k]
    return (float(d[DEGREE][0]), float(d[DEGREE][1]))


def reference_outline(end_x, half, n=2001):
    """The outline as an (n, 2) array of (x, y) mm points: u evenly spaced in
    0..1, scaled by end_x and half. One side only, tail tip (0, 0) to (end_x,
    half * OUTLINE_POLES[-1][1])."""
    pts = np.array([bspline_point(u) for u in np.linspace(0.0, 1.0, n)])
    return pts * np.array([end_x, half])
