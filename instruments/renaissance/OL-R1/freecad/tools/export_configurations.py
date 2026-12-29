"""Rebuild the configuration folders beside freecad/ from the presets.

    python3 tools/export_configurations.py [--only CONFIG ...] [--jobs N]

For each configuration folder (CONFIGS) this runs `openlute.build` and files the
results as

    ../<config>/cad/<NAME>[-split].FCStd and .json
    ../<config>/printable/bed-<N>/<NAME>_<part>.stl

`bed-<N>` is the square bed the parts were checked against (LAYOUTS), at the
default margin. A build that fails, or a part that doesn't fit its bed, leaves that
folder as it was and the exit status is 1. STL files from an earlier export are
removed first, so a renamed part leaves nothing behind. Never edit the exported
files by hand: change the builders or presets and run this again.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.dirname(ROOT)

# STL deviation, mm. The build's default 0.01 makes 60 MB per lute (41 MB of it the
# rose); 0.05 is a quarter of the 0.2 joint clearance and about a quarter of the size.
TOLERANCE = "0.05"
# layout: (bed folder, --bed value, suffix of the CAD file names)
LAYOUTS = {"full": ("bed-305", "305x305x280", ""),
           "split": ("bed-220", "220x220x250", "-split")}
# folder: (preset, layouts)
CONFIGS = {"7-course": ("R7", ("full",)),
           "7-course-slim": ("R7-slim", ("full",)),
           "7-course-travel": ("R7-travel", ("full", "split")),
           "6-course-travel": ("R6-travel", ("full", "split")),
           "8-course": ("R8", ("full",))}


def export(config, layout, out=OUT):
    """Build one layout and file it under `out`; returns an error text or None."""
    preset = CONFIGS[config][0]
    folder, bed, suffix = LAYOUTS[layout]
    with tempfile.TemporaryDirectory() as tmp:
        run = subprocess.run(
            [sys.executable, "-m", "openlute.build", "--preset", preset,
             "--layout", layout, "--bed", bed, "--tolerance", TOLERANCE,
             "--out", tmp],
            cwd=ROOT, capture_output=True, text=True)
        if run.returncode:
            return "%s %s: exit status %d\n%s" % (config, layout, run.returncode,
                                                  run.stderr[-2000:])
        cad = os.path.join(out, config, "cad")
        stls = os.path.join(out, config, "printable", folder)
        os.makedirs(cad, exist_ok=True)
        os.makedirs(stls, exist_ok=True)
        for name in os.listdir(stls):
            if name.endswith(".stl"):
                os.remove(os.path.join(stls, name))
        for name in sorted(os.listdir(tmp)):
            stem, ext = os.path.splitext(name)
            if ext == ".stl":
                shutil.copyfile(os.path.join(tmp, name), os.path.join(stls, name))
            elif ext in (".FCStd", ".json"):
                shutil.copyfile(os.path.join(tmp, name),
                                os.path.join(cad, stem + suffix + ext))
    return None


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--only", action="append", choices=sorted(CONFIGS),
                        help="configuration folder; may be repeated (default: all)")
    parser.add_argument("--jobs", type=int, default=1,
                        help="builds to run at the same time (default 1)")
    args = parser.parse_args(argv)
    todo = [(c, layout) for c in (args.only or CONFIGS) for layout in CONFIGS[c][1]]
    failed = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for (config, layout), error in zip(todo, pool.map(lambda t: export(*t), todo)):
            print(error or "%s %s: done" % (config, layout), flush=True)
            failed += bool(error)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
