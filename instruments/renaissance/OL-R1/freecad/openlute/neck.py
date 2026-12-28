"""Neck builder: PartDesign body driven by the `Params` spreadsheet.

Geometry (docs/neck-pegbox-spec.md, "Neck"):
- Envelope: ruled loft between two B-spline back profiles (heel face, end face).
- Tongue: ruled loft between two trapezoid sketches (end face, pegbox front).
- Dovetail: through-all pocket of the two side wedges at the heel.
- Dowels: two blind holes into the end face.

Every sketch dimension is an expression on `Params`, and every sketch is fully
constrained.
"""
import math

from . import fc  # noqa: F401  (puts FreeCAD on sys.path)
import Part
import Sketcher

from .sketch import H_AXIS, ORIGIN, V, V_AXIS, dim as _dim, sketch as _sketch

# Back profile shape: half of a symmetric clamped cubic B-spline, as pole ratios
# (y / half-width, (z - base) / height), from the base corner (+Y) to the pole next to
# the centreline. Fitted 2026-10-31 to the reference STL sections at x 440-625 for a
# ruled loft between the heel and end faces (max deviation 0.16 mm).
HEEL_POLES = [(1.0, 0.0), (0.9258, 0.4737), (0.507, 0.975), (0.0271, 1.0011)]
END_POLES = [(1.0, 0.0), (0.8675, 0.4327), (0.4858, 0.9018), (0.0438, 1.0043)]


def _back_profile(sk, poles, half_expr, height_expr, base_expr, hw, h, base):
    """Neck back: symmetric B-spline over a flat base line (sketch u = Y, v = Z).

    `poles` are shape ratios (see HEEL_POLES); every pole centre is dimensioned by an
    expression on the half-width, height and base, so the sketch is fully constrained.
    `hw`, `h`, `base` are only the initial guess.
    """
    full = [(-k, m) for k, m in poles] + list(reversed(poles))
    pts = [V(k * hw, base + m * h, 0) for k, m in full]
    spline = sk.addGeometry(Part.BSplineCurve(pts, None, None, False, 3, None, False))
    first = spline + 1
    sk.exposeInternalGeometry(spline)
    circles = [i for i in range(first, len(sk.Geometry))
               if sk.Geometry[i].TypeId == "Part::GeomCircle"]
    line = sk.addGeometry(Part.LineSegment(pts[-1], pts[0]))
    C = Sketcher.Constraint
    sk.addConstraint(C("Coincident", spline, 2, line, 1))
    sk.addConstraint(C("Coincident", spline, 1, line, 2))
    # exposeInternalGeometry already fixes the pole weights.
    for i, (c, (k, m)) in enumerate(zip(circles, full)):
        _dim(sk, C("DistanceX", *ORIGIN, c, 3, k * hw), "%s_p%dy" % (sk.Name, i),
             "%s * %r" % (half_expr, k))
        _dim(sk, C("DistanceY", *ORIGIN, c, 3, base + m * h), "%s_p%dz" % (sk.Name, i),
             "%s + %s * %r" % (base_expr, height_expr, m))


def _trapezoid(sk, half_bottom_expr, inset_expr, base_expr, top_expr, hb, inset, base, top):
    """Symmetric trapezoid: bottom edge on `base`, top edge on `top` (sketch u=Y, v=Z)."""
    ht = hb - inset
    pts = [V(-hb, base, 0), V(hb, base, 0), V(ht, top, 0), V(-ht, top, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 4])) for i in range(4)]
    C = Sketcher.Constraint
    for i in range(4):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 4], 1))
    bottom, _, top_line, _ = lines
    sk.addConstraint(C("Symmetric", bottom, 1, bottom, 2, V_AXIS))
    sk.addConstraint(C("Symmetric", top_line, 1, top_line, 2, V_AXIS))
    _dim(sk, C("DistanceY", *ORIGIN, bottom, 1, base), sk.Name + "_base", base_expr)
    _dim(sk, C("DistanceY", *ORIGIN, top_line, 1, top), sk.Name + "_top", top_expr)
    _dim(sk, C("Distance", bottom, 2 * hb), sk.Name + "_bottom", "2 * " + half_bottom_expr)
    _dim(sk, C("Distance", top_line, 2 * ht), sk.Name + "_topw",
         "2 * (%s - %s)" % (half_bottom_expr, inset_expr))


def _dovetail_wedges(sk, v):
    """Two side wedges removed at the heel (sketch on XY: u = X, v = Y).

    Each wedge: flank line from the cut start to the shoulder corner, shoulder arc
    out to the outer edge, then back along the outer edge. A construction point on
    the heel face fixes each flank. The two shoulder arcs share one circle.
    """
    x0, heel_x = v["neck_heel_x"] - 2, v["neck_heel_x"]
    r = v["dovetail_shoulder_radius"]
    xc = heel_x + v["dovetail_length"] + r
    yo = v["neck_width_heel"] / 2 + 10
    C = Sketcher.Constraint
    arcs = []
    for s, tag in ((1, "pos"), (-1, "neg")):
        ys = v["dovetail_half_shoulder_" + tag]
        hh = v["dovetail_half_heel"]
        slope = (hh - ys) / (xc - (r * r - ys * ys) ** 0.5 - heel_x)
        corner = V(xc - (r * r - ys * ys) ** 0.5, s * ys, 0)
        outer = V(xc - (r * r - yo * yo) ** 0.5, s * yo, 0)
        start = V(x0, s * (hh + 2 * slope), 0)
        a_c, a_o = math.pi - s * math.asin(ys / r), math.pi - s * math.asin(yo / r)
        circle = Part.Circle(V(xc, 0, 0), V(0, 0, 1), r)
        arc = sk.addGeometry(Part.ArcOfCircle(circle, *sorted((a_c, a_o))))
        # For +Y the arc runs outer -> corner (counter-clockwise); for -Y corner -> outer.
        p_corner, p_outer = (2, 1) if s > 0 else (1, 2)
        flank = sk.addGeometry(Part.LineSegment(start, corner))
        top = sk.addGeometry(Part.LineSegment(outer, V(x0, s * yo, 0)))
        back = sk.addGeometry(Part.LineSegment(V(x0, s * yo, 0), start))
        pt = sk.addGeometry(Part.Point(V(heel_x, s * hh, 0)), True)
        sk.addConstraint(C("Coincident", flank, 2, arc, p_corner))
        sk.addConstraint(C("Coincident", arc, p_outer, top, 1))
        sk.addConstraint(C("Coincident", top, 2, back, 1))
        sk.addConstraint(C("Coincident", back, 2, flank, 1))
        sk.addConstraint(C("Horizontal", top))
        sk.addConstraint(C("Vertical", back))
        sk.addConstraint(C("PointOnObject", pt, 1, flank))
        _dim(sk, C("DistanceX", *ORIGIN, flank, 1, x0), "dt_cut_x_" + tag, "Params.dovetail_cut_x")
        _dim(sk, C("DistanceX", *ORIGIN, pt, 1, heel_x), "dt_heel_x_" + tag, "Params.neck_heel_x")
        # DistanceY is signed (second point minus first): measure toward the axis on -Y.
        ends = (ORIGIN + (pt, 1)) if s > 0 else ((pt, 1) + ORIGIN)
        _dim(sk, C("DistanceY", *ends, hh), "dt_heel_half_" + tag, "Params.dovetail_half_heel")
        ends = (ORIGIN + (arc, p_corner)) if s > 0 else ((arc, p_corner) + ORIGIN)
        _dim(sk, C("DistanceY", *ends, ys), "dt_shoulder_half_" + tag,
             "Params.dovetail_half_shoulder_" + tag)
        ends = (ORIGIN + (top, 1)) if s > 0 else ((top, 1) + ORIGIN)
        _dim(sk, C("DistanceY", *ends, yo), "dt_outer_" + tag, "Params.dovetail_cut_outer")
        arcs.append(arc)
    a, b = arcs
    sk.addConstraint(C("PointOnObject", a, 3, H_AXIS))
    _dim(sk, C("DistanceX", *ORIGIN, a, 3, xc), "dt_shoulder_cx", "Params.dovetail_shoulder_cx")
    _dim(sk, C("Radius", a, r), "dt_shoulder_r", "Params.dovetail_shoulder_radius")
    sk.addConstraint(C("Coincident", a, 3, b, 3))
    sk.addConstraint(C("Equal", a, b))


def _dowels(sk, v):
    """Two equal circles symmetric about the centreline (sketch on YZ: u = Y, v = Z)."""
    r, y, z = v["dowel_radius"], v["dowel_y"], v["dowel_z"]
    c1 = sk.addGeometry(Part.Circle(V(y, z, 0), V(0, 0, 1), r))
    c2 = sk.addGeometry(Part.Circle(V(-y, z, 0), V(0, 0, 1), r))
    C = Sketcher.Constraint
    _dim(sk, C("DistanceX", *ORIGIN, c1, 3, y), sk.Name + "_y", "Params.dowel_y")
    _dim(sk, C("DistanceY", *ORIGIN, c1, 3, z), sk.Name + "_z", "Params.dowel_z")
    _dim(sk, C("Radius", c1, r), sk.Name + "_r", "Params.dowel_radius")
    sk.addConstraint(C("Symmetric", c1, 3, c2, 3, V_AXIS))
    sk.addConstraint(C("Equal", c1, c2))


def build_neck(doc, v):
    """Add the Neck body to `doc`. `v` holds reference values (initial sketch guesses)."""
    body = doc.addObject("PartDesign::Body", "Neck")
    w_heel, w_end = v["neck_width_heel"], v["neck_width_end"]
    heel_x = v["neck_heel_x"]
    end_x = heel_x + v["neck_length"] - v["pegbox_depth"]
    base = v["neck_base_z"]

    s_heel = _sketch(body, "EnvelopeHeel", "YZ_Plane", "Params.neck_heel_x")
    _back_profile(s_heel, HEEL_POLES, "Params.neck_half_heel", "Params.neck_height_heel",
                  "Params.neck_base_z", w_heel / 2, w_heel * v["neck_height_ratio_heel"], base)
    s_end = _sketch(body, "EnvelopeEnd", "YZ_Plane", "Params.neck_end_x")
    _back_profile(s_end, END_POLES, "Params.neck_half_end", "Params.neck_height_end",
                  "Params.neck_base_z", w_end / 2, w_end * v["neck_height_ratio_end"], base)
    env = body.newObject("PartDesign::AdditiveLoft", "Envelope")
    env.Profile = s_heel
    env.Sections = [s_end]
    env.Ruled = True

    hb = w_end / 2
    taper = (w_heel - w_end) / 2 / (end_x - heel_x)
    s_t0 = _sketch(body, "TongueStart", "YZ_Plane", "Params.neck_end_x")
    _trapezoid(s_t0, "Params.tongue_half_start", "Params.tongue_side_inset",
               "Params.neck_base_z", "Params.tongue_top_z",
               hb, v["tongue_side_inset"], base, v["tongue_top_z"])
    s_t1 = _sketch(body, "TongueFront", "YZ_Plane", "Params.neck_front_x")
    _trapezoid(s_t1, "Params.tongue_half_front", "Params.tongue_side_inset",
               "Params.neck_base_z", "Params.tongue_top_z",
               hb - taper * v["pegbox_depth"], v["tongue_side_inset"], base, v["tongue_top_z"])
    tongue = body.newObject("PartDesign::AdditiveLoft", "Tongue")
    tongue.Profile = s_t0
    tongue.Sections = [s_t1]
    tongue.Ruled = True

    s_dt = _sketch(body, "DovetailWedges", "XY_Plane")
    _dovetail_wedges(s_dt, v)
    dt = body.newObject("PartDesign::Pocket", "Dovetail")
    dt.Profile = s_dt
    dt.Type = "ThroughAll"
    dt.SideType = "Symmetric"

    s_dw = _sketch(body, "DowelHoles", "YZ_Plane", "Params.neck_end_x")
    _dowels(s_dw, v)
    dw = body.newObject("PartDesign::Pocket", "Dowels")
    dw.Profile = s_dw
    dw.Type = "Length"
    dw.setExpression("Length", "Params.neck_dowel_depth")

    for sk in (s_heel, s_end, s_t0, s_t1, s_dt, s_dw):
        sk.Visibility = False
    return body
