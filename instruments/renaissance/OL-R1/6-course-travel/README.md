# OL-R1: 6-Course Travel

Preset R6-travel: a smaller lute with 6 courses, 550 mm string length and a 269 mm wide body.

![R6-travel from the front and back](images/assembled.png)

## Status: experimental

Not printed yet, in either layout. Checked in CAD only.

## Files

- [`printable/bed-305/`](printable/bed-305/): the full layout, 16 parts. The largest needs a
  bed of about 275 × 275 mm.
- [`printable/bed-220/`](printable/bed-220/): the split layout, 21 parts, for 220 × 220 mm beds
- [`cad/`](cad/): `R6-travel.FCStd` is the full layout, `R6-travel-split.FCStd` the split one

## Split layout

**Not printed yet.** The same lute, with the large body parts cut to fit a 220 × 220 mm bed.
This is what to expect:

![Split layout, assembled](images/split-assembled.png)

![Split layout, exploded](images/split-exploded.png)

- **Soundboard:** each half is a main piece and a strip, glued along a stepped seam. The
  bridge and the rose each stay in one piece.
- **Bowl:** each half is split down the middle, with an overlapping strip inside the seam.
- **Neck block:** the end of the bowl that holds the neck is a separate part.

It adds glued seams that the full layout doesn't have. How they hold up under string tension
is untested, so if your bed is big enough, print the full layout.

## Older prints

The joint between the neck and the body changed in January 2027. Don't combine neck, bowl or
soundboard parts from older files with the ones here.

## Building it

There is no separate guide yet. The [7-course guide](../7-course/documentation/) covers the
same construction, but its long rod and string set are for the 7-course lute. The string set
has not been checked for this one. OL-R1 7-course is the official design; this is a variant
of it.

The pegbox is shorter here, so cut the long rod (the pegbox reinforcement shaft) to about
**6 3/16 inches** instead of 7 1/8. The two 1 3/8-inch neck rods and the 1/4-inch rod diameter
stay the same. These lengths come from the FreeCAD model and have not been tried on a print.

A lute is under significant string tension: build and use it at your own risk. Build
reports are welcome.
