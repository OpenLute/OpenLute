# Spec: Soundboard braces and connector

Measured 2026-11-01 from the Fusion STEP export (`lute-step/`, exact B-rep; matches the
pinned STLs, see `reference-baseline.md`). All are separate printed parts glued to the
inside face of the soundboard (z 0), standing toward +Z. Every face is planar.

## Braces (6 parts, one shape)

A prism 3 thick (`brace_thickness`) of a trapezoid in the brace's length–height plane:
base length L on z 0, height 8 (`brace_height`), both ends sloped at 45°, so the top is
L − 2 × 8 long (`brace_end_run` 8). Volume = 3 × 8 × (L − 8).

| reference part | name here | centre x | centre y | angle from +X | L | volume |
|---|---|---|---|---|---|---|
| SndBrd-Bot-Brace1 | BottomBrace1 | 141.5 | 0 | 90° | 260 | 6048 |
| SndBrd-Bot-Brace2 | BottomBrace2 | 111.5 | 0 | 90° | 260 | 6048 |
| SndBrd-Bot-Brace3 | BottomBrace3 | 52.0 | 0 | 0° | 100 | 2208 |
| SndBrd-Bot-Brace4 | BottomBrace4 | 58.575 | −66.635 | 45° | 70 | 1488 |
| SndBrd-Top Brace1 | TopBrace1 | 323.5 | 0 | 90° | 190 | 4368 |
| SndBrd-Top Brace2 | TopBrace2 | 366.5 | 0 | 90° | 150 | 3408 |

Centre = midpoint of the base, at z 0. BottomBrace4's base corners: (32.766, −90.323),
(34.887, −92.444), (82.263, −40.825), (84.385, −42.946).

Clearance from the brace ends to the outline (|y| of the outline at the brace minus
L / 2): 15.7, 14.6, 17.8, 13.2 for the four transverse braces. The braces don't follow
`body_width` (their positions and lengths are their own parameters); at body_width × 0.9
BottomBrace1 still clears the outline by about 1.

## Connector (SndBrd-Connector)

A bar across the joint, 7 wide in X centred on the joint (x 196.5 → 203.5), 250 long
in Y centred on y 0, 8 tall (z 0 → 8). Its top-half side (x 200 → 203.5) starts at
z 0.2, not 0: a 0.2 step under it (`connector_step`). Volume 7 × 250 × 8 − 3.5 × 250 ×
0.2 = 13825. Cross-section in XZ: (196.5, 0) → (200, 0) → (200, 0.2) → (203.5, 0.2) →
(203.5, 8) → (196.5, 8).

## Acceptance (reference build, 2026-11-01)

`tests/test_braces_reference.py` against the pinned STLs (all faces planar, so both
meshes are exact):

| part | volume here | STL volume | max deviation |
|---|---|---|---|
| BottomBrace1, 2 | 6048.0 | 6048.0 | 0.0000 |
| BottomBrace3 | 2208.0 | 2208.0 | 0.0000 |
| BottomBrace4 | 1488.0 | 1488.0 | 0.0004 |
| TopBrace1 | 4368.0 | 4368.0 | 0.0000 |
| TopBrace2 | 3408.0 | 3408.0 | 0.0000 |
| SoundboardConnector | 13825.0 | 13825.0 | 0.0000 |

Tests: volume within 0.1 %, deviation under 0.02; every brace's base corners lie on its
soundboard half at the reference and at `body_width` × 0.9.
