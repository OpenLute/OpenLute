#!/usr/bin/env python3
"""Fit chains of tangent circular arcs to the OL-R1 outline (variants plan
step 2, candidate (a): "tangent arcs from a few radii").

The classical construction (see docs/lutedesigner-provenance.md), upper half
only, coordinates x from the tail tip (0, 0) and y the half-width:

    bottom arc (big radius, round tail) -> small fillet arc -> side arc (big
    radius, widest point and the end on the centreline) -> optional shoulder
    arc -> centreline.

Two fits are run by Nelder-Mead on the maximum deviation from the reference
outline (openlute/outline.py), scaled to end_x = 433.11 mm and half = 145.8 mm:
A without a shoulder (W, L, Rb, Rs, Rside), B with one (also Rsh, red). The
chain is cut at x = end_x to meet the straight end of the soundboard outline.

Pure Python + numpy, no FreeCAD. Run: python3 tools/fit_outline.py
Writes outline-fit.json in the current directory.
"""
import json
import math
import os
import sys
from collections import namedtuple

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                os.pardir))
from openlute.outline import reference_outline  # noqa: E402

END_X = 433.11          # OL-R1 soundboard_end_x, mm
HALF = 145.8            # OL-R1 soundboard_half, mm
UNIT = 75.0             # printed per unit of u, from a 600 mm string
N_REF = 2001            # reference sample count
N_FIT = 400             # chain samples while fitting (speed)
N_OUT = 2001            # chain samples for the reported result
FIT_STRIDE = 2          # reference subsampling while fitting (speed)

START_A = [300.0, 487.5, 675.0, 93.75, 450.0]                 # W L Rb Rs Rside
START_B = START_A + [150.0, 20.0]                             # + Rsh red
NAMES = ["W", "L", "Rb", "Rs", "Rside", "Rsh", "red"]


class ChainError(ValueError):
    """The arc construction doesn't close; .err is by how much, so the fitter
    gets a gradient-ish penalty instead of a flat wall."""

    def __init__(self, message, err=0.0):
        ValueError.__init__(self, message)
        self.err = float(err)


Arc = namedtuple("Arc", ["centre", "radius", "start", "end"])


def _unit(v):
    n = math.hypot(v[0], v[1])
    if n == 0.0:
        raise ChainError("coincident centres", 0.0)
    return (v[0] / n, v[1] / n)


def _circle_intersections(c1, r1, c2, r2, what):
    """The two points where circles (c1, r1) and (c2, r2) meet. Raises
    ChainError with the shortfall if they don't."""
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    d = math.hypot(dx, dy)
    if d == 0.0:
        raise ChainError("%s: concentric circles" % what, abs(r1 - r2))
    if d > r1 + r2:
        raise ChainError("%s: circles too far apart" % what, d - (r1 + r2))
    if d < abs(r1 - r2):
        raise ChainError("%s: one circle inside the other" % what,
                         abs(r1 - r2) - d)
    a = (r1 * r1 - r2 * r2 + d * d) / (2.0 * d)
    h2 = max(0.0, r1 * r1 - a * a)
    h = math.sqrt(h2)
    ux, uy = dx / d, dy / d
    px, py = c1[0] + a * ux, c1[1] + a * uy
    return [(px - h * uy, py + h * ux), (px + h * uy, py - h * ux)]


def arc_chain(W, L, Rb, Rs, Rside, Rsh=None, red=None):
    """The tangent arc chain: bottom -> small -> side -> (shoulder) ->
    centreline. Upper half only, in mm. Returns a list of Arc (centre, radius,
    start, end), in chain order. Raises ChainError (a ValueError) if the
    construction doesn't close or the tangent points go backwards in x."""
    if min(W, L, Rb, Rs, Rside) <= 0.0:
        raise ChainError("dimensions must be positive",
                         -min(W, L, Rb, Rs, Rside))
    half = W / 2.0
    bottom_c = (Rb, 0.0)
    ys = half - Rside
    xs2 = Rside * Rside - ys * ys
    if xs2 < 0.0:
        raise ChainError("side arc cannot reach the centreline", math.sqrt(-xs2))
    side_c = (L - math.sqrt(xs2), ys)   # passes through (L, 0), widest at (xs, W/2)
    if Rb <= Rs or Rside <= Rs:
        raise ChainError("the small arc must be smaller than both big arcs",
                         max(Rs - Rb, Rs - Rside))

    # Small fillet: internally tangent to bottom and side, centre above the axis.
    small_c = None
    for p in _circle_intersections(bottom_c, Rb - Rs, side_c, Rside - Rs,
                                   "small arc"):
        if p[1] > 0.0 and (small_c is None or p[1] > small_c[1]):
            small_c = p
    if small_c is None:
        raise ChainError("small arc centre is not above the centreline",
                         abs(Rb - Rside))

    def tangent(big_c, big_r, other_c):
        u = _unit((other_c[0] - big_c[0], other_c[1] - big_c[1]))
        return (big_c[0] + big_r * u[0], big_c[1] + big_r * u[1])

    p0 = (0.0, 0.0)
    p1 = tangent(bottom_c, Rb, small_c)       # bottom / small
    p2 = tangent(side_c, Rside, small_c)      # small / side
    arcs = [Arc(bottom_c, Rb, p0, p1), Arc(small_c, Rs, p1, p2)]

    if Rsh is not None and red is not None:
        if Rsh <= 0.0 or red < 0.0:
            raise ChainError("Rsh must be positive and red non-negative",
                             max(-Rsh, -red))
        if Rside <= Rsh:
            raise ChainError("shoulder must be smaller than the side arc",
                             Rsh - Rside)
        end_pt = (L - red, 0.0)
        sh_cs = _circle_intersections(side_c, Rside - Rsh, end_pt, Rsh,
                                      "shoulder arc")
        sh_c = max(sh_cs, key=lambda p: p[1])          # the higher intersection
        p3 = tangent(side_c, Rside, sh_c)              # side / shoulder
        arcs.append(Arc(side_c, Rside, p2, p3))
        arcs.append(Arc(sh_c, Rsh, p3, end_pt))
        chain_end = end_pt
    else:
        arcs.append(Arc(side_c, Rside, p2, (L, 0.0)))
        chain_end = (L, 0.0)

    xs_seq = [p0[0]] + [p1[0], p2[0]]
    if Rsh is not None and red is not None:
        xs_seq += [p3[0], chain_end[0]]
    else:
        xs_seq += [chain_end[0]]
    back = sum(min(0.0, xs_seq[i] - xs_seq[i - 1])
               for i in range(1, len(xs_seq)))
    if back < -1e-9:
        raise ChainError("tangent points out of order along x", -back)
    return arcs


def _arc_sweep(arc):
    """Start angle and signed short-way sweep of the arc about its centre."""
    c = arc.centre
    a0 = math.atan2(arc.start[1] - c[1], arc.start[0] - c[0])
    a1 = math.atan2(arc.end[1] - c[1], arc.end[0] - c[0])
    return a0, (a1 - a0 + math.pi) % (2.0 * math.pi) - math.pi


def _angle_in_span(a, a0, dth):
    if dth >= 0.0:
        return (a - a0) % (2.0 * math.pi) <= dth + 1e-9
    return (a0 - a) % (2.0 * math.pi) <= -dth + 1e-9


def _arc_crossing(arc, a0, dth, end_x):
    """Where the arc crosses x = end_x (the crossing is known to lie on it)."""
    c = arc.centre
    cosv = (end_x - c[0]) / arc.radius
    if not -1.0 <= cosv <= 1.0:
        raise ChainError("arc does not cross x = end_x", abs(cosv) - 1.0)
    base = math.acos(max(-1.0, min(1.0, cosv)))
    two = 2.0 * math.pi
    for a in (base, -base, base + two, base - two):
        if _angle_in_span(a, a0, dth):
            return (end_x, c[1] + arc.radius * math.sin(a))
    raise ChainError("arc does not cross x = end_x", 0.0)


def chain_points(arcs, end_x, n):
    """Points along the chain in order, cut at x = end_x (the cut point is the
    last one). Returns an (m, 2) array."""
    spans = []
    total = 0.0
    for arc in arcs:
        a0, dth = _arc_sweep(arc)
        length = arc.radius * abs(dth)
        spans.append((arc, a0, dth, length))
        total += length
    if total <= 1e-12:
        raise ChainError("chain has no length", total)
    pts = []
    for arc, a0, dth, length in spans:
        m = max(1, int(round(n * length / total)))
        c = arc.centre
        for k in range(m + 1):
            f = k / m
            ang = a0 + dth * f
            p = (c[0] + arc.radius * math.cos(ang),
                 c[1] + arc.radius * math.sin(ang))
            if p[0] > end_x + 1e-9:
                pts.append(_arc_crossing(arc, a0, dth, end_x))
                return np.asarray(pts)
            if pts and math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) < 1e-12:
                continue                      # arc joins: don't duplicate
            pts.append(p)
    return np.asarray(pts)


def deviation(ref_pts, chain_pts):
    """Max and RMS distance from each reference point to the chain polyline
    (point to segment), and the chain's half-width at x = end_x minus the
    reference's (chain_pts and ref_pts both end at x = end_x)."""
    a = chain_pts[:-1]
    d = chain_pts[1:] - a
    len2 = (d * d).sum(axis=1)
    keep = len2 > 0.0                 # drop degenerate (duplicated) segments
    a, d, len2 = a[keep], d[keep], len2[keep]
    best = np.full(len(ref_pts), np.inf)
    # chunk the segments so the (chunk, ref, xy) temporaries stay small
    step = max(1, 1000000 // max(1, len(ref_pts)))
    for i0 in range(0, len(d), step):
        aa, dd, ll = a[i0:i0 + step], d[i0:i0 + step], len2[i0:i0 + step]
        t = np.clip(((ref_pts[None, :, :] - aa[:, None, :]) * dd[:, None, :])
                    .sum(axis=2) / ll[:, None], 0.0, 1.0)
        diff = ref_pts[None, :, :] - (aa[:, None, :] + t[:, :, None] * dd[:, None, :])
        np.minimum(best, np.minimum.reduce((diff * diff).sum(axis=2), axis=0),
                   out=best)
    dist = np.sqrt(best)
    return (float(dist.max()), float(np.sqrt((dist * dist).mean())),
            float(chain_pts[-1, 1] - ref_pts[-1, 1]))


def nelder_mead(f, x0, step, max_iter=1500, ftol=1e-9, xtol=1e-4):
    """Plain Nelder-Mead (no scipy): alpha=1, gamma=2, rho=0.5, shrink 0.5.
    Returns the best (x, f(x))."""
    x0 = np.asarray(x0, float)
    n = x0.size
    steps = np.broadcast_to(np.asarray(step, float), (n,)).astype(float) + 1e-12
    simplex = np.vstack([x0] + [x0 + np.eye(n)[i] * steps[i] for i in range(n)])
    fvals = np.array([f(p) for p in simplex])
    for _ in range(max_iter):
        order = fvals.argsort()
        simplex, fvals = simplex[order], fvals[order]
        if (fvals[-1] - fvals[0] < ftol
                and np.ptp(simplex, axis=0).max() < xtol):
            break
        xbar = simplex[:-1].mean(axis=0)
        xr = xbar + (xbar - simplex[-1])
        fr = f(xr)
        if fr < fvals[0]:
            xe = xbar + 2.0 * (xbar - simplex[-1])
            fe = f(xe)
            simplex[-1], fvals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < fvals[-2]:
            simplex[-1], fvals[-1] = xr, fr
        else:
            xc = xbar + 0.5 * (simplex[-1] - xbar)
            fc = f(xc)
            if fc < fr:
                simplex[-1], fvals[-1] = xc, fc
            else:
                simplex[1:] = simplex[0] + 0.5 * (simplex[1:] - simplex[0])
                fvals[1:] = [f(p) for p in simplex[1:]]
    i = fvals.argmin()
    return simplex[i], fvals[i]


def widest_x(arcs, end_x):
    """x of the chain's widest point (max y) up to x = end_x: junctions and the
    cut point are already exact in chain_points; add the side arc apexes."""
    pts = list(chain_points(arcs, end_x, 4001))
    for arc in arcs:
        a0, dth = _arc_sweep(arc)
        c = arc.centre
        if _angle_in_span(math.pi / 2.0, a0, dth) and c[0] <= end_x + 1e-9:
            pts.append((c[0], c[1] + arc.radius))
    pts = np.asarray(pts)
    return float(pts[pts[:, 1].argmax(), 0])


def make_objective(ref, n_chain):
    def objective(v):
        try:
            arcs = arc_chain(*[float(x) for x in v])
            pts = chain_points(arcs, END_X, n_chain)
            max_dev, _rms, _end_err = deviation(ref, pts)
            return max_dev
        except ValueError as e:
            return 1000.0 + abs(getattr(e, "err", 0.0))
    return objective


def fit(ref, x0):
    """Nelder-Mead on the max deviation, then two restarts from its own best
    result with smaller starting steps."""
    x0 = np.asarray(x0, float)
    objective = make_objective(ref[::FIT_STRIDE], N_FIT)
    x = x0
    for factor in (0.05, 0.01, 0.002):
        x, _fx = nelder_mead(objective, x, factor * x0)
    return x


def main():
    ref = reference_outline(END_X, HALF, N_REF)
    ref_end_half = ref[-1, 1]
    print("OL-R1 outline: end_x %.2f mm, half %.2f mm, half-width at the end "
          "%.3f mm; chain cut at x = end_x." % (END_X, HALF, ref_end_half))
    results = {"end_x": END_X, "half": HALF, "unit": UNIT,
               "reference_end_half": float(ref_end_half)}
    for label, x0 in (("A (no shoulder)", START_A), ("B (with shoulder)", START_B)):
        names = NAMES[:len(x0)]
        x = fit(ref, x0)
        arcs = arc_chain(*x)
        pts = chain_points(arcs, END_X, N_OUT)
        max_dev, rms, end_err = deviation(ref, pts)
        wx = widest_x(arcs, END_X)
        print("\nFit %s  free: %s" % (label, " ".join(names)))
        values = {}
        per_unit = {}
        for name, value in zip(names, x):
            values[name] = float(value)
            per_unit[name] = float(value / UNIT)
            print("  %-6s = %10.3f mm   /%.0f = %8.4f"
                  % (name, value, UNIT, value / UNIT))
        print("  max deviation      %8.3f mm" % max_dev)
        print("  RMS deviation      %8.3f mm" % rms)
        print("  end half-width err %+10.3f mm (chain - reference %.3f)"
              % (end_err, ref_end_half))
        print("  widest point at x = %.2f mm" % wx)
        results[label[0]] = {
            "values_mm": values, "values_per_unit": per_unit,
            "max_deviation_mm": max_dev, "rms_deviation_mm": rms,
            "end_half_width_err_mm": end_err, "widest_x_mm": wx}
    out = os.path.join(os.getcwd(), "outline-fit.json")
    with open(out, "w") as fh:
        json.dump(results, fh, indent=2)
        fh.write("\n")
    print("\nwrote %s" % out)


if __name__ == "__main__":
    main()
