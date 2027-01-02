# Spec: Bowl halves

Measured 2026-11-01 from the Fusion STEP export (`lute-step/Bowl-Bot.step`,
`Bowl-Top.step`; exact B-rep, matches the pinned STLs within 0.12, see
`reference-baseline.md`). Use `optimalBoundingBox()`, never `BoundBox`, on B-spline
faces. Reference volumes, from the pinned STLs: Bowl-Bot 344649.2, Bowl-Top 340028.6.
(The STEP's Bowl-Bot holds an extra body, bbox z to −142.8, so its volume, 351490.7,
is not the part's; Bowl-Top's STEP volume is 341908.3.)

## Decisions

- **Profile = the soundboard outline.** The outer surface is a half surface of
  revolution about the X axis (z ≥ 0); its radius at each x is the soundboard outline's
  half-width (same poles, `body_width`, `soundboard_end_x`), so the rim always matches
  the soundboard. The reference profile differs by ≤ 0.16 (table below), the same as
  the outline fit's own plate deviation.
- **Tip past the soundboard end:** a circular arc tangent to the outline's end at
  (soundboard_end_x, 38.34) through (soundboard_end_x + `bowl_tip_run` 9.66,
  `bowl_tip_r` 28.92). The reference fits a quadratic there within 0.02.
  `bowl_tip_r` is derived, `soundboard_half` × 0.198354: the end half-width scales
  with `body_width`, and a fixed tip radius puts the tip on the other side of the
  end tangent from about ×0.95, where the tangent arc can't be solved.
  `bowl_tip_run` is derived the same way along X, `body_length` × 9.66 / 433.11:
  with a fixed run, shortening the body steepens the end tangent until the arc
  straightens at about ×0.93 and flips (radius −512 at ×0.95, +2419 at ×0.92).
  A fresh build drew the flipped arc, but `set_params` from ×0.95 to ×0.92 could
  not pass through the straight line and left BowlCurve unsolved (2026-11-13).
  Scaling the run with the length keeps the tip region an affine stretch, so the
  arc's bend never changes sign.
- **The end follows a wide neck:** `body_end_widen` (`soundboard-spec.md`) moves the
  outline's end and `bowl_tip_r` out together. Before, a neck wider than the body's end
  ate into the bowl. Thinnest plastic around the neck, 5 mm behind the body's end:

  | lute | before | now |
  |---|---|---|
  | OL-R1 | 6.5 | 6.5 |
  | R7-travel | 3.5 | 6.4 |
  | R8 | 3.5 | 6.7 |
  | 8 courses on the travel body | 0.4 | 6.6 |

  Checked in CAD only; `tests/test_presets_build.py` keeps it above 6.
- **A neck too wide for the body is refused:** behind the dovetail (17 to 18 mm behind
  the body's end) the bowl gets thin when a wide neck meets a narrow or a long body, and
  `body_end_widen` doesn't reach that far. Nothing breaks or overlaps, so
  `structural_problems` misses it. `bowl_behind_neck` in `params.py` estimates the
  thickness there as the outline's half width 17.25 behind the end, less 1.175 x
  `neck_half_heel`, and refuses less than 4.0. The bowl's plain wall, measured the same
  way (square to the X axis), is about 3.6. The estimate is within 0.2 of 38 builds:

  | lute | built | estimate |
  |---|---|---|
  | OL-R1 | 7.7 | 7.5 |
  | `body_width` 240 | 4.8 | 4.6 |
  | `body_length` 563 | 4.4 | 4.2 |
  | `bridge_course_pitch` 28.3 | 2.6 | 2.6 (refused) |
  | 8 courses, 10.5 and 16 spacing, 450 x 240 body | 1.9 | 1.9 (refused) |
- **Neck socket: a prism for the dovetail, the Neck body for the passage** (decided
  2026-11-02, see "Neck socket"). The reference socket is a flat-roofed prism in the
  dovetail zone, not the neck's rounded heel; a plain Cut with our Neck leaves ~5000
  mm³ more than the reference there (up to 18 mm deviation). Past the shoulder the
  passage is a Cut with the Neck body, which keeps it fitting whatever the neck
  parameters are (our neck stands 0.10–0.17 above the reference neck, the envelope fit
  error in `neck-pegbox-spec.md`, so ours overlaps the reference Bowl-Top by 1.8 mm³).
  A 3D offset of the Neck fails in OCC (every join type), so the passage has no
  clearance, as in the reference.
- **Build approach, one body per half** (built in bowl step 1): an open XY sketch
  `BowlCurve` (outline side + tip arc) → document-level `Part::Offset2D` `BowlWall2D`
  (Skin, +`bowl_wall`: the wall's cross-section) → in each half a SubShapeBinder of it,
  revolved 180° about X. (PartDesign Thickness and Part makeThickness fail on the
  plain revolution: it pinches to a point on the axis at the tail.) The hidden helper
  body `BowlEnvelope` is the solid revolution of the closed profile; Bowl-Top pads the
  end block oversize and trims it with a PartDesign::Boolean Common with that body,
  then each half is pocketed at `bowl_split_x`. A body can be the tool of only one
  Boolean (one GeoFeatureGroup), so Bowl-Bot's oversize features (step 3 bars) need
  their own trim: a second helper body or sketches cut to the wall. Small
  wall-following faces (doublers, tabs) may be planar or cylindrical
  approximations; the deviation budget there is 0.2.

## Shell (both halves)

| x | outer r | inner r | outline half-width |
|---|---|---|---|
| 3 | 39.481 | (tail) | 38.297 |
| 20 | 105.865 | 99.393 | 105.873 |
| 50 | 132.482 | 129.181 | 132.378 |
| 100 | 143.641 | 140.627 | 143.800 |
| 150 | 145.800 | 142.801 | 145.681 |
| 200 | 144.471 | 141.466 | 144.403 |
| 250 | 138.597 | 135.541 | 138.671 |
| 300 | 124.104 | 120.871 | 124.056 |
| 350 | 99.317 | 95.830 | 99.269 |
| 399 | 66.579 | 62.825 | 66.613 |
| 433.11 | 38.339 | (end block) | 38.44 (end) |
| 437 / 440 / 442 | 34.657 / 31.719 / 29.707 | (end block) | — |

- Wall `bowl_wall` 3.0, a normal offset of the outer surface (radial difference 3.0 mid
  bowl, 3.3–3.75 near the ends). The inner surface closes on the axis at x 3 (the
  outline has a vertical tangent at the tail), so there is no separate tail wall.
- End block: the inner surface ends at the plane x 399.79 (`bowl_block_x`); solid from
  there to the tip.
- Rim: open face at z 0, where the soundboard sits (both halves touch both soundboard
  halves, common volume 0).

## Split and lap joint

- Bowl-Bot x 0 → 217 (`bowl_split_x`), Bowl-Top 217 → tip. They touch with no
  overlap. The joint is 17 past the soundboard joint (200).
- Bowl-Bot end plane x 217 everywhere except a notch in each side wall (|y| 129.3 →
  144.3, i.e. through the wall): in XZ a trapezoid with z 25 → 40 at x 217, widening
  at 45° to z 7.5 → 57.5 at x 199.5 (17.5 deep).
- Bowl-Top has the matching tongue: its shell continues to x 199.7 inside that
  trapezoid, offset 0.2 inward on every face (z 7.98 → 57.02 at x 199.7, 25.28 / 39.72
  at x 217): `bowl_joint_clearance` 0.2.
- Doubler strips on Bowl-Top, inside each tongue: x 205.5 → 230.5 (S − 11.5 →
  S + 13.5), z 27 → 38 (planar top and bottom faces). Lens-shaped: in the (x, radius)
  plane the inner face is a circular arc of radius 50.42 (fit residual 0.005)
  meeting the inner wall at both ends, revolved about X; radial thickness 0.29 /
  0.78 / 1.32 / 1.67 / 1.79 / 1.72 / 1.45 / 0.97 / 0.55 / 0.30 at x 206.5 / 208.5 /
  210.5 / 214.5 / 218.5 / 220.5 / 223.5 / 226.5 / 228.5 / 229.5 (peak 1.79 near
  218).
- Crown tab on Bowl-Top: 2.0 thick against the inner surface, x 199.6 → 234.3. Its
  side edges are radial, as if a strip drawn on the inner wall to |y| = 60 were
  thickened square to it: y 60.00 at the wall, 59.15 at the tab face, at
  asin(60 / r_in) from Z (25.095° at x 200, 25.160° at 205, 25.452° at 222, 25.688° at
  232). Built: the strip windowed to |y| ≤ 65, then a ruled SubtractiveLoft of three
  YZ sketches (1 behind the tab, at `bowl_split_x`, 1 ahead), each the region outside
  rays at asin(`bowl_tab_half` / (`soundboard_half` × `bowl_tab_k_*`)); the k's are our
  r_in / soundboard_half there at the reference, so the angle follows `body_width`
  but not `bowl_split_x` (moving the split shifts the edge at most ~1 at the wall).
  Ours: 60.01–60.04 at the wall, 59.16–59.18 at the face. From 199.6 to 217 it lies
  under Bowl-Bot's crown (touching its inner surface), from 217 on it thickens
  Bowl-Top's wall to 5. (The separate
  Bowl-Seam Brace part sits here; it has no STL at the pinned revision.)

## Internal features

- Cross bars, wall to wall, rectangular in XZ: Bowl-Bot x 85 → 100 and 182.92 →
  197.92, z 10 → 13; Bowl-Top x 217.97 → 220.97, z 10 → 15. (The connector's top, z 8,
  is 2.0 under the Bowl-Bot bar at x 196.5–197.9.)
- Bowl-Bot tabs ("lugs" in the params) on the inner wall: x 193 → 205, z 1.5 → 6.5
  (planar top and bottom). In plan (= the (x, radius) plane this close to z 0) 2.0
  thick against the inner wall from x 196.46 to 201.54, ends rounded by arcs of
  radius 4 tangent to that face and meeting the wall at 193 and 205: thickness 0.41 /
  1.19 / 1.74 / 2.00 / 1.14 / 0.39 at x 193.25 / 194 / 195 / 199 / 204 / 204.75 (the
  arcs give 0.39 / 1.15 / 1.72 at the first three). Purpose unknown; model as
  measured. Bowl-Bot bar 2, the lugs and the connector are tied to
  `soundboard_split_x`; bar 1 is absolute; the Bowl-Top bar moves with
  `bowl_split_x`.

## Neck socket (Bowl-Top)

Open at the rim. Measured on the STEP (sections at z 2 / 15 / 28 and vertical probes):
- **Dovetail zone, a prism** z 0 → 30.00 (flat roof): back wall x 411.81 (|y| ≤ 39),
  straight flanks to (428.27, 19.07) and (428.27, −20.79), closed by the neck's
  shoulder arc (R 935, centre on the axis, touching the reference neck). Clearances to
  the neck: back wall 0.39, flanks 0.38–0.43 square to the flank (0.6 along Y), roof 0
  (reference neck), shoulder 0. Our heel's rounded back sits below that roof towards
  the sides (30.1 at y 0, 18.6 at y 30).
- **Passage** from the shoulder arc to the tip: follows the neck envelope (sides 0.08,
  roof within 0.17 of our neck), cut through to the rim over the neck's footprint
  (no material under the neck base z 0.4, which also clears the fretboard; the
  reference fretboard is 0.004 from Bowl-Top). The dovetail pins beside the flanks
  keep their rim at z 0.

Build (`build_bowl_top`, checked at the reference and the sweeps): in BowlTop after JointInlay, a Pocket "Socket" of an XY
sketch (back wall at `neck_heel_x − bowl_neck_clear_back`, each flank parallel to the
neck's flank line at `bowl_neck_clear_flank`, the shoulder arc), length
`neck_base_z + neck_height_heel + bowl_neck_clear_roof`; a Pocket "SocketFloor" of the
footprint ahead of the shoulder (shoulder arc, neck half-width lines, x tip + 5),
length `neck_base_z`; then a Boolean Cut "NeckCut" with the hidden helper body
`BowlNeckTool` (BaseFeature: a document-level SubShapeBinder of Neck; a binder inside
a body leaves the body's shape null). Result at the reference: one valid solid, volume
+241 vs the reference (+114 from the socket region, the rest in the shell), socket
deviation 0.175 max (roof 30.16 vs 30.00, passage roof), common 0 with Neck,
Fretboard, SoundboardTop and BowlBottom. The passage cuts into the tip face: Bowl-Top
ends at x 442.62 (reference 442.77, its neck being 0.16 lower); at `body_width` ×0.9
the smaller tip lies inside the passage (x max 439.37). Same at `body_width` ×0.9 / ×1.05,
`bowl_split_x` 230, `neck_width_heel` ±10%.

## Split layout seam (travel presets, `--layout split`)

Decisions in `tasks/print-2-split.md` (4, 5). The default layout is unchanged.

- Each half is built whole without its cross bars (`BowlBars`, `BowlTopBar` are not
  built: a centre seam would cut them; the wall lugs stay), as the hidden bodies
  `BowlBottomWhole` / `BowlTopWhole`, then cut at y 0 into `Bowl{Bottom,Top}Bass`
  (y < 0) and `...Treble` (y > 0); each piece starts from a binder of the whole half.
- Seam doubler, fused to the Bass pieces: a wall-following strip `bowl_seam_doubler_t`
  (= `bowl_tab_t`, 2) thick, flat against the Bass wall from y −12 to 0
  (`...SeamOwn`) and `bowl_seam_clearance` (0.2) off the Treble wall from y 0 to +12
  (`...SeamLap`). Bowl-Bot's runs from x `bowl_seam_doubler_from_x` (20) to the crown
  tab, Bowl-Top's from the tab to the neck block's spigot, each 0.2 clear of both.
- Neck block (decision 5): `NeckBlock` is the whole Bowl-Top (with the neck socket) cut
  to x ≥ `bowl_block_x`, and the Bowl-Top pieces are cut to x < `bowl_block_x`. A
  half-sleeve spigot (hidden helper `NeckBlockSpigot`) is fused on its back:
  `neck_block_spigot_t` (4) thick, `neck_block_spigot_len` (15) long, standing
  `neck_block_clearance` (0.2) off the halves' inner wall. The halves butt the block's
  back face; string tension pushes the block into them.
- BottomBrace3's tail end runs into both Bowl-Bot pieces (1.03 each on R7-travel), so
  the tail allowance (`checks.TAIL_PAIRS`) covers each piece.
- Measured on R7-travel (R6-travel is the same: one body): the reassembled pieces gain
  exactly the doubler (Bowl-Top: 6946.5) and the spigot (14412.4), and lose only
  the cross bars (all but the ends sunk in the wall: 545 of 23776 mm³ stays on
  Bowl-Bot); all five pieces fit 220 × 220 × 250 at a 3 mm margin. Tested in
  `tests/test_split_layout.py`.

## Fit checks (measured)

- Bowl-Bot vs Bowl-Top: common 0, distance 0.
- Braces clear the bowl by 8.0–12.9; connector 2.0 (the bar above it). Except
  BottomBrace3's tail end, which runs into the solid tail at x 2 → 3.1 (reference
  common 1.648, ours 1.541).
- Fretboard 0.004 from Bowl-Top (ours 0.078 with the socket built).
- Ours against the pinned STLs: volume +0.45% (Bowl-Bot) / +0.62% (Bowl-Top), two-sided
  deviation 0.245 / 0.268 (30000 samples). The STLs are coarse (14480 / 9320
  triangles); the largest gaps are Bowl-Bot's outer profile near x 105 and Bowl-Top's
  crown tab end face (x 234.3). Before the radial tab edges, Bowl-Top was 0.86.
  Tested in `tests/test_bowl_reference.py`.

## Steps

1. ~~Params rows and `BowlEnvelope` + shell of both halves split at `bowl_split_x`
   (no joint features), registered after the connector.~~ Done.
2. ~~Lap joint: notches, tongues, doublers, crown tab.~~ Done.
3. ~~Cross bars and tabs.~~ Done.
4. ~~Neck socket.~~ Done.
5. ~~Reference tests, docs.~~ Done (radial crown tab edges
   built first).

## Build notes (from steps 1–3)

- Oversize features are cut to the outer surface in hidden helper bodies (envelope
  revolution or `_strip_body` rings, pocketed to keep windows) and fused into a half
  with a `PartDesign::Boolean` Fuse (BowlBottom "Inlay", BowlTop "JointInlay"). A body
  can be the tool of only one Boolean, so each helper serves one half.
- Don't pad oversize features before BowlTop's `EnvelopeTrim`: a bar padded there made
  that Common return a null shape at `bowl_split_x` 230.
- Line probes in tests must reach past the outer wall at every sweep (`body_width`
  ×1.05 puts the side wall near y 152): end them at y 200.
- Known issue for the parameter work: the braces and the connector have fixed widths,
  so at `body_width` ×0.9 the BowlBottom wall (braces) and the wall lugs (connector,
  |y| ≤ 125) reach them. The reference and the sweeps' fit checks exclude this.
