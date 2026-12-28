# Spec: Strap handle

Measured 2026-11-03 from the Fusion STEP export (`lute-step/`, exact B-rep): volume
5180.77, 32 faces (planes and cylinders), bbox x −14..0, y ±10, z 10..60. The pinned
STL (`OL_R1_Strap Handle.stl`, 896 triangles) has volume 5177.34. Built by
`openlute/strap.py` as body `StrapHandle`. Only `strap_z` is an editable parameter; the
sizes are consts (they still drive the sketches, and the tests sweep them).

## Shape

A flat back plate on x 0 with a post standing out toward −X, through which the strap
passes in a rectangular slot. There are no corner blends: every round is mitred, so the
part is the intersection of two prisms with the same kind of outline:

- top view (XY): `TopShape`, half width `strap_half_width` 10, centred on y 0;
- side view (XZ): `SideShape`, half height `strap_half_height` 25, centred on
  z `strap_z` 35.

Each outline is a back line on x 0, edge rounds of radius `strap_plate_t` 2 (the
plate's thickness), neck rounds of radius `strap_neck_r` 3 down to the post, the post
sides at ±(half − plate − neck) (derived `strap_post_half_w` 5, `strap_post_half_h` 20),
and end rounds of radius `strap_end_r` 3 to the end line at x −`strap_length` 14.

The slot is cut by a Boolean from the hidden body `StrapSlotTool`, itself an
intersection of two profiles:

- top view (`SlotTopShape`): from the near wall at x −`strap_slot_near` 5 to the far
  wall at x −`strap_slot_far` 10, with radius `strap_slot_r_x` 1 rounds; the near rounds
  run tangent into the neck rounds;
- end view (`SlotEndShape`, YZ): z `strap_z` ± `strap_slot_half_h` 15 across the post,
  with radius `strap_slot_r_z` 0.5 rounds where it meets the post sides.

## Mounting (decided 2026-11-03: match the reference)

The back is flat at x 0, the same position and shape as upstream. The bowl's tail
curves away behind it, so there is a wedge gap: 0.518 at the closest point (0.469 to our BowlBottom), about 5.8
at the plate's edge. Left as is; the handle is glued on.

## Checks (`tests/test_strap.py`)

- All four sketches fully constrained, every dimension bound to Params.
- BREP bbox and inside/outside probes (plate, post, slot, beside the post) at the
  reference and through sweeps of `strap_z`, the half sizes, `strap_length`,
  `strap_neck_r` and the slot size.
- Volume 5180.80 against the STEP's 5180.77 (the Boolean difference with the STEP
  solid is 0 both ways); against the STL volume within 0.1% and deviation 0.040
  (limit 0.05).
- 0.469 clear of BowlBottom.
