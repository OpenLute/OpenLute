# OL-R1 configurations

Every OL-R1 lute has its own folder here, laid out the same way. All of them are built
from one parametric FreeCAD model, in [`freecad/`](freecad/).

| Folder | Preset | Strings | Smallest square bed | Build status |
|---|---|---|---:|---|
| [`7-course/`](7-course/) | R7 (**official OL-R1**) | 7 courses, 596 mm | 300 mm | Experimental. One Fusion original built; it has held string tension for a few months. FreeCAD version not printed yet. |
| [`7-course-slim/`](7-course-slim/) | R7-slim | 7 courses, 596 mm, narrower body | 275 mm | Not printed yet |
| [`7-course-travel/`](7-course-travel/) | R7-travel | 7 courses, 550 mm | 275 mm, or 220 mm split | Full layout printed before a change to the neck joint, not assembled yet. Current files and split layout not printed yet. |
| [`6-course-travel/`](6-course-travel/) | R6-travel | 6 courses, 550 mm | 275 mm, or 220 mm split | Not printed yet |
| [`8-course/`](8-course/) | R8 | 8 courses, 596 mm | 300 mm | Not printed yet |

## Moving to FreeCAD

OL-R1 was designed in Fusion 360, and the only lute built and strung so far was printed
from those files. The plan is to make the FreeCAD model the main version. We expect it to
behave much like the original, but no FreeCAD version has been strung yet. Until one has,
**print the [Fusion original](7-course/original-fusion/) for R7.** It is the only version
strung so far, and it is still experimental.

If you print one of the others, please tell us how it went.

## What is in each folder

- `cad/`: the FreeCAD model (`.FCStd`, FreeCAD 1.1) and a `.json` with its exact settings.
  Files ending in `-split` are the split layout.
- `printable/bed-<size>/`: STL files, one per part. The number is the square bed, in mm,
  that the parts were checked against with a 3 mm margin. `bed-305` holds the full-size
  parts and `bed-220` the split ones.
- `images/`: pictures of the CAD model.

The bed check turns each part flat on the bed as it is stored in the file. Print
orientation, supports and slicer settings have not been worked out. The `cad` and `printable`
files are generated, so change the FreeCAD scripts rather than editing them.

Licence: CERN-OHL-S-2.0. The source is the FreeCAD model in
[`freecad/`](freecad/), and the Fusion 360 file for the original.
A lute is under significant string tension: build and use it at your own risk.
