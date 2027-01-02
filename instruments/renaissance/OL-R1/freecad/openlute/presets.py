"""Preset layer (variants plan step 6 part 1): named JSON presets, plus
`resolve` and `validate`.

Pure Python: no FreeCAD import. A web form can list presets, merge a form's
overrides, and collect every problem with them without building anything; the
CLI refuses to build when `validate` returns problems.
"""
import json
import math
from pathlib import Path

from openlute.params import (ROWS, reference_values, bowl_behind_neck, dowel_holes,
                             peg_holes, nut_strings, bridge_holes, rose_span,
                             soundboard_seam)

# The presets/ folder, next to openlute/.
PRESET_DIR = Path(__file__).resolve().parent.parent / "presets"

# The tested parameter ranges from tools/param_limits.py, in docs/.
LIMITS_PATH = Path(__file__).resolve().parent.parent / "docs" / "param-limits.json"

_GEOMETRY_CHECKS = (dowel_holes, bowl_behind_neck, peg_holes, nut_strings,
                    bridge_holes, rose_span, soundboard_seam)

# Old preset name (lower case) -> current name, so `--preset OLD` keeps working.
# Renamed 2026-11-13: the small presets are the travel-sized ones. (The full-length
# slim body was called R7-travel first, now R7-slim; that name now means the small
# R7, so it is not an alias.)
RENAMED = {"r6-small": "R6-travel", "r7-small": "R7-travel"}

# Manufacturing layouts (tasks/print-2-split.md): applied between a preset's
# overrides and the user's, and allowed only for the listed presets. "full" is
# the unsplit layout every preset builds by default. The split layout moves the
# soundboard joint to x 192 on the travel body (rose clear by 5.42).
LAYOUTS = {
    "full": {"presets": None, "overrides": {}},
    "split": {"presets": ("R6-travel", "R7-travel"),
              "overrides": {"split_layout": 1,
                            "soundboard_split_x_ratio": 192.0 / 399.47}},
}


def _preset_paths():
    return sorted(PRESET_DIR.glob("*.json"))


def preset_names():
    """The `name` field of every presets/*.json, sorted."""
    return sorted(json.loads(path.read_text())["name"] for path in _preset_paths())


def load_preset(name):
    """The preset whose `name` matches, case-insensitively; an old name in
    `RENAMED` loads the renamed preset.

    Raises ValueError listing the known names if there is none.
    """
    name = RENAMED.get(str(name).lower(), name)
    for path in _preset_paths():
        preset = json.loads(path.read_text())
        if str(preset.get("name", "")).lower() == str(name).lower():
            return preset
    raise ValueError("unknown preset %r; known presets: %s"
                     % (name, ", ".join(preset_names())))


def rename_note(name):
    """'OLD was renamed NEW' if `name` is an old preset name, else None."""
    new = RENAMED.get(str(name).lower())
    return "preset %s was renamed %s" % (name, new) if new else None


def layout_overrides(preset_name, layout):
    """The overrides `layout` adds for `preset_name`.

    Raises ValueError for an unknown layout, or one the preset doesn't support
    (the message names the presets that do).
    """
    if layout not in LAYOUTS:
        raise ValueError("unknown layout %r; known layouts: %s"
                         % (layout, ", ".join(sorted(LAYOUTS))))
    allowed = LAYOUTS[layout]["presets"]
    if allowed is not None and str(preset_name).lower() not in {a.lower() for a in allowed}:
        raise ValueError("layout %s is only for %s, not %s"
                         % (layout, " and ".join(allowed), preset_name))
    return dict(LAYOUTS[layout]["overrides"])


def resolve(preset, overrides=None, layout="full"):
    """The merged input overrides to build with: the preset's `overrides`, then
    the layout's (`layout_overrides`), then `overrides` on top (later wins).

    `preset` may be a loaded preset dict or a preset name (then `load_preset`).
    Returns a new dict; does not validate, but raises ValueError for a layout
    the preset doesn't support.
    """
    if isinstance(preset, str):
        preset = load_preset(preset)
    merged = dict(preset.get("overrides") or {})
    merged.update(layout_overrides(preset.get("name", ""), layout))
    if overrides:
        merged.update(overrides)
    return merged


def load_limits(path=None):
    """{alias: (low, high)} of tested values, from the param-limits JSON.

    `low` is `down.last_ok` and `high` is `up.last_ok`: the farthest value
    tested in each direction that still built clean. A missing file gives {}.
    """
    if path is None:
        path = LIMITS_PATH
    try:
        data = json.loads(Path(path).read_text())
    except FileNotFoundError:
        return {}
    limits = {}
    for alias, entry in data.items():
        low = (entry.get("down") or {}).get("last_ok")
        high = (entry.get("up") or {}).get("last_ok")
        # Ordered, so a file written by an older tool (whose "down" for a negative
        # reference went toward zero) can't give an empty range.
        if low is not None and high is not None and low > high:
            low, high = high, low
        limits[alias] = (low, high)
    return limits


def _is_number(value):
    """A finite int or float; bool is an int subclass, so excluded first."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def validate(overrides, limits=None):
    """Every problem with a set of input overrides, as messages; [] means
    buildable. Never raises.

    `limits` is the `load_limits` mapping of tested ranges; it defaults to
    reading the shipped param-limits JSON. Values past `last_ok` are either
    known to break or were never tested, so a preset or a web form must stay
    inside the tested range.

    Geometry checks run only if nothing else was wrong, so a malformed value
    set reports its own problems rather than an internal error.
    """
    if limits is None:
        limits = load_limits()
    kinds = {alias: kind for alias, _, kind, _ in ROWS}
    problems = []
    for alias in overrides:
        kind = kinds.get(alias)
        if kind is None:
            problems.append("%s: not a parameter" % alias)
        elif kind == "derived":
            problems.append("%s: derived, set the rows it is computed from" % alias)
        elif kind == "const":
            problems.append("%s: fixed design value" % alias)
    for alias, value in overrides.items():
        if not _is_number(value):
            problems.append("%s: not a number" % alias)
    if "courses" in overrides and _is_number(overrides["courses"]):
        courses = overrides["courses"]
        if courses != int(courses) or not 6 <= courses <= 8:
            problems.append("courses: must be a whole number from 6 to 8")
    if overrides.get("split_layout", 0) not in (0, 1):
        problems.append("split_layout: must be 0 or 1")
    # Past last_ok the geometry is either known to break or was never built,
    # so a preset or a web form must stay inside the tested range. The file
    # may still list aliases that are no longer params; skip those silently.
    for alias, value in overrides.items():
        if alias not in limits or kinds.get(alias) != "param":
            continue
        if not _is_number(value):
            continue
        low, high = limits[alias]
        if low is None or high is None:
            continue
        if not low <= value <= high:
            problems.append("%s: %g is outside the tested range %g to %g"
                            % (alias, value, low, high))
    if not problems:
        # ArithmeticError: degenerate inputs (a zero string_length) divide by zero
        # in the formulas or checks; report them instead of raising.
        try:
            p = reference_values(overrides=overrides)
        except (ValueError, ArithmeticError) as exc:
            problems.append("%s: %s" % (type(exc).__name__, exc))
        else:
            for check in _GEOMETRY_CHECKS:
                try:
                    check(p)
                except ValueError as exc:
                    problems.append(str(exc))
                except ArithmeticError as exc:
                    problems.append("%s in %s: %s" % (type(exc).__name__,
                                                      check.__name__, exc))
    return problems
