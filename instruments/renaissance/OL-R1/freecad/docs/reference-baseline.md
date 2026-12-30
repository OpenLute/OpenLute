# Reference baseline: OpenLute OL-R1 7-course

Measured 2026-10-31 with FreeCAD 1.1.4 (`tools/compare_step_stl.py`).

## Pinned source

- Repo: https://github.com/OpenLute/OpenLute, licence CERN-OHL-S-2.0
- Revision: `afac5c4dc11b027f616b689ab6f614332ef391c2` (2026-09-11, "dovetail_bot_strengthen (#10)")
- Local copy:
  ```bash
  git clone --filter=blob:none --sparse https://github.com/OpenLute/OpenLute reference/OpenLute
  git -C reference/OpenLute sparse-checkout set instruments/renaissance/OL-R1
  git -C reference/OpenLute checkout afac5c4dc11b027f616b689ab6f614332ef391c2
  ```
- Source of truth: `cad/OL-R1-7-course.f3d` (single Fusion timeline, named bodies, no
  components). `printable/` holds 16 STLs. These are the paths in `7-course/` at the
  pinned revision; the same files are now in `7-course/original-fusion/`.

OL-R1 history: dcc22ef (08-30, CAD + printables), a63a573 (08-31, raising bridge holes),
a8260a9 (09-10, dovetail strengthen: f3d + Bowl-Top.stl), afac5c4 (09-11, bottom dovetail
strengthen: f3d + Bowl-Bot.stl).

## Coordinate frame (inferred from STEP/STL bounding boxes; confirm in Fusion)

- Units: mm.
- X: along the instrument. x=0 is the tail of the bowl/soundboard (strap handle at
  x -14..0); the nut's headstock face is at x≈650.8.
- Y: lateral; y=0 is the centerline (every part is symmetric about it except Brace4).
- Z: z=0 is the soundboard's outer (playing) surface. The playing side faces **-Z**:
  braces (z 0..8), bowl and neck lie at +Z; fingerboard top is z=-2.5, nut top z≈-4.6.
- Upstream STLs are exported in this assembly frame (not print orientation), except where
  noted below.

## Part inventory and local STEP check

Earlier local STEP exports (from previous FreeCAD attempts)
(16 byte-identical files, mtime 2026-09-06, so they **predate** a8260a9 and afac5c4).

| Part | Assembly bbox X (mm) | STEP vs pinned STL |
|---|---|---|
| Strap Handle | -14..0 | match (vol within 0.1%) |
| SndBrd-Bot | 0..200 | match |
| SndBrd-Bot-Brace1..4 | 2..143 | match (exact) |
| SndBrd-Connector | 196.5..203.5 | match (exact) |
| SndBrd-Top | 200..433.1 | match (an earlier "z-min −10" was a loose-bbox artifact; see 2026-11-01) |
| SndBrd-Top Brace1/2 | 322..368 | match (exact) |
| Bowl-Bot | 0..217 | **stale**: changed upstream in afac5c4 (the bbox mismatch first seen here was a loose-bbox artifact; see 2026-11-01) |
| Bowl-Top | 199.6..443 | **stale**: changed upstream in a8260a9 (same artifact) |
| Neck | 412..651 | match (vol within 0.02%, bbox within 0.5) |
| Fret-Board | 433.1..650.8 | match |
| Nut | 645.8..650.8 | match |
| Pegbox | 630.8..650.8, z 6..191 | match (vol within 0.3%) |

Conclusion: the local STEPs are stale for both bowl halves and must not be used as the
bowl reference. Re-export from the pinned `.f3d`, in assembly coordinates, before
modelling the bowl (done 2026-11-01, below). The other 14 parts agree with the pinned STLs closely enough to serve
as a provisional reference, but the STL is the pinned artifact; prefer it (or a fresh
export) when the two disagree.

## STEP export of 2026-11-01

A fresh Fusion export, kept untracked in `lute-step/` (gitignored): the 16 part STEPs plus
`Bowl-Seam Brace.step` and the full assembly `Lute - V5 (working version).step`. Checked
with `STEP_DIR=lute-step STL_DIR=reference/.../printable freecadcmd
tools/compare_step_stl.py`.

Correction (same day): the first check reported bowl and SndBrd-Top mismatches. Those
came from the tool's `Shape.BoundBox`, which can include B-spline control points; it now
uses `optimalBoundingBox`. With tight boxes:

- Every part's bbox matches its pinned STL within 0.1, the bowls and SndBrd-Top
  included (SndBrd-Top z −2.5..0; the "z-min −10" below was the same artifact).
- Volumes: the 14 non-bowl parts within 0.35 % (SndBrd-Bot +0.04 %, SndBrd-Top +0.01 %).
  The bowl BREP volumes read +1.99 % (Bot) and +0.56 % (Top), but the STEPs' own
  tessellations (0.01 mm) give +0.35 % and +0.63 %, so the BREP volume integration on
  these surfaces is off, not the shape.
- Surface deviation (`openlute.measure.deviation`, n 5000, STEP tessellated at 0.01):
  Bowl-Bot max 0.116 (p95 0.068), Bowl-Top max 0.113 (p95 0.076), SndBrd-Bot max 0.051.
  The bowls' uniform 0.03 mean is the STL's chord error on curved faces.
- `Bowl-Seam Brace` (x 199.7..234.3, y ±60, z 124.4..141.5) has no STL at the pinned
  revision, and FreeCAD reads its volume as −25853.8 (faces likely inverted).

So this export matches the pinned revision (upstream `main` is still `afac5c4`), and its
STEPs can serve as the BREP reference for the bowl slice, alongside the STLs. The export
came from the "Lute - V5 (working version)" Fusion design, which matches
the upstream `.f3d` and STLs, as the checks above show.

## Not yet established

- Scale length (docs do not state it). The bridge has no separate part: it is part of
  SndBrd-Bot, and its position is measured from that STL (`tasks/soundboard.md`).
- Intended contact areas, joint gaps and clearances between parts.
