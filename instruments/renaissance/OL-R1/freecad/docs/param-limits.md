# Parameter limits

Refreshed 2026-11-11/12 (variants plan step 6, part 1b)
with `python3 tools/param_limits.py`, in 4 parallel `--only` shards. The raw results
are in `param-limits.json`, which `openlute.presets.validate` reads: a value outside
`lowest OK … highest OK` below is rejected before any build.

Each parameter was changed alone from the OL-R1 reference, along a fixed ladder:
- sizes and ratios of sizes: ×0.95, 0.9, 0.8, 0.7, 0.6, 0.5 and ×1.05 … ×2.0
  (swapped for a negative reference, so "below" always means smaller values);
- `*_y_ratio` (fractions of the soundboard half-width): ±0.01, 0.03, 0.07, 0.14;
- X positions and `strap_z`: ±5 … ±40 mm; Y offsets: ±2 … ±20 mm; angles: ±5 … ±45°.

A step fails if `set_params` rejects it, or if `openlute.checks.structural_problems`
reports a broken solid or two printed parts overlapping. After each direction the
parameter goes back to its reference; if the document doesn't come back clean, the
tool records `restore_problems` and rebuilds. This run had none, and no tool errors.

**These are limits where the geometry breaks, or the edge of what was tested, not
recommended ranges.** The check does not see wrong dimensions, and parameters are
tested one at a time: combinations can still fail (the presets' own tests build them).

## How this run was made

- First attempt: almost every parameter failed at its first step with
  "invalid SoundboardBottom". A large `body_length` jump had let the Sketcher put the
  bridge profile's tail arc on the circle's far crossing, and the break survived the
  restore. Fixed by anchoring the bridge sketches at `bridge_x`
  (`tests/test_body_length.py::test_large_jump_round_trip`), and by making the tool
  rebuild after an unclean restore.
- Second run: clean, but the ladders were too coarse: `*_y_ratio` references of 0
  never moved under a factor ladder, `bottom_brace4_y_ratio`'s bounds came out
  reversed, and ×0.9 as the first step left no tested room just below the reference.
  Fixed with the ladders above. Its 12 angle, X/Y offset and `strap_z` rows
  are kept, since those ladders didn't change.
- Third run (213 min): the other 37 parameters.
- `body_length` and `body_width` rerun 2026-11-13 after three
  fixes: `bowl_tip_run` scales with the body (a fixed run flipped the bowl tip arc
  near ×0.93 and `set_params` left BowlCurve unsolved, which showed as a neck
  collision only when editing in place); `set_params` rejects a recompute that
  leaves a feature Invalid; and the tail-brace allowance is 2.5 mm³. The tool now
  records every problem at a failing step, joined by "; ", instead of the first.

## Findings

- **`body_length` low is 389.8 (×0.9),** enough for the small presets' ×0.92. The
  tail brace's overlap grows as the body shrinks (1.54 at the reference, 2.21 at
  ×0.9, 3.0 at ×0.8) and SoundboardBottom splits at ×0.8. Below about ×0.75 the
  rose (fixed size) also crosses the soundboard split.
- **`body_width` 233–437 and `string_length` 358–656** are wide. Past them: the
  rose inlay fails to recompute (width ×0.7), bowl halves and the tail brace
  collide (width ×2), and SoundboardBottom splits into 2 solids (string length).
- **Every row has run with the Invalid-feature check.** `body_length` and
  `body_width` were rerun with it first; a full sharded refresh on 2026-11-13
  (8 shards, about 40 min) reproduced the whole file exactly, so no limit
  had passed on a sketch that silently failed to solve.
- **No room in one direction** (the reference is already at the limit):
  `rose_x_ratio` down (the rose would cross the soundboard split), `nut_string_offset`
  up, `bottom_brace3_x_ratio` down, `bottom_brace3_length_ratio` up,
  `top_brace2_x_ratio` up, `bowl_split_offset` down.
- **Splits:** `soundboard_split_x_ratio` 0.439–0.485. Below, BowlBottom has no solid;
  above, the rose falls off the top half.
- **Braces** still sit close to the bowl wall and to each other: most y offsets fail
  at ±0.07–0.14 (±10–20 mm) and the tail and top braces at small X moves.
- `bridge_end_*` and most pegbox and peg-hole parameters pass their whole ladder: the
  derived widths and pegbox length follow them.
- **`nut_course_pitch` low is 8.208 (×0.9),** rerun 2026-12-31 after `dowel_holes` was
  added. The neck gets thinner as it gets narrower, and below about 54.8 wide at the
  pegbox it can't hold the dowels. Before that check the whole ladder passed, although
  the dowel bores broke through the back of the neck.
- The eight parameters that set the neck's and the body's size were scanned again after
  the body's end and the dovetail started to follow the neck's width. Only
  `bridge_course_pitch` changed: ×2.0 used to split Bowl-Top in two at the neck.
- They were scanned once more on 2027-01-02, after `bowl_behind_neck` was added.
  `body_length` above ×1.3 and `bridge_course_pitch` above ×1.5 are now refused, because
  too little of the bowl would be left behind the neck's dovetail. `body_width` ×0.7 is
  refused for the same reason, before its rose inlay can fail.

## Table

Values in mm (angles in degrees; `*_ratio` as fractions). "End of ladder" means
every step passed.

| parameter | reference | lowest OK | first fail below | highest OK | first fail above |
|---|---|---|---|---|---|
| `body_length` | 433.11 | 389.799 | 346.488: overlap BottomBrace3 BowlBottom 2.997; solids SoundboardBottom 2 | 563.043 | 649.665: rejected: the bowl would be about 2.7 thick behind the neck's dovetail |
| `string_length` | 596.32 | 357.792 | 298.16: solids SoundboardBottom 2 | 655.952 | 715.584: solids SoundboardBottom 2 |
| `frets_to_body` | 7.71924 | 5.40346 | 4.63154: solids SoundboardBottom 2 | 15.4385 (end of ladder) | — |
| `nut_course_pitch` | 9.12 | 8.208 | 7.296: rejected: the neck is 53.53 wide at the pegbox, too thin for the dowels | 18.24 (end of ladder) | — |
| `bridge_course_pitch` | 14.1667 | 7.08335 (end of ladder) | — | 21.25 | 28.3334: rejected: the bowl would be about 2.6 thick behind the neck's dovetail |
| `neck_margin_heel` | 11.3352 | 5.66762 (end of ladder) | — | 22.6705 (end of ladder) | — |
| `neck_margin_end` | 8.5954 | 6.01678 | 5.15724: rejected: slot 0 (y=27.88) has its outer wall at 28.38, within 0.5 of  | 17.1908 (end of ladder) | — |
| `pegbox_depth` | 20 | 10 (end of ladder) | — | 40 (end of ladder) | — |
| `pegbox_width_ratio` | 0.883902 | 0.441951 (end of ladder) | — | 1.7678 (end of ladder) | — |
| `pegbox_min_width` | 56.72 | 28.36 (end of ladder) | — | 113.44 (end of ladder) | — |
| `peg_hole_edge_offset` | 10 | -10 (end of ladder) | — | 30 (end of ladder) | — |
| `peg_hole_bottom_offset` | 30.18 | 10.18 (end of ladder) | — | 50.18 (end of ladder) | — |
| `peg_hole_pitch` | 11.655 | 5.8275 (end of ladder) | — | 23.31 (end of ladder) | — |
| `nut_pair_gap` | 2.3 | 1.15 (end of ladder) | — | 4.6 (end of ladder) | — |
| `nut_string_offset` | 0.52 | -1.48 | -4.48: rejected: slot 11 (y=-29.54) has its outer wall at 30.04, within 0.5 o | 0.52 | 2.52: rejected: slot 0 (y=29.88) has its outer wall at 30.38, within 0.5 of  |
| `body_width` | 291.6 | 233.28 | 204.12: rejected: the bowl would be about 2.7 thick behind the neck's dovetail | 437.4 | 583.2: overlap BottomBrace4 BowlBottom 76.631; overlap BowlBottom BowlTop 530 |
| `soundboard_split_x_ratio` | 0.461776 | 0.438688 | 0.415599: solids BowlBottom 0 | 0.484865 | 0.507954: rejected: rose x 217.6 → 302.4 is off the top half (220.0 → 433.1) |
| `bridge_pair_gap` | 5 | 2.5 (end of ladder) | — | 10 (end of ladder) | — |
| `bridge_string_offset` | -2.878 | -22.878 (end of ladder) | — | 17.122 (end of ladder) | — |
| `bridge_end_treble` | 9.9999 | 4.99995 (end of ladder) | — | 19.9998 (end of ladder) | — |
| `bridge_end_bass` | 4.9999 | 2.49995 (end of ladder) | — | 9.9998 (end of ladder) | — |
| `rose_x_ratio` | 0.600309 | 0.600309 | 0.570294: rejected: rose x 204.6 → 289.4 is off the top half (200.0 → 433.1) | 0.780402 | 0.900464: rejected: rose x 347.6 → 432.4 is off the top half (200.0 → 433.1) |
| `bottom_brace1_x_ratio` | 0.326707 | 0.294036 | 0.261365: overlap BottomBrace1 BottomBrace2 2620.800 | 0.49006 | 0.653414: overlap BottomBrace1 BowlTop 26.244 |
| `bottom_brace1_y_ratio` | 0 | -0.07 | -0.14: overlap BottomBrace1 BowlBottom 57.481 | 0.07 | 0.14: overlap BottomBrace1 BowlBottom 57.481 |
| `bottom_brace1_angle` | 90 | 80 | 70: overlap BottomBrace1 BottomBrace2 210.514 | 100 | 110: overlap BottomBrace1 BottomBrace2 210.514 |
| `bottom_brace1_length_ratio` | 0.891632 | 0.445816 (end of ladder) | — | 0.936214 | 0.980796: overlap BottomBrace1 BowlBottom 0.323 |
| `bottom_brace2_x_ratio` | 0.25744 | 0.244568 | 0.231696: overlap BottomBrace2 BottomBrace3 14.850 | 0.514881 (end of ladder) | — |
| `bottom_brace2_y_ratio` | 0 | -0.07 | -0.14: overlap BottomBrace2 BowlBottom 65.322 | 0.07 | 0.14: overlap BottomBrace2 BowlBottom 65.322 |
| `bottom_brace2_angle` | 90 | 80 | 70: overlap BottomBrace1 BottomBrace2 210.514 | 100 | 110: overlap BottomBrace1 BottomBrace2 210.514 |
| `bottom_brace2_length_ratio` | 0.891632 | 0.445816 (end of ladder) | — | 0.936214 | 0.980796: overlap BottomBrace2 BowlBottom 5.010 |
| `bottom_brace3_x_ratio` | 0.120062 | 0.120062 | 0.114059: overlap BottomBrace3 BowlBottom 19.417 | 0.132068 | 0.144074: overlap BottomBrace2 BottomBrace3 8.640 |
| `bottom_brace3_y_ratio` | 0 | -0.03 | -0.07: overlap BottomBrace3 BowlBottom 3.354 | 0.03 | 0.07: overlap BottomBrace3 BowlBottom 3.354 |
| `bottom_brace3_angle` | 0 | -45 (end of ladder) | — | 45 (end of ladder) | — |
| `bottom_brace3_length_ratio` | 0.230888 | 0.115444 (end of ladder) | — | 0.230888 | 0.242433: overlap BottomBrace3 BowlBottom 18.487 |
| `bottom_brace4_x_ratio` | 0.135243 | 0.108194 | 0.0946699: overlap BottomBrace4 BowlBottom 0.435 | 0.175816 | 0.202864: overlap BottomBrace2 BottomBrace4 21.438 |
| `bottom_brace4_y_ratio` | -0.45703 | -0.59703 (end of ladder) | — | -0.31703 (end of ladder) | — |
| `bottom_brace4_angle` | 45 | 0 (end of ladder) | — | 90 (end of ladder) | — |
| `bottom_brace4_length_ratio` | 0.240055 | 0.120027 (end of ladder) | — | 0.312071 | 0.360082: overlap BottomBrace4 BowlBottom 0.889 |
| `top_brace1_x_ratio` | 0.746923 | 0.373462 (end of ladder) | — | 0.78427 | 0.821616: overlap TopBrace1 BowlTop 23.167 |
| `top_brace1_y_ratio` | 0 | -0.07 | -0.14: overlap TopBrace1 BowlTop 36.223 | 0.07 | 0.14: overlap TopBrace1 BowlTop 36.223 |
| `top_brace1_angle` | 90 | 70 | 45: overlap TopBrace1 TopBrace2 101.823 | 110 | 135: overlap TopBrace1 TopBrace2 101.823 |
| `top_brace1_length_ratio` | 0.651578 | 0.325789 (end of ladder) | — | 0.716735 | 0.781893: overlap TopBrace1 BowlTop 43.340 |
| `top_brace2_x_ratio` | 0.846205 | 0.423103 (end of ladder) | — | 0.846205 | 0.888516: overlap TopBrace2 BowlTop 10.531 |
| `top_brace2_y_ratio` | 0 | -0.03 | -0.07: overlap TopBrace2 BowlTop 0.045 | 0.03 | 0.07: overlap TopBrace2 BowlTop 0.045 |
| `top_brace2_angle` | 90 | 80 | 70: overlap TopBrace2 BowlTop 6.851 | 100 | 110: overlap TopBrace2 BowlTop 6.851 |
| `top_brace2_length_ratio` | 0.514403 | 0.257202 (end of ladder) | — | 0.565844 | 0.617284: overlap TopBrace2 BowlTop 56.735 |
| `connector_length_ratio` | 0.857339 | 0.428669 (end of ladder) | — | 0.943073 | 1.02881: overlap SoundboardConnector BowlBottom 468.074 |
| `bowl_split_offset` | 17 | 17 | 15: overlap BowlBottom BowlTop 3.979 | 37 (end of ladder) | — |
| `strap_z` | 35 | 25 | 15: solids StrapHandle 0 | 75 (end of ladder) | — |
