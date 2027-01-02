"""Parameter table for the OL-R1 neck and pegbox (docs/neck-pegbox-spec.md).

Pure Python: no FreeCAD import. The builder writes these rows into the `Params`
spreadsheet; derived rows are spreadsheet formulas, so editing a parameter in the
FreeCAD GUI updates the model the same way the build script does.
"""
import math

from .outline import OUTLINE_END_POLES, OUTLINE_POLES, bspline_point

# (alias, value, kind, note). kind: "param" (user-editable), "build" (editable only
# when building), "const" (fixed design value), "derived" (spreadsheet formula over
# other aliases).
def _ol_r1_spread(x):
    """OL-R1's outer-string spread at X: 7 courses, linear from the bridge hole
    mouths (x 51.31) to the nut slot apex (x 647.63). Sets the margin defaults so
    the reference widths are exact (tasks/strings-2-widths.md)."""
    nut, bridge = 6 * 9.12, 6 * 14.1667
    return bridge + (nut - bridge) * (x - 51.31) / 596.32


BODY_ROWS = [
    ("body_length", 433.11, "param", "tail tip to the soundboard's straight end (body joint)"),
    ("neck_heel_inset", 20.91, "const", "heel face, inside the body joint"),
]

# Variants plan step 5: the string length and the fret at the body joint set the neck
# length and the bridge position. Strings leave the nut at the slot-floor apex and the
# bridge at the hole mouths on the block's neck face. The defaults are OL-R1's
# (measured 2026-11-08, tasks/strings-1-length.md), so the reference is unchanged.
STRING_ROWS = [
    ("string_length", 596.32, "param", "speaking length: nut slot apex to bridge hole mouths"),
    ("frets_to_body", -12 * math.log2(1 - (647.63 - 433.11) / 596.32), "param",
     "fret (12-TET, may be fractional) at the body joint; OL-R1 7.719"),
    ("nut_length", 5.0, "const", "along X, ending at the pegbox front"),
    ("nut_slot_dx", 1.83, "const", "nut back to the floor arc centre, along X"),
    ("string_nut_x", "=body_length + string_length * (1 - pow(2, -frets_to_body / 12))",
     "derived", "where the strings leave the nut (slot floor apex)"),
    ("string_bridge_x", "=string_nut_x - string_length", "derived",
     "where the strings leave the bridge (hole mouths, block neck face)"),
    # Part 2: the course count and pitches set the string fan, and the neck,
    # pegbox and bridge widths follow it.
    ("courses", 7, "build", "holes = 2 × courses − 1; changes the feature count, so rebuild"),
    ("nut_course_pitch", 9.12, "param", "centre to centre of adjacent courses at the nut"),
    ("bridge_course_pitch", 14.1667, "param",
     "centre to centre of adjacent courses at the bridge"),
    ("string_spread_nut", "=(courses - 1) * nut_course_pitch", "derived",
     "outer string to outer string at the nut"),
    ("string_spread_bridge", "=(courses - 1) * bridge_course_pitch", "derived",
     "outer string to outer string at the bridge"),
]

NECK_ROWS = [
    ("neck_margin_heel", 78.01 - _ol_r1_spread(412.2), "param",
     "neck width at the heel face less the string spread there (both sides)"),
    ("neck_margin_end", 64.17 - _ol_r1_spread(630.8), "param",
     "neck width at the pegbox end face less the string spread there (both sides)"),
    ("pegbox_depth", 20.0, "param", "pegbox back to front face; also the tongue length"),
    ("neck_heel_x", "=body_length - neck_heel_inset", "derived", "heel face X (body joint)"),
    ("neck_length", "=string_nut_x - nut_slot_dx + nut_length - neck_heel_x", "derived",
     "heel face to pegbox front face"),
    ("neck_base_z", 0.4, "const", "flat bottom of the neck (fingerboard side)"),
    ("neck_height_ratio_heel", 0.3815, "const", "back height / width at the heel"),
    ("neck_height_ratio_end", 0.3431, "const", "back height / width at the end face"),
    ("tongue_top_z", 6.0, "const", "top of the tongue plate = pegbox bottom"),
    ("tongue_side_inset", 2.92, "const", "tongue side slope: inset from bottom to top"),
    ("dovetail_length", 15.88, "const", "heel face to the dovetail shoulder, on the centreline"),
    ("dovetail_shoulder_radius", 935.0, "const",
     "shoulder is an arc in plan, centred on the centreline beyond the shoulder"),
    ("dowel_radius", 3.5, "const", "1/4 in rod holes"),
    ("dowel_y", 8.67, "const", "dowel centre offset from centreline"),
    ("dowel_max_z", 14.17, "const", "OL-R1's dowel centre height; never higher"),
    ("dowel_back_drop", 7.8, "const",
     "dowel centre at least this far below the neck back's crown at the end face"),
    ("neck_dowel_depth", 21.0, "const", "dowel hole depth into the neck"),
    ("neck_end_x", "=neck_heel_x + neck_length - pegbox_depth", "derived",
     "neck end face X (pegbox back)"),
    ("neck_front_x", "=neck_heel_x + neck_length", "derived", "tongue end X (pegbox front)"),
    ("neck_width_heel",
     "=string_spread_bridge + (string_spread_nut - string_spread_bridge)"
     " * (neck_heel_x - string_bridge_x) / string_length + neck_margin_heel",
     "derived", "envelope width at the heel face"),
    ("neck_width_end",
     "=string_spread_bridge + (string_spread_nut - string_spread_bridge)"
     " * (neck_end_x - string_bridge_x) / string_length + neck_margin_end",
     "derived", "envelope width at the pegbox end face"),
    ("neck_half_heel", "=neck_width_heel / 2", "derived", ""),
    # The dovetail keeps OL-R1's proportions to the neck, so a narrow neck keeps its
    # grip and a wide one gets more.
    ("dovetail_half_heel", "=neck_width_heel * 37.93 / 78.01", "derived",
     "dovetail flank half-width at the heel face (37.93 at the reference)"),
    # The reference dovetail is asymmetric: the -Y flank ends 1.75 further out.
    ("dovetail_half_shoulder_pos", "=neck_width_heel * 18.44 / 78.01", "derived",
     "+Y flank half-width at the shoulder (18.44 at the reference)"),
    ("dovetail_half_shoulder_neg", "=neck_width_heel * 20.19 / 78.01", "derived",
     "-Y flank half-width at the shoulder (20.19 at the reference)"),
    ("neck_half_end", "=neck_width_end / 2", "derived", ""),
    ("neck_height_heel", "=neck_width_heel * neck_height_ratio_heel", "derived",
     "back height above neck_base_z"),
    ("neck_height_end", "=neck_width_end * neck_height_ratio_end", "derived", ""),
    ("dowel_z", "=min(dowel_max_z, neck_height_end - dowel_back_drop)", "derived",
     "dowel centre height; lower on a thin neck, so the bores stay inside its back"),
    ("neck_taper", "=(neck_half_heel - neck_half_end) / (neck_end_x - neck_heel_x)",
     "derived", "half-width lost per mm along X"),
    ("tongue_half_start", "=neck_half_end", "derived", "tongue bottom half-width at end face"),
    ("tongue_half_front", "=neck_half_end - neck_taper * pegbox_depth", "derived",
     "tongue bottom half-width at the front, continuing the taper"),
    ("tongue_height", "=tongue_top_z - neck_base_z", "derived", ""),
    ("dovetail_shoulder_x", "=neck_heel_x + dovetail_length", "derived", "shoulder vertex X"),
    ("dovetail_shoulder_cx", "=dovetail_shoulder_x + dovetail_shoulder_radius", "derived",
     "shoulder arc centre X"),
    # The cut starts 2 mm outside the heel face so no cut face coincides with it.
    ("dovetail_cut_x", "=neck_heel_x - 2", "derived", ""),
    ("dovetail_cut_outer", "=neck_half_heel + 10", "derived", "outer edge of the cut region"),
]

PEGBOX_ROWS = [
    ("pegbox_width_ratio", 56.72 / 64.17, "param", "pegbox bottom width / neck_width_end"),
    ("pegbox_min_width", 56.72, "param",
     "OL-R1's width; the tuning pegs barely fit, so the pegbox never gets narrower"),
    ("pegbox_width", "=max(neck_width_end * pegbox_width_ratio, pegbox_min_width)", "derived",
     "width at the bottom"),
    ("peg_hole_edge_offset", 10.0, "param", "tapered side edge to hole centre, along Y"),
    ("peg_hole_bottom_offset", 30.18, "param", "pegbox bottom to the first hole's centre"),
    ("peg_hole_pitch", 11.655, "param", "Z step between consecutive holes"),
    ("pegbox_top_ratio", 0.7052, "const", "top width / bottom width"),
    ("pegbox_plate_ratio", 0.6, "const", "face plate thickness / pegbox_depth"),
    ("pegbox_block_height", 17.03, "const", "solid bottom block"),
    ("pegbox_cap_height", 2.0, "const", "solid top cap"),
    ("pegbox_wall", 2.0, "const", "side wall / fin thickness"),
    ("peg_hole_radius", 5.0, "const", "ukulele tuner holes"),
    ("peg_hole_top_margin", 14.96, "const",
     "minimum distance from the last hole centre to the top"),
    ("pegbox_length",
     "=peg_hole_bottom_offset + (2 * courses - 2) * peg_hole_pitch + peg_hole_top_margin",
     "derived", "bottom (on the tongue) to top: just fits the 2 × courses − 1 pegs"),
    ("fin_radius", 7.5, "const", "stem-support fin disc"),
    ("fin_centre_dx", 10.05, "const", "back face to fin disc centre, along X"),
    ("fin_drop", 5.15, "const", "fin disc centre is this far below its hole centre"),
    ("ramp_radius", 16.5, "const", "first fin on each side: ramp arc"),
    ("ramp_drop", 12.03, "const", "ramp arc centre is this far below the side's first hole"),
    ("top_big_radius", 14.49, "const", "top wall piece on the side without the last hole"),
    ("top_big_drop", 1.44, "const", "its arc centre is this far below the cap bottom"),
    ("top_small_radius", 1.74, "const", "top wall piece on the side of the last hole"),
    ("top_small_drop", 0.22, "const", "its arc centre is this far below the cap bottom"),
    ("shaft_radius", 3.5, "const", "1/4 in reinforcement rod"),
    ("shaft_dx", 14.0, "const", "back face to shaft axis, along X"),
    ("pegbox_dowel_depth", 17.0, "const", "dowel hole depth into the pegbox"),
    ("pegbox_back_x", "=neck_end_x", "derived", ""),
    ("pegbox_front_x", "=neck_front_x", "derived", ""),
    ("pegbox_bottom_z", "=tongue_top_z", "derived", ""),
    ("pegbox_top_z", "=pegbox_bottom_z + pegbox_length", "derived", ""),
    ("pegbox_half_bottom", "=pegbox_width / 2", "derived", ""),
    ("pegbox_half_top", "=pegbox_half_bottom * pegbox_top_ratio", "derived", ""),
    ("pegbox_slope", "=(pegbox_half_bottom - pegbox_half_top) / pegbox_length", "derived",
     "half-width lost per mm of Z"),
    ("pegbox_plate_back_x", "=pegbox_front_x - pegbox_depth * pegbox_plate_ratio", "derived",
     ""),
    ("pegbox_block_top_z", "=pegbox_bottom_z + pegbox_block_height", "derived", ""),
    ("pegbox_cap_bottom_z", "=pegbox_top_z - pegbox_cap_height", "derived", ""),
]

FRETBOARD_ROWS = [
    ("fretboard_start_x", "=body_length", "derived", "body end of the fingerboard (soundboard top edge)"),
    ("fretboard_thickness", 2.9, "const", ""),
    ("fretboard_inset", 0.08, "const", "side edge inside the neck's base edge"),
    ("fretboard_edge_radius", 1.0, "const", "round on the two long playing-side edges"),
    ("fretboard_end_x", "=neck_front_x", "derived", ""),
    ("fretboard_top_z", "=neck_base_z", "derived", "glued face"),
    ("fretboard_bottom_z", "=neck_base_z - fretboard_thickness", "derived", "playing face"),
    ("fretboard_half_start",
     "=neck_half_heel - neck_taper * (fretboard_start_x - neck_heel_x) - fretboard_inset",
     "derived", ""),
    ("fretboard_half_end",
     "=neck_half_heel - neck_taper * (fretboard_end_x - neck_heel_x) - fretboard_inset",
     "derived", ""),
]

NUT_ROWS = [
    ("nut_pair_gap", 2.30, "param", "string to string within a course"),
    ("nut_string_offset", 0.52, "param",
     "midpoint of the two outer slots in Y (measured; 0 centres them)"),
    ("nut_height", 2.0, "const", "proud of the fingerboard"),
    ("nut_inset", 1.0, "const", "side inside the fingerboard edge"),
    ("nut_edge_radius", 1.5, "const", "round on both top edges"),
    ("nut_slot_width", 1.0, "const", ""),
    ("nut_slot_radius", 4.06, "const", "slot floor arc in XZ"),
    ("nut_slot_dz", 2.52, "const", "nut base to the floor arc centre, along +Z"),
    ("nut_treble_y", "=nut_string_offset + (courses - 1) * nut_course_pitch / 2",
     "derived", "the single chanterelle's slot"),
    ("nut_front_x", "=fretboard_end_x", "derived", ""),
    ("nut_back_x", "=nut_front_x - nut_length", "derived", ""),
    ("nut_base_z", "=fretboard_bottom_z", "derived", ""),
    ("nut_top_z", "=nut_base_z - nut_height", "derived", ""),
    ("nut_half_back",
     "=fretboard_half_start - (fretboard_half_start - fretboard_half_end)"
     " * (nut_back_x - fretboard_start_x) / (fretboard_end_x - fretboard_start_x)"
     " - nut_inset",
     "derived", ""),
    ("nut_half_front", "=fretboard_half_end - nut_inset", "derived", ""),
]

SOUNDBOARD_ROWS = [
    ("body_width", 291.6, "param", "soundboard outline maximum width"),
    # The split and the rose sit at fractions of the body (variants plan step 4
    # part 2), so a body size change moves them with it; the mm aliases the
    # builder reads are derived rows. The denominators are the reference body
    # length, so the OL-R1 values are unchanged.
    ("soundboard_split_x_ratio", 200.0 / 433.11, "param",
     "split X / body_length; joint between the two printed halves"),
    ("soundboard_split_x", "=body_length * soundboard_split_x_ratio", "derived", ""),
    ("soundboard_thickness", 2.5, "const", ""),
    ("soundboard_end_x", "=fretboard_start_x", "derived", "straight end under the fingerboard"),
    ("soundboard_half", "=body_width / 2", "derived", ""),
    # OL-R1's neck is as wide as the body's end. The end widens with a wider neck, so
    # the bowl keeps its wall around the neck; it never gets narrower than its share
    # of body_width.
    ("body_end_lip", 0.09, "const", "body end at least this far outside the neck, per side"),
    ("body_end_widen",
     "=max(0, neck_half_heel - neck_taper * neck_heel_inset + body_end_lip"
     " - soundboard_half * 0.263649)", "derived",
     "widens the outline's end per side (openlute/outline.py); 0 at the reference"),
    ("soundboard_face_z", "=-soundboard_thickness", "derived",
     "playing face; the bridge stands on it"),
    ("bridge_pair_gap", 5.0, "param", "hole to hole within a course"),
    ("bridge_string_offset", -2.878, "param",
     "midpoint of the two outer holes in Y (measured; 0 centres them)"),
    # OL-R1: 100 long, outer holes 10 from the treble end and 5 from the bass end
    # (4.9999 each, from the 14.1667 pitch).
    ("bridge_end_treble", (100 - 6 * 14.1667) / 2 + 2.5, "param",
     "treble hole centre to the treble end"),
    ("bridge_end_bass", (100 - 6 * 14.1667) / 2 - 2.5, "param",
     "bass hole centre to the bass end"),
    ("bridge_length", "=string_spread_bridge + bridge_end_treble + bridge_end_bass",
     "derived", "along Y"),
    ("bridge_y", "=bridge_string_offset + (bridge_end_treble - bridge_end_bass) / 2",
     "derived", "block centre in Y"),
    ("bridge_block_width", 7.0, "const", "along X"),
    ("bridge_x", "=string_bridge_x - bridge_block_width / 2", "derived", "block centre X"),
    ("bridge_height", 6.825, "const", "block top above the face, at bridge_y"),
    ("bridge_height_slope", 0.0035, "const", "extra height per mm toward −Y (bass)"),
    ("bridge_top_radius", 2.0, "const", "rounds on the block's top edges"),
    ("bridge_tail_run", 7.0, "const", "tail wing length along X"),
    ("bridge_tail_rise", 1.8, "const", "tail wing height at the block"),
    ("bridge_neck_run", 5.0, "const", "neck ramp length along X"),
    ("bridge_neck_rise", 1.5, "const", "neck ramp height at the block"),
    ("bridge_channel", 3.0, "const", "square tunnel side, centred on the block in X"),
    ("bridge_channel_inset", 5.0, "const", "channel end inside each bridge end"),
    ("bridge_channel_length", "=bridge_length - 2 * bridge_channel_inset", "derived",
     "centred on bridge_y"),
    ("bridge_hole_radius", 0.9, "const", ""),
    ("bridge_hole_drop", 3.0, "const", "hole centre below the block top"),
    ("bridge_end_radius", 2.0, "const",
     "round on the bass end's top edge (the treble end is square)"),
    ("bridge_treble_y",
     "=bridge_string_offset + (courses - 1) * bridge_course_pitch / 2", "derived",
     "the single chanterelle's hole"),
    ("bridge_tail_x", "=bridge_x - bridge_block_width / 2", "derived",
     "block face toward the tail"),
    ("bridge_neck_x", "=bridge_x + bridge_block_width / 2", "derived",
     "block face toward the neck"),
    ("bridge_tail_radius",
     "=(bridge_tail_run * bridge_tail_run + bridge_tail_rise * bridge_tail_rise)"
     " / (2 * bridge_tail_rise)", "derived", "arc tangent horizontal at the block"),
    ("bridge_bass_y", "=bridge_y - bridge_length / 2", "derived", ""),
    ("bridge_treble_end_y", "=bridge_y + bridge_length / 2", "derived", ""),
    ("bridge_height_bass", "=bridge_height + bridge_height_slope * bridge_length / 2",
     "derived", ""),
    ("bridge_height_treble", "=bridge_height - bridge_height_slope * bridge_length / 2",
     "derived", ""),
    ("rose_x_ratio", 260.0 / 433.11, "param",
     "rose centre X / body_length; the hole pattern is centred on y = 0"),
    ("rose_x", "=body_length * rose_x_ratio", "derived", ""),
    ("rose_diameter", 84.777, "build",
     "outer diameter of the rose holes; scales the outlines, so rebuild"),
]

BRACE_ROWS = [
    ("brace_thickness", 3.0, "const", ""),
    ("brace_height", 8.0, "const", ""),
    ("brace_end_run", 8.0, "const", "45° ends: the top is this much shorter at each end"),
    # Positions and lengths are fractions of the body (variants plan step 4), so a
    # body size change moves the whole brace set with it; the mm aliases the
    # builder reads are derived rows. The denominators are the reference body
    # dimensions, so the OL-R1 values are unchanged.
    ("bottom_brace1_x_ratio", 141.5 / 433.11, "param", "centre X / body_length"),
    ("bottom_brace1_y_ratio", 0.0 / 145.8, "param", "centre Y / soundboard_half"),
    ("bottom_brace1_angle", 90.0, "param", "degrees from +X"),
    ("bottom_brace1_length_ratio", 260.0 / 291.6, "param", "length / body_width"),
    ("bottom_brace1_x", "=body_length * bottom_brace1_x_ratio", "derived", ""),
    ("bottom_brace1_y", "=soundboard_half * bottom_brace1_y_ratio", "derived", ""),
    ("bottom_brace1_length", "=body_width * bottom_brace1_length_ratio", "derived", ""),
    ("bottom_brace2_x_ratio", 111.5 / 433.11, "param", "centre X / body_length"),
    ("bottom_brace2_y_ratio", 0.0 / 145.8, "param", "centre Y / soundboard_half"),
    ("bottom_brace2_angle", 90.0, "param", "degrees from +X"),
    ("bottom_brace2_length_ratio", 260.0 / 291.6, "param", "length / body_width"),
    ("bottom_brace2_x", "=body_length * bottom_brace2_x_ratio", "derived", ""),
    ("bottom_brace2_y", "=soundboard_half * bottom_brace2_y_ratio", "derived", ""),
    ("bottom_brace2_length", "=body_width * bottom_brace2_length_ratio", "derived", ""),
    ("bottom_brace3_x_ratio", 52.0 / 433.11, "param", "centre X / body_length"),
    ("bottom_brace3_y_ratio", 0.0 / 145.8, "param", "centre Y / soundboard_half"),
    ("bottom_brace3_angle", 0.0, "param", "degrees from +X"),
    ("bottom_brace3_length_ratio", 100.0 / 433.11, "param",
     "length / body_length (runs along X)"),
    ("bottom_brace3_x", "=body_length * bottom_brace3_x_ratio", "derived", ""),
    ("bottom_brace3_y", "=soundboard_half * bottom_brace3_y_ratio", "derived", ""),
    ("bottom_brace3_length", "=body_length * bottom_brace3_length_ratio", "derived", ""),
    ("bottom_brace4_x_ratio", 58.575 / 433.11, "param", "centre X / body_length"),
    ("bottom_brace4_y_ratio", -66.635 / 145.8, "param", "centre Y / soundboard_half"),
    ("bottom_brace4_angle", 45.0, "param", "degrees from +X"),
    ("bottom_brace4_length_ratio", 70.0 / 291.6, "param", "length / body_width"),
    ("bottom_brace4_x", "=body_length * bottom_brace4_x_ratio", "derived", ""),
    ("bottom_brace4_y", "=soundboard_half * bottom_brace4_y_ratio", "derived", ""),
    ("bottom_brace4_length", "=body_width * bottom_brace4_length_ratio", "derived", ""),
    ("top_brace1_x_ratio", 323.5 / 433.11, "param", "centre X / body_length"),
    ("top_brace1_y_ratio", 0.0 / 145.8, "param", "centre Y / soundboard_half"),
    ("top_brace1_angle", 90.0, "param", "degrees from +X"),
    ("top_brace1_length_ratio", 190.0 / 291.6, "param", "length / body_width"),
    ("top_brace1_x", "=body_length * top_brace1_x_ratio", "derived", ""),
    ("top_brace1_y", "=soundboard_half * top_brace1_y_ratio", "derived", ""),
    ("top_brace1_length", "=body_width * top_brace1_length_ratio", "derived", ""),
    ("top_brace2_x_ratio", 366.5 / 433.11, "param", "centre X / body_length"),
    ("top_brace2_y_ratio", 0.0 / 145.8, "param", "centre Y / soundboard_half"),
    ("top_brace2_angle", 90.0, "param", "degrees from +X"),
    ("top_brace2_length_ratio", 150.0 / 291.6, "param", "length / body_width"),
    ("top_brace2_x", "=body_length * top_brace2_x_ratio", "derived", ""),
    ("top_brace2_y", "=soundboard_half * top_brace2_y_ratio", "derived", ""),
    ("top_brace2_length", "=body_width * top_brace2_length_ratio", "derived", ""),
    ("connector_width", 7.0, "const", ""),
    ("connector_height", 8.0, "const", ""),
    ("connector_step", 0.2, "const", "the top half's side starts this far above the plate"),
    ("connector_length_ratio", 250.0 / 291.6, "param", "length / body_width"),
    ("connector_length", "=body_width * connector_length_ratio", "derived", ""),
]

BRACES = ("bottom_brace1", "bottom_brace2", "bottom_brace3", "bottom_brace4",
          "top_brace1", "top_brace2")

BOWL_ROWS = [
    ("bowl_wall", 3.0, "const", "wall: normal offset of the outer surface"),
    ("bowl_tip_run", "=body_length * 9.66 / 433.11", "derived",
     "soundboard end to the bowl tip, along X (9.66 at the reference); scales with "
     "body_length so the tip arc never straightens (see docs/bowl-spec.md)"),
    ("bowl_tip_r", "=soundboard_half * 0.198354 + body_end_widen", "derived",
     "radius at the bowl tip (28.92 at the reference); follows the outline's end"),
    # Bowl-Top's solid end block follows the body end. The bowl split keeps a fixed
    # gap ahead of the soundboard split, deliberately not a fraction: the step 1
    # scan (docs/param-limits.md) shows the bowl halves collide when the gap is
    # under ~17 mm, and a fraction would shrink it on a smaller body.
    ("bowl_block_inset", 33.32, "const",
     "Bowl-Top's solid end block starts this far behind the body end"),
    ("bowl_block_x", "=body_length - bowl_block_inset", "derived",
     "inner surface ends here; solid to the tip"),
    ("bowl_split_offset", 17.0, "param",
     "bowl split this far ahead of the soundboard split; under ~17 the bowl "
     "halves collide"),
    ("bowl_split_x", "=soundboard_split_x + bowl_split_offset", "derived",
     "joint between the two bowl halves"),
    ("bowl_joint_clearance", 0.2, "const",
     "gap between the notch and the tongue, on every face"),
    ("bowl_notch_z_lo", 25.0, "const", "notch lower z at bowl_split_x"),
    ("bowl_notch_z_hi", 40.0, "const", "notch upper z at bowl_split_x"),
    ("bowl_notch_depth", 17.5, "const", "notch depth behind bowl_split_x; sides at 45 degrees"),
    ("bowl_doubler_from", 11.5, "const",
     "doubler strip starts this far behind bowl_split_x"),
    ("bowl_doubler_to", 13.5, "const",
     "doubler strip ends this far ahead of bowl_split_x"),
    ("bowl_doubler_z_lo", 27.0, "const", "doubler strip lower z"),
    ("bowl_doubler_z_hi", 38.0, "const", "doubler strip upper z"),
    ("bowl_doubler_blank", 2.5, "const",
     "ring the lens is cut from; more than its 1.79 peak"),
    ("bowl_doubler_r", 50.42, "const",
     "radius of the doubler's inner face in the (x, radius) plane"),
    ("bowl_doubler_floor", 100.0, "const",
     "y of the lens sketch's floor line, well below the doubler"),
    ("bowl_tab_from", 17.4, "const", "crown tab starts this far behind bowl_split_x"),
    ("bowl_tab_to", 17.3, "const", "crown tab ends this far ahead of bowl_split_x"),
    ("bowl_tab_half", 60.0, "const", "crown tab half width in Y"),
    ("bowl_tab_t", 2.0, "const", "crown tab thickness, inward from the inner surface"),
    ("bowl_tab_k_lo", 0.97033, "const",
     "inner radius / soundboard_half 1 mm behind the crown tab (side-edge angle)"),
    ("bowl_tab_k_mid", 0.96139, "const",
     "inner radius / soundboard_half at bowl_split_x (side-edge angle)"),
    ("bowl_tab_k_hi", 0.94694, "const",
     "inner radius / soundboard_half 1 mm ahead of the crown tab (side-edge angle)"),
    ("bowl_bar_z", 10.0, "const", "underside of all three cross bars"),
    ("bowl_bar_t", 3.0, "const", "thickness of the Bowl-Bot cross bars in Z"),
    ("bowl_bar_w", 15.0, "const", "width of each Bowl-Bot cross bar in X"),
    ("bowl_bar1_x_ratio", 85.0 / 433.11, "const",
     "start x of Bowl-Bot bar 1 / body_length"),
    ("bowl_bar1_x", "=body_length * bowl_bar1_x_ratio", "derived",
     "start x of Bowl-Bot bar 1"),
    ("bowl_bar2_x", "=soundboard_split_x - 17.08", "derived",
     "start x of Bowl-Bot bar 2"),
    ("bowl_top_bar_from", 0.97, "const",
     "Bowl-Top bar starts this far ahead of bowl_split_x"),
    ("bowl_top_bar_w", 3.0, "const", "Bowl-Top bar width in X"),
    ("bowl_top_bar_t", 5.0, "const", "Bowl-Top bar thickness in Z"),
    ("bowl_lug_x", "=soundboard_split_x - 1", "derived", "centre of each Bowl-Bot wall lug"),
    ("bowl_lug_half", 6.0, "const", "lug half length in X"),
    ("bowl_lug_t", 2.0, "const", "lug thickness, inward from the inner wall"),
    ("bowl_lug_r", 4.0, "const",
     "radius of the lug's rounded ends, in the (x, radius) plane"),
    ("bowl_lug_z_lo", 1.5, "const", "lug lower z"),
    ("bowl_lug_z_hi", 6.5, "const", "lug upper z"),
    ("bowl_neck_clear_back", 0.39, "const", "socket back wall behind the neck heel face"),
    ("bowl_neck_clear_flank", 0.4, "const",
     "socket flanks outside the neck's dovetail flanks, square to the flank"),
    ("bowl_neck_clear_roof", 0.0, "const", "socket roof above the neck heel's top"),
]

STRAP_ROWS = [
    ("strap_z", 35.0, "param", "strap handle plate centre above the soundboard surface"),
    ("strap_half_width", 10.0, "const", "plate half width in Y"),
    ("strap_half_height", 25.0, "const", "plate half height in Z"),
    ("strap_plate_t", 2.0, "const",
     "plate thickness (x 0 → −t); its outer edges are full rounds of this radius"),
    ("strap_neck_r", 3.0, "const", "concave fillet from the plate to the post"),
    ("strap_post_half_w", "=strap_half_width - strap_plate_t - strap_neck_r", "derived",
     "post half width in Y"),
    ("strap_post_half_h", "=strap_half_height - strap_plate_t - strap_neck_r", "derived",
     "post half height in Z"),
    ("strap_length", 14.0, "const", "plate back (x 0) to the post's outer end"),
    ("strap_end_r", 3.0, "const", "rounds on the post's outer end"),
    ("strap_slot_near", 5.0, "const", "slot wall nearer the bowl, at x = −this"),
    ("strap_slot_far", 10.0, "const", "slot wall farther from the bowl, at x = −this"),
    ("strap_slot_half_h", 15.0, "const", "slot half height in Z, about strap_z"),
    ("strap_slot_r_x", 1.0, "const", "rounds where the slot's X walls meet the post sides"),
    ("strap_slot_r_z", 0.5, "const",
     "rounds where the slot's top and bottom meet the post sides"),
]

# Every part's rows, in sheet order. Each part's builder appends its own table here;
# aliases are shared, so a part may reference another part's rows.
# BODY_ROWS goes first: derived rows are evaluated in row order, and neck_heel_x
# depends on it.
# Manufacturing layout, separate from the preset's musical size (tasks/print-2-split.md).
# Last, so adding it moved no existing Params cell.
LAYOUT_ROWS = [
    ("split_layout", 0, "build",
     "1: split layout for 220 mm beds (build --layout split, travel presets only); "
     "0: full layout"),
    # Split layout soundboard seam (tasks/print-2-split.md decisions 2 and 3): each
    # half is cut along X into Main (y < seam, with the bridge or the rose) and
    # Strip (treble side). Half-lap: Main's inside layer runs on as a tongue; the
    # clearance comes off Strip, so nothing is cut away near the bridge.
    ("soundboard_seam_y", 55.0, "const",
     "split layout: soundboard seam line on the playing face"),
    ("soundboard_lap_width", 6.0, "const", "Main's tongue runs this far past the seam"),
    ("soundboard_lap_z", "=-soundboard_thickness / 2", "derived",
     "lap boundary: Main's tongue is z 0 → here"),
    ("soundboard_lap_clearance", "=bowl_joint_clearance", "derived",
     "gap on every lap face, taken off Strip"),
    # Split layout bowl seam (decision 4): both bowl halves cut at y 0 into Bass
    # (y < 0) and Treble; the Bass half carries a doubler strip along the seam,
    # against its own inner wall for y −w → 0 and seam clearance off the Treble
    # half's for 0 → w. It skips the crown tab's span (by the clearance) and
    # starts where the tail's inner radius allows.
    ("bowl_seam_doubler_t", "=bowl_tab_t", "derived", "seam doubler thickness"),
    ("bowl_seam_doubler_w", 12.0, "const", "seam doubler reach in Y each side of y 0"),
    ("bowl_seam_doubler_from_x", 20.0, "const", "seam doubler starts here"),
    ("bowl_seam_clearance", "=bowl_joint_clearance", "derived",
     "gap between the seam doubler and the Treble half's inner wall, and the tab"),
    # Split layout neck block (decision 5): the solid bowl end from bowl_block_x with
    # the neck socket, a separate part; a half-sleeve spigot on its back slides into
    # the bowl halves, which end at bowl_block_x.
    ("neck_block_spigot_len", 15.0, "const", "spigot length behind bowl_block_x"),
    ("neck_block_spigot_t", 4.0, "const", "spigot wall thickness"),
    ("neck_block_clearance", "=bowl_joint_clearance", "derived",
     "gap between the spigot and the bowl halves' inner wall"),
]

ROWS = (BODY_ROWS + STRING_ROWS + NECK_ROWS + PEGBOX_ROWS + FRETBOARD_ROWS + NUT_ROWS
        + SOUNDBOARD_ROWS + BRACE_ROWS + BOWL_ROWS + STRAP_ROWS + LAYOUT_ROWS)


def reference_values(rows=ROWS, overrides=None):
    """Numeric values of every row keyed by alias, derived rows evaluated in row order.

    `overrides` replace input rows before the derived rows are evaluated. An
    override naming a derived row or an unknown alias raises ValueError: a derived
    row is always recomputed, so its override would be silently dropped.
    """
    overrides = overrides or {}
    kinds = {alias: kind for alias, _, kind, _ in rows}
    for alias in overrides:
        if alias not in kinds:
            raise ValueError("%s is not a parameter" % alias)
        if kinds[alias] == "derived":
            raise ValueError("%s is derived; override the rows it is computed from"
                             % alias)
    values = {}
    for alias, value, kind, _ in rows:
        if alias in overrides and kind != "derived":
            values[alias] = overrides[alias]
        elif kind == "derived":
            values[alias] = eval(str(value)[1:], {"__builtins__": {}, "pow": pow, "max": max, "min": min}, values)
        else:
            values[alias] = value
    return values


def param_names(rows=ROWS):
    return [alias for alias, _, kind, _ in rows if kind == "param"]


def _shoulder_dx(p, y):
    """Heel face to the dovetail shoulder arc at half-width `y`."""
    r = p["dovetail_shoulder_radius"]
    return p["dovetail_length"] + r - (r * r - y * y) ** 0.5


def neck_expected(p):
    """Independent computation of the key neck positions for parameters `p`.

    Tests compare these against the built model, so they deliberately do not reuse
    the spreadsheet formulas.
    """
    heel_x = p["neck_heel_x"]
    front_x = heel_x + p["neck_length"]
    end_x = front_x - p["pegbox_depth"]
    half_heel, half_end = p["neck_width_heel"] / 2, p["neck_width_end"] / 2
    taper = (half_heel - half_end) / (end_x - heel_x)
    return {
        "heel_x": heel_x,
        "end_x": end_x,
        "front_x": front_x,
        "half_heel": half_heel,
        "half_end": half_end,
        # The dovetail removes the sides up to the shoulder, so the widest point left
        # is the envelope just behind it, or the heel face if the heel is narrower
        # than the (fixed) dovetail.
        "max_half": max(half_heel - taper * _shoulder_dx(p, half_heel),
                        min(half_heel, p["dovetail_half_heel"])),
        "top_z_heel": p["neck_base_z"] + p["neck_width_heel"] * p["neck_height_ratio_heel"],
        "top_z_end": p["neck_base_z"] + p["neck_width_end"] * p["neck_height_ratio_end"],
        "base_z": p["neck_base_z"],
    }


# Plastic left under a dowel bore in the pegbox, where it runs closest to the tongue.
DOWEL_MIN_FLOOR = 1.5


def dowel_holes(p):
    """[(y, z), ...] of the two neck-to-pegbox dowels; raises ValueError if the neck
    is too thin to hold them: `dowel_z` drops with the neck's back, down towards the
    pegbox's bottom face."""
    floor = p["dowel_z"] - p["dowel_radius"] - p["tongue_top_z"]
    if floor < DOWEL_MIN_FLOOR:
        raise ValueError("the neck is %.2f wide at the pegbox, too thin for the dowels: "
                         "they would be %.2f from the pegbox bottom, less than %.1f; "
                         "check nut_course_pitch and neck_margin_end"
                         % (p["neck_width_end"], floor, DOWEL_MIN_FLOOR))
    return [(-p["dowel_y"], p["dowel_z"]), (p["dowel_y"], p["dowel_z"])]


# A lute whose bowl would be thinner than this behind the neck's dovetail (mm) is
# refused. OL-R1 has 7.7 there and the bowl's plain wall, measured the same way, 3.6.
BOWL_MIN_BEHIND_NECK = 4.0


def bowl_behind_neck(p):
    """About how thick the bowl is behind the neck's dovetail, in mm, its thinnest place
    near the neck; raises ValueError if that is too thin. A wide neck in a narrow or a
    long body gets there although `body_end_widen` keeps the body's end around it.

    The outline's half width 17.25 behind the body's end, less what the neck takes up
    (1.175 x its half width at the heel). Fitted to builds (docs/bowl-spec.md)."""
    half, at = p["soundboard_half"], 1 - 17.25 / p["soundboard_end_x"]
    widen = p["body_end_widen"] / half
    poles = [(x, y + widen if i in OUTLINE_END_POLES else y)
             for i, (x, y) in enumerate(OUTLINE_POLES)]
    low, high = 0.5, 1.0
    for _ in range(30):     # x rises with u, so bisect for the u at this x
        u = (low + high) / 2
        if bspline_point(u, poles)[0] < at:
            low = u
        else:
            high = u
    thickness = bspline_point(low, poles)[1] * half - 1.175 * p["neck_half_heel"]
    if thickness < BOWL_MIN_BEHIND_NECK:
        raise ValueError("the bowl would be about %.1f thick behind the neck's dovetail, "
                         "less than %.1f: the neck, %.1f wide at the body, is too wide "
                         "for this body; check body_width, body_length and "
                         "bridge_course_pitch"
                         % (thickness, BOWL_MIN_BEHIND_NECK, p["neck_width_heel"]))
    return thickness


def peg_holes(p):
    """[(y, z), ...] hole centres, in order; raises ValueError if they don't fit."""
    courses = int(p["courses"])
    n = 2 * courses - 1
    bottom_z = p["tongue_top_z"]
    half_bottom = p["pegbox_width"] / 2
    slope = half_bottom * (1 - p["pegbox_top_ratio"]) / p["pegbox_length"]
    holes = []
    for i in range(n):
        z = bottom_z + p["peg_hole_bottom_offset"] + i * p["peg_hole_pitch"]
        side = -1 if i % 2 == 0 else 1
        y = side * (half_bottom - slope * (z - bottom_z) - p["peg_hole_edge_offset"])
        holes.append((y, z))
    if holes[-1][1] > bottom_z + p["pegbox_length"] - p["peg_hole_top_margin"] + 1e-6:
        min_length = (p["peg_hole_bottom_offset"] + (n - 1) * p["peg_hole_pitch"]
                      + p["peg_hole_top_margin"])
        raise ValueError("courses %d gives %d holes; they need pegbox_length >= %.2f, got %g"
                         % (courses, n, min_length, p["pegbox_length"]))
    return holes


def pegbox_expected(p):
    """Independent computation of the key pegbox positions for parameters `p`.

    Tests compare these against the built model, so they deliberately do not reuse
    the spreadsheet formulas.
    """
    front_x = p["neck_heel_x"] + p["neck_length"]
    half_bottom = p["pegbox_width"] / 2
    return {
        "back_x": front_x - p["pegbox_depth"],
        "front_x": front_x,
        "bottom_z": p["tongue_top_z"],
        "top_z": p["tongue_top_z"] + p["pegbox_length"],
        "half_bottom": half_bottom,
        "half_top": half_bottom * p["pegbox_top_ratio"],
    }


def fretboard_expected(p):
    """Independent computation of the key fingerboard positions for parameters `p`.

    Tests compare these against the built model, so they deliberately do not reuse
    the spreadsheet formulas.
    """
    heel_x = p["neck_heel_x"]
    front_x = heel_x + p["neck_length"]
    end_x = front_x - p["pegbox_depth"]
    half_heel, half_end = p["neck_width_heel"] / 2, p["neck_width_end"] / 2
    taper = (half_heel - half_end) / (end_x - heel_x)
    start_x = p["fretboard_start_x"]
    return {
        "start_x": start_x,
        "end_x": front_x,
        "top_z": p["neck_base_z"],
        "bottom_z": p["neck_base_z"] - p["fretboard_thickness"],
        "half_start": half_heel - taper * (start_x - heel_x) - p["fretboard_inset"],
        "half_end": half_heel - taper * (front_x - heel_x) - p["fretboard_inset"],
    }


def strings_for(p, neck_length, bridge_x):
    """{"string_length", "frets_to_body"} that put the pegbox front at
    `neck_heel_x + neck_length` and the bridge block centre at `bridge_x`, for the
    body in `p`. The inverse of the `string_nut_x` and `bridge_x` rows; tests use it
    to reach positions that were params before step 5.
    """
    nut_x = p["neck_heel_x"] + neck_length - p["nut_length"] + p["nut_slot_dx"]
    length = nut_x - (bridge_x + p["bridge_block_width"] / 2)
    return {"string_length": length,
            "frets_to_body": -12 * math.log2(1 - (nut_x - p["body_length"]) / length)}


def string_spread(p, x):
    """Outer string to outer string at X: linear from the bridge spread at the hole
    mouths to the nut spread at the slot apex. Computed from the input rows, so it
    also works on raw parameter dicts."""
    n = int(p["courses"]) - 1
    nut, bridge = n * p["nut_course_pitch"], n * p["bridge_course_pitch"]
    return bridge + (nut - bridge) * (x - p["string_bridge_x"]) / p["string_length"]


def widths_for(p, neck_width_heel=None, neck_width_end=None, pegbox_width=None):
    """The margin and ratio overrides that give these widths for the strings in
    `p`. The inverse of the width rows; tests use it to reach widths that were
    params before step 5 part 2. `pegbox_width` is relative to the new end width
    when both are given, and also sets the floor so a narrower box is reached."""
    out = {}
    if neck_width_heel is not None:
        out["neck_margin_heel"] = neck_width_heel - string_spread(p, p["neck_heel_x"])
    end = p["neck_width_end"]
    if neck_width_end is not None:
        out["neck_margin_end"] = neck_width_end - string_spread(p, p["neck_end_x"])
        end = neck_width_end
    if pegbox_width is not None:
        out["pegbox_width_ratio"] = pegbox_width / end
        out["pegbox_min_width"] = pegbox_width
    return out


def course_y(treble_y, pitch, gap, courses):
    """[y, ...] centres of 2 × courses − 1 strings:
    y_j = treble_y − (j // 2) × pitch − (j % 2) × (pitch − gap).

    The soundboard reuses this for the bridge.
    """
    return [treble_y - (j // 2) * pitch - (j % 2) * (pitch - gap)
            for j in range(2 * int(courses) - 1)]


def nut_strings(p):
    """[y, ...] slot centres at the nut; raises ValueError if they don't fit.

    `nut_treble_y` and `nut_half_back` are computed here from the input parameters,
    not from the sheet, so the check works on raw parameter dicts.
    """
    courses = int(p["courses"])
    treble_y = p["nut_string_offset"] + (courses - 1) * p["nut_course_pitch"] / 2
    ys = course_y(treble_y, p["nut_course_pitch"], p["nut_pair_gap"], courses)
    half_back = nut_expected(p)["half_back"]
    for j, y in enumerate(ys):
        wall = abs(y) + p["nut_slot_width"] / 2
        if wall >= half_back - 0.5:
            raise ValueError("slot %d (y=%.2f) has its outer wall at %.2f, within 0.5 "
                             "of the nut side %.2f; check nut_course_pitch"
                             % (j, y, wall, half_back))
    return ys


def nut_expected(p):
    """Independent computation of the key nut positions for parameters `p`.

    Tests compare these against the built model, so they deliberately do not reuse
    the spreadsheet formulas.
    """
    heel_x = p["neck_heel_x"]
    front_x = heel_x + p["neck_length"]
    end_x = front_x - p["pegbox_depth"]
    half_heel, half_end = p["neck_width_heel"] / 2, p["neck_width_end"] / 2
    taper = (half_heel - half_end) / (end_x - heel_x)
    back_x = front_x - p["nut_length"]
    # The nut sides sit inside the fingerboard sides, which follow the neck taper.
    inset = p["fretboard_inset"] + p["nut_inset"]
    base_z = p["neck_base_z"] - p["fretboard_thickness"]
    return {
        "back_x": back_x,
        "front_x": front_x,
        "base_z": base_z,
        "top_z": base_z - p["nut_height"],
        "half_back": half_heel - taper * (back_x - heel_x) - inset,
        "half_front": half_heel - taper * (front_x - heel_x) - inset,
    }


def bridge_holes(p):
    """[(y, z), ...] hole centres, in order; raises ValueError if they don't fit.

    `bridge_treble_y` is computed here from the input parameters, not from the sheet,
    so the check works on raw parameter dicts.
    """
    courses = int(p["courses"])
    treble_y = p["bridge_string_offset"] + (courses - 1) * p["bridge_course_pitch"] / 2
    ys = course_y(treble_y, p["bridge_course_pitch"], p["bridge_pair_gap"], courses)
    face_z = -p["soundboard_thickness"]
    holes = []
    for y in ys:
        z = (face_z - p["bridge_height"] - p["bridge_height_slope"] * (p["bridge_y"] - y)
             + p["bridge_hole_drop"])
        holes.append((y, z))
    half_length = p["bridge_length"] / 2
    r = p["bridge_hole_radius"]
    for j, (y, _) in enumerate(holes):
        if p["bridge_y"] + half_length - (y + r) < 1.0:
            raise ValueError("hole %d (y=%.2f) has its treble edge at %.2f, within 1.0 "
                             "of the bridge end %.2f; check bridge_course_pitch"
                             % (j, y, y + r, p["bridge_y"] + half_length))
        if (y - r) - (p["bridge_y"] - half_length) < 1.0:
            raise ValueError("hole %d (y=%.2f) has its bass edge at %.2f, within 1.0 of "
                             "the bridge end %.2f; check bridge_course_pitch"
                             % (j, y, y - r, p["bridge_y"] - half_length))
    return holes


def soundboard_expected(p):
    """Independent computation of the key soundboard positions for parameters `p`.

    Tests compare these against the built model, so they deliberately do not reuse
    the spreadsheet formulas.
    """
    return {
        "end_x": p["fretboard_start_x"],
        "split_x": p["soundboard_split_x"],
        "half": p["body_width"] / 2,
        "face_z": -p["soundboard_thickness"],
    }


def brace_corners(p, prefix):
    """The 4 base corners (x, y) at z 0 of brace `prefix`, computed by hand from
    centre, angle, length and thickness (not from the sheet)."""
    cx, cy = p[prefix + "_x"], p[prefix + "_y"]
    a = math.radians(p[prefix + "_angle"])
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    hl = p[prefix + "_length"] / 2
    ht = p["brace_thickness"] / 2
    return [(cx + ux * s + nx * t, cy + uy * s + ny * t)
            for s in (-hl, hl) for t in (ht, -ht)]


def brace_volume(p, prefix):
    """Volume of brace `prefix`: 3 × 8 × (L − run) — trapezoid area × thickness."""
    return (p["brace_thickness"] * p["brace_height"]
            * (p[prefix + "_length"] - p["brace_end_run"]))


def connector_expected(p):
    """Independent computation of the connector box for parameters `p`: joint-centred
    x bounds, y half-length, height, and volume less the step under the top half."""
    w, ln, h = p["connector_width"], p["connector_length"], p["connector_height"]
    return {
        "x_lo": p["soundboard_split_x"] - w / 2,
        "x_hi": p["soundboard_split_x"] + w / 2,
        "half_length": ln / 2,
        "height": h,
        "volume": w * ln * h - w / 2 * ln * p["connector_step"],
    }


def bowl_expected(p):
    """Independent computation of the key bowl positions for parameters `p`.

    Tests compare these against the built model, so they deliberately do not reuse
    the spreadsheet formulas.
    """
    return {
        "tip_x": p["fretboard_start_x"] + p["bowl_tip_run"],
        "split_x": p["bowl_split_x"],
        "block_x": p["bowl_block_x"],
        "wall": p["bowl_wall"],
    }


def soundboard_seam(p):
    """(bridge clearance, rose clearance) to the split layout's seam; raises
    ValueError if either is under its minimum (5 and 12, tasks/print-2-split.md).
    Returns None in the full layout, which has no seam."""
    if not p.get("split_layout"):
        return None
    bridge = p["soundboard_seam_y"] - p["bridge_treble_end_y"]
    rose = p["soundboard_seam_y"] - p["rose_diameter"] / 2
    if bridge < 5 or rose < 12:
        raise ValueError("soundboard seam y %.1f is too close: bridge end %.1f away "
                         "(min 5), rose %.1f away (min 12)"
                         % (p["soundboard_seam_y"], bridge, rose))
    return bridge, rose


def rose_span(p):
    """(x_min, x_max) of the rose's circle; raises ValueError unless it lies on the top
    half, at least 5 from the joint and from the straight end."""
    lo = p["rose_x"] - p["rose_diameter"] / 2
    hi = p["rose_x"] + p["rose_diameter"] / 2
    if lo < p["soundboard_split_x"] + 5 or hi > p["fretboard_start_x"] - 5:
        raise ValueError("rose x %.1f → %.1f is off the top half (%.1f → %.1f)"
                         % (lo, hi, p["soundboard_split_x"], p["fretboard_start_x"]))
    return lo, hi
