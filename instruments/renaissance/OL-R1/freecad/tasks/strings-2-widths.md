# Task: neck, pegbox and bridge widths follow the strings (variants plan step 5, part 2)

Done on `variants/step5-strings` after part 1 (`strings-1-length.md`).

## Why
`neck_width_heel`, `neck_width_end`, `pegbox_width` and `bridge_length` are fixed mm
values, so more courses or a wider string pitch overflow them: at 8 courses the 15
bridge holes span 99.2 of the 100 mm bridge, and the reference nut refuses pitches
over 8.43. Decided 2026-11-08: the neck widths are derived only (string fan plus
margins), and the pegbox width follows the neck end width at OL-R1's ratio.

## OL-R1 (from the params; they match the pinned STLs)
- Outer strings span `(courses − 1) × pitch`: 54.72 at the nut, 85.0002 at the bridge.
  The fan between them is linear in X from `string_bridge_x` 51.31 to `string_nut_x`
  647.63.
- Fan spread 66.67 at the heel face (x 412.2) and 55.58 at the neck end face
  (x 630.8): total margins 11.34 and 8.60 (both sides together; the string offsets
  stay separate params).
- Pegbox width / neck end width = 56.72 / 64.17 = 0.8839.
- Bridge: outer holes 10.0 from the treble end and 5.0 from the bass end (each
  4.9999, from the 14.1667 pitch), so `bridge_y` = `bridge_string_offset` + 2.5.
  Channel 90 = bridge 100 less 5 a side.
- Soundboard half-width at the bridge (x 37–56) is 125–135; an 8-course bridge
  (114.2) needs 57.

## Do
1. `openlute/params.py` (derived rows after the rows they use; OL-R1 values exact):
   - `courses`, `nut_course_pitch` and `bridge_course_pitch` move into `STRING_ROWS`
     (unchanged), with derived `string_spread_nut` and `string_spread_bridge`.
   - `NECK_ROWS`: params `neck_margin_heel`, `neck_margin_end` (exact expressions);
     `neck_width_heel` / `neck_width_end` derived after `neck_end_x`: fan spread at
     that X plus the margin.
   - `PEGBOX_ROWS`: param `pegbox_width_ratio` 56.72 / 64.17 and param
     `pegbox_min_width` 56.72; derived `pegbox_width` = max(end × ratio, floor).
     Decided 2026-11-09: never narrower than OL-R1, because its tuning pegs barely fit.
     Without the floor a 6-course pegbox (48.53) also breaks: it builds as one solid only
     from 50.0. With the floor, 6 courses builds clean, overhanging the 54.91 neck end by
     about 0.9 a side.
   - `SOUNDBOARD_ROWS`: params `bridge_end_treble`, `bridge_end_bass` (outer hole
     centre to bridge end); derived `bridge_length`, `bridge_y`; const
     `bridge_channel_inset` 5 and derived `bridge_channel_length`.
   - Pure helpers: `string_spread(p, x)`, and `widths_for(p, neck_width_heel=None,
     neck_width_end=None, pegbox_width=None)` → the margin / ratio overrides that
     reach those widths (the tests' old cases keep their geometry).
2. Tests: sweeps and sets that set the old params go through `widths_for`
   (`test_bowl`, `test_fretboard`, `test_nut`, `test_combinations`, `test_soundboard`
   `bridge_y` case). Rejection tests whose trigger no longer rejects (nut pitch ×1.1,
   bridge pitch ×1.1, 8 courses at the reference nut) become "fits and widens" checks,
   and the rollback checks use a too-small margin instead. Pure tests use
   `reference_values(overrides=...)`, not a mutated dict, so derived rows follow.
3. New tests in `tests/test_strings.py`: OL-R1 widths exact; more courses widen the
   neck, pegbox and bridge as predicted; a built 8-course instrument (pegbox 210) has
   the predicted nut, bridge and pegbox widths.
4. Docs: `neck-pegbox-spec.md` and `soundboard-spec.md` rows; `param-limits.md` note.

## Check
`python3 -m unittest discover -s tests` with the reference STLs (about 70 min).
