# Slice 1 spec: Neck + Pegbox

Status: **reviewed 2026-10-31**: parameters and questions Q1–Q6 answered; the "~"
items are accepted as approximations.

Reference: pinned STLs `OL_R1_Neck.stl` and `OL_R1_Pegbox.stl` (upstream `afac5c4`;
unchanged since `dcc22ef`), measured 2026-10-31 by planar sections in FreeCAD 1.1.4.
Frame and units: see `reference-baseline.md` (mm; X along the instrument, Y=0 centerline,
Z=0 soundboard surface, playing side -Z). The STLs are coarse meshes, so curved
values are good to about ±0.1 mm and flat faces to about ±0.02 mm.

Status of each value: **M** = measured, **~** = measured approximately (shape assumed),
**I** = inferred design intent.

## Parameters

| Name | Reference | Meaning |
|---|---:|---|
| `neck_length` | 238.6 | heel face (x 412.2) to pegbox front face (x 650.8); derived since variants step 5 from `string_length` and `frets_to_body` |
| `neck_width_heel` | 78.01 | envelope base width at the heel face (fit; Fusion parameter 78); derived since variants step 5 part 2: string spread there + `neck_margin_heel` (11.34) |
| `neck_width_end` | 64.17 | envelope base width at the pegbox end face (x 630.8); derived: string spread there + `neck_margin_end` (8.60) |
| `pegbox_length` | 185.0 | bottom (z 6) to top (z 191); derived since step 5 part 3: exactly what the 2 × `courses` − 1 pegs need (161.69 at 6 courses, 208.31 at 8) |
| `pegbox_width` | 56.72 | width at the bottom (z 6); derived since step 5 part 2: `neck_width_end` × `pegbox_width_ratio` (0.884), never below `pegbox_min_width` (56.72, OL-R1: the tuning pegs barely fit) |
| `pegbox_depth` | 20.0 | back (x 630.81) to front face (x 650.81) |
| `peg_hole_edge_offset` | 10.0 | tapered side edge to hole centre, along Y |
| `peg_hole_bottom_offset` | 30.18 | pegbox bottom to the first hole's centre |
| `peg_hole_pitch` | 11.655 | Z step between consecutive holes, one common pitch |
| `courses` | 7 | number of holes = 2 × courses − 1 (13) |

Decisions behind the table (2026-10-31):
- The neck has separate widths at each end.
- The pegbox width is independent of the neck.
- "Spacing from edges" covers both the side and the bottom.
- The pitch is common to both sides; the 0.13 mm left/right difference in the
  reference is dropped. (Measured: the reference's +Y holes step 23.176 per pair from
  z 47.88, the −Y holes 23.31, so the model's +Y holes drift up to 0.63 high by hole 11.)
- The hole count must follow `courses`. The builder checks that the last hole still
  fits under the top cap, with the reference top margin at 14.96.

Everything else is a fixed constant or a ratio; neither is a parameter.

## Neck

- **Envelope** (~), x 412.2 → 630.8: a ruled loft between two back profiles, one on
  the heel face and one on the end face, over a flat bottom at z 0.4.
  - Each profile is a symmetric clamped cubic B-spline with 8 poles. The pole
    positions are fixed shape ratios of the half-width and height (`HEEL_POLES`,
    `END_POLES` in `openlute/neck.py`).
  - The ratios were fitted (2026-10-31) jointly to the reference sections at x 440, 500,
    550, 600 and 625. Max deviation per station: 0.16, 0.12, 0.10, 0.09, 0.08. The
    envelope volume is within 0.1% of the reference.
  - Base half-width runs 39.01 → 32.09, back height 29.76 → 22.02.
  - **I:** height/width stay fixed ratios at each end (0.3815 heel, 0.3431 end).
  - The earlier half-ellipse model was dropped: it came out 3.9% over the reference
    volume, with up to 1.9 mm deviation. A single circular arc only fits near the pegbox
    end. The `.f3d` timeline has no Loft, so the upstream construction differs; the
    ruled loft is a fit, not a copy.
- **Heel dovetail** (M), x 412.2 → ~428.9: the joint to the body (mates in a later
  slice). Vertical, straight flanks run from the heel face to a shoulder, with full
  envelope width behind the shoulder. Re-measured 2026-10-31 from sections at z 3, 12
  and 22; the model matches within 0.05 on the flanks and shoulder.
  - **Asymmetric** in the reference. Both flanks meet the heel face at half-width
    37.93. The +Y flank ends at 18.44 and the −Y flank at 20.19, so the slopes are
    1.211 and 1.106. Decision (2026-10-31): kept as measured, since it must mate with
    the body part in a later slice.
    The body socket will tell (later slice).
  - The shoulder is not flat. It is an arc in plan, R 935, centred on the centreline
    beyond it, with its vertex at x 428.08 (`dovetail_length` 15.88). The flank
    corners sit at x 428.27, and the outer edge at about x 428.86.
  - **I:** positioned from the heel face, 15.88 long. The flank half-widths keep their
    ratio to `neck_width_heel` (37.93, 18.44 and 20.19 at 78.01). They used to be fixed:
    a neck under 2 × 37.93 = 75.9 wide lost part of its flanks (the 6-course neck, 67.0
    wide, kept 77%), and a wide neck gained nothing.
- **End face** (M), x 630.8: flat. The pegbox back butts against it from z 6 up to the
  neck back.
- **Tongue plate** (~), x 630.8 → 650.8, z 0.4 → 6.
  - Width at z 0.4 continues the envelope taper (measured ±31.72 at x 640; model ±31.80).
  - The sides slope in by about 2.9 over the 5.6 height (to ±28.8 at the top).
  - The pegbox bottom (z 6) sits on it. The tongue overhangs the pegbox by about 0.4
    per side.
- **Dowel holes** (M), 2 × Ø7.0 blind holes along -X from the end face, at y ±8.67,
  z 14.17, depth 21.0 (flat bottoms at x 609.81).
  - **I:** the bore size, spacing and depths are fixed, so every variant takes the same
    rods. The height is `dowel_z` = the lower of 14.17 (`dowel_max_z`) and
    `neck_height_end` − 7.8 (`dowel_back_drop`). A neck as thick as OL-R1's or thicker
    keeps 14.17; a thinner one lowers the bores with its back. At a fixed 14.17 they
    broke through the back of the 6-course neck. With the rule, R6-travel has them at
    z 11.06 with at least 2.5 mm of neck around them.
  - `dowel_holes` refuses a neck so thin that the bores would come within 1.5 mm of the
    pegbox bottom (`neck_width_end` under about 54.8).
  - `bowl_behind_neck` refuses a neck too wide for the body (`docs/bowl-spec.md`).

## Pegbox

- **Envelope** (M), x 630.81 → 650.81, z 6 → 191, symmetric about Y=0.
  - Half-width falls linearly from 28.36 at z 6 to 20.0 at z 191 (slope 0.04517).
  - **I:** the top width scales with `pegbox_width` (top/bottom ratio 0.705).
- **Face plate** (M): x 638.81 → 650.81 (12 thick), full height. **I:** thickness =
  0.6 × `pegbox_depth`.
- **Bottom block** (M): full depth, z 6 → 23.03, across the width.
- **Top cap** (M): full depth, z 189 → 191.
- **Peg holes** (M): Ø10.0 through the face plate along X, for ukulele-style tuners.
  - They alternate sides, starting on -Y.
  - Each centre is `peg_hole_edge_offset` in from the tapered edge, at that hole's Z.
- **Peg stem supports** (M, re-measured 2026-10-31): 2.0-thick side walls flush with
  the tapered edge, behind the plate (x 630.81 → 638.81), between the block and the cap.
  The hollow between them is open at the back, and the walls exist only where the fins,
  ramps and top pieces are (the reference section at x 632 shows no wall between fins).
  - Every hole except the first on its side has a fin: a disc of R 7.5 centred at
    x = back + 10.05, z = hole_z − 5.15, clipped by the plate.
  - The first hole on each side gets a ramp instead: a quarter arc of R 16.5 centred at
    (back + 16.5, hole_z − 12.03), vertical at the back face, full depth below it down
    to the block.
  - Under the cap, the side holding the last hole has a small piece (arc R 1.74, centre
    0.22 below the cap bottom); the other side has a large one (R 14.49, 1.44 below).
- **Reinforcement shaft** (M): Ø7.0 along Z at x 644.81, y 0, z 6 → 189 (blind at the
  top), for the 7 1/8" length of 1/4" rod. **I:** it grows with `pegbox_length`: 159.7
  deep at 6 courses and 206.3 at 8, so about 6 3/16" and 8" of rod.
- **Dowel holes** (M): 2 × Ø7.0 along +X from the back face, at y ±8.67, z 14.17
  (`dowel_z`, shared with the neck),
  depth 17.0 (flat bottoms at x 647.81). Combined with the neck holes that
  is 38 for the 34.9 rod.

## Neck ↔ Pegbox interface (what slice 1 must keep fitting)

1. Neck end face x 630.8 = pegbox back face x 630.81.
2. Tongue top z 6 = pegbox bottom z 6.
3. Pegbox front x 650.81 = tongue end x 650.8.
4. Dowel holes coaxial (y ±8.67, z `dowel_z`: 14.17 or lower), Ø7, combined depth ≥ rod length + clearance.
5. The shaft and dowel holes don't intersect (shaft |y| ≤ 3.5, dowels |y| ≥ 5.17).

Changing `neck_length` moves the pegbox along X. Since variants step 5 part 2 the
pegbox width follows `neck_width_end` (`tasks/strings-2-widths.md`). The tongue's top width follows the neck, so a narrow
`neck_width_end` can leave the pegbox overhanging the tongue. The builder reports that
case, but doesn't block it.

## Acceptance

Neck status (2026-10-31, `tests/test_neck.py`): max two-sided deviation is 0.167
overall. By zone: heel + dovetail 0.17, envelope 0.16, base 0.07, end face 0.05,
dowel bores 0.04, tongue 0.12. Volume is within 0.02%. The ±10% sweep passes, and the
Neck body has 10 features.

Pegbox status (2026-10-31, `tests/test_pegbox.py`): volume 97039 vs reference 97277
(−0.25%). By zone: bottom block 0.04, cap 0.01, walls and fins 0.45 (limit 0.5, "~").
The face plate is 0.66 against a 0.1 limit, entirely from the +Y peg holes under the
common pitch decision above; that test is marked as an expected failure. The ±10%
sweep passes, with these cases refused by `peg_holes`: `pegbox_length` ×0.9,
`peg_hole_bottom_offset` ×1.1, `peg_hole_pitch` ×1.1. Since variants step 5 part 3
`pegbox_length` is derived, so the larger offset and pitch lengthen the pegbox instead.


- Reference build: each part within 0.3 mm on curves and 0.1 mm on flat/joint faces
  (sampled surface distance against the pinned STL). "~" features are reported
  separately and must be within 0.5 mm.
- Neck∩Pegbox interference equals the reference's (measure the reference first;
  expected 0).
- Parameter sweep: each parameter at ±10%, plus `courses` = 6 and 8 (8 → 15 holes; since
  step 5 part 3 the pegbox lengthens to 208.31 by itself). Each case
  recomputes, sizes and joints move as predicted, and the interface checks still hold.
- Feature tree: under ~30 features per part. Sketch dimensions are bound to the
  `Params` spreadsheet.
