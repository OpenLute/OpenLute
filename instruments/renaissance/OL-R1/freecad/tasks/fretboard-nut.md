# Task: Fingerboard and Nut builders and tests

**Status: done (2026-10-31).** Results are in `docs/fretboard-nut-spec.md`. Kept as the reference spec.

Read first: `docs/fretboard-nut-spec.md` (geometry; values are measured, don't
re-measure), `openlute/neck.py` and `openlute/pegbox.py` (patterns to copy),
`openlute/sketch.py`, `openlute/params.py`, `openlute/document.py`, `tests/test_neck.py`,
`tests/test_pegbox.py`.

Sketch planes (verified): `YZ_Plane`: u = +Y, v = +Z, normal +X. `XZ_Plane`: u = +X,
v = +Z, normal **−Y**. `XY_Plane`: u = +X, v = +Y, normal +Z. Playing side is −Z, so
"top" of the nut means more negative Z.

## 1. Parameters (`openlute/params.py`)

Add `FRETBOARD_ROWS` and `NUT_ROWS`; `ROWS = NECK_ROWS + PEGBOX_ROWS + FRETBOARD_ROWS +
NUT_ROWS`. Exactly these rows:

| alias | value | kind | note |
|---|---|---|---|
| fretboard_start_x | 433.11 | const | body end of the fingerboard (soundboard top edge) |
| fretboard_thickness | 2.9 | const | |
| fretboard_inset | 0.08 | const | side edge inside the neck's base edge |
| fretboard_edge_radius | 1.0 | const | round on the two long playing-side edges |
| fretboard_end_x | =neck_front_x | derived | |
| fretboard_top_z | =neck_base_z | derived | glued face |
| fretboard_bottom_z | =neck_base_z - fretboard_thickness | derived | playing face |
| fretboard_half_start | =neck_half_heel - neck_taper * (fretboard_start_x - neck_heel_x) - fretboard_inset | derived | |
| fretboard_half_end | =neck_half_heel - neck_taper * (fretboard_end_x - neck_heel_x) - fretboard_inset | derived | |
| nut_course_pitch | 9.12 | param | centre to centre of adjacent courses |
| nut_pair_gap | 2.30 | param | string to string within a course |
| nut_string_offset | 0.52 | param | midpoint of the two outer slots in Y (measured; 0 centres them) |
| nut_length | 5.0 | const | along X, ending at the pegbox front |
| nut_height | 2.0 | const | proud of the fingerboard |
| nut_inset | 1.0 | const | side inside the fingerboard edge |
| nut_edge_radius | 1.5 | const | round on both top edges |
| nut_slot_width | 1.0 | const | |
| nut_slot_radius | 4.06 | const | slot floor arc in XZ |
| nut_slot_dx | 1.83 | const | nut back to the floor arc centre, along X |
| nut_slot_dz | 2.52 | const | nut base to the floor arc centre, along +Z |
| nut_treble_y | =nut_string_offset + (courses - 1) * nut_course_pitch / 2 | derived | the single chanterelle's slot |
| nut_front_x | =fretboard_end_x | derived | |
| nut_back_x | =nut_front_x - nut_length | derived | |
| nut_base_z | =fretboard_bottom_z | derived | |
| nut_top_z | =nut_base_z - nut_height | derived | |
| nut_half_back | =fretboard_half_start - (fretboard_half_start - fretboard_half_end) * (nut_back_x - fretboard_start_x) / (fretboard_end_x - fretboard_start_x) - nut_inset | derived | |
| nut_half_front | =fretboard_half_end - nut_inset | derived | |

Pure functions (no FreeCAD), computed independently of the sheet:
- `nut_strings(p)`: list of slot centre y, length 2 × courses − 1:
  y_j = nut_treble_y − (j // 2) × pitch − (j % 2) × (pitch − pair_gap). Raise
  `ValueError` if any slot's outer wall (|y| + slot_width / 2) is within 0.5 of the nut's
  side at the nut back (`nut_half_back`).
- `fretboard_expected(p)`: start_x, end_x, top_z, bottom_z, half_start, half_end.
- `nut_expected(p)`: back_x, front_x, base_z, top_z, half_back, half_front.

Reference values: fretboard half 38.27 / 31.38 (± 0.01), nut half 30.54 / 30.38 (± 0.02),
slots as listed in the spec.

## 2. Builders, registered in `document.PARTS` after the Pegbox

Same rules as the neck and pegbox: every dimensional constraint named and bound with
`dim(...)` to a `Params.` expression, every sketch fully constrained, sketches hidden,
single valid solid after each feature.

### `openlute/fretboard.py`, `build_fretboard(doc, v)`, body "Fretboard"
1. **StartProfile** and **EndProfile**: YZ sketches at offsets fretboard_start_x and
   fretboard_end_x. Each a closed profile: top edge z = top from −half to +half, vertical
   sides down to bottom + edge_radius, quarter arcs R edge_radius (tangent) to the bottom
   edge z = bottom. half = that end's half-width.
2. **Plate**: `PartDesign::AdditiveLoft`, Ruled, Profile StartProfile, Sections
   [EndProfile]. (Ruled is exact here: the taper is linear and the radius constant.)

### `openlute/nut.py`, `build_nut(doc, v)`, body "Nut"
1. **Profile** (XZ sketch, no offset): base line z = base from back to front, vertical
   0.5 (`nut_height - nut_edge_radius`) at each end, R nut_edge_radius tangent arcs to the
   top line z = top.
2. **Bar**: Pad, `SideType = "Symmetric"`, Length `2 * (Params.nut_half_back + 2)`.
3. **Trim**: Pocket, through all, symmetric, from an XY sketch at offset nut_base_z: on
   each side a quad outside the line through (back, ±half_back) and (front, ±half_front),
   extended 1 mm beyond back and front, out to |y| = half_back + 10.
4. **Slots**: the slot removes everything below the floor arc (z less than the arc's
   lower branch). Floor centre (back + nut_slot_dx, base + nut_slot_dz), radius R.
   - **SlotProfile** (XZ sketch): closed region from (cx − R, cz) down to
     (cx − R, top − 1), across to (cx + R, top − 1), up to (cx + R, cz), then the lower
     half of the floor circle back to (cx − R, cz). Attach it at y = nut_treble_y (XZ
     normal is −Y, so the offset is `-Params.nut_treble_y`; check with the bbox).
   - **SlotsEven**: Pocket symmetric, Length nut_slot_width, through the slot at the
     treble position; then **PatternEven**: `PartDesign::LinearPattern` of SlotsEven,
     direction −Y, `Occurrences = courses`, spacing `Params.nut_course_pitch` (bind the
     spacing or overall length to an expression; read the 1.1 property names from
     `PropertiesList`, e.g. `Mode`, `Offset`, `Length`).
   - **SlotProfileOdd**, **SlotsOdd**, **PatternOdd**: the same at
     y = nut_treble_y − (nut_course_pitch − nut_pair_gap), `Occurrences = courses − 1`.
   - If LinearPattern can't be bound or doesn't recompute after a `set_params` change,
     stop and report what you tried; don't fall back to one feature per slot.

## 3. Tests: `tests/test_fretboard.py`, `tests/test_nut.py` (unittest; follow the others)

References: `.../7-course/printable/OL_R1_Fret-Board.stl` and `OL_R1_Nut.stl` (same
directory as the pegbox's; skip if missing).

Fretboard:
- Valid single solid; volume within 0.3 % of the STL (43877); deviation (two-sided max,
  n = 3000) over the whole part < 0.1; sketches fully constrained and bound; under 30
  features; only the tip visible.
- `fretboard_expected` matches the bbox (tessellated, ±0.02) at reference and in the
  sweep.
- Joint: `Neck.common(Fretboard).Volume < 0.01`; the fretboard's top face is at
  neck_base_z (1e-6).
- Sweep: `neck_length`, `neck_width_heel`, `neck_width_end` at ×0.9 / ×1.1: valid single
  solid, bbox matches `fretboard_expected`, joint check holds. Restore after each.

Nut:
- Valid single solid; volume within 1.5 % of the STL (505); sketches fully constrained and
  bound; under 30 features; only the tip visible.
- Deviation, two-sided max, n = 3000, Y bands between slots: for each pair of adjacent
  slot centres more than 4 apart (the 6.82 gaps) the box y (left + 1.5, right − 1.5),
  x (645.7, 650.9), z (−4.6, −2.4): < 0.15 (all such bands combined is fine). Whole part:
  < 0.5.
- Slots: for each `nut_strings` centre, the solid has no material at
  (back + nut_slot_dx, y, top + 0.2) and has material at (back + nut_slot_dx, y + 1.0 or
  − 1.0 whichever is between slots, top + 0.2) — use `Shape.isInside(point, 1e-6, True)`.
- Joints: `Fretboard.common(Nut).Volume < 0.01`; nut base at fretboard bottom; nut front
  at the pegbox front x.
- Sweep: `nut_course_pitch` ×0.9 (×1.1 must raise ValueError from `nut_strings` at
  reference width, so test that it raises; the builder calls `nut_strings` at build), 
  `nut_pair_gap` ×0.9 / ×1.1, `neck_length` ×0.9 / ×1.1, `neck_width_end` ×1.1: valid
  single solid, slot checks hold, joint checks hold.
  - Note: `set_params` can't run the builder's check. Add `check_params(doc)` in
    `document.py` that reads the sheet values and calls `peg_holes` and `nut_strings`
    (raising their ValueError); call it from `set_params` after recompute. Test it.
- `build({"courses": 6})`: 11 slots.

Close documents you create in tests (`App.closeDocument(doc.Name)`).

Run: `python3 -m unittest discover -s tests` (all tests must pass).

## Constraints
- Only touch: `openlute/fretboard.py`, `openlute/nut.py`, `openlute/params.py`,
  `openlute/document.py`, `openlute/sketch.py`, `tests/test_fretboard.py`,
  `tests/test_nut.py`. Don't change other parts' geometry or tests.
- If a tolerance fails and you can't find a bug, stop and report the zone, the measured
  values and the worst points; don't loosen tolerances.
- Short docstrings, match the existing style. Commit when tests pass.
