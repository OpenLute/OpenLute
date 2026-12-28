"""Shared helpers for building constrained, Params-driven sketches in a PartDesign body."""
from . import fc  # noqa: F401  (puts FreeCAD on sys.path)
import FreeCAD as App

V = App.Vector
ORIGIN = (-1, 1)  # sketch root point
H_AXIS = -1
V_AXIS = -2


def origin_feature(body, role):
    return next(f for f in body.Origin.OriginFeatures if f.Role == role)


def sketch(body, name, plane, offset_expr=None):
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(origin_feature(body, plane), "")]
    sk.MapMode = "FlatFace"
    if offset_expr:
        sk.setExpression(".AttachmentOffset.Base.z", offset_expr)
    return sk


def dim(sk, constraint, name, expr):
    """Add a dimensional constraint, name it, and bind it to an expression."""
    i = sk.addConstraint(constraint)
    sk.renameConstraint(i, name)
    sk.setExpression("Constraints." + name, expr)
    return i
