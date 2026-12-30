# Design notes: split layout for the travel presets on 220 × 220 beds

**Status: built in CAD (2026-12-29)**, see "Built". Never printed: how the glued seams
hold up under string tension is untested.

## Why
Many printers have a 220 × 220 bed. Every preset passes the default 305 × 305 × 280 bed,
but four body parts need a much larger one than 220: BowlBottom, BowlTop, SoundboardBottom and SoundboardTop. The travel presets
are the ones split for 220 × 220. (R7-travel has been printed unsplit, but not assembled;
R6-travel has not been printed.)

## Scope
- **Travel presets only:** R6-travel and R7-travel (same body: `body_length` 399.47,
  `body_width` 268.95). Full-size presets keep the current layout; a full-size split would
  need extra cross cuts in the top soundboard and the bowl to reach 220, and is not
  planned.
- The split is a **layout**, separate from the preset (musical size vs manufacturing). The
  default layout stays the current unsplit one and its output must not change: the
  existing reference tests pass unchanged.
- No geometry is scaled to fit a bed.

## Decisions (2026-12-28)
Numbers are for the travel body. Coordinates as in `docs/reference-baseline.md`; the
soundboard's inside face (where the braces sit) is z 0, its playing face z −2.5.

1. **Soundboard split moves to x 192** (from 184.47, `soundboard_split_x_ratio`
   192 / 399.47 ≈ 0.48064, in the split layout only). The rose (centre x 239.81,
   Ø 84.777) then clears the joint by 5.42, inside the 5.0 `rose_span` rule. Everything
   tied to `soundboard_split_x` follows: the connector, the wall lugs, and the bowl split
   at +17 (`bowl_split_offset`) = **x 209**.
2. **Both soundboard halves are cut along X at y = +55**, not on the centreline:
   - It clears the bridge: the treble end is at y +42.5 (R6-travel) and +49.6
     (R7-travel). The bridge must stay in one piece: a separately glued bridge failed
     under string tension in an earlier test.
   - It clears the rose (radius 42.39 on y 0) by 12.6, so the rose stays whole.
   - The same y on both halves, so the seams line up at the cross joint, where the
     connector bar (length about 230.6) spans them.
   - The seam runs with the string pull, not across it. BottomBrace1 and BottomBrace2 and
     the connector cross it on the inside face.
3. **Soundboard seam joint: a half-lap.** Visible line on the playing face at y +55. The
   larger piece's inside layer (z 0 → −1.25) continues as a tongue to y +61 (6 lap);
   the narrow piece keeps only its playing layer (z −1.25 → −2.5) from y +55 to +61.
   Clearance 0.2 on the lap faces (as `bowl_joint_clearance`). The tongue is on the larger
   piece so nothing is cut away near the bridge; it adds 3.4 to the larger bottom
   piece's footprint and nothing to the top's (length-limited).
4. **Bowl: centreline seam (y 0)** in both BowlBottom and BowlTop.
   - **No cross bars** in the split layout (all three: Bowl-Bot bars 1 and 2, the Bowl-Top
     bar). A centre seam would cut them anyway; the glued seam and the soundboard hold the
     width. The wall lugs stay (each is on one side wall).
   - **Inside doubler along the seam**, built on one half, lying against the other half's
     inner wall: 2 thick (as the crown tab), 12 past the seam, 0.2 clearance. It skips
     the crown tab's span at the X joint (the tab is cut at y 0 with BowlTop and
     already covers the seam there), and starts where the tail's inner radius allows
     (about x 20). Measured cost: +0.3 on BowlBottom's footprint.
   - The X lap joint at `bowl_split_x` is unchanged: its notches, tongues and doublers are
     on the side walls, each inside one half.
5. **Separate neck block**: the solid bowl end from `bowl_block_x` (366.15) to
   the tip (about 408.2), carrying the whole neck socket (dovetail prism and passage, as
   built now). The bowl halves end at `bowl_block_x`.
   - **Spigot** on the block's back: a half-sleeve 15 long (x 351.15 → 366.15), 4 thick,
     outer face 0.2 inside the bowl halves' inner wall, so the halves slide over it.
   - String tension pushes the block into the halves; the glue area is the spigot ring.

6. **Names**:
   - CLI: `python3 -m openlute.build --layout full|split`, default `full`.
   - `--layout split` with any preset other than R6-travel or R7-travel exits with
     code 2 and a message naming the two travel presets.
   - Soundboard pieces: `SoundboardBottomMain`, `SoundboardBottomStrip`,
     `SoundboardTopMain`, `SoundboardTopStrip` (Strip = the narrow piece beyond y +55,
     treble side).
   - Bowl halves: `BowlBottomBass`, `BowlBottomTreble`, `BowlTopBass`, `BowlTopTreble`
     (Bass = y < 0, as in `params.py`).
   - Neck block: `NeckBlock`.

## Open
- **Print orientation** isn't documented yet. The fit numbers assume the bowl
  halves rim-down; a quarter shell on its cut face has the same footprint.

## Built (2026-12-29)
Choices the decisions left open, made while building:
- Soundboard half-lap: the Strip takes the whole 0.2 clearance (its lap layer is 1.05
  thick, the Main's tongue 1.25), so the Main's playing face is untouched.
- The bowl seam doubler is fused to the Bass pieces. Bowl-Top's stops 0.2 short of the
  neck block's spigot (x 350.95), not at `bowl_block_x`.
- BottomBrace3's tail end meets both Bowl-Bot pieces (1.03 each); the tail allowance
  (`checks.TAIL_PAIRS`) covers each.
- Internal names: the `split_layout` build row and `presets.LAYOUTS`.
- Measured (both travel presets, one body): every printed part fits 220 × 220 × 250 at
  3 mm and at 5 mm. Tests: `tests/test_split_layout.py`.

## Measured fit (estimates, 2026-12-28)
Plate and outer-shell outlines from `openlute/outline.py` (soundboard) and the outline
revolved with the bowl-spec tip (bowl), whole-degree Z rotation, 3 mm margin, joint
features approximated as noted. Smallest square bed that fits each piece; 220 leaves
2.5 per side at 215.0. The same method gave 190.3 / 216.9 / 207.3 for the unsplit-layout
centre halves where the real build measured 190.2 / 216.8 / 207.2, and is about 2.3 high
for BowlTop (it treats the tongues and crown tab as full width).

| Piece (split at 192) | Smallest square bed |
|---|---:|
| SoundboardBottom, larger piece (with the lap tongue to y +61) | 201.4 |
| SoundboardBottom, narrow piece | about 176–180 |
| SoundboardTop, larger piece | 213.5 |
| SoundboardTop, narrow piece | about 169–176 |
| BowlBottom half (with the seam doubler) | 215.0 |
| BowlTop half (without the neck block) | 180.6 |
| Neck block | about 106 |

Not measured here: the braces (BottomBrace1 about 240 long) and the connector (about
230.6) only fit diagonally; the neck (R6-travel 205.6 unsplit); the pegbox, fretboard,
nut and strap. `bed_problems` must confirm every part.

Rejected while measuring: an offset bowl seam or a stepped seam that keeps the socket in
one half both put BowlTop at 249 (full size); moving the split only to 188 leaves
SoundboardTop at 217.5 (1.3 per side).

## Tests
- Reassemble the split pieces and compare with the same preset unsplit at split 192:
  volume equal apart from the stated joint features (half-lap clearance, seam doubler,
  spigot, removed bars), each with its expected delta.
- No interference between mating pieces, or with the braces, connector, bridge, rose,
  neck and fretboard (the existing overlap checks).
- The bridge and the rose are whole, on one piece each; the soundboard seam clears the
  bridge end by at least 5 and the rose by at least 12.
- `bed_problems` passes for R6-travel and R7-travel with the split layout on
  220 × 220 × 250 at the default 3 mm margin. Also run 5 mm and report without failing.
- The CLI: the split layout writes the expected STL names; the default layout's output is
  unchanged (all reference tests pass).

## Not covered
- Full-size presets, 245 or 250 × 210 layouts, 180 mm beds, automatic split counts and
  slicer profiles.
- Print, strength and acoustic testing, which need a physical build.
