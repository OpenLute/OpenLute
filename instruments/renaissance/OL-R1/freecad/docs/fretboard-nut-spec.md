# Spec: Fingerboard and Nut

Reference: pinned STLs `OL_R1_Fret-Board.stl` and `OL_R1_Nut.stl`, measured 2026-10-31
by planar sections. Frame and status letters as in `neck-pegbox-spec.md` (M measured,
~ approximate, I inferred). Playing side is −Z: the fingerboard is glued under the neck's
flat base, and the nut sits on the fingerboard's playing face.

## Fingerboard (body `Fretboard`)

- **Plan** (M): a trapezoid from x 433.11 (where the soundboard top ends) to the pegbox
  front x 650.81. Half-width 38.27 → 31.38.
  - **I:** the sides follow the neck taper, 0.08 inside the neck's base edge (the neck
    model's base edge is 38.343 at x 433.11 and 31.469 at 650.81, so the inset is
    0.07–0.09).
  - `fretboard_start_x` is now `body_length` (variants plan step 3), 433.11 at the reference.
- **Section** (M): a flat plate 2.9 thick, z 0.4 (the neck base) → −2.5. The two long
  playing-side edges are rounded R 1.0. The ends are square. There are no fret slots
  (gut frets are tied on).
- Volume check: plate 43972 − rounds 93 = 43879; reference 43877.
- Status (2026-10-31, `tests/test_fretboard.py`): ruled loft between two end sections.
  Volume 43867 vs reference 43877 (−0.02%); max two-sided deviation 0.011. The sweep of
  `neck_length`, `neck_width_heel` and `neck_width_end` at ±10% passes.

## Nut (body `Nut`)

- **Bar** (M): x 645.81 → 650.81 (5.0, ending at the pegbox front), z −2.5 → −4.5 (2.0
  proud of the fingerboard). Both top edges along Y are rounded R 1.5, leaving a 2.0 flat
  top and 0.5 of vertical face at each end.
- **Sides** (M): parallel to the fingerboard edge, 1.0 inside it (half-width 30.54 at the
  back, 30.38 at the front).
- **String slots** (M, floor ~): 2 × courses − 1 = 13 slots, each 1.0 wide with
  vertical walls (the reference flares by about 0.4 at the top; not modelled, about 1 % of
  the volume).
  - Centres in Y: 27.88 (the single chanterelle), then pairs 21.06/18.76, 11.94/9.64,
    2.82/0.52, −6.30/−8.60, −15.42/−17.72, −24.58/−26.88. Course pitch 9.12, pair gap
    2.30. String j has y = 27.88 − (j // 2) × 9.12 − (j % 2) × (9.12 − 2.30).
  - The pattern is about 0.5 off centre: outer strings at +27.88 and −26.88. Decision
    (2026-10-31): a parameter, `nut_string_offset` = 0.52 (the outer slots' midpoint
    under the spacing rule), so 0 centres the pattern; `nut_treble_y` is derived from it.
  - Floor: an arc in XZ, R 4.06, centre x 647.64 (back + 1.83), z 0.02 (base + 2.52).
    Slot depth below the flat top is about 0.46 at its shallowest (x 647.6) and reaches
    the base near the front edge, where the strings break toward the pegbox. Fit
    residual 0.02.
- Volume: the model gives about 510; reference 505 (the difference is the flare).
- Status (2026-10-31, `tests/test_nut.py`): volume 510.0 vs reference 504.9 (+1.0%,
  the unmodelled flare). Deviation between slots 0.08 (limit 0.15), whole part 0.20
  (limit 0.5). Slots are two LinearPatterns (even and odd strings) bound to
  `Params.courses` and `Params.nut_course_pitch`; `courses` 6 gives 11 slots.
  - `nut_strings` refuses layouts whose outer slot wall comes within 0.5 of the nut side.
    At reference widths that refuses `nut_course_pitch` ×1.1, `neck_width_end` ×0.9,
    and 8 courses unless the pitch is under 8.43. Since variants step 5 part 2 the neck
    widths follow the strings, so only a small `neck_margin_end` (under about 5.3)
    trips it.
