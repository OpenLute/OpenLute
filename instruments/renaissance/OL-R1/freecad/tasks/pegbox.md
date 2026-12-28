# Task: Pegbox builder (`openlute/pegbox.py`) and tests

**Status: done (2026-10-31)**, plus a Cavity pocket (1b below) added after the reference check. Results are in
`docs/neck-pegbox-spec.md`, "Acceptance".

Read first: `openlute/neck.py` (the pattern to copy), `openlute/sketch.py`,
`openlute/params.py`, `openlute/document.py`, `tests/test_neck.py`,
`docs/neck-pegbox-spec.md` ("Pegbox" section; this file supersedes it where they differ).

Frame: mm. X along the instrument; the pegbox spans x 630.81 → 650.81 (back face → front
face). Y = 0 is the centreline. Z up; the pegbox spans z 6 → 191. All values below are
measured from the reference STL and are correct; do not re-measure.

Sketch planes (verified): `YZ_Plane`: u = +Y, v = +Z, normal +X. `XZ_Plane`: u = +X,
v = +Z, normal **−Y**. `XY_Plane`: u = +X, v = +Y, normal +Z. A sketch's attachment offset
(`sketch(body, name, plane, offset_expr)`) moves it along its normal. Pad goes along the
normal (`Reversed = True` flips it); Pocket goes against the normal by default.

## 1. Parameters: add `PEGBOX_ROWS` to `openlute/params.py`

Append to `ROWS` (`ROWS = NECK_ROWS + PEGBOX_ROWS`). Use exactly these rows:

| alias | value | kind | note |
|---|---|---|---|
| pegbox_length | 185.0 | param | bottom (on the tongue) to top |
| pegbox_width | 56.72 | param | width at the bottom; independent of the neck |
| peg_hole_edge_offset | 10.0 | param | tapered side edge to hole centre, along Y |
| peg_hole_bottom_offset | 30.18 | param | pegbox bottom to the first hole's centre |
| peg_hole_pitch | 11.655 | param | Z step between consecutive holes |
| courses | 7 | build | holes = 2 × courses − 1; changes the feature count, so rebuild |
| pegbox_top_ratio | 0.7052 | const | top width / bottom width |
| pegbox_plate_ratio | 0.6 | const | face plate thickness / pegbox_depth |
| pegbox_block_height | 17.03 | const | solid bottom block |
| pegbox_cap_height | 2.0 | const | solid top cap |
| pegbox_wall | 2.0 | const | side wall / fin thickness |
| peg_hole_radius | 5.0 | const | ukulele tuner holes |
| peg_hole_top_margin | 14.96 | const | minimum distance from the last hole centre to the top |
| fin_radius | 7.5 | const | stem-support fin disc |
| fin_centre_dx | 10.05 | const | back face to fin disc centre, along X |
| fin_drop | 5.15 | const | fin disc centre is this far below its hole centre |
| ramp_radius | 16.5 | const | first fin on each side: ramp arc |
| ramp_drop | 12.03 | const | ramp arc centre is this far below the side's first hole |
| top_big_radius | 14.49 | const | top wall piece on the side without the last hole |
| top_big_drop | 1.44 | const | its arc centre is this far below the cap bottom |
| top_small_radius | 1.74 | const | top wall piece on the side of the last hole |
| top_small_drop | 0.22 | const | its arc centre is this far below the cap bottom |
| shaft_radius | 3.5 | const | 1/4 in reinforcement rod |
| shaft_dx | 14.0 | const | back face to shaft axis, along X |
| pegbox_dowel_depth | 17.0 | const | dowel hole depth into the pegbox |
| pegbox_back_x | =neck_end_x | derived | |
| pegbox_front_x | =neck_front_x | derived | |
| pegbox_bottom_z | =tongue_top_z | derived | |
| pegbox_top_z | =pegbox_bottom_z + pegbox_length | derived | |
| pegbox_half_bottom | =pegbox_width / 2 | derived | |
| pegbox_half_top | =pegbox_half_bottom * pegbox_top_ratio | derived | |
| pegbox_slope | =(pegbox_half_bottom - pegbox_half_top) / pegbox_length | derived | half-width lost per mm of Z |
| pegbox_plate_back_x | =pegbox_front_x - pegbox_depth * pegbox_plate_ratio | derived | |
| pegbox_block_top_z | =pegbox_bottom_z + pegbox_block_height | derived | |
| pegbox_cap_bottom_z | =pegbox_top_z - pegbox_cap_height | derived | |

Kind `build`: editable only when building. In `document.py`, `_write_params` accepts
overrides for kinds `param` and `build`; `set_params` keeps rejecting everything except
`param`, and for a `build` row raises `ValueError` saying to rebuild with
`build({"courses": n})`. `param_names()` stays params only.

Also add to `params.py` (pure Python, no FreeCAD):

```python
def peg_holes(p):
    """[(y, z), ...] hole centres, in order; raises ValueError if they don't fit."""
```
- n = 2 × courses − 1. Hole i (from 0): z_i = bottom_z + peg_hole_bottom_offset + i × pitch,
  where bottom_z = tongue_top_z. Side s_i = −1 for even i (first hole on −Y), +1 for odd.
  y_i = s_i × (half_bottom − slope × (z_i − bottom_z) − peg_hole_edge_offset), with
  half_bottom = pegbox_width / 2 and slope = half_bottom × (1 − pegbox_top_ratio) / pegbox_length.
- If the last z > bottom_z + pegbox_length − peg_hole_top_margin + 1e-6, raise
  `ValueError` naming courses, the hole count and the minimum pegbox_length.
- Reference check: 13 holes; hole 0 at z 36.18, y ≈ −17.00; hole 12 at z 176.04.

and `pegbox_expected(p)` (like `neck_expected`, computed independently of the sheet):
back_x, front_x, bottom_z, top_z, half_bottom, half_top.

## 2. Builder: `openlute/pegbox.py`, `build_pegbox(doc, v)`

Body "Pegbox". Register it in `document.PARTS` after the Neck. Same rules as the neck:
every dimensional constraint named and bound with `dim(...)` to a `Params.` expression,
every sketch fully constrained (`sk.solve() == 0` and `sk.FullyConstrained`), initial
geometry from `v` close to final. Hole and fin counts come from `peg_holes(v)`; positions
are expressions (so editing pitch/offsets in the sheet moves them).

Notation: back = pegbox_back_x, front = pegbox_front_x, plate = pegbox_plate_back_x,
bottom/top = pegbox_bottom_z/top_z, cap = pegbox_cap_bottom_z, block = pegbox_block_top_z,
edge(z) = half_bottom − slope × (z − bottom). For expressions of hole i use
`Params.pegbox_bottom_z + Params.peg_hole_bottom_offset + i * Params.peg_hole_pitch`.

Features, in this order:
1. **Envelope** (Pad). YZ sketch at offset back: symmetric trapezoid, bottom edge z=bottom
   half-width half_bottom, top edge z=top half-width half_top (reuse the neck's
   `_trapezoid` idea; you may move it into `sketch.py`). Pad Length = `Params.pegbox_depth`.
1b. **Cavity** (Pocket, added after the reference check): YZ sketch at offset plate,
   rectangle z block → cap, |y| ≤ half_bottom + 15, Length plate − back. Clears the
   envelope behind the plate so the walls exist only where the fins put them back.
2. **FinsNeg** (Pad) and 3. **FinsPos** (Pad): XZ sketches at y = 0 (no offset), padded
   Length 40 toward −Y (default, normal is −Y) and +Y (`Reversed = True`) respectively.
   Each sketch holds, for its side:
   - a **disc** per hole on that side except the side's first hole: circle radius
     fin_radius, centre (back + fin_centre_dx, z_i − fin_drop).
   - a **ramp** for the side's first hole i0 (−Y: hole 0; +Y: hole 1): closed profile
     (back, bottom) → (front, bottom) → (front, zr + R) → (back + R, zr + R) → quarter arc
     centred (back + R, zr) to (back, zr) → back to start; R = ramp_radius,
     zr = z_i0 − ramp_drop.
   - a **top piece**: the side holding the last hole uses top_small_*, the other side
     top_big_*. Closed profile (back, top) → (back, zc) → quarter arc centred
     (back + R, zc) to (back + R, zc − R) → (front, zc − R) → (front, top) → back to start;
     zc = cap − drop.
   These overlap the block, cap and face plate; that is intended (the next two features
   trim them).
4. **Trim** (Pocket, through all, symmetric about the sketch plane): YZ sketch at offset
   back; on each side a quad outside the envelope edge: from the edge line (through
   (±half_bottom, bottom) and (±half_top, top), extended 1 mm below bottom and above top)
   out to |y| = half_bottom + 15. Removes the fin pads outside the tapered sides.
5. **Hollow** (Pocket): YZ sketch at offset plate: trapezoid z from block to cap,
   half-width edge(z) − pegbox_wall at those two heights. Pocket Length = plate − back
   (`Params.pegbox_plate_back_x - Params.pegbox_back_x`), toward −X (Pocket default from
   a +X-normal sketch). Leaves 2 mm side walls and the fins.
6. **PegHoles** (Pocket, through all, symmetric): YZ sketch at offset front; one circle
   per hole, radius peg_hole_radius, centre (y_i, z_i) as expressions.
7. **Shaft** (Pocket): XY sketch at offset bottom; circle radius shaft_radius at
   (back + shaft_dx, 0). Length = `Params.pegbox_length - Params.pegbox_cap_height`,
   upward (+Z): set `Reversed = True`, then check the bbox of the removed volume.
8. **Dowels** (Pocket): YZ sketch at offset back; two circles radius dowel_radius at
   (±dowel_y, dowel_z) (neck aliases), Length `Params.pegbox_dowel_depth`, into +X.

Check after each step that the shape is a single valid solid; hide sketches.

## 3. Tests: `tests/test_pegbox.py` (unittest; follow `tests/test_neck.py`)

Reference STL: `reference/OpenLute/instruments/renaissance/OL-R1/7-course/printable/OL_R1_Pegbox.stl`
(skip the reference tests if missing). Use `openlute.stl.read_stl`, `shape_triangles`,
`openlute.measure.deviation_in_box`.

- Reference build: valid single solid; volume within 0.5 % of the STL's `volume()`
  (reference 97277); every sketch fully constrained and every dimensional constraint bound;
  under 30 features; only the tip visible.
- Peg holes: the cylindrical faces of radius 5 with axis along X have centres matching
  `peg_holes(p)` within 0.01 (13 at reference).
- Deviation (two-sided max, n=3000) per zone `((x),(y),(z))`, Y = (−40, 40):
  - plate x (638.9, 651), z (23.5, 188.5): < 0.1
  - bottom block z (5.9, 23.0): < 0.1
  - top cap z (189.05, 191.1): < 0.1
  - side walls and fins x (630.7, 638.7), z (23.1, 188.9): < 0.5
- Joint: `Neck.Shape.common(Pegbox.Shape).Volume < 0.01`, at reference and after each
  sweep case below; the pegbox back x equals the neck end x and its bottom equals the
  tongue top (within 1e-6).
- Sweep: each pegbox `param` at ×0.9 and ×1.1 via `set_params` (restore after): valid
  single solid, bbox (tessellated) x [back, front], z [bottom, top], |y| max = half_bottom
  within 0.05, hole centres match `peg_holes`. Also `neck_length` ×0.9/×1.1: the pegbox
  moves with the neck and the joint check holds.
- courses: `build({"courses": 6})` gives 11 holes; `build({"courses": 8})` raises
  ValueError; `build({"courses": 8, "pegbox_length": 210})` gives 15 holes and a valid solid;
  `set_params(doc, {"courses": 6})` raises ValueError.

Close documents you create in tests (`App.closeDocument(doc.Name)`) to keep memory down.

Run: `python3 -m unittest discover -s tests` (all tests, including the neck's, must pass).

## Constraints
- Only touch: `openlute/pegbox.py`, `openlute/params.py`, `openlute/document.py`,
  `openlute/sketch.py`, `tests/test_pegbox.py`. Don't change the neck's geometry or tests.
- If a tolerance fails and you can't find a bug in your code, stop and report the zone,
  the measured values and where the worst points are; don't loosen tolerances.
- Short docstrings, match the existing style. Commit when tests pass.
