# Plan: Renaissance variants

Goal: a set of named Renaissance lute presets (course count, size, string length),
each buildable as printable parts, plus user overrides on top. FreeCAD-only for
now; a web GUI comes later, so keep every decision usable without FreeCAD (see
"Web-ready rules").

Inspiration: Lauri Niskanen's Lute Designer (GPLv3); what we take from it is logged
in `lutedesigner-provenance.md`.

## Decisions (agreed 2026-11-07)

- Renaissance variants first. Other pegbox and extension styles (archlute,
  theorbo, swan neck) come later, each as its own builder.
- The bowl stays OL-R1 style: a printed shell revolved from the outline half. It
  gets no rib geometry or rib calculations. Decorative rib lines may be added
  later as a separate optional feature.
- Single user in FreeCAD for now; web GUI later.
- Printer bed: 305 × 305 × 280 mm. OL-R1's parts fit it "just right". Measured
  from the pinned STLs, the widest parts are SndBrd-Bot and Bowl-Bot (291.6 in
  Y), then Bowl-Top (288.5) and SndBrd-Top (288.9). The longest is Bowl-Top
  (243.2 in X), and the tallest is the Pegbox (185 in Z). So the width has
  13.4 mm to spare (about +4.5%, less a print margin). Length and height have
  plenty, if the split positions follow the body.
- No historical sources are available. The first presets derive from OL-R1's own
  proportions: string length is the main control, body length and width scale
  with it, and course count changes only the neck, nut and bridge. Presets are
  therefore OL-R1-shaped lutes, not copies of particular historical instruments.
  Their descriptions must say so.
- Presets wider than the bed (larger lutes, roughly string length > 62 cm) need a
  centreline split of the bowl and soundboard. That is a separate later step, not
  part of steps 1–7. Until then, `validate` rejects them.

- Every variant keeps OL-R1's pegbox, bent back about 90° from the neck (decided
  2026-11-13). The pegbox follows the courses and string sizes, never a different
  angle; other angles belong to the later pegbox styles, if ever.

## Where we start

- The outline is a clamped cubic B-spline with pole ratios fitted to OL-R1. It is
  scaled only by `body_width`, and its length is fixed by `fretboard_start_x`.
- `neck_heel_x`, `fretboard_start_x` and `bowl_block_x` are constants, so body
  length and string length can't change. The only lever is `bridge_x`.
- Many constants are absolute X positions measured from OL-R1, for example
  `bowl_bar1_x`, the braces, and `bowl_tab_k_*`.
- Tests sweep one parameter at a time within ±10%. No combinations are tested,
  and no limits are known.
- `courses` works for the pegbox, nut and bridge. Neck width and string spacing are
  not derived from it.
- Upstream has only OL-R1 7-course. Other variants have no reference STL, so they
  are verified by self-consistency (valid solids, no interference, bed fit,
  spacing rules), not by deviation.

## Steps

Each step stops for review.

1. **Robustness baseline** (done 2026-11-07: `param-limits.md`). Write a combination test: a few fixed
   multi-parameter sets within the tested ranges. Write a boundary-search script
   (in `tools/`, not the unit suite) that widens each parameter until a check
   fails, and record the safe ranges in the Params notes. This shows what breaks
   before anything changes.
2. **Outline construction: research and decision** (done 2026-11-07: keep the
   B-spline; see the result below). Read how Lute Designer's
   "classical construction" builds the outline, and log it. In pure Python, fit
   two candidates to the OL-R1 outline:
   - (a) tangent arcs from a few radii;
   - (b) a B-spline whose poles come from a few design dimensions (length, width,
     position of the widest point, shoulder fullness).

   Report the maximum deviation of each. *Stop:* you pick one. Constraint: the
   bowl revolve must stay robust. Arcs give toroidal faces, which should be
   faster and more stable than the current B-spline faces.

   Result (`tools/fit_outline.py`): arcs fit OL-R1 to a max of
   2.96 mm without a shoulder arc and 2.68 mm with one (RMS 1.97 / 1.77 mm), against
   0.21 mm for the current spline and a 0.3 mm tolerance. Without the shoulder, the fit
   settles close to Lute Designer's default proportions (R_bottom 9.0 units, R_side
   5.75). Decision: keep the current pole ratios and stretch them with `body_length`
   and `body_width` in step 3, so OL-R1 stays exact. Arcs may come back later as an
   optional "classical" outline for other variants.
3. **Outline builder** (done 2026-11-08: `body_length`, `tests/test_body_length.py`;
   builds clean from 424.45 to 454.77; at 411.45 the top braces hit BowlTop and at
   476.42 BowlBottom has 0 solids, both for step 4). Keep the pole ratios (step 2), scaled by length and width. Make `body_length` a parameter,
   and derive `soundboard_end_x`, `neck_heel_x` and `fretboard_start_x` from it.
   The soundboard, bowl, braces and socket follow. The OL-R1 reference tests must
   still pass at the agreed tolerances (0.3 mm curved, 0.1 mm joints), or the
   tolerance is renegotiated explicitly.
4. **Make the absolute constants relative.** (done 2026-11-08: clean from body
   length ×0.95 to ×1.1 and width ×0.9 to ×1.1, fresh and through `set_params`; at
   length ×0.9 the tail brace overlaps BowlBottom by 2.209 mm³, just over the 2.0
   allowance, left for the small presets; see `param-limits.md`.) Part 3
   fixed five bowl pocket depths that ignored a changed
   `body_width` on recompute. Bar 2, the lugs, crown tab and doublers were already
   offsets from the splits, and the strap sits at the tail. Decided 2026-11-08: editable
   positions become fractions of the body (`<name>_ratio` params), with the mm values
   as derived rows. Part 1: braces and connector. Part 2: splits, rose, bowl
   end block and bar 1; the bowl split is a fixed 17 mm
   gap ahead of the soundboard split, not a fraction (step 1: under ~17 they collide). Express braces, bowl bars, lugs,
   tab ratios, `rose_x`, the split positions and the strap position as fractions
   of the body (or as offsets from features that already move). Reference values
   must not change. Combination sweeps now include `body_length`.
5. **String length and courses.** Part 1 (`tasks/strings-1-length.md`): OL-R1 measured
   2026-11-08 at a 596.32 mm speaking length (nut slot apex to the bridge hole
   mouths) with the body joining at fret 7.719, not 8. Decided 2026-11-08:
   `string_length` is measured between those points, `frets_to_body` is real-valued
   (default OL-R1's 7.719; presets may use 8), the neck widths become derived only
   (string fan plus margins), and the pegbox width follows the neck end width at
   OL-R1's ratio (0.884), never narrower than OL-R1's 56.72 (decided 2026-11-09:
   the pegs barely fit). Part 2: widths from courses (neck, pegbox, bridge length;
   at 8 courses the 100 mm bridge is too short). Part 3: `courses` rebuild checks, 6 to 8
   courses supported (decided 2026-11-11), with `pegbox_length` derived from the
   courses (exactly what the pegs need; 185.0 for OL-R1).
   - Neck length is derived from `string_length` and `frets_to_body` (the
     historical rule: the body joins at about the 8th fret). Check what OL-R1
     implies first.
   - `bridge_x` follows from those two.
   - Nut and bridge widths come from `courses` and the spacing parameters.
   - Neck widths come from nut and bridge widths plus margins.
   - `courses` becomes a whole-instrument rebuild parameter.
6. **Preset layer and CLI.** Started 2026-11-11 on `variants/presets`, in three parts:
   part 1 (`resolve`, `validate`, R7), part 2 (CLI, STL
   export), then part 3: the other presets, with their numbers checked on real builds
   before the task is written. Part 3 done 2026-11-13 (`presets/*.json`,
   `tests/test_presets_build.py`). The small presets' ×0.922 body first needed
   `bowl_tip_run` to scale with `body_length` (the tip arc flipped near ×0.93) and
   the tail-brace allowance raised to 2.5 mm³ (`docs/param-limits.md`). R7-slim's
   (then R7-travel) overall length is not compared with the 832 mm guide: that length includes a
   pegbox bent back only 45°, and every preset keeps OL-R1's pegbox at about 90°
   to the neck (decided 2026-11-13, see Decisions). Preset list and names as proposed below (agreed
   2026-11-11). First, `reference_values` now raises on an override of a derived or
   unknown row: it used to drop it silently, which let stale sweeps over
   formerly-param rows pass in step 5 part 1.
   - `presets/*.json`: name, description, and overrides of the "param" and
     "build" rows only.
   - `resolve(preset, overrides)` → the merged input overrides, and
     `validate(overrides)` → list of problems, both pure Python. (`validate` takes the
     input overrides rather than every value, so it can report rows that can't be
     set.)
   - `python3 -m openlute.build --preset X --set k=v --out DIR` writes the
     FCStd and one STL per printed part.
   - Proposed first presets (to be agreed at this step):
     - R7: OL-R1 unchanged.
     - R8: OL-R1 body, 8 courses, with a wider neck, nut and bridge.
     - R6-small (renamed R6-travel 2026-11-13): about 55 cm string length, the body scaled down
       proportionally.
     - R7-small (renamed R7-travel 2026-11-13; `--preset R6-small`/`R7-small` still
       load them, `presets.RENAMED`): the same body, with 7 courses.
     - The first R7-travel (renamed R7-slim 2026-11-13: it is slimmer, not shorter,
       the same length as R7; the name R7-travel went to the shorter R7-small): 7
       courses at
       OL-R1's string length, on a narrower, shallower body. A rough guide (a commercial 7-course travel lute's published specs,
       dimensions only, noted 2026-11-08): scale 597 mm, overall 832 × 267 × 140 mm
       (32.75 × 10.5 × 5.5 in), pegbox angle 135°. Width 267 is `body_width` ×0.916,
       and the revolved bowl is half the width deep (133.5 + soundboard ≈ 140), so the
       height follows. Needs step 4 (body width ×0.9 currently breaks the braces).
       The guide's overall length includes its pegbox, bent back only about 45°;
       the presets keep OL-R1's 90° pegbox, so 832 is not a check value (decided
       2026-11-13). R7-slim matches the guide's scale, width and depth.
7. **Printability checks.** (done 2026-11-13: `openlute/printability.py`, checked after
   the build by `python3 -m openlute.build --bed --margin`, exit 3, since part sizes need
   a build; measured on the STL triangles, as `Shape.BoundBox` is loose until
   tessellation; every preset fits the default bed.) Check every printed part's bounding box against the
   bed size (`bed_x`, `bed_y`, `bed_z`, default 305 × 305 × 280, with a print
   margin parameter, default 3 mm a side, so the widest part may be 299 mm). Parts may be placed rotated about Z; the smallest XY
   footprint counts. If a body doesn't fit, `validate` reports it
   rather than adding a split; automatic split counts are later.

Later: centreline split for bodies wider than the bed; decorative rib lines on the bowl exterior; other pegbox and extension
styles; the web GUI.

## Web-ready rules (apply from step 1)

- Parameters, presets, resolution, validation and the outline maths stay pure
  Python with no FreeCAD import, as `params.py` already does. A web front end can
  then show a 2D outline preview and validation errors without building
  anything.
- One entry point builds from a resolved value set, with no GUI state. A server
  later calls the same CLI.
- Presets are data (JSON), not code. Parameter metadata (kind, unit, note, safe
  range) stays in the row tables so a form can be generated from them.

## Open questions

- ~~The exact preset list and string lengths (step 6)~~: OL-R1's string length was
  measured at step 5 (596.32 mm, nut slot apex to the bridge hole mouths) and the
  presets agreed 2026-11-11 (step 6).
- ~~R7-slim's (then R7-travel) overall length against the 832 mm guide~~: dropped 2026-11-13; the
  presets keep OL-R1's 90° pegbox, so the guide's 45° length doesn't apply.
- ~~Most rows of `param-limits.json` predate the failed-recompute check~~: a full
  sharded refresh on 2026-11-13 reproduced every row unchanged (`param-limits.md`).
