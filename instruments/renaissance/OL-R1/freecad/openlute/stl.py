"""Read STL meshes as (M, 3, 3) triangle arrays (numpy only; no FreeCAD Mesh)."""
import numpy as np

_RECORD = np.dtype([("normal", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])


def read_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    n = int.from_bytes(data[80:84], "little")
    if len(data) == 84 + 50 * n:
        return np.frombuffer(data, _RECORD, count=n, offset=84)["v"].astype(float)
    # ASCII: every "vertex x y z" line, three per facet.
    verts = [line.split()[1:4] for line in data.decode().splitlines()
             if line.strip().startswith("vertex")]
    return np.array(verts, dtype=float).reshape(-1, 3, 3)


def volume(tris):
    """Signed volume of a closed, outward-oriented triangle mesh."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    return float(np.einsum("ij,ij->", a, np.cross(b - a, c - a)) / 6)


def write_stl(path, tris):
    """Write an (M, 3, 3) triangle array as binary STL (numpy only).

    Facet normals follow the right-hand rule on each triangle, normalised to
    unit length, zero for degenerate triangles; attr is 0. read_stl reads the
    vertices back exactly, since every field is float32.
    """
    tris = np.asarray(tris, dtype=np.float64).reshape(-1, 3, 3)
    cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    lengths = np.linalg.norm(cross, axis=1)
    normals = np.divide(cross, lengths[:, None], out=np.zeros_like(cross),
                        where=lengths[:, None] > 0)
    records = np.zeros(len(tris), dtype=_RECORD)
    records["normal"] = normals
    records["v"] = tris
    with open(path, "wb") as f:
        # 80-byte header, triangle count, then one fixed-size record each.
        f.write(b"openlute.stl binary STL".ljust(80, b" "))
        f.write(int(len(tris)).to_bytes(4, "little"))
        f.write(records.tobytes())
