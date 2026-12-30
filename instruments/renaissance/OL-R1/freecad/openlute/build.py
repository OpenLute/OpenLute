"""Build a preset and export printable parts (variants plan step 6 part 2).

    python3 -m openlute.build [--preset NAME] [--layout full|split]
        [--set alias=value ...] [--bed XxYxZ] [--margin MM]
        [--tolerance MM] --out DIR

Writes DIR/<NAME>.FCStd, DIR/<NAME>_<part>.stl for each name in
document.printed_parts, and DIR/<NAME>.json recording the exact overrides, so
the build can be repeated. `--layout split` (R6-travel and R7-travel only,
tasks/print-2-split.md) splits the large body parts for 220 × 220 beds; any
other preset exits 2. `validate` runs before openlute.document (and so
FreeCAD) is imported: a rejected value set never starts a build. After the
export, every printed part is checked against the bed (openlute.printability,
default 305 × 305 × 280 with a 3 mm margin); a part that doesn't fit is
reported and the exit status is 3, with the files still written. `--tolerance`
is how far the STL triangles may stray from the model (default 0.01 mm); a
larger value gives smaller files.
"""
import argparse
import json
import os
import sys

from openlute.params import reference_values
from openlute.presets import LAYOUTS, load_preset, rename_note, resolve, validate
from openlute.printability import DEFAULT_BED, DEFAULT_MARGIN, bed_problems
from openlute.stl import write_stl


def _parse_value(text):
    """int if int(text) works, else float if float(text) works, else text.

    A value that doesn't parse is passed through as the string so `validate`
    reports it ("not a number") instead of argparse failing without the
    parameter context.
    """
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text


def _bed(text):
    try:
        bed = tuple(float(v) for v in text.lower().split("x"))
    except ValueError:
        bed = ()
    if len(bed) != 3 or min(bed) <= 0:
        raise argparse.ArgumentTypeError("expected XxYxZ in mm, got %r" % text)
    return bed


def _tolerance(text):
    try:
        value = float(text)
    except ValueError:
        value = 0.0
    if not 0.0 < value <= 1.0:
        raise argparse.ArgumentTypeError("expected mm between 0 and 1, got %r" % text)
    return value


def parse_args(argv):
    """(preset name, {alias: value}, out dir, bed, margin, layout, tolerance); no
    FreeCAD involved."""
    parser = argparse.ArgumentParser(
        prog="python3 -m openlute.build",
        description="Build a preset: FCStd, one STL per printed part, and "
                    "the exact overrides as JSON.")
    parser.add_argument("--preset", default="R7",
                        help="preset name (default R7)")
    parser.add_argument("--layout", choices=sorted(LAYOUTS), default="full",
                        help="full (default) or split: the travel presets' body "
                             "parts split for 220 x 220 beds")
    parser.add_argument("--set", dest="sets", action="append", default=[],
                        metavar="ALIAS=VALUE",
                        help="override a parameter; may be repeated")
    parser.add_argument("--out", required=True, metavar="DIR",
                        help="output directory, created if missing")
    parser.add_argument("--bed", type=_bed, default=DEFAULT_BED, metavar="XxYxZ",
                        help="printer bed in mm (default %gx%gx%g)" % DEFAULT_BED)
    parser.add_argument("--margin", type=float, default=DEFAULT_MARGIN, metavar="MM",
                        help="clearance kept on each side (default %(default)g)")
    parser.add_argument("--tolerance", type=_tolerance, default=0.01, metavar="MM",
                        help="largest STL deviation from the model (default %(default)g)")
    args = parser.parse_args(argv)
    sets = {}
    for item in args.sets:
        alias, _, value = item.partition("=")
        sets[alias] = _parse_value(value)
    return (args.preset, sets, args.out, args.bed, args.margin, args.layout,
            args.tolerance)


def main(argv):
    """Build and export; returns the exit status (0 built, 2 bad overrides,
    3 built but a part doesn't fit the bed)."""
    preset_name, sets, out, bed, margin, layout, tolerance = parse_args(argv)
    try:
        preset = load_preset(preset_name)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    note = rename_note(preset_name)
    if note:
        print(note, file=sys.stderr)
    if "split_layout" in sets:
        print("split_layout: set it with --layout split", file=sys.stderr)
        return 2
    try:
        overrides = resolve(preset, sets, layout)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    problems = validate(overrides)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 2

    import openlute.document as document
    import FreeCAD as App

    name = preset["name"]
    os.makedirs(out, exist_ok=True)
    doc = document.build(overrides)
    try:
        fcstd = os.path.join(out, name + ".FCStd")
        document.save(doc, fcstd)
        print(fcstd)
        points = {}
        for part in document.printed_parts(reference_values(overrides=overrides)):
            stl = os.path.join(out, "%s_%s.stl" % (name, part))
            tris = document.shape_triangles(doc.getObject(part).Shape, tolerance)
            write_stl(stl, tris)
            points[part] = [tuple(v) for v in tris.reshape(-1, 3).tolist()]
            print(stl)
        params_json = os.path.join(out, name + ".json")
        with open(params_json, "w") as f:
            json.dump({"preset": name, "layout": layout, "overrides": overrides},
                      f, indent=2)
            f.write("\n")
        print(params_json)
    finally:
        App.closeDocument(doc.Name)
    problems = bed_problems(points, bed, margin)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 3 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
