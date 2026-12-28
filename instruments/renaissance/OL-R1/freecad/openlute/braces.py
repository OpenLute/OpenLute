"""Soundboard brace and connector builders: PartDesign bodies driven by `Params`.

Geometry (docs/braces-spec.md): each brace is a prism `brace_thickness` thick of a
trapezoid in its length–height plane (base L on z 0, height `brace_height`, both ends
sloped by `brace_end_run`), placed at (`_x`, `_y`) rotated `_angle` from +X about Z.
The connector is a bar across the soundboard joint with a step under its top half.

Every sketch dimension is an expression on `Params`, and every sketch is fully
constrained.
"""
from . import fc  # noqa: F401  (puts FreeCAD on sys.path)
import FreeCAD as App
import Part
import Sketcher

from .sketch import ORIGIN, V, V_AXIS, dim as _dim, sketch as _sketch


def _trapezoid(sk, L, run, h, L_e, run_e, h_e):
    """Closed brace section (XZ sketch, u = X, v = Z): base from -L/2 to L/2 on z 0,
    top from -L/2 + run to L/2 - run at z h."""
    C = Sketcher.Constraint
    base = sk.addGeometry(Part.LineSegment(V(-L / 2, 0, 0), V(L / 2, 0, 0)))
    right = sk.addGeometry(Part.LineSegment(V(L / 2, 0, 0), V(L / 2 - run, h, 0)))
    top = sk.addGeometry(Part.LineSegment(V(L / 2 - run, h, 0), V(-L / 2 + run, h, 0)))
    left = sk.addGeometry(Part.LineSegment(V(-L / 2 + run, h, 0), V(-L / 2, 0, 0)))
    sk.addConstraint(C("Coincident", base, 2, right, 1))
    sk.addConstraint(C("Coincident", right, 2, top, 1))
    sk.addConstraint(C("Coincident", top, 2, left, 1))
    sk.addConstraint(C("Coincident", left, 2, base, 1))
    sk.addConstraint(C("Symmetric", base, 1, base, 2, V_AXIS))
    sk.addConstraint(C("Symmetric", top, 1, top, 2, V_AXIS))
    _dim(sk, C("Distance", base, L), sk.Name + "_L", L_e)
    # (the left end's run is implied by the two Symmetric constraints)
    _dim(sk, C("DistanceX", top, 1, base, 2, run), sk.Name + "_run", run_e)
    _dim(sk, C("DistanceY", *ORIGIN, base, 1, 0), sk.Name + "_z0", "0")
    _dim(sk, C("DistanceY", base, 1, top, 1, h), sk.Name + "_h", h_e)


def build_brace(doc, v, prefix, name):
    """Add the brace body `name` to `doc`, placed and rotated from Params."""
    body = doc.addObject("PartDesign::Body", name)
    L = v[prefix + "_length"]
    run, h = v["brace_end_run"], v["brace_height"]

    sk = _sketch(body, "Section", "XZ_Plane")
    _trapezoid(sk, L, run, h, "Params.%s_length" % prefix,
               "Params.brace_end_run", "Params.brace_height")

    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.SideType = "Symmetric"
    pad.setExpression(".Length", "Params.brace_thickness")

    x, y = v[prefix + "_x"], v[prefix + "_y"]
    angle = v[prefix + "_angle"]
    body.Placement = App.Placement(App.Vector(x, y, 0),
                                   App.Rotation(App.Vector(0, 0, 1), angle))
    body.setExpression(".Placement.Base.x", "Params.%s_x" % prefix)
    body.setExpression(".Placement.Base.y", "Params.%s_y" % prefix)
    body.setExpression(".Placement.Rotation.Angle", "Params.%s_angle" % prefix)

    sk.Visibility = False
    return body


def build_bottom_brace1(doc, v):
    return build_brace(doc, v, "bottom_brace1", "BottomBrace1")


def build_bottom_brace2(doc, v):
    return build_brace(doc, v, "bottom_brace2", "BottomBrace2")


def build_bottom_brace3(doc, v):
    return build_brace(doc, v, "bottom_brace3", "BottomBrace3")


def build_bottom_brace4(doc, v):
    return build_brace(doc, v, "bottom_brace4", "BottomBrace4")


def build_top_brace1(doc, v):
    return build_brace(doc, v, "top_brace1", "TopBrace1")


def build_top_brace2(doc, v):
    return build_brace(doc, v, "top_brace2", "TopBrace2")


def build_connector(doc, v):
    """Add the SoundboardConnector body to `doc` (docs/braces-spec.md, "Connector")."""
    body = doc.addObject("PartDesign::Body", "SoundboardConnector")
    C = Sketcher.Constraint
    split = v["soundboard_split_x"]
    w, step, h = v["connector_width"], v["connector_step"], v["connector_height"]

    sk = _sketch(body, "Section", "XZ_Plane")
    lo, hi = split - w / 2, split + w / 2
    g = [sk.addGeometry(Part.LineSegment(V(a, b, 0), V(c, d, 0))) for a, b, c, d in (
        (lo, 0, split, 0), (split, 0, split, step), (split, step, hi, step),
        (hi, step, hi, h), (hi, h, lo, h), (lo, h, lo, 0))]
    for i in range(6):
        sk.addConstraint(C("Coincident", g[i], 2, g[(i + 1) % 6], 1))
    for i, kind in enumerate(("Horizontal", "Vertical", "Horizontal", "Vertical",
                              "Horizontal", "Vertical")):
        sk.addConstraint(C(kind, g[i]))
    _dim(sk, C("DistanceX", *ORIGIN, g[0], 1, lo), sk.Name + "_x_lo",
         "Params.soundboard_split_x - Params.connector_width / 2")
    _dim(sk, C("DistanceX", *ORIGIN, g[1], 1, split), sk.Name + "_split",
         "Params.soundboard_split_x")
    _dim(sk, C("DistanceX", g[0], 1, g[3], 1, w), sk.Name + "_width",
         "Params.connector_width")
    _dim(sk, C("DistanceY", *ORIGIN, g[0], 1, 0), sk.Name + "_z0", "0")
    _dim(sk, C("DistanceY", *ORIGIN, g[2], 1, step), sk.Name + "_step",
         "Params.connector_step")
    _dim(sk, C("DistanceY", *ORIGIN, g[5], 1, h), sk.Name + "_h",
         "Params.connector_height")

    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.SideType = "Symmetric"
    pad.setExpression(".Length", "Params.connector_length")

    sk.Visibility = False
    return body
