"""Compare local Fusion STEP exports against OpenLute printable STLs.

Run with FreeCAD's interpreter:
    STEP_DIR=... STL_DIR=... freecadcmd tools/compare_step_stl.py
Prints volume (mm^3) and bounding box (mm) for each STEP/STL pair.
"""
import glob
import os


def fmt_box(b):
    return "x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]" % (
        b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)


def step_summary(shape):
    """(volume, tight bounding box) of a BREP shape.

    `Shape.BoundBox` can include B-spline control points, which made the bowl and
    SndBrd-Top boxes look larger than the STLs; `optimalBoundingBox` doesn't.
    """
    return shape.Volume, shape.optimalBoundingBox()


def main():
    import Mesh  # only under freecadcmd: importing Mesh in plain python segfaults
    import Part

    step_dir = os.environ["STEP_DIR"]
    stl_dir = os.environ["STL_DIR"]
    for step_path in sorted(glob.glob(os.path.join(step_dir, "*.step"))):
        name = os.path.basename(step_path)[:-5]
        # Upstream STL names use "Top-Brace" where the STEP exports use "Top Brace".
        stl_path = os.path.join(stl_dir,
                                "OL_R1_" + name.replace("Top Brace", "Top-Brace") + ".stl")
        volume, box = step_summary(Part.read(step_path))
        print("%-18s STEP vol=%10.1f %s" % (name, volume, fmt_box(box)))
        if os.path.exists(stl_path):
            mesh = Mesh.Mesh(stl_path)
            print("%-18s STL  vol=%10.1f %s" % ("", mesh.Volume, fmt_box(mesh.BoundBox)))
        else:
            print("%-18s STL  missing" % "")


if __name__ in ("__main__", "compare_step_stl"):
    main()
