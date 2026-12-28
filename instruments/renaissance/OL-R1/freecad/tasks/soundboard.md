# Task: Soundboard halves (plate outline + bridge) and tests

**Status: done** (2026-11-01). This file is the full spec.

Read first: `docs/soundboard-spec.md` (geometry; values are measured, don't re-measure),
`openlute/neck.py` (B-spline sketch with exposed poles bound to expressions: copy that
approach), `openlute/sketch.py`, `openlute/params.py` (`course_y`, `nut_strings`),
`openlute/document.py` (`check_params`, `set_params`), and the existing tests.

Already in place (from the nut work): `course_y(treble_y, pitch, gap, courses)` in
`params.py`, and `check_params(doc)` in `document.py`, which `set_params` calls after
recompute and which rolls the sheet back if it raises.

Existing tests the bridge check will break (allow these edits in the step whose builder
calls `bridge_holes`; `build()` itself doesn't call `check_params`):
- `tests/test_pegbox.py` `test_courses_8_with_length_210`: 8 courses at the bridge pitch
  span 7 × 14.1667 = 99.2 on a 100 mm bridge, so `bridge_holes` refuses it. Add a
  narrower `bridge_course_pitch` to that build (≤ about 13.0), as it already does for
  `nut_course_pitch`.
- Any sweep that changes a parameter `bridge_holes` depends on: guard it as the neck
  and fingerboard sweeps guard `nut_strings` (assert `set_params` raises, check the
  sheet rolled back, skip).
- Structural tests count sketches per body (`body.Group`), never document-wide.

Sketch planes (verified): `YZ_Plane`: u = +Y, v = +Z, normal +X. `XZ_Plane`: u = +X,
v = +Z, normal **−Y** (an attachment offset d puts the sketch at y = −d; check with the
bbox). `XY_Plane`: u = +X, v = +Y, normal +Z. The soundboard's playing face is z −2.5
and the bridge stands on it toward −Z.

Out of scope: the rose (the top half stays solid), braces, connector.

## 1. Parameters (`openlute/params.py`)

Add `SOUNDBOARD_ROWS` and append to `ROWS`. Exactly these rows:

| alias | value | kind | note |
|---|---|---|---|
| body_width | 291.6 | param | soundboard outline maximum width |
| soundboard_split_x | 200.0 | param | joint between the two printed halves |
| soundboard_thickness | 2.5 | const | |
| soundboard_end_x | =fretboard_start_x | derived | straight end under the fingerboard |
| soundboard_half | =body_width / 2 | derived | |
| soundboard_face_z | =-soundboard_thickness | derived | playing face; the bridge stands on it |
| bridge_x | 47.81 | param | block centre X (sets the string length) |
| bridge_course_pitch | 14.1667 | param | centre to centre of adjacent courses |
| bridge_pair_gap | 5.0 | param | hole to hole within a course |
| bridge_y | -0.378 | param | block centre in Y (measured; 0 centres it) |
| bridge_string_offset | -2.878 | param | midpoint of the two outer holes in Y (measured; 0 centres them) |
| bridge_length | 100.0 | const | along Y |
| bridge_block_width | 7.0 | const | along X |
| bridge_height | 6.825 | const | block top above the face, at bridge_y |
| bridge_height_slope | 0.0035 | const | extra height per mm toward −Y (bass) |
| bridge_top_radius | 2.0 | const | rounds on the block's top edges |
| bridge_tail_run | 7.0 | const | tail wing length along X |
| bridge_tail_rise | 1.8 | const | tail wing height at the block |
| bridge_neck_run | 5.0 | const | neck ramp length along X |
| bridge_neck_rise | 1.5 | const | neck ramp height at the block |
| bridge_channel | 3.0 | const | square tunnel side, centred on the block in X |
| bridge_channel_length | 90.0 | const | centred on bridge_y |
| bridge_hole_radius | 0.9 | const | |
| bridge_hole_drop | 3.0 | const | hole centre below the block top |
| bridge_end_radius | 2.0 | const | round on the bass end's top edge (the treble end is square; added in step 4) |
| bridge_treble_y | =bridge_string_offset + (courses - 1) * bridge_course_pitch / 2 | derived | the single chanterelle's hole |
| bridge_tail_x | =bridge_x - bridge_block_width / 2 | derived | block face toward the tail |
| bridge_neck_x | =bridge_x + bridge_block_width / 2 | derived | block face toward the neck |
| bridge_tail_radius | =(bridge_tail_run ^ 2 + bridge_tail_rise ^ 2) / (2 * bridge_tail_rise) | derived | arc tangent horizontal at the block |
| bridge_bass_y | =bridge_y - bridge_length / 2 | derived | |
| bridge_treble_end_y | =bridge_y + bridge_length / 2 | derived | |
| bridge_height_bass | =bridge_height + bridge_height_slope * bridge_length / 2 | derived | |
| bridge_height_treble | =bridge_height - bridge_height_slope * bridge_length / 2 | derived | |

(Check the spreadsheet's power operator: `^` works in FreeCAD expressions; otherwise
use `pow(a; 2)` or `a * a`.)

Module constants in `openlute/soundboard.py` (shape ratios, like `HEEL_POLES`):
`OUTLINE_POLES` (the 8 (x ratio, y ratio) pairs from the spec: x × soundboard_end_x,
y × soundboard_half) and `OUTLINE_KNOTS = [0, 0.089443, 0.252982, 0.464758, 0.715542, 1]`
with multiplicities [4, 1, 1, 1, 1, 4].

Pure functions in `params.py`:
- `bridge_holes(p)` uses the existing `course_y`, with `bridge_treble_y` computed in
  Python as `bridge_string_offset + (courses - 1) * bridge_course_pitch / 2` (like
  `nut_strings`): [(y, z)], z = soundboard_face_z
  − bridge_height − bridge_height_slope × (bridge_y − y) + bridge_hole_drop.
  `bridge_holes` raises `ValueError` if a hole's edge is within 1.0 of a bridge end.
  Reference: 13 holes, y as in the spec (± 0.002), z −6.483 at y −45.378 and −6.186 at
  39.622 (± 0.01).
- `soundboard_expected(p)`: end_x, split_x, half (= body_width / 2), face_z.
- `check_params(doc)` in `document.py` also calls `bridge_holes`.

## 2. Builders: `openlute/soundboard.py`, registered in `document.PARTS` after the Nut

`build_soundboard_bottom(doc, v)` → body "SoundboardBottom"; `build_soundboard_top(doc,
v)` → body "SoundboardTop". Share one helper for the plate. Same rules as the other
parts: dimensions named and bound to `Params.` expressions, sketches fully constrained and
hidden, a single valid solid after each feature.

Plate (both bodies):
1. **Outline**: XY sketch, no offset. Two B-splines (the +Y side, and the −Y side with
   pole y negated), built with `Part.BSplineCurve().buildFromPolesMultsKnots(poles,
   mults, knots, False, 3)`, poles exposed and bound like the neck's. They share the
   tip point (0, 0); a line closes the end at x = soundboard_end_x. Bind each pole's x
   and y to `ratio * Params.soundboard_end_x` and `ratio * Params.soundboard_half`.
2. **Plate**: Pad, `Reversed = True` if needed so it spans z 0 → −2.5, Length
   `Params.soundboard_thickness`.
3. **Trim**: Pocket, through all, symmetric. An XY sketch rectangle covering the other
   half: for the bottom, x from soundboard_split_x to soundboard_end_x + 10; for the
   top, x from −10 to soundboard_split_x; |y| ≤ soundboard_half + 10.

Bridge (bottom body only, after Trim):
4. **BridgeBass** and **BridgeTreble**: XZ sketches at y = bridge_bass_y and
   y = bridge_treble_end_y. Each is the closed bridge profile at that end's height h
   (`Params.bridge_height_bass` / `_treble`). In XZ, with face = soundboard_face_z and
   "up" = −Z:
   - (tail_x − tail_run, face)
   - tail wing arc, radius bridge_tail_radius, centre at x = tail_x (horizontal tangent
     at the block), to (tail_x, face − tail_rise)
   - block face up to (tail_x, face − h + top_radius)
   - R top_radius round to the flat top at z = face − h
   - flat top, then the round down to (neck_x, face − h + top_radius)
   - block face down to (neck_x, face − neck_rise)
   - straight ramp to (neck_x + neck_run, face)
   - base line back along z = face.
5. **Bridge**: `PartDesign::AdditiveLoft`, Ruled, BridgeBass → BridgeTreble (a shear,
   so ruled is exact).
6. **Channel**: Pocket, symmetric, Length `Params.bridge_channel_length`, from an XZ
   sketch at y = bridge_y. A square of side bridge_channel centred on bridge_x in X,
   from z = face to face − bridge_channel.
7. **StringHoles**: Pocket, through all, symmetric, from a YZ sketch at offset bridge_x.
   One circle per `bridge_holes(v)` entry, radius bridge_hole_radius, centres bound to
   expressions (as the pegbox holes are).
8. **BassEndRound** (added in step 4): Pocket, through all, symmetric, from a YZ sketch
   at offset bridge_x: the waste outside an R bridge_end_radius quarter arc on the
   block's top edge at y = bridge_bass_y.

## 3. Tests: `tests/test_soundboard.py` (unittest; follow the others)

References: `.../7-course/printable/OL_R1_SndBrd-Bot.stl` and `OL_R1_SndBrd-Top.stl`
(skip if missing).

- Each body: valid single solid; sketches fully constrained and bound; under 30
  features; only the tip visible.
- Volume: bottom within 0.5 % of the STL (137812). Top within 0.3 % of STL volume +
  7689.5 (the rose holes are not cut yet; spec).
- Deviation (two-sided max, n = 4000):
  - plate outside the rose and the bridge: boxes cover the whole part, minus
    x (215, 305) × |y| < 45 (rose) and x (37, 57) × y (−51, 50.5) (bridge): < 0.3.
    Split this into a few boxes; any that miss the excluded areas are fine.
  - bridge block x (44.2, 51.4), y (−50.5, 49.7), z (−9.6, −2.6): < 0.1 in y bands
    1.2 clear of the hole axes, < 0.2 over the whole zone (the reference hole mouths
    flare; see "Acceptance" in the spec)
  - tail wing x (37.2, 44.3), z (−4.4, −2.55): < 0.1
  - neck ramp x (51.3, 56.4), z (−4.1, −2.55): < 0.15
- String holes: cylindrical faces of radius 0.9 with axis along X; centres match
  `bridge_holes` within 0.01.
- Bbox matches `soundboard_expected` (x, z), at reference and in the sweep. |y| max
  is not soundboard_half: the fitted spline peaks at 0.99923 × half (145.69), and the
  top half is widest at its joint edge (144.40). Compare with the outline spline
  trimmed to each half's x range (`outline_half_width` in `tests/test_soundboard.py`).
- Joints: `SoundboardTop.common(SoundboardBottom).Volume < 0.01` and their common face
  at x = split (`Top.Shape.section(Bottom.Shape)` is non-empty). Fretboard and Neck
  each have common volume < 0.01 with both halves.
- Sweep (×0.9 / ×1.1 via `set_params`, restore after): `body_width`,
  `soundboard_split_x`, `bridge_x`, `bridge_course_pitch`, `bridge_pair_gap`; also
  `bridge_y` and `bridge_string_offset` set to 0 (centred). Valid
  single solids, bbox as predicted, hole centres match `bridge_holes`, joints hold. If a
  case raises ValueError by the rule above, assert that it raises, and say which case
  in the commit message.
- `build({"courses": 6})`: 11 bridge holes.

Close documents you create in tests (`App.closeDocument(doc.Name)`).

Run: `python3 -m unittest discover -s tests` (all tests must pass).

## Constraints
- Only touch: `openlute/soundboard.py`, `openlute/params.py`, `openlute/document.py`,
  `openlute/sketch.py`, `tests/test_soundboard.py`, plus the existing-test guards listed
  at the top. Don't change other geometry.
- If a tolerance fails and you can't find a bug, stop and report the zone, the measured
  values and the worst points; don't loosen tolerances.
- Short docstrings, match the existing style. Commit when tests pass.
