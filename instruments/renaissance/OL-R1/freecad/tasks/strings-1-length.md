# Design notes: string length and frets to body set the neck and bridge (variants plan step 5, part 1)

## Why
`neck_length` and `bridge_x` are independent mm params, so the string length is only
implied. Step 5 makes the string length the control, with the historical rule for where
the body joins the neck (`frets_to_body`).

## OL-R1 (measured 2026-11-08 from the params, which match the pinned STLs)
- Strings leave the nut at the slot-floor apex, `nut_back_x + nut_slot_dx` = 647.63, and
  leave the bridge at the hole mouths on the block's neck face, `bridge_x +
  bridge_block_width / 2` = 51.31. Speaking length 596.32 (599.82 to the block centre).
- Nut to body joint (`body_length` 433.11): 214.52, which is fret 7.719, not 8 (fret 7 is
  at 198.3, fret 8 at 220.7).

## Decisions (2026-11-08)
- `string_length` = nut slot apex to bridge hole mouths (596.32 for OL-R1).
- `frets_to_body` is real-valued; its default is OL-R1's 7.719 (exact Python expression), so the
  reference geometry doesn't change. Presets may use 8.
- (For part 2) neck widths are derived only, from the string fan plus margins; the
  pegbox width follows the neck end width at OL-R1's ratio.

## Do
1. `openlute/params.py`: a `STRING_ROWS` group after `BODY_ROWS`:
   - params `string_length` 596.32, `frets_to_body` `-12 * math.log2(1 - (647.63 -
     433.11) / 596.32)`;
   - `nut_length` and `nut_slot_dx` move here from `NUT_ROWS` (derived rows are evaluated
     in row order, and `neck_length` needs them);
   - derived `string_nut_x` `=body_length + string_length * (1 - pow(2, -frets_to_body / 12))`
     and `string_bridge_x` `=string_nut_x - string_length`.
   - `neck_length` becomes derived: `=string_nut_x - nut_slot_dx + nut_length - neck_heel_x`.
   - `bridge_x` becomes derived, after `bridge_block_width`:
     `=string_bridge_x - bridge_block_width / 2`.
   - `reference_values` evaluates with `pow` available (FreeCAD's sheet takes
     `pow(a, b)` too; `^` would be XOR in Python).
   - Pure helper `strings_for(p, neck_length, bridge_x)` → `{"string_length",
     "frets_to_body"}` giving those positions, so existing sweeps and combination sets
     keep the geometry they were tested at.
2. Tests to update (they set `neck_length` / `bridge_x`, which are no longer params):
   `tests/test_pegbox.py` neck length sweep, `tests/test_fretboard.py` `SWEEP_PARAMS`,
   `tests/test_soundboard.py` bridge X cases, `tests/test_combinations.py` sets: each goes
   through `strings_for`.
3. New `tests/test_strings.py`: pure (OL-R1 values exact; `frets_to_body` 8 puts fret 8
   at the body joint; `strings_for` round-trips) and one build (setting `string_length`
   and `frets_to_body` moves the nut front and the bridge block in the model as predicted).
4. `docs/param-limits.md`: `neck_length` / `bridge_x` rows become derived; note it.

## Check
`python3 -m unittest discover -s tests` with the reference STLs (about 70 min).
