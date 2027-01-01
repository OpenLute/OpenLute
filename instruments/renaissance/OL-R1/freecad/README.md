# FreeCAD model of OL-R1 and its configurations

This folder holds a scripted, parametric FreeCAD 1.1 model of the OpenLute OL-R1
7-course Renaissance lute, plus named presets for related configurations: R7 (OL-R1
itself), R8, R6-travel, R7-travel and R7-slim.

OL-R1 was designed in Fusion 360. The original file and its STLs are in
[`../7-course/original-fusion/`](../7-course/original-fusion/). This FreeCAD model is a
reconstruction of it: constrained sketches, named parameters and a feature tree, built
by scripts and checked against the original STLs within stated tolerances
(`docs/*-spec.md`).

**The plan is to make the FreeCAD model the main version, but the Fusion original is
still the recommended R7 print.** It is the only version that has been built and strung:
one lute, which has held string tension for a few months and is still experimental. From
the FreeCAD model, only the full layout of R7-travel has been printed, before the neck
joint changed in January 2027, and it is not assembled yet. The split layout has never
been printed, and its seams are untested under string tension.

The finished files for each lute (FreeCAD model, STLs, pictures, build status) are in
the configuration folders beside this one, listed in [`../README.md`](../README.md).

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
- `tasks/`: design notes for the nut, pegbox, soundboard, string parameters and split
  layout that the code and specs refer to
- `tests/`: the unittest suite
- `tools/`: export, rendering, comparison, measurement, outline-fit and parallel test
  tools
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
status is 3. `--tolerance` sets how closely the STLs follow the model (default 0.01 mm).

`tools/export_configurations.py` rebuilds the files in all the configuration folders, at
0.05 mm. Don't edit those files by hand.

For 220 × 220 beds, the travel presets have a split layout:

    python3 -m openlute.build --preset R7-travel --layout split --bed 220x220x250 --out build/r7-travel-split

It cuts each soundboard half at y +55 with a half-lap (`...Main` and the treble-side
`...Strip`), each bowl half at the centreline (`...Bass` and `...Treble`, with a seam
doubler on the Bass piece), and makes the bowl's end with the neck socket a separate
`NeckBlock`. Every part then fits at the 3 mm margin (`docs/soundboard-spec.md`,
`docs/bowl-spec.md`, `tasks/print-2-split.md`). Other presets refuse `--layout split`
(exit status 2). The default is `--layout full`.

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
