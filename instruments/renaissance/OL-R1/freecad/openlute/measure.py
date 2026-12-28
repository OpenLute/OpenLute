"""Surface-deviation measurement between two tessellated shapes.

Pure numpy: no FreeCAD import. FreeCAD code tessellates both shapes into triangle
arrays ((M, 3, 3) float, millimetres) and passes them here. Distances are exact
closest-point distances (Ericson, Real-Time Collision Detection 5.1.5), evaluated
for every point/triangle pair in point batches so no point x triangle temporary
exceeds _MAX_PAIR elements.
"""

import numpy as np

# Point x triangle pairs per batch; the largest temporary (the vector temps at
# 3 elements per pair) stays several times under the 2e7-element budget.
_MAX_PAIRS = 1000000


def _prep(triangles):
    """Per-triangle vectors and dot products for the region tests.

    Zero-area triangles are rewritten as doubled segments (A, B, B) along their
    longest edge, so the region code never divides by a zero area and degenerate
    triangles are handled as segments or points.
    """
    t = np.asarray(triangles, dtype=float)
    if t.ndim < 3 or t.shape[-2:] != (3, 3):
        raise ValueError("triangles must have shape (M, 3, 3)")
    t = t.reshape(-1, 3, 3).copy()
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    ab, ac = b - a, c - a
    aa = np.einsum("ij,ij->i", ab, ab)
    cc = np.einsum("ij,ij->i", ac, ac)
    bc = np.einsum("ij,ij->i", ab, ac)
    bb = np.einsum("ij,ij->i", ac - ab, ac - ab)  # |C - B|^2
    cross2 = aa * cc - bc * bc
    # Degenerate: triangle area zero to within double rounding of the cross
    # product; scale ~1e-12 of the edge lengths still resolves the regions.
    degen = cross2 <= 1e-24 * aa * cc
    if degen.any():
        longest = np.stack([aa, cc, bb], axis=1).argmax(axis=1)
        m = degen & (longest == 1)  # keep A, double up along A-C
        t[m, 1] = c[m]
        t[m, 2] = c[m]
        m = degen & (longest == 2)  # double up along B-C
        t[m, 0] = b[m]
        t[m, 1] = c[m]
        t[m, 2] = c[m]
        # longest == 0 already has the right A and B; just drop C onto B.
        m = degen & (longest == 0)
        t[m, 2] = t[m, 1]
        ab = t[:, 1] - t[:, 0]
        ac = t[:, 2] - t[:, 0]
        aa = np.einsum("ij,ij->i", ab, ab)
        cc = np.einsum("ij,ij->i", ac, ac)
        bc = np.einsum("ij,ij->i", ab, ac)
        bb = np.einsum("ij,ij->i", ac - ab, ac - ab)
    return t[:, 0], ab, ac, aa, cc, bc, bb


def point_triangle_distance(points, triangles):
    """Distance from each point to the nearest triangle; points (N, 3),
    triangles (M, 3, 3), result (N,)."""
    points = np.asarray(points, dtype=float)
    single = points.ndim == 1
    points = points.reshape(-1, 3)
    a, ab, ac, aa, cc, bc, bb = _prep(triangles)
    m = a.shape[0]
    if m == 0:
        d = np.full(points.shape[0], np.inf)
        return float(d[0]) if single else d
    out = np.empty(points.shape[0])
    chunk = max(1, _MAX_PAIRS // m)
    for i in range(0, points.shape[0], chunk):
        out[i:i + chunk] = np.sqrt(_chunk_sq(points[i:i + chunk],
                                             a, ab, ac, aa, cc, bc, bb).min(axis=1))
    return float(out[0]) if single else out


def _chunk_sq(pts, a, ab, ac, aa, cc, bc, bb):
    """Squared nearest-triangle distance for one batch of points, per pair."""
    ap = pts[:, None, :] - a[None, :, :]
    d1 = np.einsum("ijk,jk->ij", ap, ab)
    d2 = np.einsum("ijk,jk->ij", ap, ac)
    # d3..d6 are d1/d2 shifted by the per-triangle dot products.
    d3 = d1 - aa
    d4 = d2 - bc
    d5 = d1 - bc
    d6 = d2 - cc
    bn = d1 * d4 - d3 * d2  # (AB x AP) . (AB x AC)
    cn = d2 * d5 - d6 * d1  # (AP x AC) . (AB x AC)
    an = d3 * d6 - d5 * d4  # edge BC side test
    zero = np.zeros_like(d1)
    one = np.ones_like(d1)
    # Barycentric (alpha, beta) of the closest point a + alpha*ab + beta*ac,
    # per Voronoi region. Divisions are guarded so regions that are never
    # selected for degenerate (canonicalised) triangles cannot produce NaN.
    t = np.divide(d4 - d3, bb, out=zero.copy(), where=bb > 0.0)
    den = aa * cc - bc * bc
    u = np.divide(cn, den, out=zero.copy(), where=den > 0.0)
    v = np.divide(bn, den, out=zero.copy(), where=den > 0.0)
    conds = [
        (d1 <= 0.0) & (d2 <= 0.0),
        (d3 >= 0.0) & (d4 <= d3),
        (bn <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0),
        (d6 >= 0.0) & (d5 <= d6),
        (cn <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0),
        (an <= 0.0) & (d4 >= d3) & (d5 >= d6),
    ]
    alpha = np.select(conds, [zero, one,
                              np.divide(d1, aa, out=zero.copy(), where=aa > 0.0),
                              zero, zero, one - t], default=u)
    beta = np.select(conds, [zero, zero, zero, one,
                             np.divide(d2, cc, out=zero.copy(), where=cc > 0.0),
                             t], default=v)
    r = ap - alpha[:, :, None] * ab - beta[:, :, None] * ac
    return np.maximum(np.einsum("ijk,ijk->ij", r, r), 0.0)


def sample_surface(triangles, n, seed=0):
    """n points uniformly over the triangles' surface area; deterministic per
    seed."""
    t = np.asarray(triangles, dtype=float).reshape(-1, 3, 3)
    rng = np.random.default_rng(seed)
    ab = t[:, 1] - t[:, 0]
    ac = t[:, 2] - t[:, 0]
    area = 0.5 * np.sqrt(np.maximum(np.einsum("ij,ij->i", ab, ab)
                                    * np.einsum("ij,ij->i", ac, ac)
                                    - np.einsum("ij,ij->i", ab, ac) ** 2, 0.0))
    total = area.sum()
    if total <= 0.0:
        raise ValueError("triangles have zero total area")
    pick = rng.choice(t.shape[0], size=n, p=area / total)
    r1 = rng.random(n)
    r2 = rng.random(n)
    s = np.sqrt(r1)  # uniform barycentric sampling (sqrt trick)
    return ((1.0 - s)[:, None] * t[pick, 0]
            + (s * np.sqrt(r2))[:, None] * t[pick, 1]
            + (s * (1.0 - np.sqrt(r2)))[:, None] * t[pick, 2])


def _stats(d):
    """max/p95/rms/mean of a distance array, as plain floats."""
    return {"max": float(np.max(d)),
            "p95": float(np.percentile(d, 95)),
            "rms": float(np.sqrt(np.mean(np.square(d)))),
            "mean": float(np.mean(d))}


def deviation(model_tris, ref_tris, n=5000, seed=0):
    """Two-sided surface deviation: n samples on each mesh measured against the
    other. Returns per-side stats and the larger of the two maxima."""
    d_mr = point_triangle_distance(sample_surface(model_tris, n, seed), ref_tris)
    d_rm = point_triangle_distance(sample_surface(ref_tris, n, seed), model_tris)
    mr, rm = _stats(d_mr), _stats(d_rm)
    return {"model_to_ref": mr, "ref_to_model": rm, "max": max(mr["max"], rm["max"])}


def crop_triangles(triangles, lo, hi):
    """The triangles whose bounding box overlaps the box lo..hi (each (3,))."""
    triangles = np.asarray(triangles, dtype=float)
    keep = ((triangles.max(axis=1) >= lo) & (triangles.min(axis=1) <= hi)).all(axis=1)
    return triangles[keep]


def deviation_in_box(model_tris, ref_tris, box, n=5000, seed=0, margin=1.0):
    """deviation() restricted to sampled points inside box = ((xmin, xmax),
    (ymin, ymax), (zmin, zmax)).

    Distances run to the other mesh's triangles within `margin` of the box (for
    speed on dense meshes). That only drops triangles farther than `margin` from
    every sample, so distances under `margin` are exact and larger ones can only be
    overstated, never hidden.

    Samples outside the box are dropped, not resampled; a side with no samples
    in the box has stats None, and the overall max ignores such sides (None
    when neither side has samples).
    """
    lo = np.asarray([b[0] for b in box], dtype=float)
    hi = np.asarray([b[1] for b in box], dtype=float)
    mr, rm = None, None
    pts = sample_surface(model_tris, n, seed)
    keep = ((pts >= lo) & (pts <= hi)).all(axis=1)
    if keep.any():
        mr = _stats(point_triangle_distance(
            pts[keep], crop_triangles(ref_tris, lo - margin, hi + margin)))
    pts = sample_surface(ref_tris, n, seed)
    keep = ((pts >= lo) & (pts <= hi)).all(axis=1)
    if keep.any():
        rm = _stats(point_triangle_distance(
            pts[keep], crop_triangles(model_tris, lo - margin, hi + margin)))
    return {"model_to_ref": mr, "ref_to_model": rm,
            "max": max(s["max"] for s in (mr, rm) if s is not None)
                   if (mr or rm) else None}
