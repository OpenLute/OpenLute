"""Soundboard half builders: PartDesign bodies driven by the `Params` spreadsheet.

Geometry (docs/soundboard-spec.md, "Plate"):
- Outline: closed XY sketch (u = X, v = Y): two clamped cubic B-splines, +Y and −Y,
  with exposed poles bound to expressions, closed by a line at x = soundboard_end_x.
- Plate: pad of the outline from z 0 down to z −soundboard_thickness.
- Trim: through-all symmetric pocket of the other half's x range.

Bridge (bottom body only, after Trim):
- BridgeBass / BridgeTreble: the bridge profile at the bass / treble end height
  (XZ sketches at y = bridge_bass_y / bridge_treble_end_y).
- Bridge: ruled AdditiveLoft between them (a shear, so ruled is exact).
- Channel: symmetric pocket, a square tunnel along Y inside the block.
- StringHoles: through-all symmetric pocket, one circle per `bridge_holes` entry.
- BassEndRound: through-all symmetric pocket rounding the bass end's top edge (the
  reference's treble end is square).

Rose (top body only, after Trim):
- RoseShape: the 52 traced hole outlines from `rose.json`, Block-constrained, placed
  at x = rose_x and scaled to rose_diameter.
- Rose: symmetric pocket through the plate.

Split layout seam (tasks/print-2-split.md, `split_layout` 1): each half becomes
Main (the half's builder, then Seam) and Strip (plate only, then Seam):
- Main's Seam pocket removes y > seam + lap_width, and the playing layer
  (z lap_z → −thickness) from the seam to there, leaving the tongue.
- Strip's Seam pocket keeps y ≥ seam + lap_width + clearance at full thickness and
  the playing layer from seam + clearance, below lap_z − clearance.

Every sketch dimension is an expression on `Params`, and every sketch is fully
constrained.
"""
import json
import math
import os

from . import fc  # noqa: F401  (puts FreeCAD on sys.path)
import Part
import Sketcher

from .params import bridge_holes, rose_span

ROSE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rose.json")
from .sketch import ORIGIN, V, dim as _dim, sketch as _sketch

from .outline import (OUTLINE_END_POLES, OUTLINE_KNOTS, OUTLINE_MULTS,
                      OUTLINE_POLES)


def _outline_side(sk, y_sign, tag, v):
    """One outline side: clamped cubic B-spline with its pole centres exposed and
    bound to `Params` (like the neck's back profile). Returns the spline's index."""
    end_x, half = v["soundboard_end_x"], v["soundboard_half"]
    ys = [y * half + (v["body_end_widen"] if i in OUTLINE_END_POLES else 0.0)
          for i, (_, y) in enumerate(OUTLINE_POLES)]
    curve = Part.BSplineCurve()
    curve.buildFromPolesMultsKnots([V(x * end_x, y_sign * y, 0)
                                    for (x, _), y in zip(OUTLINE_POLES, ys)],
                                   OUTLINE_MULTS, OUTLINE_KNOTS, False, 3)
    spline = sk.addGeometry(curve)
    sk.exposeInternalGeometry(spline)
    # exposeInternalGeometry already fixes the pole weights.
    circles = [i for i in range(spline + 1, len(sk.Geometry))
               if sk.Geometry[i].TypeId == "Part::GeomCircle"]
    C = Sketcher.Constraint
    for i, (c, (x, y)) in enumerate(zip(circles, OUTLINE_POLES)):
        _dim(sk, C("DistanceX", *ORIGIN, c, 3, x * end_x),
             "%s_%sp%dx" % (sk.Name, tag, i), "Params.soundboard_end_x * %r" % x)
        _dim(sk, C("DistanceY", *ORIGIN, c, 3, y_sign * ys[i]),
             "%s_%sp%dy" % (sk.Name, tag, i), "Params.soundboard_half * %r%s"
             % (y_sign * y, (" + " if y_sign > 0 else " - ") + "Params.body_end_widen"
                if i in OUTLINE_END_POLES else ""))
    return spline


def _outline(sk, v):
    """Closed soundboard outline (XY sketch): both spline sides start at the tip
    (0, 0); a line joins their far ends at x = soundboard_end_x."""
    end_x = v["soundboard_end_x"]
    s_p = _outline_side(sk, 1, "p", v)
    s_n = _outline_side(sk, -1, "n", v)
    y_end = OUTLINE_POLES[-1][1] * v["soundboard_half"] + v["body_end_widen"]
    line = sk.addGeometry(Part.LineSegment(V(end_x, y_end, 0), V(end_x, -y_end, 0)))
    C = Sketcher.Constraint
    sk.addConstraint(C("Coincident", line, 1, s_p, 2))
    sk.addConstraint(C("Coincident", line, 2, s_n, 2))


def _trim_rect(sk, x_lo, x_hi, half, x_lo_expr, x_hi_expr):
    """Trimming rectangle (XY sketch): x_lo → x_hi, |y| ≤ half."""
    pts = [V(x_lo, -half, 0), V(x_hi, -half, 0), V(x_hi, half, 0), V(x_lo, half, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 4])) for i in range(4)]
    C = Sketcher.Constraint
    for i in range(4):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 4], 1))
    bottom, right, top, left = lines
    sk.addConstraint(C("Horizontal", bottom))
    sk.addConstraint(C("Horizontal", top))
    sk.addConstraint(C("Vertical", left))
    sk.addConstraint(C("Vertical", right))
    _dim(sk, C("DistanceX", *ORIGIN, left, 1, x_lo), sk.Name + "_xlo", x_lo_expr)
    _dim(sk, C("DistanceX", *ORIGIN, right, 1, x_hi), sk.Name + "_xhi", x_hi_expr)
    _dim(sk, C("DistanceY", *ORIGIN, bottom, 1, -half), sk.Name + "_ylo",
         "-(Params.soundboard_half + 10)")
    _dim(sk, C("DistanceY", *ORIGIN, top, 1, half), sk.Name + "_yhi",
         "Params.soundboard_half + 10")


def _plate_body(doc, v, name, x_lo, x_hi, x_lo_expr, x_hi_expr):
    """One soundboard half: outline, pad to −soundboard_thickness, then a pocket
    leaving only x_lo → x_hi."""
    body = doc.addObject("PartDesign::Body", name)
    s_out = _sketch(body, "Outline", "XY_Plane")
    _outline(s_out, v)
    plate = body.newObject("PartDesign::Pad", "Plate")
    plate.Profile = s_out
    plate.Reversed = True
    plate.setExpression("Length", "Params.soundboard_thickness")
    s_trim = _sketch(body, "Trim", "XY_Plane")
    _trim_rect(s_trim, x_lo, x_hi, v["soundboard_half"] + 10, x_lo_expr, x_hi_expr)
    trim = body.newObject("PartDesign::Pocket", "Trim")
    trim.Profile = s_trim
    trim.Type = "ThroughAll"
    trim.SideType = "Symmetric"
    for sk in (s_out, s_trim):
        sk.Visibility = False
    return body


def _bridge_profile(sk, h_ref, h_expr, v):
    """Bridge profile at one end (XZ sketch, u = X, v = Z), height `h_ref` above
    the face (expression `h_expr`); the bridge stands on the face toward −Z.

    Tail wing arc (tangent horizontal at the block) → block face → top rounds →
    flat top → block face → straight neck ramp → base line on the face.
    """
    face = v["soundboard_face_z"]
    # The sketch sits at X = bridge_x (see _bridge_sketch), so a body or string
    # change moves its placement, not its geometry: a large jump in sketch
    # coordinates let the solver settle the tail arc's end on the circle's far
    # crossing with x = bridge_tail_x, and it stayed there on the way back.
    tx, nx = v["bridge_tail_x"] - v["bridge_x"], v["bridge_neck_x"] - v["bridge_x"]
    R, tr = v["bridge_tail_radius"], v["bridge_top_radius"]
    run, rise = v["bridge_tail_run"], v["bridge_tail_rise"]
    nrun, nrise = v["bridge_neck_run"], v["bridge_neck_rise"]
    h = h_ref
    A = V(tx - run, face, 0)
    B = V(tx, face - rise, 0)
    C = V(tx, face - h + tr, 0)
    D = V(tx + tr, face - h, 0)
    E = V(nx - tr, face - h, 0)
    F = V(nx, face - h + tr, 0)
    G = V(nx, face - nrise, 0)
    H = V(nx + nrun, face, 0)
    tc = V(tx, face + R - rise, 0)  # tail arc centre: on x = tail_x, radius R
    arcT = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(tc, V(0, 0, 1), R),
        math.atan2(A.y - tc.y, A.x - tc.x), -math.pi / 2))
    l1 = sk.addGeometry(Part.LineSegment(B, C))
    arc1 = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(V(tx + tr, face - h + tr, 0), V(0, 0, 1), tr),
        math.pi, 3 * math.pi / 2))
    l2 = sk.addGeometry(Part.LineSegment(D, E))
    arc2 = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(V(nx - tr, face - h + tr, 0), V(0, 0, 1), tr),
        3 * math.pi / 2, 2 * math.pi))
    l3 = sk.addGeometry(Part.LineSegment(F, G))
    l4 = sk.addGeometry(Part.LineSegment(G, H))
    l5 = sk.addGeometry(Part.LineSegment(H, A))
    Cst = Sketcher.Constraint
    # End-to-end Tangent at the arc joins already implies coincidence there.
    sk.addConstraint(Cst("Coincident", arcT, 2, l1, 1))
    sk.addConstraint(Cst("Coincident", l3, 2, l4, 1))
    sk.addConstraint(Cst("Coincident", l4, 2, l5, 1))
    sk.addConstraint(Cst("Coincident", l5, 2, arcT, 1))
    sk.addConstraint(Cst("Tangent", l1, 2, arc1, 1))
    sk.addConstraint(Cst("Tangent", arc1, 2, l2, 1))
    sk.addConstraint(Cst("Tangent", l2, 2, arc2, 1))
    sk.addConstraint(Cst("Tangent", arc2, 2, l3, 1))
    sk.addConstraint(Cst("Vertical", l1))
    sk.addConstraint(Cst("Vertical", l3))
    he = "(%s)" % h_expr
    hz = "Params.soundboard_face_z - " + he + " + Params.bridge_top_radius"
    _dim(sk, Cst("DistanceX", *ORIGIN, arcT, 1, A.x), "tail_ax",
         "Params.bridge_tail_x - Params.bridge_tail_run - Params.bridge_x")
    _dim(sk, Cst("DistanceY", *ORIGIN, arcT, 1, A.y), "tail_ay",
         "Params.soundboard_face_z")
    _dim(sk, Cst("DistanceX", *ORIGIN, arcT, 3, tx), "tail_ox",
         "Params.bridge_tail_x - Params.bridge_x")
    _dim(sk, Cst("Radius", arcT, R), "tail_r", "Params.bridge_tail_radius")
    _dim(sk, Cst("DistanceX", *ORIGIN, arc1, 3, tx + tr), "round1_ox",
         "Params.bridge_tail_x + Params.bridge_top_radius - Params.bridge_x")
    _dim(sk, Cst("DistanceY", *ORIGIN, arc1, 3, face - h + tr), "round1_oz", hz)
    _dim(sk, Cst("Radius", arc1, tr), "round1_r", "Params.bridge_top_radius")
    _dim(sk, Cst("DistanceX", *ORIGIN, l2, 2, E.x), "top_ex",
         "Params.bridge_neck_x - Params.bridge_top_radius - Params.bridge_x")
    _dim(sk, Cst("DistanceX", *ORIGIN, arc2, 3, nx - tr), "round2_ox",
         "Params.bridge_neck_x - Params.bridge_top_radius - Params.bridge_x")
    _dim(sk, Cst("DistanceY", *ORIGIN, arc2, 3, face - h + tr), "round2_oz", hz)
    _dim(sk, Cst("DistanceY", *ORIGIN, l3, 2, G.y), "face_gy",
         "Params.soundboard_face_z - Params.bridge_neck_rise")
    # the ramp's end on the face pins the two free ends of the ramp/base lines
    _dim(sk, Cst("DistanceX", *ORIGIN, l4, 2, H.x), "ramp_hx",
         "Params.bridge_neck_x + Params.bridge_neck_run - Params.bridge_x")
    _dim(sk, Cst("DistanceY", *ORIGIN, l5, 1, H.y), "base_hy",
         "Params.soundboard_face_z")


def _bridge_sketch(body, name, offset_expr):
    """XZ sketch at Y offset `offset_expr` with its origin moved to X = bridge_x, so
    the bridge geometry stays put in sketch coordinates when the bridge moves."""
    sk = _sketch(body, name, "XZ_Plane", offset_expr)
    sk.setExpression(".AttachmentOffset.Base.x", "Params.bridge_x")
    return sk


def _channel_rect(sk, v):
    """Channel section (XZ sketch, u = X, v = Z): square of side bridge_channel,
    centred on the sketch origin (X = bridge_x, see _bridge_sketch), hanging from
    the face."""
    bx, c = 0.0, v["bridge_channel"]
    x_lo, x_hi = bx - c / 2, bx + c / 2
    z_lo, z_hi = v["soundboard_face_z"] - c, v["soundboard_face_z"]
    pts = [V(x_lo, z_lo, 0), V(x_hi, z_lo, 0), V(x_hi, z_hi, 0), V(x_lo, z_hi, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 4])) for i in range(4)]
    C = Sketcher.Constraint
    for i in range(4):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 4], 1))
    bottom, right, top, left = lines
    sk.addConstraint(C("Horizontal", bottom))
    sk.addConstraint(C("Horizontal", top))
    sk.addConstraint(C("Vertical", left))
    sk.addConstraint(C("Vertical", right))
    _dim(sk, C("DistanceX", *ORIGIN, left, 1, x_lo), "chan_xlo",
         "-Params.bridge_channel / 2")
    _dim(sk, C("DistanceX", *ORIGIN, right, 1, x_hi), "chan_xhi",
         "Params.bridge_channel / 2")
    _dim(sk, C("DistanceY", *ORIGIN, bottom, 1, z_lo), "chan_zlo",
         "Params.soundboard_face_z - Params.bridge_channel")
    _dim(sk, C("DistanceY", *ORIGIN, top, 1, z_hi), "chan_zhi",
         "Params.soundboard_face_z")


def _string_holes(sk, v, holes):
    """One circle per bridge hole (YZ sketch, u = Y, v = Z), centres as expressions
    reproducing `bridge_holes` from the sheet."""
    C = Sketcher.Constraint
    for j, (y, z) in enumerate(holes):
        c = sk.addGeometry(Part.Circle(V(y, z, 0), V(0, 0, 1), v["bridge_hole_radius"]))
        if j == 0:
            y_e = "Params.bridge_treble_y"
        else:
            y_e = "Params.bridge_treble_y - %d * Params.bridge_course_pitch" % (j // 2)
            if j % 2:
                y_e += " - (Params.bridge_course_pitch - Params.bridge_pair_gap)"
        _dim(sk, C("DistanceX", *ORIGIN, c, 3, y), "hole%d_y" % j, y_e)
        _dim(sk, C("DistanceY", *ORIGIN, c, 3, z), "hole%d_z" % j,
             "Params.soundboard_face_z - Params.bridge_height"
             " - Params.bridge_height_slope * (Params.bridge_y - (%s))"
             " + Params.bridge_hole_drop" % y_e)
        _dim(sk, C("Radius", c, v["bridge_hole_radius"]), "hole%d_r" % j,
             "Params.bridge_hole_radius")


def _bass_end_round(sk, v):
    """Waste beyond the R bridge_end_radius round on the bass end's top edge (YZ
    sketch, u = Y, v = Z): the quarter arc plus a box reaching 1 mm past the corner."""
    yb = v["bridge_bass_y"]
    zt = v["soundboard_face_z"] - v["bridge_height_bass"]
    r = v["bridge_end_radius"]
    a = sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(V(yb + r, zt + r, 0), V(0, 0, 1), r), math.pi, 3 * math.pi / 2))
    pts = [V(yb + r, zt, 0), V(yb + r, zt - 1, 0), V(yb - 1, zt - 1, 0),
           V(yb - 1, zt + r, 0), V(yb, zt + r, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[i + 1])) for i in range(4)]
    C = Sketcher.Constraint
    sk.addConstraint(C("Coincident", a, 2, lines[0], 1))
    for i in range(3):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[i + 1], 1))
    sk.addConstraint(C("Coincident", lines[3], 2, a, 1))
    sk.addConstraint(C("Vertical", lines[0]))
    sk.addConstraint(C("Horizontal", lines[1]))
    sk.addConstraint(C("Vertical", lines[2]))
    sk.addConstraint(C("Horizontal", lines[3]))
    zt_e = "Params.soundboard_face_z - Params.bridge_height_bass"
    _dim(sk, C("DistanceX", *ORIGIN, a, 3, yb + r), "end_oy",
         "Params.bridge_bass_y + Params.bridge_end_radius")
    _dim(sk, C("DistanceY", *ORIGIN, a, 3, zt + r), "end_oz",
         zt_e + " + Params.bridge_end_radius")
    _dim(sk, C("Radius", a, r), "end_r", "Params.bridge_end_radius")
    # pin the arc ends along their tangents (pinning y at the start or z at the end
    # is singular there and the solver reports it redundant)
    _dim(sk, C("DistanceY", *ORIGIN, a, 1, zt + r), "end_az",
         zt_e + " + Params.bridge_end_radius")
    _dim(sk, C("DistanceX", *ORIGIN, a, 2, yb + r), "end_by",
         "Params.bridge_bass_y + Params.bridge_end_radius")
    _dim(sk, C("DistanceY", *ORIGIN, lines[1], 1, zt - 1), "end_boxz", zt_e + " - 1")
    _dim(sk, C("DistanceX", *ORIGIN, lines[2], 1, yb - 1), "end_boxy",
         "Params.bridge_bass_y - 1")


def _polygon(sk, pts):
    """Closed polygon (sketch u, v) from [((u, v), (u_expr, v_expr))]: each vertex
    placed by a signed DistanceX and DistanceY from the origin, so fully constrained."""
    C = Sketcher.Constraint
    n = len(pts)
    lines = [sk.addGeometry(Part.LineSegment(V(*pts[i][0], 0), V(*pts[(i + 1) % n][0], 0)))
             for i in range(n)]
    for i in range(n):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % n], 1))
    for i, ((u, w), (u_expr, w_expr)) in enumerate(pts):
        _dim(sk, C("DistanceX", *ORIGIN, lines[i], 1, u), "%s_u%d" % (sk.Name, i), u_expr)
        _dim(sk, C("DistanceY", *ORIGIN, lines[i], 1, w), "%s_v%d" % (sk.Name, i), w_expr)


def _seam_points(v, strip):
    """The Seam pocket's waste (YZ sketch, u = Y, v = Z) for Main or Strip, 1 beyond
    both faces and 10 beyond the outline."""
    seam, lap, z, c = (v["soundboard_seam_y"], v["soundboard_lap_width"],
                       v["soundboard_lap_z"], v["soundboard_lap_clearance"])
    half, t = v["soundboard_half"] + 10, v["soundboard_thickness"]
    P = "Params."
    top, top_e = 1.0, "1"
    bot, bot_e = -t - 1, "-%ssoundboard_thickness - 1" % P
    edge_e = "%ssoundboard_half + 10" % P
    seam_e, lap_e = P + "soundboard_seam_y", "%ssoundboard_seam_y + %ssoundboard_lap_width" % (P, P)
    if not strip:
        z_e = P + "soundboard_lap_z"
        return [((seam, z), (seam_e, z_e)), ((seam + lap, z), (lap_e, z_e)),
                ((seam + lap, top), (lap_e, top_e)), ((half, top), (edge_e, top_e)),
                ((half, bot), (edge_e, bot_e)), ((seam, bot), (seam_e, bot_e))]
    c_e = P + "soundboard_lap_clearance"
    z_e = "%ssoundboard_lap_z - %s" % (P, c_e)
    seam_c, lap_c = seam_e + " + " + c_e, lap_e + " + " + c_e
    return [((-half, bot), ("-(%s)" % edge_e, bot_e)), ((seam + c, bot), (seam_c, bot_e)),
            ((seam + c, z - c), (seam_c, z_e)), ((seam + lap + c, z - c), (lap_c, z_e)),
            ((seam + lap + c, top), (lap_c, top_e)), ((-half, top), ("-(%s)" % edge_e, top_e))]


def _seam(body, v, strip):
    """Add the Seam pocket (through all along X) to a split layout piece."""
    sk = _sketch(body, "SeamShape", "YZ_Plane")
    _polygon(sk, _seam_points(v, strip))
    pocket = body.newObject("PartDesign::Pocket", "Seam")
    pocket.Profile = sk
    pocket.Type = "ThroughAll"
    pocket.SideType = "Symmetric"
    sk.Visibility = False
    return body


def build_soundboard_bottom_main(doc, v):
    """Split layout: the tail half's Main piece, with the bridge and the tongue."""
    return _seam(build_soundboard_bottom(doc, v, "SoundboardBottomMain"), v, False)


def build_soundboard_bottom_strip(doc, v):
    """Split layout: the tail half's treble Strip."""
    body = _plate_body(doc, v, "SoundboardBottomStrip", v["soundboard_split_x"],
                       v["soundboard_end_x"] + 10,
                       "Params.soundboard_split_x", "Params.soundboard_end_x + 10")
    return _seam(body, v, True)


def build_soundboard_top_main(doc, v):
    """Split layout: the neck half's Main piece, with the rose and the tongue."""
    return _seam(build_soundboard_top(doc, v, "SoundboardTopMain"), v, False)


def build_soundboard_top_strip(doc, v):
    """Split layout: the neck half's treble Strip."""
    body = _plate_body(doc, v, "SoundboardTopStrip", -10.0, v["soundboard_split_x"],
                       "-10", "Params.soundboard_split_x")
    return _seam(body, v, True)


def build_soundboard_bottom(doc, v, name="SoundboardBottom"):
    """Add the tail half (x 0 → soundboard_split_x) with the bridge, as body
    `name` (default "SoundboardBottom")."""
    holes = bridge_holes(v)  # raises before any geometry if the layout doesn't fit
    body = _plate_body(doc, v, name, v["soundboard_split_x"],
                       v["soundboard_end_x"] + 10,
                       "Params.soundboard_split_x", "Params.soundboard_end_x + 10")

    s_bb = _bridge_sketch(body, "BridgeBassShape", "-(Params.bridge_bass_y)")
    _bridge_profile(s_bb, v["bridge_height_bass"], "Params.bridge_height_bass", v)
    s_bt = _bridge_sketch(body, "BridgeTrebleShape", "-(Params.bridge_treble_end_y)")
    _bridge_profile(s_bt, v["bridge_height_treble"], "Params.bridge_height_treble", v)
    loft = body.newObject("PartDesign::AdditiveLoft", "Bridge")
    loft.Profile = s_bb
    loft.Sections = [s_bt]
    loft.Ruled = True

    s_ch = _bridge_sketch(body, "ChannelShape", "-(Params.bridge_y)")
    _channel_rect(s_ch, v)
    ch = body.newObject("PartDesign::Pocket", "Channel")
    ch.Profile = s_ch
    ch.Type = "Length"
    ch.SideType = "Symmetric"
    ch.setExpression("Length", "Params.bridge_channel_length")

    s_sh = _sketch(body, "StringHolesShape", "YZ_Plane", "Params.bridge_x")
    _string_holes(s_sh, v, holes)
    sh = body.newObject("PartDesign::Pocket", "StringHoles")
    sh.Profile = s_sh
    sh.Type = "ThroughAll"
    sh.SideType = "Symmetric"

    s_er = _sketch(body, "BassEndRoundShape", "YZ_Plane", "Params.bridge_x")
    _bass_end_round(s_er, v)
    er = body.newObject("PartDesign::Pocket", "BassEndRound")
    er.Profile = s_er
    er.Type = "ThroughAll"
    er.SideType = "Symmetric"

    for sk in (s_bb, s_bt, s_ch, s_sh, s_er):
        sk.Visibility = False
    return body


def load_rose():
    """The rose outlines from `rose.json` (extracted by tools/extract_rose.py)."""
    with open(ROSE_FILE) as f:
        return json.load(f)


def _rose(sk, v):
    """The rose holes (XY sketch placed at x = rose_x): each outline segment is a line
    or a cubic Bezier from `rose.json`, scaled to rose_diameter and Block-constrained.
    The outlines are traced data, not dimensions (see docs/soundboard-spec.md)."""
    rose = load_rose()
    k = v["rose_diameter"] / rose["diameter"]
    C = Sketcher.Constraint
    for hole in rose["holes"]:
        for seg in hole:
            pts = [V(x * k, y * k, 0) for x, y in seg]
            if len(pts) == 2:
                g = Part.LineSegment(*pts)
            else:
                g = Part.BSplineCurve()
                g.buildFromPolesMultsKnots(pts, [4, 4], [0, 1], False, 3)
            sk.addConstraint(C("Block", sk.addGeometry(g)))


def build_soundboard_top(doc, v, name="SoundboardTop"):
    """Add the neck half (soundboard_split_x → soundboard_end_x) with the rose cut, as
    body `name` (default "SoundboardTop")."""
    rose_span(v)  # raises before any geometry if the rose doesn't fit
    body = _plate_body(doc, v, name, -10.0, v["soundboard_split_x"],
                       "-10", "Params.soundboard_split_x")
    s_r = _sketch(body, "RoseShape", "XY_Plane")
    s_r.setExpression(".AttachmentOffset.Base.x", "Params.rose_x")
    _rose(s_r, v)
    rose = body.newObject("PartDesign::Pocket", "Rose")
    rose.Profile = s_r
    # a set length, not ThroughAll: through-all takes minutes on these B-spline faces
    rose.Type = "Length"
    rose.SideType = "Symmetric"
    rose.setExpression("Length", "4 * Params.soundboard_thickness")
    s_r.Visibility = False
    return body
