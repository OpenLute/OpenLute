"""Pegbox builder: PartDesign body driven by the `Params` spreadsheet.

Geometry (tasks/pegbox.md, "Builder"):
- Envelope: pad of the tapered trapezoid, back face to front face.
- Cavity: pocket clearing everything behind the face plate between the block and
  the cap, so the side walls exist only where the fins put them back.
- FinsNeg / FinsPos: pads of the side-wall profiles (ramp, support discs, top
  piece) on each side of the centreline.
- Trim: through-all pocket of the region outside the tapered sides.
- Hollow: pocket leaving 2 mm side walls, a solid bottom block and a face plate.
- PegHoles: one through-all hole per peg; Shaft: vertical rod bore; Dowels:
  two blind holes into the back face.

Every sketch dimension is an expression on `Params`, and every sketch is fully
constrained.
"""
import math

from . import fc  # noqa: F401  (puts FreeCAD on sys.path)
import Part
import Sketcher

from .params import peg_holes
from .sketch import H_AXIS, ORIGIN, V, V_AXIS, dim as _dim, sketch as _sketch


def _hole_z(i):
    """Expression for the centre height of peg hole `i`."""
    return ("Params.pegbox_bottom_z + Params.peg_hole_bottom_offset"
            " + %d * Params.peg_hole_pitch" % i)


def _side_z(i, v):
    """Reference centre height of peg hole `i`."""
    return peg_holes(v)[i][1]


def _trap(sk, zb, zt, hb, ht, zb_e, zt_e, hb_e, ht_e):
    """Symmetric trapezoid: bottom at `zb` half-width `hb`, top at `zt` half-width `ht`
    (sketch u = Y, v = Z)."""
    pts = [V(-hb, zb, 0), V(hb, zb, 0), V(ht, zt, 0), V(-ht, zt, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 4])) for i in range(4)]
    C = Sketcher.Constraint
    for i in range(4):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 4], 1))
    bottom, _, top_line, _ = lines
    sk.addConstraint(C("Symmetric", bottom, 1, bottom, 2, V_AXIS))
    sk.addConstraint(C("Symmetric", top_line, 1, top_line, 2, V_AXIS))
    _dim(sk, C("DistanceY", *ORIGIN, bottom, 1, zb), sk.Name + "_base", zb_e)
    _dim(sk, C("DistanceY", *ORIGIN, top_line, 1, zt), sk.Name + "_top", zt_e)
    _dim(sk, C("Distance", bottom, 2 * hb), sk.Name + "_bottom", "2 * " + hb_e)
    _dim(sk, C("Distance", top_line, 2 * ht), sk.Name + "_topw", "2 * " + ht_e)


def _trim_quad(sk, s, v):
    """One Trim quad: from the envelope edge line out past |y| = half_bottom + 15.

    Sketch on YZ (u = Y, v = Z); `s` is the side (+1 or -1). The inner edge is the
    envelope side line extended 1 mm below the bottom and above the top.
    """
    half_b, half_t = v["pegbox_half_bottom"], v["pegbox_half_top"]
    slope, zb, zt = v["pegbox_slope"], v["pegbox_bottom_z"], v["pegbox_top_z"]
    A = V(s * (half_b + slope), zb - 1, 0)
    B = V(s * (half_t - slope), zt + 1, 0)
    Cc = V(s * (half_b + 15), zt + 1, 0)
    D = V(s * (half_b + 15), zb - 1, 0)
    pts = [A, B, Cc, D]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 4])) for i in range(4)]
    C = Sketcher.Constraint
    for i in range(4):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 4], 1))
    edge, top_line, outer, bot_line = lines
    sk.addConstraint(C("Horizontal", top_line))
    sk.addConstraint(C("Vertical", outer))
    sk.addConstraint(C("Horizontal", bot_line))
    t = "p" if s > 0 else "n"
    sgn = "" if s > 0 else "-"
    _dim(sk, C("DistanceX", *ORIGIN, edge, 1, A.x), "trim_ax_" + t,
         sgn + "(Params.pegbox_half_bottom + Params.pegbox_slope)")
    _dim(sk, C("DistanceY", *ORIGIN, edge, 1, A.y), "trim_ay_" + t, "Params.pegbox_bottom_z - 1")
    _dim(sk, C("DistanceX", *ORIGIN, edge, 2, B.x), "trim_bx_" + t,
         sgn + "(Params.pegbox_half_top - Params.pegbox_slope)")
    _dim(sk, C("DistanceY", *ORIGIN, edge, 2, B.y), "trim_by_" + t, "Params.pegbox_top_z + 1")
    _dim(sk, C("DistanceX", *ORIGIN, top_line, 2, Cc.x), "trim_cx_" + t,
         sgn + "(Params.pegbox_half_bottom + 15)")


def _ramp(sk, i0, v):
    """First fin on a side (XZ sketch, u = X, v = Z): bottom plate swept up by a
    quarter arc.

    Profile (back, bottom) -> (front, bottom) -> (front, zr + R) -> (back + R, zr + R)
    -> quarter arc centred (back + R, zr) to (back, zr) -> start; R = ramp_radius,
    zr = hole i0's centre height minus ramp_drop.
    """
    R = v["ramp_radius"]
    zr = _side_z(i0, v) - v["ramp_drop"]
    back, front, zb = v["pegbox_back_x"], v["pegbox_front_x"], v["pegbox_bottom_z"]
    pts = [V(back, zb, 0), V(front, zb, 0), V(front, zr + R, 0), V(back + R, zr + R, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[i + 1])) for i in range(3)]
    circle = Part.Circle(V(back + R, zr, 0), V(0, 0, 1), R)
    arc = sk.addGeometry(Part.ArcOfCircle(circle, math.pi / 2, math.pi))
    lines.append(sk.addGeometry(Part.LineSegment(V(back, zr, 0), pts[0])))
    C = Sketcher.Constraint
    # End-to-end Tangent at the arc joins already implies coincidence there.
    sk.addConstraint(C("Coincident", lines[0], 2, lines[1], 1))
    sk.addConstraint(C("Coincident", lines[1], 2, lines[2], 1))
    sk.addConstraint(C("Coincident", lines[3], 2, lines[0], 1))
    sk.addConstraint(C("Horizontal", lines[0]))
    sk.addConstraint(C("Vertical", lines[1]))
    sk.addConstraint(C("Tangent", lines[2], 2, arc, 1))
    sk.addConstraint(C("Tangent", arc, 2, lines[3], 1))
    z_exp = _hole_z(i0)
    tag = "ramp%d" % i0
    _dim(sk, C("DistanceX", *ORIGIN, lines[0], 1, back), tag + "_ax", "Params.pegbox_back_x")
    _dim(sk, C("DistanceY", *ORIGIN, lines[0], 1, zb), tag + "_ay", "Params.pegbox_bottom_z")
    _dim(sk, C("DistanceX", *ORIGIN, lines[0], 2, front), tag + "_bx", "Params.pegbox_front_x")
    _dim(sk, C("DistanceY", *ORIGIN, lines[1], 2, zr + R), tag + "_cy",
         "(%s - Params.ramp_drop) + Params.ramp_radius" % z_exp)
    _dim(sk, C("DistanceX", *ORIGIN, arc, 3, back + R), tag + "_ox",
         "Params.pegbox_back_x + Params.ramp_radius")
    _dim(sk, C("DistanceY", *ORIGIN, arc, 3, zr), tag + "_oy", "%s - Params.ramp_drop" % z_exp)
    _dim(sk, C("Radius", arc, R), tag + "_r", "Params.ramp_radius")


def _top_piece(sk, big, v):
    """Top wall piece on one side (XZ sketch, u = X, v = Z).

    Profile (back, top) -> (back, zc) -> quarter arc centred (back + R, zc) to
    (back + R, zc - R) -> (front, zc - R) -> (front, top) -> start; zc = cap bottom
    minus drop. `big` picks top_big_* (side without the last hole) or top_small_*.
    """
    which = "big" if big else "small"
    R = v["top_%s_radius" % which]
    zc = v["pegbox_cap_bottom_z"] - v["top_%s_drop" % which]
    back, front, zt = v["pegbox_back_x"], v["pegbox_front_x"], v["pegbox_top_z"]
    lines = [sk.addGeometry(Part.LineSegment(V(back, zt, 0), V(back, zc, 0)))]
    circle = Part.Circle(V(back + R, zc, 0), V(0, 0, 1), R)
    arc = sk.addGeometry(Part.ArcOfCircle(circle, math.pi, 3 * math.pi / 2))
    lines.append(sk.addGeometry(Part.LineSegment(V(back + R, zc - R, 0), V(front, zc - R, 0))))
    lines.append(sk.addGeometry(Part.LineSegment(V(front, zc - R, 0), V(front, zt, 0))))
    lines.append(sk.addGeometry(Part.LineSegment(V(front, zt, 0), V(back, zt, 0))))
    C = Sketcher.Constraint
    # End-to-end Tangent at the arc joins already implies coincidence there.
    sk.addConstraint(C("Coincident", lines[1], 2, lines[2], 1))
    sk.addConstraint(C("Coincident", lines[2], 2, lines[3], 1))
    sk.addConstraint(C("Coincident", lines[3], 2, lines[0], 1))
    sk.addConstraint(C("Tangent", lines[0], 2, arc, 1))
    sk.addConstraint(C("Tangent", arc, 2, lines[1], 1))
    sk.addConstraint(C("Vertical", lines[2]))
    sk.addConstraint(C("Horizontal", lines[3]))
    tag = "top_" + which
    _dim(sk, C("DistanceX", *ORIGIN, lines[0], 1, back), tag + "_ax", "Params.pegbox_back_x")
    _dim(sk, C("DistanceY", *ORIGIN, lines[0], 1, zt), tag + "_ay", "Params.pegbox_top_z")
    _dim(sk, C("DistanceX", *ORIGIN, arc, 3, back + R), tag + "_ox",
         "Params.pegbox_back_x + Params.top_%s_radius" % which)
    _dim(sk, C("DistanceY", *ORIGIN, arc, 3, zc), tag + "_oy",
         "Params.pegbox_cap_bottom_z - Params.top_%s_drop" % which)
    _dim(sk, C("Radius", arc, R), tag + "_r", "Params.top_%s_radius" % which)
    _dim(sk, C("DistanceX", *ORIGIN, lines[1], 2, front), tag + "_dx", "Params.pegbox_front_x")
    _dim(sk, C("DistanceY", *ORIGIN, lines[1], 2, zc - R), tag + "_dy",
         "Params.pegbox_cap_bottom_z - Params.top_%s_drop - Params.top_%s_radius" % (which, which))


def _fins(sk, side, v, holes):
    """One side's fin profile (XZ sketch, u = X, v = Z): ramp, support discs, top
    piece.

    `side` -1 is the -Y side (even hole indices), +1 the +Y side (odd indices).
    """
    first = 0 if side < 0 else 1
    last = len(holes) - 1
    last_side = -1 if last % 2 == 0 else 1
    _ramp(sk, first, v)
    for i, (_, z) in enumerate(holes):
        if i % 2 == (0 if side < 0 else 1) and i != first:
            r = v["fin_radius"]
            cx = v["pegbox_back_x"] + v["fin_centre_dx"]
            cz = z - v["fin_drop"]
            c = sk.addGeometry(Part.Circle(V(cx, cz, 0), V(0, 0, 1), r))
            _dim(sk, Sketcher.Constraint("DistanceX", *ORIGIN, c, 3, cx), "disc%d_x" % i,
                 "Params.pegbox_back_x + Params.fin_centre_dx")
            _dim(sk, Sketcher.Constraint("DistanceY", *ORIGIN, c, 3, cz), "disc%d_z" % i,
                 "(%s) - Params.fin_drop" % _hole_z(i))
            _dim(sk, Sketcher.Constraint("Radius", c, r), "disc%d_r" % i, "Params.fin_radius")
    _top_piece(sk, big=last_side != side, v=v)


def _peg_holes(sk, v, holes):
    """One circle per peg hole (YZ sketch, u = Y, v = Z), centres as expressions."""
    C = Sketcher.Constraint
    for i, (y, z) in enumerate(holes):
        c = sk.addGeometry(Part.Circle(V(y, z, 0), V(0, 0, 1), v["peg_hole_radius"]))
        step = "(Params.peg_hole_bottom_offset + %d * Params.peg_hole_pitch)" % i
        if y >= 0:
            y_exp = "Params.pegbox_half_bottom - Params.pegbox_slope * %s" % step
            y_exp += " - Params.peg_hole_edge_offset"
        else:
            y_exp = "Params.pegbox_slope * %s" % step
            y_exp += " + Params.peg_hole_edge_offset - Params.pegbox_half_bottom"
        _dim(sk, C("DistanceX", *ORIGIN, c, 3, y), "hole%d_y" % i, y_exp)
        _dim(sk, C("DistanceY", *ORIGIN, c, 3, z), "hole%d_z" % i, _hole_z(i))
        _dim(sk, C("Radius", c, v["peg_hole_radius"]), "hole%d_r" % i, "Params.peg_hole_radius")


def build_pegbox(doc, v):
    """Add the Pegbox body to `doc`. `v` holds reference values (initial sketch guesses)."""
    body = doc.addObject("PartDesign::Body", "Pegbox")
    holes = peg_holes(v)
    back, plate = v["pegbox_back_x"], v["pegbox_plate_back_x"]

    s_env = _sketch(body, "EnvelopeShape", "YZ_Plane", "Params.pegbox_back_x")
    _trap(s_env, v["pegbox_bottom_z"], v["pegbox_top_z"],
          v["pegbox_half_bottom"], v["pegbox_half_top"],
          "Params.pegbox_bottom_z", "Params.pegbox_top_z",
          "Params.pegbox_half_bottom", "Params.pegbox_half_top")
    env = body.newObject("PartDesign::Pad", "Envelope")
    env.Profile = s_env
    env.setExpression("Length", "Params.pegbox_depth")

    s_cav = _sketch(body, "CavityShape", "YZ_Plane", "Params.pegbox_plate_back_x")
    wide = v["pegbox_half_bottom"] + 15
    _trap(s_cav, v["pegbox_block_top_z"], v["pegbox_cap_bottom_z"], wide, wide,
          "Params.pegbox_block_top_z", "Params.pegbox_cap_bottom_z",
          "(Params.pegbox_half_bottom + 15)", "(Params.pegbox_half_bottom + 15)")
    cav = body.newObject("PartDesign::Pocket", "Cavity")
    cav.Profile = s_cav
    cav.Type = "Length"
    cav.setExpression("Length", "Params.pegbox_plate_back_x - Params.pegbox_back_x")

    s_fn = _sketch(body, "FinsNegShape", "XZ_Plane")
    _fins(s_fn, -1, v, holes)
    fn = body.newObject("PartDesign::Pad", "FinsNeg")
    fn.Profile = s_fn
    fn.Length = 40

    s_fp = _sketch(body, "FinsPosShape", "XZ_Plane")
    _fins(s_fp, 1, v, holes)
    fp = body.newObject("PartDesign::Pad", "FinsPos")
    fp.Profile = s_fp
    fp.Length = 40
    fp.Reversed = True

    s_trim = _sketch(body, "TrimShape", "YZ_Plane", "Params.pegbox_back_x")
    _trim_quad(s_trim, -1, v)
    _trim_quad(s_trim, 1, v)
    trim = body.newObject("PartDesign::Pocket", "Trim")
    trim.Profile = s_trim
    trim.Type = "ThroughAll"
    trim.SideType = "Symmetric"

    s_hol = _sketch(body, "HollowShape", "YZ_Plane", "Params.pegbox_plate_back_x")
    hb = v["pegbox_half_bottom"] - v["pegbox_slope"] * v["pegbox_block_height"] - v["pegbox_wall"]
    ht = v["pegbox_half_top"] + v["pegbox_slope"] * v["pegbox_cap_height"] - v["pegbox_wall"]
    _trap(s_hol, v["pegbox_block_top_z"], v["pegbox_cap_bottom_z"], hb, ht,
          "Params.pegbox_block_top_z", "Params.pegbox_cap_bottom_z",
          "(Params.pegbox_half_bottom - Params.pegbox_slope * Params.pegbox_block_height"
          " - Params.pegbox_wall)",
          "(Params.pegbox_half_top + Params.pegbox_slope * Params.pegbox_cap_height"
          " - Params.pegbox_wall)")
    hol = body.newObject("PartDesign::Pocket", "Hollow")
    hol.Profile = s_hol
    hol.Type = "Length"
    hol.setExpression("Length", "Params.pegbox_plate_back_x - Params.pegbox_back_x")

    s_ph = _sketch(body, "PegHolesShape", "YZ_Plane", "Params.pegbox_front_x")
    _peg_holes(s_ph, v, holes)
    ph = body.newObject("PartDesign::Pocket", "PegHoles")
    ph.Profile = s_ph
    ph.Type = "ThroughAll"
    ph.SideType = "Symmetric"

    s_sh = _sketch(body, "ShaftShape", "XY_Plane", "Params.pegbox_bottom_z")
    sx = v["pegbox_back_x"] + v["shaft_dx"]
    circ = s_sh.addGeometry(Part.Circle(V(sx, 0, 0), V(0, 0, 1), v["shaft_radius"]))
    C = Sketcher.Constraint
    s_sh.addConstraint(C("PointOnObject", circ, 3, H_AXIS))
    _dim(s_sh, C("DistanceX", *ORIGIN, circ, 3, sx), "shaft_x",
         "Params.pegbox_back_x + Params.shaft_dx")
    _dim(s_sh, C("Radius", circ, v["shaft_radius"]), "shaft_r", "Params.shaft_radius")
    sh = body.newObject("PartDesign::Pocket", "Shaft")
    sh.Profile = s_sh
    sh.Type = "Length"
    sh.setExpression("Length", "Params.pegbox_length - Params.pegbox_cap_height")
    sh.Reversed = True

    s_dw = _sketch(body, "DowelHoles", "YZ_Plane", "Params.pegbox_back_x")
    r, dy, dz = v["dowel_radius"], v["dowel_y"], v["dowel_z"]
    c1 = s_dw.addGeometry(Part.Circle(V(dy, dz, 0), V(0, 0, 1), r))
    c2 = s_dw.addGeometry(Part.Circle(V(-dy, dz, 0), V(0, 0, 1), r))
    _dim(s_dw, C("DistanceX", *ORIGIN, c1, 3, dy), "dw_y", "Params.dowel_y")
    _dim(s_dw, C("DistanceY", *ORIGIN, c1, 3, dz), "dw_z", "Params.dowel_z")
    _dim(s_dw, C("Radius", c1, r), "dw_r", "Params.dowel_radius")
    s_dw.addConstraint(C("Symmetric", c1, 3, c2, 3, V_AXIS))
    s_dw.addConstraint(C("Equal", c1, c2))
    dw = body.newObject("PartDesign::Pocket", "Dowels")
    dw.Profile = s_dw
    dw.Type = "Length"
    dw.setExpression("Length", "Params.pegbox_dowel_depth")
    dw.Reversed = True

    for sk in (s_env, s_cav, s_fn, s_fp, s_trim, s_hol, s_ph, s_sh, s_dw):
        sk.Visibility = False
    return body
