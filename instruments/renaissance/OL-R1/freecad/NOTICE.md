# Notices

## Upstream design

The FreeCAD model in this folder is a modified version of the OpenLute OL-R1
7-course Renaissance lute design in this repository: https://github.com/OpenLute/OpenLute,
`instruments/renaissance/OL-R1/7-course/`, revision
`afac5c4dc11b027f616b689ab6f614332ef391c2` (2026-09-11). The upstream design is
licensed under the CERN Open Hardware Licence Version 2 – Strongly Reciprocal
(CERN-OHL-S-2.0), and so is this FreeCAD model as a whole; the full text is in the
repository's [LICENSE](../../../../LICENSE).

The OpenLute name and branding are not granted by that licence (upstream README,
"License"). "OL-R1" here only identifies the upstream design this work derives
from.

## Modification notice (CERN-OHL-S-2.0 subsection 3.3(b))

Modified from 2026-10-31 onwards. The upstream design is rebuilt as scripted,
parametric FreeCAD 1.1 geometry (`openlute/`, driven by the `Params` spreadsheet)
instead of the upstream CAD files, and checked against the upstream STLs within
stated tolerances (`docs/*-spec.md`). Added since: parameter limits, size and
string-length controls, course counts 6 to 8, named presets (R7, R8, R6-travel,
R7-travel, R7-slim; `presets/`), a build command exporting STLs, a printer bed
check, and a split layout of the travel presets for 220 × 220 mm beds. Products
built from the presets other than R7 are OL-R1-shaped variants, not upstream
OpenLute instruments.

## Source location

https://github.com/OpenLute/OpenLute/tree/main/instruments/renaissance/OL-R1/freecad
(CERN-OHL-S-2.0 subsection 3.3(c) and section 4).

## Other sources

Ideas and published dimensions from Lute Designer (Lauri Niskanen, GPLv3) are
logged in `docs/lutedesigner-provenance.md`; no Lute Designer code is included.

## No warranty

As the licence states, the design is provided without warranty. A lute is under
significant string tension: build and use it at your own risk.
