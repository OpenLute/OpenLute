# FreeCAD model of OL-R1 and its configurations

This folder holds a scripted, parametric FreeCAD 1.1 model of the OpenLute OL-R1
7-course Renaissance lute, plus named presets for related configurations: R7 (OL-R1
itself), R8, R6-travel, R7-travel and R7-slim.

**The Fusion 360 file [`../7-course/cad/OL-R1-7-course.f3d`](../7-course/cad/OL-R1-7-course.f3d)
remains the original source of the OL-R1 design.** This FreeCAD model is a
reconstruction of it: constrained sketches, named parameters and a feature tree,
built by scripts and checked against the upstream printable STLs in
[`../7-course/printable/`](../7-course/printable/) within stated tolerances
(`docs/*-spec.md`). Where the two disagree, the Fusion 360 file and the upstream
STLs are authoritative for OL-R1.

The model sits at the OL-R1 design level, beside the configuration folders, because
one set of scripts builds R7 and the other configurations (different course counts
and sizes) from the same parameters. Products built from the presets other than R7
are OL-R1-shaped variants, not upstream OpenLute instruments.

## Contents

- `openlute/`: the build scripts (one module per part), the parameter table
  (`params.py`), the document assembly (`document.py`) and the build command
- `presets/`: the named presets (`r7.json`, `r8.json`, `r6-travel.json`,
  `r7-travel.json`, `r7-slim.json`)
- `docs/`: per-part geometry and measured values (`*-spec.md`), the pinned upstream
  revision and coordinate frame (`reference-baseline.md`), parameter limits
  (`param-limits.md`, `param-limits.json`), the variants plan (`variants-plan.md`) and the Lute Designer provenance log
  (`lutedesigner-provenance.md`)
- `tasks/`: design notes for the nut, pegbox, soundboard and string parameters that
  the code and specs refer to
- `tests/`: the unittest suite
- `tools/`: comparison, measurement, outline-fit and parallel test tools
- [`NOTICE.md`](NOTICE.md): upstream attribution, the modification notice and the
  source location

## Requirements

FreeCAD 1.1. The scripts import FreeCAD from the system Python
(`/usr/lib/freecad/lib` by default; set `FREECAD_LIB` to the folder that contains
FreeCAD's Python modules if yours is elsewhere, for example the `usr/lib` folder of
an extracted AppImage). numpy is the only other dependency.

## Build

Run these from this folder (`openlute` is not installed as a package):

    python3 -m openlute.build --preset R7 --out build/r7
    python3 -m openlute.build --preset R8 --out build/r8
    python3 -m openlute.build --preset R7 --set body_width=280 --out build/custom

`openlute.build` writes `DIR/<preset>.FCStd`, one STL per printed part and a JSON
file of the exact overrides. `--set alias=value` overrides on top of a preset and is
checked against the known limits before anything is built. After export every
printed part is checked against the printer bed (`--bed 305x305x280 --margin 3` by
default, any Z rotation allowed); a part that doesn't fit is reported and the exit
status is 3.

The `.FCStd` file opens in the FreeCAD 1.1 GUI. Editable parameters are the `param`
(and `build`, e.g. `courses`) rows of `openlute/params.py`; in the GUI, edit them in
the `Params` spreadsheet. The document holds one PartDesign body per part, in
`openlute/document.py` `PARTS` order.

## Test

    python3 -m unittest discover -s tests

The reference tests compare against the upstream STLs. To run them, add a sparse
clone of the pinned upstream revision as `reference/OpenLute` (gitignored); the
commands are in [`docs/reference-baseline.md`](docs/reference-baseline.md). Without
it, the reference tests are skipped and the rest of the suite still runs. The full
suite takes about 70 minutes serially with the reference STLs present, or about
21 minutes with `tools/parallel_suite.py`.

## Licence

CERN-OHL-S-2.0, the licence of the upstream OpenLute design this model modifies: see
the repository's [LICENSE](../../../../LICENSE) and, for attribution, the modification
notice and the source location, [NOTICE.md](NOTICE.md). The OpenLute name and
branding are not granted by the licence.
