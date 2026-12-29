"""Whole-instrument structural check: all printed bodies at once.

Each part's tests only check the parts it mates with; this walks every printed
body in the document (every `PartDesign::Body` not in `document.HIDDEN_BODIES`)
and reports, as a sorted list of strings (empty means OK):

- `invalid <name>` — the body's shape is not valid;
- `solids <name> <n>` — the body is not exactly one solid;
- `overlap <a> <b> <v>` — bodies a and b (named in document order) interfere:
  `a.Shape.common(b.Shape).Volume` is over the limit. The limit is
  `tail_overlap` (default 2.5 mm³) for BottomBrace3 and BowlBottom (or each
  split layout bowl half) — the
  brace tail deliberately runs into the solid bowl tail — and 0.01 mm³ for
  every other pair. The tail overlap grows as the body shrinks (fresh builds,
  2026-11-13: 1.54 at the reference, 1.86 at body_length ×0.95, 2.07 at ×0.92,
  2.21 at ×0.9, 2.60 at ×0.85), while a misplaced brace gives more (3.35 at a
  10 mm sideways shift, 18+ for moves along X); 2.5 allows small bodies down to
  about ×0.87. The reference build keeps its tighter check (`TAIL_OVERLAP` 2.0
  in tests/test_bowl.py). Pairs whose bounding boxes don't touch are skipped.

This is a lower bar than the part tests: it catches broken solids and
interference between any two printed bodies, but not wrong dimensions — a
mis-sized part that still clears its neighbours passes.
"""
from itertools import combinations

from .document import HIDDEN_BODIES

TAIL_PAIR = frozenset(("BottomBrace3", "BowlBottom"))
# The split layout's bowl seam (tasks/print-2-split.md) runs through that tail, so
# the brace meets both halves (R7-travel: 1.03 each, 2.06 in all).
TAIL_PAIRS = (TAIL_PAIR, frozenset(("BottomBrace3", "BowlBottomBass")),
              frozenset(("BottomBrace3", "BowlBottomTreble")))


def _boxes_touch(a, b):
    """True if the bounding boxes a and b overlap or touch."""
    return (a.XMin <= b.XMax and b.XMin <= a.XMax and
            a.YMin <= b.YMax and b.YMin <= a.YMax and
            a.ZMin <= b.ZMax and b.ZMin <= a.ZMax)


def structural_problems(doc, tail_overlap=2.5):
    """Structural problems of doc's printed bodies, sorted; [] means OK."""
    # findObjects returns document order, so each pair below reads a before b.
    bodies = [b for b in doc.findObjects("PartDesign::Body")
              if b.Name not in HIDDEN_BODIES]
    problems = []
    for body in bodies:
        if not body.Shape.isValid():
            problems.append("invalid %s" % body.Name)
        if len(body.Shape.Solids) != 1:
            problems.append("solids %s %d" % (body.Name, len(body.Shape.Solids)))
    for a, b in combinations(bodies, 2):
        if not _boxes_touch(a.Shape.BoundBox, b.Shape.BoundBox):
            continue
        volume = a.Shape.common(b.Shape).Volume
        limit = tail_overlap if {a.Name, b.Name} in TAIL_PAIRS else 0.01
        if volume > limit:
            problems.append("overlap %s %s %.3f" % (a.Name, b.Name, volume))
    return sorted(problems)
