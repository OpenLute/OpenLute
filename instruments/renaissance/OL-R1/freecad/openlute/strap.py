"""Strap handle builder: a PartDesign body driven by `Params`.

Geometry (docs/strap-spec.md): a plate on the tail (x 0, back flat) with a post out
to x −strap_length, a strap slot through the post in Y. Every rounded edge in the
reference meets its neighbours in a sharp mitre (no corner blends), so the part is
exactly the intersection of two prisms: the top-view outline padded in Z
(`_outline`, XY) and the side-view outline (`_outline`, XZ) kept by pocketing
everything else. Likewise the slot is the intersection of its top-view and
end-view outlines, built in the hidden helper body "StrapSlotTool" and cut by a
Boolean.

Every sketch dimension is an expression on `Params`, and every sketch is fully
constrained.
"""
import math

from . import fc  # noqa: F401  (puts FreeCAD on sys.path)
import Part
import Sketcher

from .bowl import _rect
from .sketch import ORIGIN, V, V_AXIS, dim as _dim, sketch as _sketch

SIDE = {"+": "_pos", "-": "_neg"}  # constraint-name suffixes


def _arc(sk, cx, cy, r, a1, a2):
    """Arc counter-clockwise from a1 to a2 (degrees): point 1 at a1, 2 at a2."""
    circle = Part.Circle(V(cx, cy, 0), V(0, 0, 1), r)
    return sk.addGeometry(Part.ArcOfCircle(circle, math.radians(a1), math.radians(a2)))


def _line(sk, p, q):
    return sk.addGeometry(Part.LineSegment(V(*p, 0), V(*q, 0)))


def _outline(sk, v, half, c, half_e, c_e, post_e):
    """Plate-and-post outline (u = X, w across, centred on w = c): the back line on
    x 0 from c − half to c + half; full rounds of radius strap_plate_t on the plate's
    outer edges; concave strap_neck_r fillets down to the post sides at
    c ± (half − strap_plate_t − strap_neck_r); post out to x −strap_length, its end
    rounded strap_end_r. `post_e` is the post half width's Params alias."""
    C = Sketcher.Constraint
    t, n, e, L = v["strap_plate_t"], v["strap_neck_r"], v["strap_end_r"], v["strap_length"]
    p = half - t - n
    g = {}
    g["back"] = _line(sk, (0, c - half), (0, c + half))
    g["e+"] = _arc(sk, 0, c + half - t, t, 90, 180)
    g["n+"] = _arc(sk, -t - n, c + half - t, n, 270, 360)
    g["s+"] = _line(sk, (-t - n, c + p), (-L + e, c + p))
    g["t+"] = _arc(sk, -L + e, c + p - e, e, 90, 180)
    g["end"] = _line(sk, (-L, c + p - e), (-L, c - p + e))
    g["t-"] = _arc(sk, -L + e, c - p + e, e, 180, 270)
    g["s-"] = _line(sk, (-L + e, c - p), (-t - n, c - p))
    g["n-"] = _arc(sk, -t - n, c - half + t, n, 0, 90)
    g["e-"] = _arc(sk, 0, c - half + t, t, 180, 270)
    sk.addConstraint(C("Coincident", g["back"], 2, g["e+"], 1))
    for a, pa, b, pb in (("e+", 2, "n+", 2), ("n+", 1, "s+", 1), ("s+", 2, "t+", 1),
                         ("t+", 2, "end", 1), ("end", 2, "t-", 1), ("t-", 2, "s-", 1),
                         ("s-", 2, "n-", 2), ("n-", 1, "e-", 1)):
        sk.addConstraint(C("Tangent", g[a], pa, g[b], pb))
    sk.addConstraint(C("Coincident", g["e-"], 2, g["back"], 1))
    for k in ("back", "end"):
        sk.addConstraint(C("Vertical", g[k]))
    for k in ("s+", "s-"):
        sk.addConstraint(C("Horizontal", g[k]))
    name = sk.Name
    _dim(sk, C("Radius", g["e+"], t), name + "_edge_r", "Params.strap_plate_t")
    _dim(sk, C("Radius", g["n+"], n), name + "_neck_r", "Params.strap_neck_r")
    _dim(sk, C("Radius", g["t+"], e), name + "_end_r", "Params.strap_end_r")
    for k in ("e", "n", "t"):
        sk.addConstraint(C("Equal", g[k + "+"], g[k + "-"]))
    sk.addConstraint(C("PointOnObject", g["back"], 1, V_AXIS))
    _dim(sk, C("DistanceY", *ORIGIN, g["back"], 2, c + half), name + "_hi",
         "%s + %s" % (c_e, half_e))
    _dim(sk, C("DistanceY", *ORIGIN, g["back"], 1, c - half), name + "_lo",
         "%s - %s" % (c_e, half_e))
    for s in "+-":
        sk.addConstraint(C("PointOnObject", g["e" + s], 3, V_AXIS))
    # Each fillet can roll around its edge round; at the reference that roll moves
    # its centre in w only, so the post sides' w (not the fillet centre's x) pin it.
    _dim(sk, C("DistanceY", *ORIGIN, g["s+"], 1, c + p), name + "_post_hi",
         "%s + %s" % (c_e, post_e))
    _dim(sk, C("DistanceY", *ORIGIN, g["s-"], 1, c - p), name + "_post_lo",
         "%s - %s" % (c_e, post_e))
    _dim(sk, C("DistanceX", *ORIGIN, g["end"], 1, -L), name + "_len",
         "-(Params.strap_length)")
    return g


def _slot_top(sk, v):
    """Slot, top view (XY): walls x −strap_slot_near and −strap_slot_far, each
    meeting the post sides in a strap_slot_r_x round. On the near side the round is
    tangent to the plate-post fillet (construction circles); beyond the post sides
    the region runs out to the fillet centres, off the part."""
    C = Sketcher.Constraint
    t, n, half = v["strap_plate_t"], v["strap_neck_r"], v["strap_half_width"]
    a, b, m = v["strap_slot_near"], v["strap_slot_far"], v["strap_slot_r_x"]
    p, fy, fx = half - t - n, half - t, -t - n
    # near-side round: centre (−a + m, yk), tangent externally to the fillet circle
    yk = fy - math.sqrt((n + m) ** 2 - (fx - (-a + m)) ** 2)
    ang = math.degrees(math.atan2(fy - yk, fx - (-a + m)))  # toward the fillet centre
    tx, ty = -a + m + m * math.cos(math.radians(ang)), yk + m * math.sin(math.radians(ang))
    g = {}
    g["near"] = _line(sk, (-a, -yk), (-a, yk))
    g["k+"] = _arc(sk, -a + m, yk, m, ang, 180)
    g["c+"] = _line(sk, (tx, ty), (fx, fy))
    g["d+"] = _line(sk, (fx, fy), (-b - m, fy))
    g["f+"] = _line(sk, (-b - m, fy), (-b - m, p))
    g["m+"] = _arc(sk, -b - m, p - m, m, 0, 90)
    g["far"] = _line(sk, (-b, p - m), (-b, -p + m))
    g["m-"] = _arc(sk, -b - m, -p + m, m, 270, 360)
    g["f-"] = _line(sk, (-b - m, -p), (-b - m, -fy))
    g["d-"] = _line(sk, (-b - m, -fy), (fx, -fy))
    g["c-"] = _line(sk, (fx, -fy), (tx, -ty))
    g["k-"] = _arc(sk, -a + m, -yk, m, 180, 360 - ang)
    g["fil+"] = sk.addGeometry(Part.Circle(V(fx, fy, 0), V(0, 0, 1), n), True)
    g["fil-"] = sk.addGeometry(Part.Circle(V(fx, -fy, 0), V(0, 0, 1), n), True)
    for x, px, y, py in (("near", 2, "k+", 2), ("m+", 1, "far", 1), ("far", 2, "m-", 2),
                         ("k-", 1, "near", 1)):
        sk.addConstraint(C("Tangent", g[x], px, g[y], py))
    for x, px, y, py in (("k+", 1, "c+", 1), ("c+", 2, "d+", 1), ("d+", 2, "f+", 1),
                         ("f+", 2, "m+", 2), ("m-", 1, "f-", 1), ("f-", 2, "d-", 1),
                         ("d-", 2, "c-", 1), ("c-", 2, "k-", 2),
                         ("c+", 2, "fil+", 3), ("c-", 1, "fil-", 3)):
        sk.addConstraint(C("Coincident", g[x], px, g[y], py))
    sk.addConstraint(C("Tangent", g["k+"], 1, g["fil+"]))
    sk.addConstraint(C("Tangent", g["k-"], 2, g["fil-"]))
    for k in ("near", "far", "f+", "f-"):
        sk.addConstraint(C("Vertical", g[k]))
    for k in ("d+", "d-"):
        sk.addConstraint(C("Horizontal", g[k]))
    N = sk.Name
    _dim(sk, C("Radius", g["fil+"], n), N + "_fil_r", "Params.strap_neck_r")
    sk.addConstraint(C("Equal", g["fil+"], g["fil-"]))
    _dim(sk, C("Radius", g["k+"], m), N + "_r", "Params.strap_slot_r_x")
    for k in ("k-", "m+", "m-"):
        sk.addConstraint(C("Equal", g["k+"], g[k]))
    fx_e = "-(Params.strap_plate_t + Params.strap_neck_r)"
    fy_e = "Params.strap_half_width - Params.strap_plate_t"
    p_e = "Params.strap_post_half_w"
    for s, sgn in (("+", ""), ("-", "-")):
        _dim(sk, C("DistanceX", *ORIGIN, g["fil" + s], 3, fx), N + "_fil_x" + SIDE[s], fx_e)
        _dim(sk, C("DistanceY", *ORIGIN, g["fil" + s], 3, fy if s == "+" else -fy),
             N + "_fil_y" + SIDE[s], "%s(%s)" % (sgn, fy_e))
        _dim(sk, C("DistanceX", *ORIGIN, g["f" + s], 1, -b - m), N + "_fx" + SIDE[s],
             "-(Params.strap_slot_far + Params.strap_slot_r_x)")
    _dim(sk, C("DistanceY", *ORIGIN, g["far"], 1, p - m), N + "_gy_pos",
         "%s - Params.strap_slot_r_x" % p_e)
    _dim(sk, C("DistanceY", *ORIGIN, g["far"], 2, -p + m), N + "_gy_neg",
         "-(%s - Params.strap_slot_r_x)" % p_e)
    _dim(sk, C("DistanceX", *ORIGIN, g["near"], 1, -a), N + "_near",
         "-(Params.strap_slot_near)")
    _dim(sk, C("DistanceX", *ORIGIN, g["far"], 1, -b), N + "_far",
         "-(Params.strap_slot_far)")


def _slot_end(sk, v):
    """Slot, end view (YZ, u = Y, w = Z), as the inner loop of a keep-only window:
    z strap_z ∓ strap_slot_half_h, its top and bottom meeting the post sides
    (|y| = post half width) in strap_slot_r_z rounds; beyond the post sides it is
    open the plate's full height (+1), out to |y| strap_half_width + 1."""
    C = Sketcher.Constraint
    c, sz, q = v["strap_z"], v["strap_slot_half_h"], v["strap_slot_r_z"]
    W, H = v["strap_half_width"] + 1, v["strap_half_height"] + 1
    p = v["strap_post_half_w"]
    g = {}
    g["bot"] = _line(sk, (-(p - q), c - sz), (p - q, c - sz))
    g["q1"] = _arc(sk, p - q, c - sz - q, q, 0, 90)
    g["r1"] = _line(sk, (p, c - sz - q), (p, c - H))
    g["r2"] = _line(sk, (p, c - H), (W, c - H))
    g["r3"] = _line(sk, (W, c - H), (W, c + H))
    g["r4"] = _line(sk, (W, c + H), (p, c + H))
    g["r5"] = _line(sk, (p, c + H), (p, c + sz + q))
    g["q2"] = _arc(sk, p - q, c + sz + q, q, 270, 360)
    g["top"] = _line(sk, (p - q, c + sz), (-(p - q), c + sz))
    g["q3"] = _arc(sk, -(p - q), c + sz + q, q, 180, 270)
    g["r6"] = _line(sk, (-p, c + sz + q), (-p, c + H))
    g["r7"] = _line(sk, (-p, c + H), (-W, c + H))
    g["r8"] = _line(sk, (-W, c + H), (-W, c - H))
    g["r9"] = _line(sk, (-W, c - H), (-p, c - H))
    g["r10"] = _line(sk, (-p, c - H), (-p, c - sz - q))
    g["q4"] = _arc(sk, -(p - q), c - sz - q, q, 90, 180)
    for x, px, y, py in (("bot", 2, "q1", 2), ("q1", 1, "r1", 1), ("r5", 2, "q2", 2),
                         ("q2", 1, "top", 1), ("top", 2, "q3", 2), ("q3", 1, "r6", 1),
                         ("r10", 2, "q4", 2), ("q4", 1, "bot", 1)):
        sk.addConstraint(C("Tangent", g[x], px, g[y], py))
    for x, y in (("r1", "r2"), ("r2", "r3"), ("r3", "r4"), ("r4", "r5"), ("r6", "r7"),
                 ("r7", "r8"), ("r8", "r9"), ("r9", "r10")):
        sk.addConstraint(C("Coincident", g[x], 2, g[y], 1))
    for k in ("bot", "top", "r2", "r4", "r7", "r9"):
        sk.addConstraint(C("Horizontal", g[k]))
    for k in ("r1", "r3", "r5", "r6", "r8", "r10"):
        sk.addConstraint(C("Vertical", g[k]))
    N = sk.Name
    _dim(sk, C("Radius", g["q1"], q), N + "_r", "Params.strap_slot_r_z")
    for k in ("q2", "q3", "q4"):
        sk.addConstraint(C("Equal", g["q1"], g[k]))
    c_e, sz_e = "Params.strap_z", "Params.strap_slot_half_h"
    H_e = "Params.strap_half_height + 1"
    W_e = "Params.strap_half_width + 1"
    p_e = "Params.strap_post_half_w"
    _dim(sk, C("DistanceY", *ORIGIN, g["bot"], 1, c - sz), N + "_lo", "%s - %s" % (c_e, sz_e))
    _dim(sk, C("DistanceY", *ORIGIN, g["top"], 1, c + sz), N + "_hi", "%s + %s" % (c_e, sz_e))
    for k, val, expr in (("r1", p, p_e), ("r5", p, p_e), ("r6", -p, "-(%s)" % p_e),
                         ("r10", -p, "-(%s)" % p_e), ("r3", W, W_e),
                         ("r8", -W, "-(%s)" % W_e)):
        _dim(sk, C("DistanceX", *ORIGIN, g[k], 1, val), N + "_" + k, expr)
    for k, val, expr in (("r2", c - H, "%s - (%s)" % (c_e, H_e)),
                         ("r4", c + H, "%s + %s" % (c_e, H_e)),
                         ("r7", c + H, "%s + %s" % (c_e, H_e)),
                         ("r9", c - H, "%s - (%s)" % (c_e, H_e))):
        _dim(sk, C("DistanceY", *ORIGIN, g[k], 1, val), N + "_" + k, expr)


def _pad_up(body, name, profile, length_expr):
    pad = body.newObject("PartDesign::Pad", name)
    pad.Profile = profile
    pad.Type = "Length"
    pad.setExpression("Length", length_expr)
    profile.Visibility = False
    return pad


def _pocket_through(body, name, profile, length_expr):
    pocket = body.newObject("PartDesign::Pocket", name)
    pocket.Profile = profile
    pocket.Type = "Length"
    pocket.SideType = "Symmetric"
    pocket.setExpression("Length", length_expr)
    profile.Visibility = False
    return pocket


TOP_E = "Params.strap_z + Params.strap_half_height + 1"


def build_strap_slot_tool(doc, v):
    """Add the hidden helper body "StrapSlotTool": the slot's top-view outline padded
    up, kept only inside its end-view outline."""
    body = doc.addObject("PartDesign::Body", "StrapSlotTool")
    sk = _sketch(body, "SlotTopShape", "XY_Plane")
    _slot_top(sk, v)
    _pad_up(body, "SlotTop", sk, TOP_E)
    sk = _sketch(body, "SlotEndShape", "YZ_Plane")
    big = v["strap_half_width"] + 5
    zb = v["strap_z"] + v["strap_half_height"] + 5
    _rect(sk, -big, big, -5, zb, ("-(Params.strap_half_width + 5)",
                                  "Params.strap_half_width + 5"),
          ("-5", "Params.strap_z + Params.strap_half_height + 5"), "_out")
    _slot_end(sk, v)
    _pocket_through(body, "SlotEnd", sk, "2 * (Params.strap_length + 5)")
    body.Visibility = False
    return body


def build_strap_handle(doc, v):
    """Add the body "StrapHandle": top-view outline padded up, kept inside the
    side-view outline, the slot cut out by StrapSlotTool."""
    body = doc.addObject("PartDesign::Body", "StrapHandle")
    sk = _sketch(body, "TopShape", "XY_Plane")
    _outline(sk, v, v["strap_half_width"], 0.0, "Params.strap_half_width", "0",
             "Params.strap_post_half_w")
    _pad_up(body, "Top", sk, TOP_E)
    sk = _sketch(body, "SideShape", "XZ_Plane")
    L = v["strap_length"]
    zb = v["strap_z"] + v["strap_half_height"] + 5
    _rect(sk, -L - 5, 5, -5, zb, ("-(Params.strap_length + 5)", "5"),
          ("-5", "Params.strap_z + Params.strap_half_height + 5"), "_out")
    _outline(sk, v, v["strap_half_height"], v["strap_z"],
             "Params.strap_half_height", "Params.strap_z", "Params.strap_post_half_h")
    _pocket_through(body, "Side", sk, "2 * (Params.strap_half_width + 5)")
    tool = doc.getObject("StrapSlotTool") or build_strap_slot_tool(doc, v)
    cut = body.newObject("PartDesign::Boolean", "Slot")
    cut.Type = "Cut"
    cut.Group = [tool]
    return body
