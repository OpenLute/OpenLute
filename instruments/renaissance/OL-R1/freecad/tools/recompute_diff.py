#!/usr/bin/env python3
"""Find where a set_params recompute diverges from a fresh build.

`build({"body_width": 320.76})` is structurally clean, but `build()` followed
by `set_params(doc, {"body_width": 320.76})` reports
`overlap BowlBottom BowlTop 21054.800`; something in the bowl doesn't follow
the Params sheet on recompute. Build A = build(overrides). Build B = build()
then set_params(B, overrides). For each named body walk body.Group in order
and compare the same-named objects in A and B: isNull, Volume (relative
difference over 1e-6) and the six BoundBox values (over 0.001 mm). For a
sketch whose shape differs, print the constraints whose Value differs and
whether each is bound by an expression; for a non-sketch feature that differs
while all its inputs agree, print the differing numeric/vector/placement
properties.

    python3 tools/recompute_diff.py [--set alias=value ...]
                                    [--bodies BowlBottom,BowlTop]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openlute import fc  # noqa: F401
import FreeCAD as App

from openlute.document import build, set_params

VOL_REL = 1e-6   # relative Shape.Volume difference that counts
BOX_ABS = 1e-3   # mm BoundBox / property difference that counts
NUM_REL = 1e-9   # relative share of the property tolerance
ANG_ABS = 1e-6   # rad rotation difference that counts


def _volume_differs(a, b):
    return abs(a - b) > VOL_REL * max(abs(a), abs(b))


def _values_differ(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) > BOX_ABS + NUM_REL * max(abs(a), abs(b))
    return a != b


def _vectors_differ(va, vb):
    return any(abs(getattr(va, c) - getattr(vb, c)) > BOX_ABS for c in "xyz")


def _rotations_differ(ra, rb):
    if abs(ra.Angle) < ANG_ABS or abs(rb.Angle) < ANG_ABS:
        return abs(ra.Angle - rb.Angle) > ANG_ABS
    return abs(ra.Angle - rb.Angle) > ANG_ABS or _vectors_differ(ra.Axis, rb.Axis)


def _shape_of(obj):
    try:
        return obj.Shape
    except Exception:
        return None


def shape_differences(sa, sb):
    """Differences between two shapes; [] means they agree."""
    if sa.isNull() != sb.isNull():
        return ["isNull A=%s B=%s" % (sa.isNull(), sb.isNull())]
    if sa.isNull():
        return []
    out = []
    if _volume_differs(sa.Volume, sb.Volume):
        out.append("Volume A=%.3f B=%.3f" % (sa.Volume, sb.Volume))
    for corner in ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax"):
        a, b = getattr(sa.BoundBox, corner), getattr(sb.BoundBox, corner)
        if abs(a - b) > BOX_ABS:
            out.append("%s A=%.3f B=%.3f" % (corner, a, b))
    return out


def _has_bound_expression(sketch, cname):
    return any(".Constraints." + cname in path for path, _expr in sketch.ExpressionEngine)


def _fmt_value(v):
    return "%.6g" % v if isinstance(v, float) else repr(v)


def sketch_constraint_differences(sa, sb):
    out = []
    na, nb = len(sa.Constraints), len(sb.Constraints)
    if na != nb:
        out.append("    constraint count: A=%d B=%d" % (na, nb))
    for i in range(min(na, nb)):
        ca, cb = sa.Constraints[i], sb.Constraints[i]
        va, vb = getattr(ca, "Value", None), getattr(cb, "Value", None)
        if ca.Name != cb.Name or ca.Type != cb.Type or _values_differ(va, vb):
            expr = None
            for sketch, cname in ((sa, ca.Name), (sb, cb.Name)):
                for path, formula in sketch.ExpressionEngine:
                    if ".Constraints." + cname in path:
                        expr = formula
            out.append("    constraint %d %s %s: A=%s B=%s expression=%s"
                       % (i, ca.Name or "(unnamed)", ca.Type,
                          _fmt_value(va), _fmt_value(vb), expr if expr else "none"))
    return out


def _scalar(v):
    """Float value of a plain number or of a FreeCAD Quantity (Length, Angle,
    ... in FreeCAD 1.1 those properties read back as App.Units.Quantity), or
    None if `v` is neither."""
    if isinstance(v, bool):
        return None
    if isinstance(v, App.Units.Quantity):
        return v.Value
    if isinstance(v, (int, float)):
        return v
    return None


def property_differences(a, b):
    out = []
    for prop in a.PropertiesList:
        if prop in ("Shape", "Label"):
            continue
        va, vb = getattr(a, prop, None), getattr(b, prop, None)
        na, nb = _scalar(va), _scalar(vb)
        if na is not None and nb is not None:
            if _values_differ(na, nb):
                out.append("    %s: A=%r B=%r" % (prop, va, vb))
        elif isinstance(va, App.Vector) and isinstance(vb, App.Vector):
            if _vectors_differ(va, vb):
                out.append("    %s: A=%s B=%s" % (prop, va, vb))
        elif isinstance(va, App.Placement) and isinstance(vb, App.Placement):
            if _vectors_differ(va.Base, vb.Base) or _rotations_differ(va.Rotation, vb.Rotation):
                out.append("    %s: A=%s B=%s" % (prop, va, vb))
    return out


def compare_body(doc_a, doc_b, name):
    print("== %s ==" % name)
    body_a, body_b = doc_a.getObject(name), doc_b.getObject(name)
    if body_a is None or body_b is None:
        print("  body missing: in A=%s in B=%s" % (body_a is not None, body_b is not None))
        return
    tip = body_a.Tip
    diffs = {}
    for obj in body_a.Group:
        other = doc_b.getObject(obj.Name)
        if other is None:
            diffs[obj.Name] = ["missing in B"]
            print("  %s (%s): missing in B" % (obj.Name, obj.TypeId))
            continue
        if not (hasattr(obj, "Shape") and hasattr(other, "Shape")):
            continue
        sa, sb = _shape_of(obj), _shape_of(other)
        if sa is None or sb is None:
            diffs[obj.Name] = ["Shape unavailable"]
            print("  %s (%s): Shape unavailable (A=%s B=%s)"
                  % (obj.Name, obj.TypeId, sa is not None, sb is not None))
            continue
        d = shape_differences(sa, sb)
        diffs[obj.Name] = d
        print("  %s (%s): %s"
              % (obj.Name, obj.TypeId, "same" if not d else "differs: " + "; ".join(d)))
        if not d:
            continue
        if obj.TypeId == "Sketcher::SketchObject":
            for line in sketch_constraint_differences(obj, other):
                print(line)
        else:
            stale = [dep.Name for dep in obj.OutList if diffs.get(dep.Name)]
            if stale:
                print("    inputs already differ: %s" % ", ".join(stale))
            else:
                print("    all inputs same; properties that differ:")
                for line in property_differences(obj, other):
                    print(line)
    tip_name = tip.Name if tip is not None else None
    if not any(diffs.get(o.Name) for o in body_a.Group if o.Name != tip_name):
        print("  nothing differs before the Tip (%s); see its line above" % tip_name)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--set", action="append", metavar="ALIAS=VALUE", default=[],
                    help="parameter override applied in both builds "
                         "(repeatable; default body_width=320.76)")
    ap.add_argument("--bodies", default="BowlBottom,BowlTop",
                    help="comma-separated body names to compare")
    args = ap.parse_args(argv)
    overrides = {}
    for item in args.set:
        alias, sep, value = item.partition("=")
        if not sep:
            ap.error("--set needs alias=value, got %r" % item)
        overrides[alias] = float(value)
    if not overrides:
        overrides = {"body_width": 320.76}
    bodies = [b.strip() for b in args.bodies.split(",") if b.strip()]

    doc_a = build(overrides, name="RecomputeDiffFresh")
    doc_b = build(name="RecomputeDiffRecompute")
    set_params(doc_b, overrides)
    print("A = build(%r), B = build() + set_params(%r)" % (overrides, overrides))
    try:
        for name in bodies:
            compare_body(doc_a, doc_b, name)
    finally:
        App.closeDocument(doc_a.Name)
        App.closeDocument(doc_b.Name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
