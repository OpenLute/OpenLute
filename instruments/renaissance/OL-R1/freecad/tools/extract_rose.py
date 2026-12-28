"""Extract the rose hole outlines from the Fusion STEP export into openlute/rose.json.

Run with plain python (Part only, no Mesh):
    python3 tools/extract_rose.py lute-step/SndBrd-Top.step
Writes each hole (inner wire of the playing face, z 0) as a closed list of segments,
coordinates in mm relative to the rose centre (ROSE_X, 0): a line is 2 points, a
cubic Bezier 4 (every outline edge in the export is one or the other).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from openlute import fc  # noqa: E402,F401  (puts FreeCAD on sys.path)
import Part  # noqa: E402

ROSE_X = 260.0  # rose centre; the hole pattern spans x 218.38 → 301.57
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "openlute", "rose.json")


def pt(v):
    return [round(v.x - ROSE_X, 4), round(v.y, 4)]


def segment(edge):
    c = edge.Curve
    if isinstance(c, Part.Line):
        return [pt(edge.Vertexes[0].Point), pt(edge.Vertexes[-1].Point)]
    if (isinstance(c, Part.BSplineCurve) and c.Degree == 3 and c.NbPoles == 4
            and not c.isRational()):
        poles = c.getPoles()
        if edge.Orientation == "Reversed":
            poles.reverse()
        return [pt(p) for p in poles]
    raise ValueError("unexpected rose edge: %s" % type(c).__name__)


def main(step_path):
    shape = Part.read(step_path)
    face = next(f for f in shape.Faces if isinstance(f.Surface, Part.Plane)
                and f.BoundBox.ZLength < 1e-6 and abs(f.BoundBox.ZMax) < 1e-6)
    holes = []
    for w in face.Wires:
        if w.isSame(face.OuterWire):
            continue
        holes.append([segment(e) for e in Part.Wire(Part.__sortEdges__(w.Edges)).OrderedEdges])
    holes.sort(key=lambda h: (h[0][0][0], h[0][0][1]))
    radius = max(math.hypot(p.x - ROSE_X, p.y) for w in face.Wires
                 if not w.isSame(face.OuterWire) for e in w.Edges for p in e.discretize(50))
    with open(OUT, "w") as f:
        json.dump({"source": os.path.basename(step_path), "centre_x": ROSE_X,
                   "diameter": round(2 * radius, 3), "holes": holes}, f, separators=(",", ":"))
    print("%d holes, diameter %.3f -> %s" % (len(holes), 2 * radius, OUT))


if __name__ == "__main__":
    main(sys.argv[1])
