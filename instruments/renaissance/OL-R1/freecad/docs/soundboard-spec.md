# Spec: Soundboard (two printed halves)

Reference: pinned STLs `OL_R1_SndBrd-Top.stl` (x 200 → 433.11, toward the neck) and
`OL_R1_SndBrd-Bot.stl` (x 0 → 200, with the bridge), measured 2026-10-31 by planar
sections. Frame and status letters as in `neck-pegbox-spec.md`. Scope decisions
(2026-10-31): the rose and the braces/connector are later slices (both done
2026-11-01; braces in `braces-spec.md`).

## Plate (both halves)

- **Thickness** (M): z 0 → −2.5, flat. The halves butt at x 200 (the connector part,
  later, spans x 196.5–203.5).
- **Outline** (~): symmetric about Y = 0, from the tail tip at x 0 to a straight end at
  x 433.11 (= `fretboard_start_x`, half-width 38.44). Max half-width 145.8 near x 157 (the
  fitted spline below peaks at 145.69 near x 146.5).
  - The curvature varies smoothly (local R from about 60 near x 30 to over 1000 near
    x 150), so this is a spline, not arcs.
  - Fitted as a clamped cubic B-spline per side with 8 poles, as ratios of
    (x / 433.11, y / 145.8). Max deviation 0.21, rms 0.07 (sampled from the mesh
    section at z −1):

    | pole | x ratio | y ratio |
    |---|---|---|
    | 0 | 0 | 0 |
    | 1 | 0 | 0.041763 |
    | 2 | 0.011685 | 0.519609 |
    | 3 | 0.067704 | 0.992147 |
    | 4 | 0.416755 | 1.009410 |
    | 5 | 0.685115 | 0.953148 |
    | 6 | 0.914033 | 0.496488 |
    | 7 | 1 | 0.263649 |

    Knots 0, 0.089443, 0.252982, 0.464758, 0.715542, 1, with end multiplicity 4
    (inner knots at (i/5)^1.5, packed toward the tip).
  - **I:** OL-R1's neck is as wide as the outline's end (38.34 and 38.44 per side). Where
    a neck is wider than that, poles 6 and 7 move out together by `body_end_widen`, so
    the end is `body_end_lip` (0.09) outside the neck. The end keeps its slope and the
    change fades out towards the split (0.3 just ahead of it with 8 courses on the travel
    body). It is 0 for OL-R1 and for narrower necks. The bowl uses the same outline.
  - Poles 0 and 1 lie on x = 0, so the two sides meet at the tip with a common vertical
    tangent.
- **Rose**: 52 cutouts inside a circle about centre (260, 0), R 42.39 (`rose_x` 260.0,
  `rose_diameter` 84.777). Hole area 3075.8 (STL; the STEP gives 3080.3).
  - Decision (2026-11-01): too intricate for dimensions (every outline is lines and
    cubic Béziers, 562 segments), so the outlines are traced data: `tools/extract_rose.py`
    writes `openlute/rose.json` from the STEP export (exact B-rep), relative to the
    centre. The `RoseShape` sketch holds them Block-constrained; `rose_x` moves the rose
    (an attachment offset), `rose_diameter` scales it at build time (kind "build").
  - `rose_span` (checked by `check_params`) keeps the rose's circle 5 clear of the joint
    and the straight end, so `soundboard_split_x` × 1.1 (220) is refused.
  - The pocket has a set length (4 × thickness, symmetric), not ThroughAll, which took
    4 minutes on these faces.
- Volume check: top (50478.8 − 3075.8) × 2.5 = 118507.5 (reference 118507.7). Bottom
  plate 53215.5 × 2.5 = 133039; the rest, 4773, is the bridge.

## Bridge (on the bottom half, playing face z −2.5)

All Y values measured; the block is centred at y −0.378, not 0, and the hole pattern's
outer holes have their midpoint at −2.878. Decision (2026-10-31): both are parameters,
`bridge_y` and `bridge_string_offset`, defaulting to the measured values (0 centres them).
Since variants step 5 part 2, `bridge_y` and `bridge_length` are derived from the hole
pattern and the end margins `bridge_end_treble` (10.0) and `bridge_end_bass` (5.0), so
the bridge lengthens with the courses or pitch (`tasks/strings-2-widths.md`).

- **Block** (M): x 44.31 → 51.31 (7.0 wide, centre 47.81), y −50.38 → 49.62 (100 long).
  The top is flat 3.0 wide with R 2.0 rounds on both long edges.
  - The block height above the face varies linearly along Y: 6.825 at the centre,
    rising 0.0035 per mm toward the bass (−Y) end (top z −9.50 there, −9.15 at the treble
    end). The whole profile is sheared, rounds included.
  - The bass end's top edge (across the block, at y −50.38) has an R 2.0 round
    (`bridge_end_radius`); the treble end is square. Found in step 4: without it the
    block zone deviated 0.76.
- **Tail wing** (M): x 37.31 → 44.31, an arc rising 1.8 from the face to the block, with
  a horizontal tangent at the block. R = (7² + 1.8²) / (2 × 1.8) = 14.51 (fit 14.5).
- **Neck ramp** (~): x 51.31 → 56.31, rising 1.5 to the block. Modelled as straight; the
  reference bulges about 0.05.
- **Channel** (M): a 3 × 3 square tunnel along Y, x 46.31 → 49.31, z −2.5 → −5.5,
  y −45.38 → 44.62 (90 long, centred on the bridge). Closed underneath by the plate.
- **String holes** (M): 13 = 2 × courses − 1, Ø1.8 along X through the block, centred
  3.0 below the block top (so they follow the slope; their tops break into the channel).
  - Y centres: 39.622 (treble), then pairs 30.455/25.455, 16.288/11.288, 2.122/−2.878,
    −12.045/−17.045, −26.212/−31.212, −40.378/−45.378. Course pitch 14.1667 (= 85/6),
    pair gap 5.0. The same rule as the nut: y_j = treble − (j // 2) × pitch −
    (j % 2) × (pitch − gap).
- Volume check: section 58.4 × 100 − channel 810 − holes about 230 ≈ 4800 (reference
  4773).

## Split layout seam (travel presets, `--layout split`)
`tasks/print-2-split.md` decisions 1–3. The joint moves to x 192 (ratio 192 / 399.47) and
each half is cut along X at y = `soundboard_seam_y` (55, treble side) into Main (y < 55,
carrying the bridge or the rose) and Strip, with a half-lap:
- Main keeps its inside layer (z 0 → `soundboard_lap_z` −1.25) as a tongue to y 61
  (`soundboard_lap_width` 6); nothing near the bridge is cut away.
- Strip keeps the playing layer from y 55.2 (top at z −1.45) and full thickness from
  y 61.2: the 0.2 `soundboard_lap_clearance` is on all three lap faces, off Strip.
- `soundboard_seam` rejects values putting the bridge's treble end within 5 of the seam
  or the rose within 12 (R7-travel: 5.38 and 12.61; R6-travel: 12.46 and 12.61).
- Built as one `Seam` pocket (YZ sketch, through all along X) on each piece;
  `tests/test_split_layout.py` checks the pieces against the unsplit build at x 192:
  the only lost volume is the clearance gap (about 317 and 306 mm³).

## Acceptance (2026-11-01, step 4)

Measured against the pinned STLs (two-sided max, n = 20000 per box); tests in
`tests/test_soundboard.py` (`SoundboardReference`). The top half is tessellated at 0.02
(0.01 gives 818k triangles on the rose walls), and `deviation_in_box` measures against
the other mesh cropped to the box ± 1 (exact under 1, never understated).

| check | measured | limit |
|---|---|---|
| bottom volume | 137810.7 vs 137812.0 (−0.001 %) | 0.5 % |
| top volume (with the rose) | 118512.9 vs 118507.7 (+0.004 %) | 0.3 % |
| rose zone, 3 × 3 boxes of 30 (n 60000 each) | 0.040 | 0.1 |
| plate, bottom boxes | 0.128 / 0.210 / 0.095 / 0.096 | 0.3 |
| plate, top boxes | 0.059 / 0.101 / 0.094 / 0.095 | 0.3 |
| block, y bands 1.2 clear of the hole axes | 0.035 | 0.1 |
| block, whole zone | 0.152 | 0.2 |
| tail wing | 0.041 | 0.1 |
| neck ramp | 0.053 | 0.15 |
| Neck, Fretboard ∩ either half | 0 | 0.01 |

The whole-block limit is 0.2, not the planned 0.1: every sample over 0.1 lies on a
string hole's mouth, 0.90–1.03 from its axis, where the reference holes flare slightly.
Clear of the holes the block holds 0.035, which the band check pins at 0.1.
