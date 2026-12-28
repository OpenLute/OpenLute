"""Fingerboard builder: PartDesign body driven by the `Params` spreadsheet.

Geometry (docs/fretboard-nut-spec.md, "Fingerboard"):
- StartProfile / EndProfile: closed YZ sections at the two ends. Flat glued top
  at neck_base_z, vertical sides, quarter arcs R fretboard_edge_radius on the two
  long playing-side edges, flat playing face at the bottom.
- Plate: ruled loft from StartProfile to EndProfile.

Every sketch dimension is an expression on `Params`, and every sketch is fully
constrained.
"""
import math

from . import fc  # noqa: F401  (puts FreeCAD on sys.path)
import Part
import Sketcher

from .sketch import ORIGIN, V, V_AXIS, dim as _dim, sketch as _sketch


def _profile(sk, half, top_z, bottom_z, r, half_e, top_e, bottom_e):
    """Closed fingerboard section (YZ sketch, u = Y, v = Z): top line at `top_z`
    from -half to +half, vertical sides down to `bottom_z + r`, quarter arcs of
    radius `r` tangent at both ends, bottom line at `bottom_z`."""
    C = Sketcher.Constraint
    top = sk.addGeometry(Part.LineSegment(V(-half, top_z, 0), V(half, top_z, 0)))
    side_p = sk.addGeometry(Part.LineSegment(V(half, top_z, 0),
                                             V(half, bottom_z + r, 0)))
    arc_p = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(V(half - r, bottom_z + r, 0), V(0, 0, 1), r),
        3 * math.pi / 2, 2 * math.pi))
    bottom = sk.addGeometry(Part.LineSegment(V(half - r, bottom_z, 0),
                                             V(r - half, bottom_z, 0)))
    arc_n = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(V(r - half, bottom_z + r, 0), V(0, 0, 1), r),
        math.pi, 3 * math.pi / 2))
    side_n = sk.addGeometry(Part.LineSegment(V(-half, bottom_z + r, 0),
                                             V(-half, top_z, 0)))
    sk.addConstraint(C("Coincident", top, 2, side_p, 1))
    sk.addConstraint(C("Coincident", side_n, 2, top, 1))
    # End-to-end Tangent at the arc joins already implies coincidence there.
    sk.addConstraint(C("Tangent", side_p, 2, arc_p, 2))
    sk.addConstraint(C("Tangent", arc_p, 1, bottom, 1))
    sk.addConstraint(C("Tangent", bottom, 2, arc_n, 2))
    sk.addConstraint(C("Tangent", arc_n, 1, side_n, 1))
    sk.addConstraint(C("Symmetric", top, 1, top, 2, V_AXIS))
    sk.addConstraint(C("Symmetric", arc_p, 3, arc_n, 3, V_AXIS))
    _dim(sk, C("DistanceY", *ORIGIN, top, 1, top_z), sk.Name + "_top", top_e)
    _dim(sk, C("Distance", top, 2 * half), sk.Name + "_width", "2 * " + half_e)
    _dim(sk, C("DistanceX", *ORIGIN, arc_p, 3, half - r), sk.Name + "_arcx",
         "%s - Params.fretboard_edge_radius" % half_e)
    _dim(sk, C("DistanceY", *ORIGIN, arc_p, 3, bottom_z + r), sk.Name + "_arcy",
         "%s + Params.fretboard_edge_radius" % bottom_e)
    _dim(sk, C("Radius", arc_p, r), sk.Name + "_r", "Params.fretboard_edge_radius")
    _dim(sk, C("Radius", arc_n, r), sk.Name + "_r2", "Params.fretboard_edge_radius")


def build_fretboard(doc, v):
    """Add the Fretboard body to `doc`. `v` holds reference values (initial sketch guesses)."""
    body = doc.addObject("PartDesign::Body", "Fretboard")
    t, b = v["fretboard_top_z"], v["fretboard_bottom_z"]
    r = v["fretboard_edge_radius"]

    s0 = _sketch(body, "StartProfile", "YZ_Plane", "Params.fretboard_start_x")
    _profile(s0, v["fretboard_half_start"], t, b, r,
             "Params.fretboard_half_start", "Params.fretboard_top_z",
             "Params.fretboard_bottom_z")
    s1 = _sketch(body, "EndProfile", "YZ_Plane", "Params.fretboard_end_x")
    _profile(s1, v["fretboard_half_end"], t, b, r,
             "Params.fretboard_half_end", "Params.fretboard_top_z",
             "Params.fretboard_bottom_z")

    plate = body.newObject("PartDesign::AdditiveLoft", "Plate")
    plate.Profile = s0
    plate.Sections = [s1]
    plate.Ruled = True

    for sk in (s0, s1):
        sk.Visibility = False
    return body
