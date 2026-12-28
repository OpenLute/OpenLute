# What we use from Lute Designer

Lute Designer by Lauri Niskanen: https://www.niskanenlutes.com/lutedesigner/,
source at https://github.com/Laukku/lutedesigner, GPLv3.

This repo derives from OpenLute and is licensed CERN-OHL-S-2.0 (the repository's `LICENSE`, and `NOTICE.md`).
The two are separate strongly reciprocal licences. So far we use ideas and
published historical dimensions, not code. Every use is logged below, so that if
the repo becomes public we know exactly what to credit, re-license or rewrite.

Kinds: **idea** (a method or a parameter set, described in our own words and
code), **data** (numbers taken from its presets), **code** (copied or translated
source). Code must not be added without a note here and a decision on licensing.

| date | what | kind | where it's used |
|---|---|---|---|
| 2026-11-07 | Overall model: named presets plus parameter groups (body, neck/pegbox style, strings, bridge/nut spacing); read from the Full Mode page only | idea | `variants-plan.md` |
| 2026-11-07 | "Classical construction" outline, read from `lutedesigner-draw.js` (repo commit 00c7cae, 2020-02-28): unit = string length / 8 (total length 9 units); a bottom arc centred on the centreline through the tail tip; a side arc whose centre is at y = width/2 − R_side, passing through the centreline at body length; a small arc tangent inside both; an optional shoulder arc tangent inside the side arc, through the centreline at body length − reduction; an optional wedge rotation about the bottom arc's centre | idea | `tools/fit_outline.py` (fit only; not used by the builder, step 2 kept the B-spline) |
| 2026-11-07 | Its default proportions, in units: width 4, body length 6.5, R_bottom 9, R_side 6, R_small 1.25 | data | starting values for the outline fit in `tools/fit_outline.py` |
