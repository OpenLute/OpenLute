"""Bowl half builders: shells of revolution driven by the `Params` spreadsheet.

Geometry (docs/bowl-spec.md, "Shell"): the +Y half of the soundboard outline plus a
tip arc tangent to its end form an open profile (XY sketch `BowlCurve`); a
document-level Part::Offset2D (`BowlWall2D`, Skin + Fill, value `bowl_wall`) gives the
wall's cross-section face — PartDesign Thickness pinches at the tail, so we offset the
2D profile instead. Each half body binds that face and revolves it 180° about the X
axis (z >= 0). The hidden body `BowlEnvelope` (revolution of the closed profile) trims
oversize features (here: Bowl-Top's solid end block from `bowl_block_x`). Each half is
then pocketed to `bowl_split_x`.

The lap joint (docs/bowl-spec.md, "Split and lap joint"): Bowl-Bot's end plane gets a
notch trapezoid through each side wall (XZ pocket "Notch"); Bowl-Top's trim sketch is
the whole XZ plane except the same trapezoid shrunk by `bowl_joint_clearance`, leaving
the tongue; hidden helper bodies `BowlDoublers` and `BowlCrownTab` are rings from
deeper `BowlCurve` offsets with the wall ring grooved out (the doublers' inner face
is then cut to a lens by a second Groove), pocketed to their windows, and fused into
Bowl-Top.

The internal features (docs/bowl-spec.md, "Internal features"): hidden helper bodies
`BowlBars` (the solid envelope pocketed to two XZ windows) and `BowlLugs` (a strip
against each Bowl-Bot side wall with lens-rounded ends) are fused into Bowl-Bot;
`BowlTopBar` (the same, one window) into Bowl-Top. (Padding Bowl-Top's bar oversize
before the envelope Common made that Common fail at bowl_split_x 230.)

The neck socket (docs/bowl-spec.md, "Neck socket"): Bowl-Top is pocketed to a
flat-roofed prism around the neck's dovetail (back wall and flanks at the
`bowl_neck_clear_*` clearances, closed by the shoulder arc) and to the neck's
footprint ahead of the shoulder down to the rim, then cut by the hidden helper body
`BowlNeckTool` (the Neck through a binder) for the passage.

Every sketch dimension is an expression on `Params`, and every sketch is fully
constrained.
"""
import math

from . import fc  # noqa: F401  (puts FreeCAD on sys.path)
import Part
import Sketcher

from .sketch import H_AXIS, ORIGIN, V, V_AXIS, dim as _dim, origin_feature, sketch as _sketch
from .soundboard import _outline_side


def _tip_arc(sk, spline, v):
    """Arc tangent to the outline side's end, ending at (tip_x, tip_r); returns the
    arc index and the vertex index of its tip end.

    The centre is computed exactly (normal at the spline end ∩ perpendicular
    bisector), so the Tangent constraint is consistent, and the arc is added with
    exact angle parameters (a 3-point arc can come out the major arc). Which arc
    end lands on which vertex isn't guaranteed, so the tip vertex index is
    checked, not assumed."""
    end_x, half = v["soundboard_end_x"], v["soundboard_half"]
    tip_x, tip_r = end_x + v["bowl_tip_run"], v["bowl_tip_r"]
    curve = sk.Geometry[spline]
    S = curve.value(curve.LastParameter)
    tan = curve.tangent(curve.LastParameter)[0]
    E = V(tip_x, tip_r, 0)
    w = S - E
    n = V(-tan.y, tan.x, 0)
    centre = S + n * (-(w.Length * w.Length) / (2 * w.dot(n)))
    r = (S - centre).Length
    # exact angle span, taken the short way; the sketch solver can otherwise
    # wander to the major arc
    a0 = math.atan2(S.y - centre.y, S.x - centre.x)
    a1 = math.atan2(E.y - centre.y, E.x - centre.x)
    if (a1 - a0) % (2 * math.pi) > math.pi:
        a0, a1 = a1, a0
    arc = sk.addGeometry(Part.ArcOfCircle(Part.Circle(centre, V(0, 0, 1), r), a0, a1))
    geo = sk.Geometry[arc]
    tip_v = 2 if (geo.StartPoint - S).Length < 1e-9 else 1
    C = Sketcher.Constraint
    # endpoint Tangent implies the coincidence with the spline end
    sk.addConstraint(C("Tangent", spline, 2, arc, 3 - tip_v))
    _dim(sk, C("DistanceX", *ORIGIN, arc, tip_v, tip_x), sk.Name + "_tipx",
         "Params.soundboard_end_x + Params.bowl_tip_run")
    _dim(sk, C("DistanceY", *ORIGIN, arc, tip_v, tip_r), sk.Name + "_tipy",
         "Params.bowl_tip_r")
    return arc, tip_v


def _bowl_curve(doc, v):
    """Create once, in the BowlEnvelope body, the shared open profile `BowlCurve`
    (outline side + tip arc) and the wall cross-section `BowlWall2D`
    (document-level Part::Offset2D)."""
    if doc.getObject("BowlWall2D"):
        return
    body = (doc.getObject("BowlEnvelope")
            or doc.addObject("PartDesign::Body", "BowlEnvelope"))
    sk = _sketch(body, "BowlCurve", "XY_Plane")
    spline = _outline_side(sk, 1, "p", v["soundboard_end_x"], v["soundboard_half"])
    _tip_arc(sk, spline, v)
    sk.Visibility = False
    off = doc.addObject("Part::Offset2D", "BowlWall2D")
    off.Source = sk
    off.Value = v["bowl_wall"]
    off.setExpression("Value", "Params.bowl_wall")
    off.Mode = "Skin"
    off.Fill = True
    off.Join = "Arc"
    off.Visibility = False


def _offset2d(doc, name, value_expr):
    """Create once a hidden document-level Part::Offset2D of `BowlCurve` (Skin, Fill,
    Arc) with its Value bound to `value_expr`, like `BowlWall2D`."""
    off = doc.getObject(name)
    if off:
        return off
    off = doc.addObject("Part::Offset2D", name)
    off.Source = doc.getObject("BowlCurve")
    off.setExpression("Value", value_expr)
    off.Mode = "Skin"
    off.Fill = True
    off.Join = "Arc"
    off.Visibility = False
    return off


def _closed_profile(sk, v):
    """Closed envelope profile (XY sketch): the same outline side + tip arc, a line
    from the tip down to the axis, and the axis line back to the tail."""
    end_x, half = v["soundboard_end_x"], v["soundboard_half"]
    tip_x, tip_r = end_x + v["bowl_tip_run"], v["bowl_tip_r"]
    spline = _outline_side(sk, 1, "p", end_x, half)
    arc, tip_v = _tip_arc(sk, spline, v)
    C = Sketcher.Constraint
    l1 = sk.addGeometry(Part.LineSegment(V(tip_x, tip_r, 0), V(tip_x, 0.0, 0)))
    l2 = sk.addGeometry(Part.LineSegment(V(tip_x, 0.0, 0), V(0.0, 0.0, 0)))
    sk.addConstraint(C("Coincident", arc, tip_v, l1, 1))
    sk.addConstraint(C("Vertical", l1))
    _dim(sk, C("DistanceY", *ORIGIN, l1, 2, 0.0), sk.Name + "_axis_y", "0")
    sk.addConstraint(C("Coincident", l1, 2, l2, 1))
    sk.addConstraint(C("Coincident", l2, 2, spline, 1))


def _revolve(body, name, profile):
    """180° revolution of `profile` about the body's X axis, kept on the z >= 0
    side (the bowl is above the soundboard plane)."""
    rev = body.newObject("PartDesign::Revolution", name)
    rev.Profile = profile
    rev.ReferenceAxis = (origin_feature(body, "X_Axis"), [""])
    rev.Angle = 180.0
    return rev


def _ensure_up(obj, doc):
    """Flip `obj` if its revolution went to −Z. Judged by the centre of mass:
    OpenCASCADE 7.8 (FreeCAD in the browser) pads `optimalBoundingBox` by about 1 mm,
    which made a correct bowl look as if it reached below z 0."""
    doc.recompute()
    if obj.Shape.Solids[0].CenterOfMass.z < 0:
        obj.Reversed = True
        doc.recompute()


def _wall_binder(body, doc):
    """Body-local copy of the shared wall face `BowlWall2D`."""
    binder = body.newObject("PartDesign::SubShapeBinder", "Wall")
    binder.Support = [(doc.getObject("BowlWall2D"), [""])]
    return binder


def _trim_rect(sk, v, x_lo, x_hi, x_lo_expr, x_hi_expr):
    """Trimming rectangle (XY sketch): x_lo → x_hi, spanning the bowl's width."""
    half = v["soundboard_half"] + 10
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


def _block_rect(sk, v):
    """End block rectangle (XY sketch), oversize: x bowl_block_x → tip + 5, wide
    past the bowl; the envelope Boolean trims it."""
    x_lo, half = v["bowl_block_x"], v["body_width"]
    x_hi = v["soundboard_end_x"] + v["bowl_tip_run"] + 5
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
    _dim(sk, C("DistanceX", *ORIGIN, left, 1, x_lo), sk.Name + "_xlo",
         "Params.bowl_block_x")
    _dim(sk, C("DistanceX", *ORIGIN, right, 1, x_hi), sk.Name + "_xhi",
         "Params.soundboard_end_x + Params.bowl_tip_run + 5")
    _dim(sk, C("DistanceY", *ORIGIN, bottom, 1, -half), sk.Name + "_ylo",
         "-Params.body_width")
    _dim(sk, C("DistanceY", *ORIGIN, top, 1, half), sk.Name + "_yhi",
         "Params.body_width")


def _notch_trap(sk, v):
    """Notch trapezoid (XZ sketch): z notch_z_lo → notch_z_hi at x bowl_split_x,
    widening at 45° (equal depth offsets in x and z) to z notch_z_lo − notch_depth →
    notch_z_hi + notch_depth at x bowl_split_x − notch_depth."""
    s, d = v["bowl_split_x"], v["bowl_notch_depth"]
    lo, hi = v["bowl_notch_z_lo"], v["bowl_notch_z_hi"]
    pts = [V(s, lo, 0), V(s - d, lo - d, 0), V(s - d, hi + d, 0), V(s, hi, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 4])) for i in range(4)]
    C = Sketcher.Constraint
    for i in range(4):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 4], 1))
    xs = ["Params.bowl_split_x", "Params.bowl_split_x - Params.bowl_notch_depth",
          "Params.bowl_split_x - Params.bowl_notch_depth", "Params.bowl_split_x"]
    zs = ["Params.bowl_notch_z_lo", "Params.bowl_notch_z_lo - Params.bowl_notch_depth",
          "Params.bowl_notch_z_hi + Params.bowl_notch_depth", "Params.bowl_notch_z_hi"]
    for i, ln in enumerate(lines):
        _dim(sk, C("DistanceX", *ORIGIN, ln, 1, pts[i].x), sk.Name + "_x%d" % i, xs[i])
        _dim(sk, C("DistanceY", *ORIGIN, ln, 1, pts[i].z), sk.Name + "_z%d" % i, zs[i])


def _rect(sk, u_lo, u_hi, v_lo, v_hi, u_expr, v_expr, tag):
    """Closed axis-aligned rectangle in a sketch, origin dimensions bound to
    `u_expr`/`v_expr` (each (low, high)); returns its lines."""
    pts = [V(u_lo, v_lo, 0), V(u_hi, v_lo, 0), V(u_hi, v_hi, 0), V(u_lo, v_hi, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 4])) for i in range(4)]
    C = Sketcher.Constraint
    for i in range(4):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 4], 1))
    bottom, right, top, left = lines
    sk.addConstraint(C("Horizontal", bottom))
    sk.addConstraint(C("Horizontal", top))
    sk.addConstraint(C("Vertical", left))
    sk.addConstraint(C("Vertical", right))
    _dim(sk, C("DistanceX", *ORIGIN, left, 1, u_lo), sk.Name + tag + "_ulo", u_expr[0])
    _dim(sk, C("DistanceX", *ORIGIN, right, 1, u_hi), sk.Name + tag + "_uhi", u_expr[1])
    _dim(sk, C("DistanceY", *ORIGIN, bottom, 1, v_lo), sk.Name + tag + "_vlo", v_expr[0])
    _dim(sk, C("DistanceY", *ORIGIN, top, 1, v_hi), sk.Name + tag + "_vhi", v_expr[1])
    return lines


def _keep_window(sk, v, wins, win_exprs):
    """Keep-only window sketch: a big rectangle (x −(soundboard_half+10) → tip+10,
    ±(soundboard_half+10)) with each window as an inner loop; pocketing it leaves
    material only inside the windows. Each window is (u_lo, u_hi, v_lo, v_hi) with
    `win_exprs` giving ((u_lo, u_hi), (v_lo, v_hi)) expressions."""
    big = v["soundboard_half"] + 10
    _rect(sk, -big, v["soundboard_end_x"] + v["bowl_tip_run"] + 10, -big, big,
          ("-(Params.soundboard_half + 10)",
           "Params.soundboard_end_x + Params.bowl_tip_run + 10"),
          ("-(Params.soundboard_half + 10)", "Params.soundboard_half + 10"), "_out")
    for i, (win, win_expr) in enumerate(zip(wins, win_exprs)):
        _rect(sk, *win, win_expr[0], win_expr[1], "_win%d" % i)


def _tongue_poly(sk, v):
    """Tongue trim polygon (XZ sketch): the whole window except the notch trapezoid
    shrunk by bowl_joint_clearance on every face; pocketing it leaves the shell at
    x < bowl_split_x only inside that shrunk trapezoid. The slanted sides' x and z
    offsets share the expression (notch_depth − joint_clearance), so they stay
    parallel (45°) to the notch's; the clearance offset along a 45° face is
    joint_clearance × sqrt(2) in z. Points: (−H, −H) → (S, −H) → (S, lo′) →
    (E, lo″) → (E, hi″) → (S, hi′) → (S, H) → (−H, H)."""
    s, d = v["bowl_split_x"], v["bowl_notch_depth"]
    c, c2 = v["bowl_joint_clearance"], v["bowl_joint_clearance"] * math.sqrt(2)
    lo, hi = v["bowl_notch_z_lo"], v["bowl_notch_z_hi"]
    h = v["soundboard_half"] + 10
    e = s - d + c
    pts = [V(-h, -h, 0), V(s, -h, 0), V(s, lo + c2, 0), V(e, lo - d + c + c2, 0),
           V(e, hi + d - c - c2, 0), V(s, hi - c2, 0), V(s, h, 0), V(-h, h, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 8]))
             for i in range(8)]
    C = Sketcher.Constraint
    for i in range(8):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 8], 1))
    p1, p2, p3, p4, p5, p6, p7 = lines[:7]
    sk.addConstraint(C("Horizontal", p1))
    sk.addConstraint(C("Horizontal", lines[6]))
    sk.addConstraint(C("Vertical", p2))
    sk.addConstraint(C("Vertical", p4))
    sk.addConstraint(C("Vertical", lines[7]))
    s_e = "Params.bowl_split_x"
    e_e = "Params.bowl_split_x - Params.bowl_notch_depth + Params.bowl_joint_clearance"
    lo_p = "Params.bowl_notch_z_lo + Params.bowl_joint_clearance * sqrt(2)"
    hi_p = "Params.bowl_notch_z_hi - Params.bowl_joint_clearance * sqrt(2)"
    lo_pp = ("Params.bowl_notch_z_lo - Params.bowl_notch_depth + Params.bowl_joint_"
             "clearance + Params.bowl_joint_clearance * sqrt(2)")
    hi_pp = ("Params.bowl_notch_z_hi + Params.bowl_notch_depth - Params.bowl_joint_"
             "clearance - Params.bowl_joint_clearance * sqrt(2)")
    dims = [("DistanceX", p1, 1, pts[0].x, "-(Params.soundboard_half + 10)"),
            ("DistanceY", p1, 1, pts[0].z, "-(Params.soundboard_half + 10)"),
            ("DistanceX", p2, 1, pts[1].x, s_e),
            ("DistanceY", p3, 1, pts[2].z, lo_p),
            ("DistanceX", p4, 1, pts[3].x, e_e),
            ("DistanceY", p4, 1, pts[3].z, lo_pp),
            ("DistanceY", p5, 1, pts[4].z, hi_pp),
            ("DistanceX", p6, 1, pts[5].x, s_e),
            ("DistanceY", p6, 1, pts[5].z, hi_p),
            ("DistanceX", p7, 1, pts[6].x, s_e),
            ("DistanceY", p7, 1, pts[6].z, "Params.soundboard_half + 10")]
    for i, (kind, ln, pos, val, expr) in enumerate(dims):
        _dim(sk, C(kind, *ORIGIN, ln, pos, val), sk.Name + "_d%d" % i, expr)


def _half_body(doc, v, name, with_block):
    """A bowl half up to the envelope trim: the wall face bound and revolved (plus,
    for Bowl-Top, the oversize solid end block); returns (body, block sketch)."""
    _bowl_curve(doc, v)
    body = doc.addObject("PartDesign::Body", name)
    shell = _revolve(body, "Shell", _wall_binder(body, doc))
    _ensure_up(shell, doc)
    s_blk = None
    if with_block:
        s_blk = _sketch(body, "BlockShape", "XY_Plane")
        _block_rect(s_blk, v)
        block = body.newObject("PartDesign::Pad", "Block")
        block.Profile = s_blk
        block.Length = 200.0
        doc.recompute()
        if block.Shape.BoundBox.ZMax < 1.0:
            block.Reversed = True
            doc.recompute()
        # only the half with oversize features does the Common (a body can be in a
        # single GeoFeatureGroup); Bowl-Bot's revolved wall is already the envelope
        env = doc.getObject("BowlEnvelope")
        if env.Tip is None:
            build_bowl_envelope(doc, v)
        common = body.newObject("PartDesign::Boolean", "EnvelopeTrim")
        common.Type = "Common"
        common.Group = [env]
        doc.recompute()
    return body, s_blk


def build_bowl_envelope(doc, v):
    """Add the hidden helper body "BowlEnvelope": the solid revolution of the closed
    profile, which trims the halves' oversize features."""
    _bowl_curve(doc, v)
    body = doc.getObject("BowlEnvelope")
    sk = _sketch(body, "EnvelopeShape", "XY_Plane")
    _closed_profile(sk, v)
    _ensure_up(_revolve(body, "Envelope", sk), doc)
    sk.Visibility = False
    body.Visibility = False
    return body


def _ensure_groove(rev, groove, doc):
    """Flip `groove` if its revolution went to the far side of the profile and cut
    nothing off `rev`; raise if neither side cuts."""
    doc.recompute()
    if groove.Shape.Volume > rev.Shape.Volume - 1.0:
        groove.Reversed = True
        doc.recompute()
        if groove.Shape.Volume > rev.Shape.Volume - 1.0:
            raise RuntimeError("Groove %s removed nothing from %s"
                               % (groove.Name, rev.Name))


def _edge_at_x(edge, x):
    """Point where `edge` (a planar edge in z = 0) crosses the vertical line at `x`,
    or None if it doesn't."""
    bb = edge.BoundBox
    if not (bb.XMin - 1e-7 <= x <= bb.XMax + 1e-7):
        return None
    d, pairs, _ = edge.distToShape(Part.makeLine(V(x, -1e4, 0), V(x, 1e4, 0)))
    return pairs[0][0] if d < 1e-7 else None


def _outer_binder(body, doc):
    """Body-local copy of the shared open profile `BowlCurve` (the outer surface's
    meridian), for the lens sketch's external geometry: Sketcher can't reference
    the offset curves of `BowlWall2D`."""
    binder = body.newObject("PartDesign::SubShapeBinder", "Outer")
    binder.Support = [(doc.getObject("BowlCurve"), [""])]
    binder.Visibility = False
    doc.recompute()
    return binder


def _lens_shape(sk, binder, ends, r, r_expr, floor, floor_expr, tag):
    """Lens profile (XY sketch): an arc of radius `r` bulging toward the axis, its
    ends `drop` straight below construction points on the outer curve (external
    geometry from `binder`) at the `ends`' x — each end a tuple
    (x, x_expr, drop, drop_expr), today drop bowl_wall at both ends — closed by
    verticals down to y `floor` and a line joining them. Grooving this region (axis
    side of the arc) leaves the lens-shaped strip between arc and wall. `tag` keeps
    the constraint names unique when the sketch holds more than one lens. Like
    `_tip_arc` the arc is added with exact angles, so the solver keeps the short
    inward arc."""
    (x_lo, x_lo_e, drop_lo, drop_lo_e), (x_hi, x_hi_e, drop_hi, drop_hi_e) = ends
    names = ["Edge%d" % (i + 1) for i, e in enumerate(binder.Shape.Edges)
             if _edge_at_x(e, x_lo) is not None and _edge_at_x(e, x_hi) is not None]
    if not names:
        raise RuntimeError("BowlCurve: no edge spans x %g → %g" % (x_lo, x_hi))
    edge = binder.Shape.getElement(names[0])
    exts = [(o.Name, s) for o, subs in sk.ExternalGeometry for s in subs]
    if (binder.Name, names[0]) not in exts:
        sk.addExternal(binder.Name, names[0])  # once per sketch
    o_lo, o_hi = _edge_at_x(edge, x_lo), _edge_at_x(edge, x_hi)
    p_lo, p_hi = o_lo - V(0, drop_lo, 0), o_hi - V(0, drop_hi, 0)
    d = (p_hi - p_lo).Length
    if d > 2 * r:
        raise RuntimeError("lens chord %g exceeds the arc diameter" % d)
    # centre on the perpendicular bisector, on the wall side of the chord, so the
    # short arc bulges toward the axis
    n = V(-(p_hi.y - p_lo.y), p_hi.x - p_lo.x, 0)
    n.normalize()
    if n.y < 0:
        n = -n
    c = (p_lo + p_hi) * 0.5 + n * math.sqrt(r * r - d * d / 4.0)
    a0 = math.atan2(p_lo.y - c.y, p_lo.x - c.x)
    a1 = math.atan2(p_hi.y - c.y, p_hi.x - c.x)
    if (a1 - a0) % (2 * math.pi) > math.pi:
        a0, a1 = a1, a0
    arc = sk.addGeometry(Part.ArcOfCircle(Part.Circle(c, V(0, 0, 1), r), a0, a1))
    geo = sk.Geometry[arc]
    e_lo, e_hi = (1, 2) if (geo.StartPoint - p_lo).Length < 1e-6 else (2, 1)
    q_lo = sk.addGeometry(Part.Point(o_lo), True)
    q_hi = sk.addGeometry(Part.Point(o_hi), True)
    l1 = sk.addGeometry(Part.LineSegment(p_lo, V(p_lo.x, floor, 0)))
    l2 = sk.addGeometry(Part.LineSegment(p_hi, V(p_hi.x, floor, 0)))
    l3 = sk.addGeometry(Part.LineSegment(V(p_lo.x, floor, 0), V(p_hi.x, floor, 0)))
    C = Sketcher.Constraint
    for q, e, (x, x_e, drop, drop_e), suf in (
            (q_lo, e_lo, ends[0], "lo"), (q_hi, e_hi, ends[1], "hi")):
        sk.addConstraint(C("PointOnObject", q, 1, -3))
        _dim(sk, C("DistanceX", *ORIGIN, q, 1, x), sk.Name + tag + "_x" + suf, x_e)
        sk.addConstraint(C("Vertical", q, 1, arc, e))
        _dim(sk, C("DistanceY", arc, e, q, 1, drop), sk.Name + tag + "_wall" + suf,
             drop_e)
    sk.addConstraint(C("Coincident", arc, e_lo, l1, 1))
    sk.addConstraint(C("Coincident", arc, e_hi, l2, 1))
    sk.addConstraint(C("Coincident", l1, 2, l3, 1))
    sk.addConstraint(C("Coincident", l3, 2, l2, 2))
    _dim(sk, C("Radius", arc, r), sk.Name + tag + "_r", r_expr)
    sk.addConstraint(C("Vertical", l1))
    sk.addConstraint(C("Vertical", l2))
    sk.addConstraint(C("Horizontal", l3))
    _dim(sk, C("DistanceY", *ORIGIN, l1, 2, floor), sk.Name + tag + "_floor",
         floor_expr)


def _strip_body(doc, v, name, off2d, off_expr, plane, win, win_expr, length,
                lenses=None, length_expr=None, inner=None):
    """Hidden helper body with one wall-following strip: a Skin-offset ring of
    `BowlCurve` (wall + t, revolved, z ≥ 0) minus the wall ring grooved out — a strip
    hanging `t` inward from the inner surface — pocketed to `win`
    (a `_keep_window` sketch on `plane`, pocketed Symmetric for `length`, bound
    to `length_expr` if given). With `inner` = (Offset2D name, value expression),
    that deeper offset's ring is grooved out instead of the wall's, so the strip
    stands off the wall. With `lenses`, a list of (ends, r, r_expr, floor, floor_expr), one "LensShape" XY
    sketch holds all the `_lens_shape` profiles (its external geometry a binder of
    BowlCurve) and one Groove cuts the strip's inner face before the window
    pocket."""
    _bowl_curve(doc, v)
    _offset2d(doc, off2d, off_expr)
    body = doc.addObject("PartDesign::Body", name)
    strip = body.newObject("PartDesign::SubShapeBinder", "Strip")
    strip.Support = [(doc.getObject(off2d), [""])]
    rev = _revolve(body, "Ring", strip)
    _ensure_up(rev, doc)
    groove = body.newObject("PartDesign::Groove", "WallCut")
    if inner:
        cut = body.newObject("PartDesign::SubShapeBinder", "Inner")
        cut.Support = [(_offset2d(doc, *inner), [""])]
        groove.Profile = cut
    else:
        groove.Profile = _wall_binder(body, doc)
    groove.ReferenceAxis = (origin_feature(body, "X_Axis"), [""])
    groove.Angle = 180.0
    _ensure_groove(rev, groove, doc)
    if lenses:
        outer = _outer_binder(body, doc)
        sk_lens = _sketch(body, "LensShape", "XY_Plane")
        for i, (ends, r, r_expr, floor, floor_expr) in enumerate(lenses):
            _lens_shape(sk_lens, outer, ends, r, r_expr, floor, floor_expr,
                        "" if len(lenses) == 1 else str(i))
        lens_cut = body.newObject("PartDesign::Groove", "LensCut")
        lens_cut.Profile = sk_lens
        lens_cut.ReferenceAxis = (origin_feature(body, "X_Axis"), [""])
        lens_cut.Angle = 180.0
        _ensure_groove(groove, lens_cut, doc)
        sk_lens.Visibility = False
    sk = _sketch(body, "KeepShape", plane)
    _keep_window(sk, v, [win], [win_expr])
    pocket = body.newObject("PartDesign::Pocket", "Window")
    pocket.Profile = sk
    pocket.Type = "Length"
    pocket.SideType = "Symmetric"
    pocket.Length = length
    if length_expr:
        pocket.setExpression("Length", length_expr)
    sk.Visibility = False
    body.Visibility = False
    return body


def build_bowl_doublers(doc, v):
    """Add the hidden helper body "BowlDoublers": a lens-shaped doubler strip on the
    inner face of each side wall at the joint, fused into BowlTop by build_bowl_top."""
    return _strip_body(
        doc, v, "BowlDoublers", "BowlDoubler2D",
        "Params.bowl_wall + Params.bowl_doubler_blank", "XZ_Plane",
        (v["bowl_split_x"] - v["bowl_doubler_from"],
         v["bowl_split_x"] + v["bowl_doubler_to"],
         v["bowl_doubler_z_lo"], v["bowl_doubler_z_hi"]),
        (("Params.bowl_split_x - Params.bowl_doubler_from",
          "Params.bowl_split_x + Params.bowl_doubler_to"),
         ("Params.bowl_doubler_z_lo", "Params.bowl_doubler_z_hi")),
        2.0 * (v["soundboard_half"] + 10),
        length_expr="2 * (Params.soundboard_half + 10)",
        lenses=[(
            ((v["bowl_split_x"] - v["bowl_doubler_from"],
              "Params.bowl_split_x - Params.bowl_doubler_from",
              v["bowl_wall"], "Params.bowl_wall"),
             (v["bowl_split_x"] + v["bowl_doubler_to"],
              "Params.bowl_split_x + Params.bowl_doubler_to",
              v["bowl_wall"], "Params.bowl_wall")),
            v["bowl_doubler_r"], "Params.bowl_doubler_r",
            v["bowl_doubler_floor"], "Params.bowl_doubler_floor")])


def _tab_edge_shape(sk, v, k_name):
    """Crown tab side-edge cut (YZ sketch): everything outside the wedge between
    two rays from the bowl axis, each at asin(bowl_tab_half / r_in) from Z, with
    r_in = soundboard_half × Params.<k_name> (the inner radius at this x). Points:
    O (axis) → A+ → B+ → D+ → D− → B− → A− → O; A± lie on the rays 1.1 × r_in out,
    B± bowl_tab_half + 30 out in Y at A's height, D± 10 below the soundboard."""
    r_in = "Params.%s * Params.soundboard_half" % k_name
    r = v[k_name] * v["soundboard_half"]
    hy = v["bowl_tab_half"]
    ay, az = 1.1 * hy, 1.1 * math.sqrt(r * r - hy * hy)
    b = hy + 30
    pts = [V(0, 0, 0), V(ay, az, 0), V(b, az, 0), V(b, -10, 0), V(-b, -10, 0),
           V(-b, az, 0), V(-ay, az, 0)]
    lines = [sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 7]))
             for i in range(7)]
    C = Sketcher.Constraint
    for i in range(7):
        sk.addConstraint(C("Coincident", lines[i], 2, lines[(i + 1) % 7], 1))
    sk.addConstraint(C("Coincident", lines[0], 1, *ORIGIN))
    _dim(sk, C("DistanceX", *ORIGIN, lines[0], 2, ay), sk.Name + "_ay",
         "1.1 * Params.bowl_tab_half")
    _dim(sk, C("DistanceY", *ORIGIN, lines[0], 2, az), sk.Name + "_az",
         "1.1 * sqrt((%s) ^ 2 - Params.bowl_tab_half ^ 2)" % r_in)
    sk.addConstraint(C("Horizontal", lines[1]))
    _dim(sk, C("DistanceX", *ORIGIN, lines[1], 2, b), sk.Name + "_b",
         "Params.bowl_tab_half + 30")
    sk.addConstraint(C("Vertical", lines[2]))
    _dim(sk, C("DistanceY", *ORIGIN, lines[2], 2, -10.0), sk.Name + "_d", "-10")
    for i in range(3):
        sk.addConstraint(C("Symmetric", lines[i], 2, lines[5 - i], 2, V_AXIS))


def build_bowl_crown_tab(doc, v):
    """Add the hidden helper body "BowlCrownTab": a crown tab against the inner
    surface under Bowl-Bot's crown, fused into BowlTop by build_bowl_top. Its side
    edges are radial, as if the strip were drawn on the inner wall to |y| =
    bowl_tab_half and thickened square to it: the strip is windowed 5 wider, then a
    ruled SubtractiveLoft of three `_tab_edge_shape` sketches (1 behind the tab, at
    bowl_split_x, 1 ahead of it) cuts both sides."""
    body = _strip_body(
        doc, v, "BowlCrownTab", "BowlTab2D",
        "Params.bowl_wall + Params.bowl_tab_t", "XY_Plane",
        (v["bowl_split_x"] - v["bowl_tab_from"],
         v["bowl_split_x"] + v["bowl_tab_to"],
         -v["bowl_tab_half"] - 5, v["bowl_tab_half"] + 5),
        (("Params.bowl_split_x - Params.bowl_tab_from",
          "Params.bowl_split_x + Params.bowl_tab_to"),
         ("-(Params.bowl_tab_half + 5)", "Params.bowl_tab_half + 5")),
        500.0)
    stations = (("TabEdgeLoShape", "Params.bowl_split_x - Params.bowl_tab_from - 1",
                 "bowl_tab_k_lo"),
                ("TabEdgeMidShape", "Params.bowl_split_x", "bowl_tab_k_mid"),
                ("TabEdgeHiShape", "Params.bowl_split_x + Params.bowl_tab_to + 1",
                 "bowl_tab_k_hi"))
    sks = []
    for name, x_expr, k_name in stations:
        sk = _sketch(body, name, "YZ_Plane", x_expr)
        _tab_edge_shape(sk, v, k_name)
        sks.append(sk)
    loft = body.newObject("PartDesign::SubtractiveLoft", "TabEdges")
    loft.Profile = sks[0]
    loft.Sections = sks[1:]
    loft.Ruled = True
    for sk in sks:
        sk.Visibility = False
    return body


def build_bowl_lugs(doc, v):
    """Add the hidden helper body "BowlLugs": a wall lug against the inner wall of
    each side under Bowl-Bot bar 2 — a strip of `bowl_lug_t` in the window x
    bowl_lug_x ∓ bowl_lug_half, z bowl_lug_z_lo → bowl_lug_z_hi, its ends rounded by
    arcs of radius bowl_lug_r lens-cut off — fused into BowlBottom by
    build_bowl_bottom."""
    r, t, wall = v["bowl_lug_r"], v["bowl_lug_t"], v["bowl_wall"]
    run = math.sqrt(r * r - (r - t) * (r - t))
    lo, hi = v["bowl_lug_x"] - v["bowl_lug_half"], v["bowl_lug_x"] + v["bowl_lug_half"]
    lo_e = "Params.bowl_lug_x - Params.bowl_lug_half"
    hi_e = "Params.bowl_lug_x + Params.bowl_lug_half"
    run_e = "sqrt(Params.bowl_lug_r ^ 2 - (Params.bowl_lug_r - Params.bowl_lug_t) ^ 2)"
    wall_e, face_e = "Params.bowl_wall", "Params.bowl_wall + Params.bowl_lug_t"
    lens_e = r, "Params.bowl_lug_r", v["bowl_doubler_floor"], "Params.bowl_doubler_floor"
    return _strip_body(
        doc, v, "BowlLugs", "BowlLug2D",
        "Params.bowl_wall + Params.bowl_lug_t", "XZ_Plane",
        (lo, hi, v["bowl_lug_z_lo"], v["bowl_lug_z_hi"]),
        ((lo_e, hi_e), ("Params.bowl_lug_z_lo", "Params.bowl_lug_z_hi")),
        2.0 * (v["soundboard_half"] + 10),
        length_expr="2 * (Params.soundboard_half + 10)",
        lenses=[(((lo, lo_e, wall, wall_e),
                  (lo + run, "%s + %s" % (lo_e, run_e), wall + t, face_e)),) + lens_e,
                (((hi - run, "%s - %s" % (hi_e, run_e), wall + t, face_e),
                  (hi, hi_e, wall, wall_e)),) + lens_e])


def _bars_body(doc, v, name, wins, win_exprs):
    """Hidden helper body of cross bars: the solid envelope pocketed to XZ keep
    windows `wins` (Symmetric, through the bowl)."""
    _bowl_curve(doc, v)
    body = doc.addObject("PartDesign::Body", name)
    sk_env = _sketch(body, "BarsShape", "XY_Plane")
    _closed_profile(sk_env, v)
    _ensure_up(_revolve(body, "Envelope", sk_env), doc)
    sk_env.Visibility = False
    sk = _sketch(body, "KeepShape", "XZ_Plane")
    _keep_window(sk, v, wins, win_exprs)
    pocket = body.newObject("PartDesign::Pocket", "Window")
    pocket.Profile = sk
    pocket.Type = "Length"
    pocket.SideType = "Symmetric"
    pocket.Length = 2.0 * (v["soundboard_half"] + 10)
    pocket.setExpression("Length", "2 * (Params.soundboard_half + 10)")
    sk.Visibility = False
    body.Visibility = False
    return body


def build_bowl_bars(doc, v):
    """Add the hidden helper body "BowlBars": the two Bowl-Bot cross bars (x
    bowl_bar1_x / bowl_bar2_x → + bowl_bar_w, z bowl_bar_z → + bowl_bar_t), fused
    into BowlBottom by build_bowl_bottom."""
    wins = [(x, x + v["bowl_bar_w"], v["bowl_bar_z"], v["bowl_bar_z"] + v["bowl_bar_t"])
            for x in (v["bowl_bar1_x"], v["bowl_bar2_x"])]
    z_e = ("Params.bowl_bar_z", "Params.bowl_bar_z + Params.bowl_bar_t")
    win_exprs = [(("Params.bowl_bar%d_x" % i,
                   "Params.bowl_bar%d_x + Params.bowl_bar_w" % i), z_e)
                 for i in (1, 2)]
    return _bars_body(doc, v, "BowlBars", wins, win_exprs)


def build_bowl_top_bar(doc, v):
    """Add the hidden helper body "BowlTopBar": the Bowl-Top cross bar (x
    bowl_split_x + bowl_top_bar_from → + bowl_top_bar_w, z bowl_bar_z → +
    bowl_top_bar_t), fused into BowlTop by build_bowl_top."""
    x = v["bowl_split_x"] + v["bowl_top_bar_from"]
    win = (x, x + v["bowl_top_bar_w"], v["bowl_bar_z"], v["bowl_bar_z"] + v["bowl_top_bar_t"])
    expr = (("Params.bowl_split_x + Params.bowl_top_bar_from",
             "Params.bowl_split_x + Params.bowl_top_bar_from + Params.bowl_top_bar_w"),
            ("Params.bowl_bar_z", "Params.bowl_bar_z + Params.bowl_top_bar_t"))
    return _bars_body(doc, v, "BowlTopBar", [win], [expr])


def _shoulder_arc(sk, v, y_a, y_b, tag):
    """The neck's dovetail shoulder arc (centre on the axis at dovetail_shoulder_cx)
    from half-width y_a (+Y end, start) to y_b (-Y end, end)."""
    r = v["dovetail_shoulder_radius"]
    xc = v["neck_heel_x"] + v["dovetail_length"] + r
    circle = Part.Circle(V(xc, 0, 0), V(0, 0, 1), r)
    arc = sk.addGeometry(Part.ArcOfCircle(circle, math.pi - math.asin(y_a / r),
                                          math.pi + math.asin(y_b / r)))
    C = Sketcher.Constraint
    sk.addConstraint(C("PointOnObject", arc, 3, H_AXIS))
    _dim(sk, C("DistanceX", *ORIGIN, arc, 3, xc), tag + "_arc_cx", "Params.dovetail_shoulder_cx")
    _dim(sk, C("Radius", arc, r), tag + "_arc_r", "Params.dovetail_shoulder_radius")
    return arc


def _socket_prism(sk, v):
    """Socket plan in the dovetail zone (XY sketch): back wall bowl_neck_clear_back
    behind the heel face, each flank parallel to the neck's flank line (construction,
    heel point to shoulder corner) at bowl_neck_clear_flank, closed by the shoulder
    arc."""
    C = Sketcher.Constraint
    hx, hh, r = v["neck_heel_x"], v["dovetail_half_heel"], v["dovetail_shoulder_radius"]
    xc = hx + v["dovetail_length"] + r
    bx, c = hx - v["bowl_neck_clear_back"], v["bowl_neck_clear_flank"]
    flanks, ends = {}, {}
    for s, tag in ((1, "pos"), (-1, "neg")):
        ys = v["dovetail_half_shoulder_" + tag]
        cx = xc - math.sqrt(r * r - ys * ys)
        g = sk.addGeometry(Part.LineSegment(V(hx, s * hh, 0), V(cx, s * ys, 0)), True)
        flip = lambda a, b: (a + b) if s > 0 else (b + a)  # DistanceY is signed
        _dim(sk, C("DistanceX", *ORIGIN, g, 1, hx), "sk_heel_x_" + tag, "Params.neck_heel_x")
        _dim(sk, C("DistanceY", *flip(ORIGIN, (g, 1)), hh), "sk_heel_half_" + tag,
             "Params.dovetail_half_heel")
        _dim(sk, C("DistanceX", *ORIGIN, g, 2, cx), "sk_corner_x_" + tag,
             "Params.dovetail_shoulder_cx - sqrt(Params.dovetail_shoulder_radius ^ 2"
             " - Params.dovetail_half_shoulder_%s ^ 2)" % tag)
        _dim(sk, C("DistanceY", *flip(ORIGIN, (g, 2)), ys), "sk_corner_half_" + tag,
             "Params.dovetail_half_shoulder_" + tag)
        # initial flank: the neck's flank shifted out in Y by c / cos
        dx, dy = cx - hx, ys - hh
        oy = c * math.hypot(dx, dy) / dx
        f = sk.addGeometry(Part.LineSegment(V(bx, s * (hh + oy + dy / dx * (bx - hx)), 0),
                                            V(cx, s * (ys + oy), 0)))
        sk.addConstraint(C("Parallel", g, f))
        _dim(sk, C("Distance", g, 1, f, c), "sk_flank_" + tag, "Params.bowl_neck_clear_flank")
        flanks[s], ends[s] = f, ys + oy
    back = sk.addGeometry(Part.LineSegment(sk.Geometry[flanks[-1]].StartPoint,
                                           sk.Geometry[flanks[1]].StartPoint))
    sk.addConstraint(C("Vertical", back))
    _dim(sk, C("DistanceX", *ORIGIN, back, 1, bx), "sk_back",
         "Params.neck_heel_x - Params.bowl_neck_clear_back")
    sk.addConstraint(C("Coincident", back, 1, flanks[-1], 1))
    sk.addConstraint(C("Coincident", back, 2, flanks[1], 1))
    arc = _shoulder_arc(sk, v, ends[1], ends[-1], "sk")
    sk.addConstraint(C("Coincident", arc, 1, flanks[1], 2))
    sk.addConstraint(C("Coincident", arc, 2, flanks[-1], 2))


def _socket_floor(sk, v):
    """The neck's footprint ahead of the shoulder (XY sketch): the shoulder arc, the
    neck's half-width lines (each through a construction point on the heel face), and
    x tip + 5."""
    C = Sketcher.Constraint
    hx, hw, t = v["neck_heel_x"], v["neck_half_heel"], v["neck_taper"]
    r = v["dovetail_shoulder_radius"]
    xc = hx + v["dovetail_length"] + r
    x1 = v["soundboard_end_x"] + v["bowl_tip_run"] + 5
    y1 = hw - t * (x1 - hx)
    ya = hw - t * (v["dovetail_length"] + 1)
    xa = xc - math.sqrt(r * r - ya * ya)
    arc = _shoulder_arc(sk, v, ya, ya, "fl")
    l0 = sk.addGeometry(Part.LineSegment(V(xa, -ya, 0), V(x1, -y1, 0)))
    l1 = sk.addGeometry(Part.LineSegment(V(x1, -y1, 0), V(x1, y1, 0)))
    l2 = sk.addGeometry(Part.LineSegment(V(x1, y1, 0), V(xa, ya, 0)))
    for a, pa, b, pb in ((arc, 2, l0, 1), (l0, 2, l1, 1), (l1, 2, l2, 1), (l2, 2, arc, 1)):
        sk.addConstraint(C("Coincident", a, pa, b, pb))
    sk.addConstraint(C("Vertical", l1))
    x1_e = "Params.soundboard_end_x + Params.bowl_tip_run + 5"
    y1_e = "Params.neck_half_heel - Params.neck_taper * (%s - Params.neck_heel_x)" % x1_e
    _dim(sk, C("DistanceX", *ORIGIN, l1, 1, x1), "fl_end_x", x1_e)
    _dim(sk, C("DistanceY", *ORIGIN, l1, 2, y1), "fl_end_half_pos", y1_e)
    _dim(sk, C("DistanceY", l1, 1, *ORIGIN, y1), "fl_end_half_neg", y1_e)
    for s, tag, side in ((1, "pos", l2), (-1, "neg", l0)):
        pt = sk.addGeometry(Part.Point(V(hx, s * hw, 0)), True)
        ends = (ORIGIN + (pt, 1)) if s > 0 else ((pt, 1) + ORIGIN)
        _dim(sk, C("DistanceX", *ORIGIN, pt, 1, hx), "fl_heel_x_" + tag, "Params.neck_heel_x")
        _dim(sk, C("DistanceY", *ends, hw), "fl_heel_half_" + tag, "Params.neck_half_heel")
        sk.addConstraint(C("PointOnObject", pt, 1, side))


def _pocket_up(body, name, profile, length_expr):
    """Pocket an XY sketch upward (+Z, into the bowl) by `length_expr`."""
    pocket = body.newObject("PartDesign::Pocket", name)
    pocket.Profile = profile
    pocket.Type = "Length"
    pocket.setExpression("Length", length_expr)
    pocket.Reversed = True
    profile.Visibility = False
    return pocket


def _seam_x_range(v, top):
    """(x_lo, x_hi, expressions) of a seam doubler: Bowl-Bot's from
    bowl_seam_doubler_from_x to the crown tab, Bowl-Top's from the tab to the end
    block's spigot; clear of the tab and the spigot by bowl_seam_clearance."""
    c = v["bowl_seam_clearance"]
    if top:
        return (v["bowl_split_x"] + v["bowl_tab_to"] + c,
                v["bowl_block_x"] - v["neck_block_spigot_len"] - c,
                ("Params.bowl_split_x + Params.bowl_tab_to + Params.bowl_seam_clearance",
                 "Params.bowl_block_x - Params.neck_block_spigot_len"
                 " - Params.bowl_seam_clearance"))
    return (v["bowl_seam_doubler_from_x"], v["bowl_split_x"] - v["bowl_tab_from"] - c,
            ("Params.bowl_seam_doubler_from_x",
             "Params.bowl_split_x - Params.bowl_tab_from - Params.bowl_seam_clearance"))


def build_bowl_seam_doublers(doc, v, top):
    """Split layout: the hidden helper bodies of one half pair's seam doubler,
    "Bowl{Bottom,Top}SeamOwn" (against the Bass half's wall, y −w → 0) and
    "...SeamLap" (bowl_seam_clearance off the Treble half's wall, y 0 → w), both
    reaching bowl_wall + clearance + t from the outer surface; returns both."""
    x_lo, x_hi, x_e = _seam_x_range(v, top)
    w, w_e = v["bowl_seam_doubler_w"], "Params.bowl_seam_doubler_w"
    reach = "Params.bowl_wall + Params.bowl_seam_clearance + Params.bowl_seam_doubler_t"
    prefix = "BowlTop" if top else "BowlBottom"
    bodies = []
    for part, (y_lo, y_hi), y_e, inner in (
            ("SeamOwn", (-w, 0.0), ("-" + w_e, "0"), None),
            ("SeamLap", (0.0, w), ("0", w_e),
             ("BowlSeamGap2D", "Params.bowl_wall + Params.bowl_seam_clearance"))):
        bodies.append(_strip_body(doc, v, prefix + part, "BowlSeam2D", reach, "XY_Plane",
                                  (x_lo, x_hi, y_lo, y_hi), (x_e, y_e), 500.0,
                                  inner=inner))
    return bodies


_TIP = (lambda v: v["soundboard_end_x"] + v["bowl_tip_run"] + 10,
        "Params.soundboard_end_x + Params.bowl_tip_run + 10")
_BIG = (lambda v: v["soundboard_half"] + 10, "Params.soundboard_half + 10")


def _cut_rect(body, name, x, y, x_e, y_e):
    """Split layout: pocket `name` through the XY rectangle x × y, both ways."""
    sk = _sketch(body, name + "Shape", "XY_Plane")
    _rect(sk, x[0], x[1], y[0], y[1], x_e, y_e, "")
    cut = body.newObject("PartDesign::Pocket", name)
    cut.Profile = sk
    cut.Type = "Length"
    cut.SideType = "Symmetric"
    cut.Length = 500.0
    sk.Visibility = False


def _seam_cut(body, v, bass):
    """Split layout: pocket a bowl half to its side of y 0 (Bass keeps y < 0)."""
    big, tip = _BIG[0](v), _TIP[0](v)
    y = (0.0, big) if bass else (-big, 0.0)
    y_e = (("0", _BIG[1]) if bass else ("-(%s)" % _BIG[1], "0"))
    _cut_rect(body, "SeamCut", (-10.0, tip), y, ("-10", _TIP[1]), y_e)


def _whole_binder(doc, v, top, name):
    """Split layout: a document-level binder of the whole half "Bowl...Whole"
    (hidden helper, built first if missing): a helper body can be in only one
    Boolean, and a binder inside a body leaves the body's shape null."""
    prefix = "BowlTop" if top else "BowlBottom"
    whole = doc.getObject(prefix + "Whole")
    if whole is None:
        whole = (build_bowl_top if top else build_bowl_bottom)(
            doc, v, prefix + "Whole", bars=False)
        whole.Visibility = False
    binder = doc.addObject("PartDesign::SubShapeBinder", name)
    binder.Support = [(whole, [""])]
    binder.Visibility = False
    return binder


def build_bowl_piece(doc, v, top, side):
    """Split layout: add "Bowl{Bottom,Top}{Bass,Treble}", the whole half through
    a binder (`_whole_binder`) as its BaseFeature, cut to its side of y 0 (and, for
    Bowl-Top, to x < bowl_block_x: the neck block is its own part); the Bass piece
    then fuses its seam doubler."""
    prefix = "BowlTop" if top else "BowlBottom"
    body = doc.addObject("PartDesign::Body", prefix + side)
    body.BaseFeature = _whole_binder(doc, v, top, prefix + side + "Binder")
    _seam_cut(body, v, side == "Bass")
    if top:
        _cut_rect(body, "BlockCut", (v["bowl_block_x"], _TIP[0](v)),
                  (-_BIG[0](v), _BIG[0](v)), ("Params.bowl_block_x", _TIP[1]),
                  ("-(%s)" % _BIG[1], _BIG[1]))
    if side == "Bass":
        if doc.getObject(prefix + "SeamOwn") is None:
            build_bowl_seam_doublers(doc, v, top)
        fuse = body.newObject("PartDesign::Boolean", "SeamDoubler")
        fuse.Type = "Fuse"
        fuse.Group = [doc.getObject(prefix + "SeamOwn"), doc.getObject(prefix + "SeamLap")]
    doc.recompute()
    return body


def build_neck_block_spigot(doc, v):
    """Split layout: the hidden helper body "NeckBlockSpigot", a wall-following
    half-sleeve neck_block_spigot_t thick standing neck_block_clearance off the
    inner wall, x bowl_block_x − neck_block_spigot_len → bowl_block_x + 1 (into
    the solid block, so it fuses)."""
    x_lo = v["bowl_block_x"] - v["neck_block_spigot_len"]
    # full width, inside _keep_window's outer rectangle (an edge on it is degenerate)
    half, half_e = v["soundboard_half"] + 5, "Params.soundboard_half + 5"
    gap = "Params.bowl_wall + Params.neck_block_clearance"
    return _strip_body(doc, v, "NeckBlockSpigot", "NeckSpigot2D",
                       gap + " + Params.neck_block_spigot_t", "XY_Plane",
                       (x_lo, v["bowl_block_x"] + 1, -half, half),
                       (("Params.bowl_block_x - Params.neck_block_spigot_len",
                         "Params.bowl_block_x + 1"), ("-(%s)" % half_e, half_e)),
                       500.0, inner=("NeckSpigotGap2D", gap))


def build_neck_block(doc, v):
    """Split layout: add "NeckBlock", the whole Bowl-Top (with the neck socket)
    through a binder, cut to x ≥ bowl_block_x, with its spigot fused on."""
    body = doc.addObject("PartDesign::Body", "NeckBlock")
    body.BaseFeature = _whole_binder(doc, v, True, "NeckBlockBinder")
    _cut_rect(body, "BlockCut", (-10.0, v["bowl_block_x"]), (-_BIG[0](v), _BIG[0](v)),
              ("-10", "Params.bowl_block_x"), ("-(%s)" % _BIG[1], _BIG[1]))
    if doc.getObject("NeckBlockSpigot") is None:
        build_neck_block_spigot(doc, v)
    fuse = body.newObject("PartDesign::Boolean", "Spigot")
    fuse.Type = "Fuse"
    fuse.Group = [doc.getObject("NeckBlockSpigot")]
    doc.recompute()
    return body


def build_bowl_neck_tool(doc, v):
    """Add the hidden helper body "BowlNeckTool": the Neck through a document-level
    binder (its BaseFeature; a binder inside a body leaves the body's shape null),
    the tool of BowlTop's NeckCut."""
    binder = doc.addObject("PartDesign::SubShapeBinder", "BowlNeckBinder")
    binder.Support = [(doc.getObject("Neck"), [""])]
    binder.Visibility = False
    body = doc.addObject("PartDesign::Body", "BowlNeckTool")
    body.BaseFeature = binder
    body.Visibility = False
    return body


def build_bowl_bottom(doc, v, name="BowlBottom", bars=True):
    """Add the tail half (x 0 → bowl_split_x) with the lap-joint notches and the
    fused cross bars (unless `bars` is False, split layout) and wall lugs as `name`
    (default "BowlBottom")."""
    body, _ = _half_body(doc, v, name, False)
    tip_x = v["soundboard_end_x"] + v["bowl_tip_run"]
    s_trim = _sketch(body, "TrimShape", "XY_Plane")
    _trim_rect(s_trim, v, v["bowl_split_x"], tip_x + 5, "Params.bowl_split_x",
               "Params.soundboard_end_x + Params.bowl_tip_run + 5")
    trim = body.newObject("PartDesign::Pocket", "Trim")
    trim.Profile = s_trim
    trim.Type = "Length"
    trim.SideType = "Symmetric"
    trim.Length = 500.0
    s_trim.Visibility = False
    s_notch = _sketch(body, "NotchShape", "XZ_Plane")
    _notch_trap(s_notch, v)
    notch = body.newObject("PartDesign::Pocket", "Notch")
    notch.Profile = s_notch
    notch.Type = "Length"
    notch.SideType = "Symmetric"
    notch.Length = 2.0 * (v["soundboard_half"] + 10)
    notch.setExpression("Length", "2 * (Params.soundboard_half + 10)")
    s_notch.Visibility = False
    helpers = (("BowlBars", build_bowl_bars), ("BowlLugs", build_bowl_lugs)) if bars else (
        ("BowlLugs", build_bowl_lugs),)
    for helper, builder in helpers:
        if doc.getObject(helper) is None:
            builder(doc, v)
    inlay = body.newObject("PartDesign::Boolean", "Inlay")
    inlay.Type = "Fuse"
    inlay.Group = [doc.getObject(helper) for helper, _ in helpers]
    doc.recompute()
    return body


def build_bowl_top(doc, v, name="BowlTop", bars=True):
    """Add the neck half (bowl_split_x → tip) with the solid end block, the
    lap-joint tongue, the fused doubler strips, crown tab and cross bar (unless
    `bars` is False, split layout), and the neck socket as `name` (default
    "BowlTop")."""
    body, s_blk = _half_body(doc, v, name, True)
    s_trim = _sketch(body, "TrimShape", "XZ_Plane")
    _tongue_poly(s_trim, v)
    trim = body.newObject("PartDesign::Pocket", "Trim")
    trim.Profile = s_trim
    trim.Type = "Length"
    trim.SideType = "Symmetric"
    trim.Length = 2.0 * (v["soundboard_half"] + 10)
    trim.setExpression("Length", "2 * (Params.soundboard_half + 10)")
    s_blk.Visibility = False
    s_trim.Visibility = False
    helpers = [("BowlDoublers", build_bowl_doublers), ("BowlCrownTab", build_bowl_crown_tab)]
    if bars:
        helpers.append(("BowlTopBar", build_bowl_top_bar))
    for helper, builder in helpers:
        if doc.getObject(helper) is None:
            builder(doc, v)
    fuse = body.newObject("PartDesign::Boolean", "JointInlay")
    fuse.Type = "Fuse"
    fuse.Group = [doc.getObject(helper) for helper, _ in helpers]
    s_sock = _sketch(body, "SocketShape", "XY_Plane")
    _socket_prism(s_sock, v)
    _pocket_up(body, "Socket", s_sock,
               "Params.neck_base_z + Params.neck_height_heel + Params.bowl_neck_clear_roof")
    s_floor = _sketch(body, "SocketFloorShape", "XY_Plane")
    _socket_floor(s_floor, v)
    _pocket_up(body, "SocketFloor", s_floor, "Params.neck_base_z")
    if doc.getObject("BowlNeckTool") is None:
        build_bowl_neck_tool(doc, v)
    cut = body.newObject("PartDesign::Boolean", "NeckCut")
    cut.Type = "Cut"
    cut.Group = [doc.getObject("BowlNeckTool")]
    doc.recompute()
    return body
