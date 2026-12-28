"""Find where each editable parameter stops working (variants plan step 1).

    python3 tools/param_limits.py [--only a,b] [--shard K/N] [--out param-limits.json]
    python3 tools/param_limits.py [--only a,b] --merge OUT PART...

`--shard K/N` scans every N-th alias starting at index K (0 <= K < N), so N
processes pinned to their own cores share one run; `--merge` combines their
result files into OUT in `param_names()` order (or the `--only` order), without
FreeCAD, and refuses (exit 1, OUT not written) if an alias is missing, in two
parts with different entries, or not expected.

Build once, then for each parameter walk its ladder away from the reference
value in each direction until one step fails, and stop that direction there.
A step fails as `rejected: <message>` if set_params raises ValueError, or with
every entry of `structural_problems(doc)` joined by "; " (only the first used to
be kept, and the minor tail-brace overlap sorted first and hid a neck collision,
2026-11-13), or as `error: <type>: <message>`
if anything else crashes — the document is rebuilt and the run continues, so
one bad parameter doesn't stop the whole search. After each direction the
parameter is set back to the reference value.

`ladder`, `record`, `shard` and `merge_parts` are pure functions using nothing FreeCAD-dependent, and
everything that imports FreeCAD does it inside functions, so
tests/test_param_limits.py can test them without a build.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ANGLE_STEPS = (5, 10, 20, 45)      # degrees, for *_angle
OFFSET_Y_STEPS = (2, 5, 10, 20)    # mm, for *_y, *_offset and bridge_y
OFFSET_X_STEPS = (5, 10, 20, 40)   # mm, for *_x and strap_z
# *_y_ratio: fractions of soundboard_half (145.8 mm), about 1.5, 4.4, 10 and 20 mm.
# Their reference is often 0, which a factor ladder never leaves.
OFFSET_Y_RATIO_STEPS = (0.01, 0.03, 0.07, 0.14)
# 0.95 and 1.05 first: the presets scale the body by about 0.92, and a first
# step at 0.9 that fails says nothing about the values in between.
DOWN_FACTORS = (0.95, 0.9, 0.8, 0.7, 0.6, 0.5)
UP_FACTORS = (1.05, 1.1, 1.2, 1.3, 1.5, 2.0)


def ladder(alias, r):
    """(down_values, up_values) to try for parameter `alias` at reference `r`.

    Offsets step away from r in the order listed; other parameters scale by
    the factors. "down" always means smaller values: for a negative r the
    factor ladders swap, since scaling it down moves it up.
    """
    if alias.endswith("_y_ratio"):
        return ([r - d for d in OFFSET_Y_RATIO_STEPS], [r + d for d in OFFSET_Y_RATIO_STEPS])
    if alias.endswith("_angle"):
        return ([r - d for d in ANGLE_STEPS], [r + d for d in ANGLE_STEPS])
    if alias.endswith("_y") or alias.endswith("_offset") or alias == "bridge_y":
        return ([r - d for d in OFFSET_Y_STEPS], [r + d for d in OFFSET_Y_STEPS])
    if alias.endswith("_x") or alias == "strap_z":
        return ([r - d for d in OFFSET_X_STEPS], [r + d for d in OFFSET_X_STEPS])
    down, up = [r * f for f in DOWN_FACTORS], [r * f for f in UP_FACTORS]
    return (up, down) if r < 0 else (down, up)


def record(r, steps):
    """One direction as {"last_ok", "first_fail", "reason"}.

    `steps` is [(value, reason_or_None)] in ladder order, built to stop at the
    first failure. `last_ok` is the reference r when the first step fails;
    `first_fail` and `reason` are None when the whole ladder passes.
    """
    last_ok = r
    for value, reason in steps:
        if reason is not None:
            return {"last_ok": last_ok, "first_fail": value, "reason": reason}
        last_ok = value
    return {"last_ok": last_ok, "first_fail": None, "reason": None}


def scan(doc, alias, r):
    """Search one parameter's ladders on doc; return (entry, doc).

    The returned document is usable and back at the reference value for this
    parameter, but after a crash it is a fresh build.
    """
    # openlute.document first: its openlute.fc import puts FreeCAD on sys.path.
    from openlute.document import build, set_params
    import FreeCAD as App
    from openlute.checks import structural_problems

    def rebuild(broken):
        try:
            App.closeDocument(broken.Name)
        except Exception:
            pass
        return build()

    entry = {"reference": r}
    down_values, up_values = ladder(alias, r)
    for direction, values in (("down", down_values), ("up", up_values)):
        steps = []
        for value in values:
            try:
                try:
                    set_params(doc, {alias: value})
                except ValueError as exc:
                    reason = "rejected: %s" % exc
                else:
                    problems = structural_problems(doc)
                    reason = "; ".join(problems) if problems else None
            except Exception as exc:  # one crash must not stop the run
                reason = "error: %s: %s" % (type(exc).__name__, exc)
                doc = rebuild(doc)
            steps.append((value, reason))
            if reason is not None:
                break
        entry[direction] = record(r, steps)
        try:
            set_params(doc, {alias: r})
            # A recompute can stay broken after the restore (2026-11-11: the bridge
            # tail arc flipped and every later parameter failed at its first step).
            # Record it and start the next search from a fresh build.
            problems = structural_problems(doc)
        except Exception as exc:
            problems = ["error: %s: %s" % (type(exc).__name__, exc)]
        if problems:
            entry.setdefault("restore_problems", {})[direction] = "; ".join(problems)
            doc = rebuild(doc)
    return entry, doc


def line(alias, entry):
    """One summary line: alias, both last_ok values, both reasons clipped."""
    down, up = entry["down"], entry["up"]
    return "%-24s down %-8s up %-8s %s | %s" % (
        alias, _num(down["last_ok"]), _num(up["last_ok"]),
        _clip(down["reason"]), _clip(up["reason"]))


def _num(value):
    return "%g" % value


def _clip(reason):
    return (reason if reason is not None else "ok")[:80]


def shard(aliases, k, n):
    """Every n-th alias of `aliases`, starting at index k, order kept."""
    if not 0 <= k < n:
        raise ValueError("shard %d/%d: need 0 <= K < N" % (k, n))
    return list(aliases)[k::n]


def merge_parts(parts, order):
    """One results dict from shard result dicts, keyed in `order` order.

    ValueError names the aliases if one in `order` is in no part, one is in two
    parts with different entries (identical copies are fine), or a part has
    one that isn't in `order`.
    """
    merged, conflicts, extra = {}, [], []
    for part in parts:
        for alias, entry in part.items():
            if alias not in order:
                extra.append(alias)
            elif alias in merged and merged[alias] != entry:
                conflicts.append(alias)
            else:
                merged[alias] = entry
    missing = [a for a in order if a not in merged]
    problems = []
    for what, names in (("in no part", missing),
                        ("in two parts with different entries", conflicts),
                        ("not expected", extra)):
        if names:
            problems.append("%s: %s" % (what, ", ".join(sorted(set(names)))))
    if problems:
        raise ValueError("; ".join(problems))
    return {a: merged[a] for a in order}


def _shard_arg(text):
    try:
        k, n = (int(x) for x in text.split("/"))
        shard([], k, n)
    except ValueError:
        raise argparse.ArgumentTypeError("expected K/N with 0 <= K < N, got %r" % text)
    return k, n


def _write(path, results):
    with open(path, "w") as fh:
        json.dump(results, fh, indent=2)
        fh.write("\n")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Search each parameter's ladder until a check fails.")
    ap.add_argument("--only", metavar="a,b",
                    help="scan only these parameter aliases")
    ap.add_argument("--out", metavar="FILE", default="param-limits.json",
                    help="results JSON (default %(default)s)")
    ap.add_argument("--shard", metavar="K/N", type=_shard_arg,
                    help="scan only every N-th alias, starting at index K")
    ap.add_argument("--merge", nargs="+", metavar=("OUT", "PART"),
                    help="merge shard result files PART... into OUT (no build)")
    args = ap.parse_args(argv)
    if args.merge and len(args.merge) < 2:
        ap.error("--merge needs OUT and at least one PART")

    from openlute.params import param_names, reference_values

    names = param_names()
    aliases = [a.strip() for a in args.only.split(",")] if args.only else names
    aliases = [a for a in aliases if a]
    unknown = [a for a in aliases if a not in names]
    if unknown:
        sys.exit("not editable parameters: %s" % ", ".join(unknown))

    if args.merge:
        out, paths = args.merge[0], args.merge[1:]
        parts = []
        for path in paths:
            with open(path) as fh:
                parts.append(json.load(fh))
        try:
            merged = merge_parts(parts, aliases)
        except ValueError as exc:
            print("merge refused: %s" % exc, file=sys.stderr)
            return 1
        _write(out, merged)
        print("merged %d aliases from %d parts into %s" % (len(merged), len(parts), out))
        return 0

    if args.shard:
        aliases = shard(aliases, *args.shard)

    from openlute.document import build

    reference = reference_values()
    doc = build()
    results = {}
    for alias in aliases:
        entry, doc = scan(doc, alias, float(reference[alias]))
        results[alias] = entry
        print(line(alias, entry), flush=True)
        # Rewrite after every alias, so a segfault keeps what it found.
        _write(args.out, results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
