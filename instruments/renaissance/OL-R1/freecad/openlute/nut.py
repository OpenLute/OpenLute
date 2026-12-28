"""Nut builder: a PartDesign body driven by the `Params` spreadsheet.

Geometry (tasks/fretboard-nut.md, "Nut"):
- Profile: closed XZ section, sketch centred at mid-X. Base line at nut_base_z from
  back to front, short verticals at each end, R nut_edge_radius tangent arcs to the
  top line at nut_top_z.
- Bar: symmetric pad of the profile, wider than the nut so Trim can taper it.
- Trim: through-all symmetric pocket of the region outside the side line through
  (back, ±half_back) and (front, ±half_front).
- SlotProfile / SlotsEven / PatternEven: one slot pocket at y = nut_treble_y,
  removing everything below the floor arc, copied along -Y every nut_course_pitch.
- SlotProfileOdd / SlotsOdd / PatternOdd: the same for the second string of each
  course at y = nut_treble_y - (nut_course_pitch - nut_pair_gap).

Every sketch dimension is an expression on `Params`, and every sketch is fully
constrained.
"""
import math

from . import fc  # noqa: F401  (puts FreeCAD on sys.path)
import Part
import Sketcher

from .params import nut_strings
from .sketch import ORIGIN, V, V_AXIS, dim as _dim, origin_feature, sketch as _sketch


def _profile(sk, v):
    """Nut section (XZ sketch, u = X, v = Z, origin at mid-X): base line z =
    nut_base_z from back to front, verticals at each end, quarter arcs R
    nut_edge_radius tangent to the top line z = nut_top_z."""
    half = (v["nut_front_x"] - v["nut_back_x"]) / 2
    base, top = v["nut_base_z"], v["nut_top_z"]
    r = v["nut_edge_radius"]
    C = Sketcher.Constraint
    base_l = sk.addGeometry(Part.LineSegment(V(-half, base, 0), V(half, base, 0)))
    side_p = sk.addGeometry(Part.LineSegment(V(half, base, 0), V(half, top + r, 0)))
    arc_p = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(V(half - r, top + r, 0), V(0, 0, 1), r),
        3 * math.pi / 2, 2 * math.pi))
    top_l = sk.addGeometry(Part.LineSegment(V(half - r, top, 0), V(r - half, top, 0)))
    arc_n = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(V(r - half, top + r, 0), V(0, 0, 1), r),
        math.pi, 3 * math.pi / 2))
    side_n = sk.addGeometry(Part.LineSegment(V(-half, top + r, 0), V(-half, base, 0)))
    sk.addConstraint(C("Coincident", base_l, 2, side_p, 1))
    sk.addConstraint(C("Coincident", side_n, 2, base_l, 1))
    # End-to-end Tangent at the arc joins already implies coincidence there.
    sk.addConstraint(C("Tangent", side_p, 2, arc_p, 2))
    sk.addConstraint(C("Tangent", arc_p, 1, top_l, 1))
    sk.addConstraint(C("Tangent", top_l, 2, arc_n, 2))
    sk.addConstraint(C("Tangent", arc_n, 1, side_n, 1))
    sk.addConstraint(C("Symmetric", base_l, 1, base_l, 2, V_AXIS))
    sk.addConstraint(C("Symmetric", arc_p, 3, arc_n, 3, V_AXIS))
    _dim(sk, C("DistanceY", *ORIGIN, base_l, 1, base), sk.Name + "_base",
         "Params.nut_base_z")
    _dim(sk, C("Distance", base_l, 2 * half), sk.Name + "_length",
         "Params.nut_front_x - Params.nut_back_x")
    _dim(sk, C("DistanceX", *ORIGIN, arc_p, 3, half - r), sk.Name + "_arcx",
         "(Params.nut_front_x - Params.nut_back_x) / 2 - Params.nut_edge_radius")
    _dim(sk, C("DistanceY", *ORIGIN, arc_p, 3, top + r), sk.Name + "_arcz",
         "Params.nut_top_z + Params.nut_edge_radius")
    _dim(sk, C("Radius", arc_p, r), sk.Name + "_r", "Params.nut_edge_radius")
    _dim(sk, C("Radius", arc_n, r), sk.Name + "_r2", "Params.nut_edge_radius")


def _trim_quad(sk, s, v):
    """One Trim quad (XY sketch, u = X, v = Y), side `s` (+1 or -1): from the side
    line through (back, s half_back) and (front, s half_front), extended 1 mm beyond
    back and front, out to |y| = half_back + 10."""
    back, front = v["nut_back_x"], v["nut_front_x"]
    hb, hf = v["nut_half_back"], v["nut_half_front"]
    L = v["nut_length"]
    yA = s * (hb + (hf - hb) * (-1) / L)
    yB = s * (hb + (hf - hb) / L)
    yC = s * (hb + 10)
    pts = [V(back - 1, yA, 0), V(front + 1, yB, 0), V(front + 1, yC, 0), V(back - 1, yC, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 4])) for i in range(4)]
    C = Sketcher.Constraint
    for i in range(4):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 4], 1))
    edge, top_line, outer, bot_line = lines
    sk.addConstraint(C("Vertical", top_line))
    sk.addConstraint(C("Horizontal", outer))
    sk.addConstraint(C("Vertical", bot_line))
    t = "p" if s > 0 else "n"
    sgn = "" if s > 0 else "-"
    lin = ("Params.nut_half_back + (Params.nut_half_front - Params.nut_half_back)"
           " * (%s - Params.nut_back_x) / Params.nut_length")
    _dim(sk, C("DistanceX", *ORIGIN, edge, 1, pts[0].x), "nut_trim_ax_" + t,
         "Params.nut_back_x - 1")
    _dim(sk, C("DistanceY", *ORIGIN, edge, 1, pts[0].y), "nut_trim_ay_" + t,
         sgn + "(" + (lin % "(Params.nut_back_x - 1)") + ")")
    _dim(sk, C("DistanceX", *ORIGIN, edge, 2, pts[1].x), "nut_trim_bx_" + t,
         "Params.nut_front_x + 1")
    _dim(sk, C("DistanceY", *ORIGIN, edge, 2, pts[1].y), "nut_trim_by_" + t,
         sgn + "(" + (lin % "(Params.nut_front_x + 1)") + ")")
    _dim(sk, C("DistanceY", *ORIGIN, top_line, 2, pts[2].y), "nut_trim_cy_" + t,
         sgn + "(Params.nut_half_back + 10)")


def _slot_profile(sk, v):
    """One slot (XZ sketch, u = X, v = Z, origin at the floor-arc centre x): from
    (-R, cz) down to (-R, top - 1), across to (R, top - 1), up to (R, cz), then the
    lower half of the floor circle back; cz = nut_base_z + nut_slot_dz,
    R = nut_slot_radius."""
    cz = v["nut_base_z"] + v["nut_slot_dz"]
    r = v["nut_slot_radius"]
    top = v["nut_top_z"]
    C = Sketcher.Constraint
    side_p = sk.addGeometry(Part.LineSegment(V(-r, cz, 0), V(-r, top - 1, 0)))
    floor_l = sk.addGeometry(Part.LineSegment(V(-r, top - 1, 0), V(r, top - 1, 0)))
    side_n = sk.addGeometry(Part.LineSegment(V(r, top - 1, 0), V(r, cz, 0)))
    arc = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(V(0, cz, 0), V(0, 0, 1), r), math.pi, 2 * math.pi))
    sk.addConstraint(C("Coincident", side_p, 2, floor_l, 1))
    sk.addConstraint(C("Coincident", floor_l, 2, side_n, 1))
    # End-to-end Tangent at the arc joins already implies coincidence there.
    sk.addConstraint(C("Tangent", side_p, 1, arc, 1))
    sk.addConstraint(C("Tangent", arc, 2, side_n, 2))
    sk.addConstraint(C("Symmetric", side_p, 1, side_n, 2, V_AXIS))
    sk.addConstraint(C("Symmetric", floor_l, 1, floor_l, 2, V_AXIS))
    _dim(sk, C("DistanceY", *ORIGIN, floor_l, 1, top - 1), sk.Name + "_floor",
         "Params.nut_top_z - 1")
    _dim(sk, C("Distance", floor_l, 2 * r), sk.Name + "_width",
         "2 * Params.nut_slot_radius")
    _dim(sk, C("DistanceY", *ORIGIN, arc, 3, cz), sk.Name + "_cz",
         "Params.nut_base_z + Params.nut_slot_dz")
    _dim(sk, C("Radius", arc, r), sk.Name + "_r", "Params.nut_slot_radius")


def _slots(body, sk, tag, occ_expr):
    """Slots<tag>: symmetric pocket nut_slot_width wide, then Pattern<tag>: copy it
    along -Y, occ_expr copies nut_course_pitch apart."""
    pk = body.newObject("PartDesign::Pocket", "Slots" + tag)
    pk.Profile = sk
    pk.Type = "Length"
    pk.setExpression("Length", "Params.nut_slot_width")
    pk.SideType = "Symmetric"
    pat = body.newObject("PartDesign::LinearPattern", "Pattern" + tag)
    pat.Originals = [pk]
    pat.Direction = (origin_feature(body, "Y_Axis"), ("",))
    pat.Reversed = True  # Y axis points +Y; slots step toward -Y
    pat.Mode = "Spacing"
    pat.setExpression("Offset", "Params.nut_course_pitch")
    pat.setExpression("Occurrences", occ_expr)
    return pk, pat


def build_nut(doc, v):
    """Add the Nut body to `doc`. `v` holds reference values (initial sketch guesses)."""
    nut_strings(v)  # raise before making any geometry if the layout does not fit
    body = doc.addObject("PartDesign::Body", "Nut")

    s_prof = _sketch(body, "Profile", "XZ_Plane")
    s_prof.setExpression(".AttachmentOffset.Base.x",
                         "(Params.nut_back_x + Params.nut_front_x) / 2")
    _profile(s_prof, v)
    bar = body.newObject("PartDesign::Pad", "Bar")
    bar.Profile = s_prof
    bar.SideType = "Symmetric"
    bar.setExpression("Length", "2 * (Params.nut_half_back + 2)")

    s_trim = _sketch(body, "TrimShape", "XY_Plane", "Params.nut_base_z")
    _trim_quad(s_trim, -1, v)
    _trim_quad(s_trim, 1, v)
    trim = body.newObject("PartDesign::Pocket", "Trim")
    trim.Profile = s_trim
    trim.Type = "ThroughAll"
    trim.SideType = "Symmetric"

    s_even = _sketch(body, "SlotProfile", "XZ_Plane", "-Params.nut_treble_y")
    s_even.setExpression(".AttachmentOffset.Base.x", "Params.nut_back_x + Params.nut_slot_dx")
    _slot_profile(s_even, v)
    _, pat_even = _slots(body, s_even, "Even", "Params.courses")

    s_odd = _sketch(body, "SlotProfileOdd", "XZ_Plane",
                    "-(Params.nut_treble_y - (Params.nut_course_pitch"
                    " - Params.nut_pair_gap))")
    s_odd.setExpression(".AttachmentOffset.Base.x", "Params.nut_back_x + Params.nut_slot_dx")
    _slot_profile(s_odd, v)
    _slots(body, s_odd, "Odd", "Params.courses - 1")
    body.Tip = pat_even  # the second pattern is inserted before this one in the chain

    for sk in (s_prof, s_trim, s_even, s_odd):
        sk.Visibility = False
    return body
