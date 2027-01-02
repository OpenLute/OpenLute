"""Build the OpenLute FreeCAD document: `Params` spreadsheet plus part bodies.

    python -m openlute.document out.FCStd [alias=value ...]
"""
import sys
import zipfile
from functools import partial
from xml.sax.saxutils import quoteattr

from . import fc  # noqa: F401
import FreeCAD as App

from .bowl import (build_bowl_bars, build_bowl_bottom, build_bowl_crown_tab,
                   build_bowl_doublers, build_bowl_envelope, build_bowl_lugs,
                   build_bowl_neck_tool, build_bowl_piece, build_bowl_top,
                   build_bowl_top_bar, build_neck_block)
from .braces import (build_bottom_brace1, build_bottom_brace2, build_bottom_brace3,
                     build_bottom_brace4, build_connector, build_top_brace1,
                     build_top_brace2)
from .fretboard import build_fretboard
from .neck import build_neck
from .nut import build_nut
from .params import (ROWS, bowl_behind_neck, bridge_holes, dowel_holes, nut_strings,
                     peg_holes, reference_values, rose_span, soundboard_seam)
from .pegbox import build_pegbox
from .soundboard import (build_soundboard_bottom, build_soundboard_bottom_main,
                         build_soundboard_bottom_strip, build_soundboard_top,
                         build_soundboard_top_main, build_soundboard_top_strip)
from .strap import build_strap_handle, build_strap_slot_tool

# (body name, builder) in build order; each builder is build_x(doc, values).
PARTS = [("Neck", build_neck), ("Pegbox", build_pegbox), ("Fretboard", build_fretboard),
         ("Nut", build_nut), ("SoundboardBottom", build_soundboard_bottom),
         ("SoundboardTop", build_soundboard_top),
         ("BottomBrace1", build_bottom_brace1), ("BottomBrace2", build_bottom_brace2),
         ("BottomBrace3", build_bottom_brace3), ("BottomBrace4", build_bottom_brace4),
         ("TopBrace1", build_top_brace1), ("TopBrace2", build_top_brace2),
         ("SoundboardConnector", build_connector),
         ("BowlEnvelope", build_bowl_envelope),
         ("BowlDoublers", build_bowl_doublers), ("BowlCrownTab", build_bowl_crown_tab),
         ("BowlLugs", build_bowl_lugs), ("BowlBars", build_bowl_bars),
         ("BowlTopBar", build_bowl_top_bar), ("BowlNeckTool", build_bowl_neck_tool),
         ("BowlBottom", build_bowl_bottom), ("BowlTop", build_bowl_top),
         ("StrapSlotTool", build_strap_slot_tool), ("StrapHandle", build_strap_handle)]

# Split layout (tasks/print-2-split.md): body name -> the bodies replacing it.
SPLIT_PARTS = {
    "SoundboardBottom": [("SoundboardBottomMain", build_soundboard_bottom_main),
                         ("SoundboardBottomStrip", build_soundboard_bottom_strip)],
    "SoundboardTop": [("SoundboardTopMain", build_soundboard_top_main),
                      ("SoundboardTopStrip", build_soundboard_top_strip)],
    # no cross bars: a centre seam would cut them (decision 4)
    "BowlBars": [], "BowlTopBar": [],
    "BowlBottom": [("BowlBottomBass", partial(build_bowl_piece, top=False, side="Bass")),
                   ("BowlBottomTreble", partial(build_bowl_piece, top=False,
                                                side="Treble"))],
    "BowlTop": [("BowlTopBass", partial(build_bowl_piece, top=True, side="Bass")),
                ("BowlTopTreble", partial(build_bowl_piece, top=True, side="Treble")),
                ("NeckBlock", build_neck_block)],
}


def parts_for(values):
    """PARTS for these Params values: in the split layout (`split_layout` 1) each
    body in SPLIT_PARTS is replaced by its pieces, in place."""
    if not values.get("split_layout"):
        return list(PARTS)
    parts = []
    for name, builder in PARTS:
        parts.extend(SPLIT_PARTS.get(name, [(name, builder)]))
    return parts


def _write_params(sheet, rows, overrides):
    sheet.set("A1", "alias")
    sheet.set("B1", "value")
    sheet.set("C1", "kind")
    sheet.set("D1", "note")
    for n, (alias, value, kind, note) in enumerate(rows, start=2):
        if alias in overrides:
            if kind not in ("param", "build"):
                raise ValueError("%s is %s, not an editable parameter" % (alias, kind))
            value = overrides[alias]
        sheet.set("A%d" % n, alias)
        sheet.set("B%d" % n, str(value))
        sheet.setAlias("B%d" % n, alias)
        sheet.set("C%d" % n, kind)
        sheet.set("D%d" % n, note)


def check_params(doc):
    """Read every alias in ROWS from the `Params` sheet and validate them with the
    pure functions; their ValueError propagates."""
    sheet = doc.getObject("Params")
    p = {alias: float(sheet.get(sheet.getCellFromAlias(alias)))
         for alias, _, _, _ in ROWS}
    dowel_holes(p)
    bowl_behind_neck(p)
    peg_holes(p)
    nut_strings(p)
    bridge_holes(p)
    rose_span(p)
    soundboard_seam(p)


def recompute_failures(doc):
    """Names of the document's objects left Invalid by the last recompute."""
    return sorted(o.Name for o in doc.Objects if "Invalid" in o.State)


def set_params(doc, overrides):
    """Change editable parameters in an existing document and recompute.

    If `check_params` rejects the new values, or a feature fails to recompute
    (a sketch the solver can't solve keeps its old geometry, and everything built
    on it silently goes stale), the previous cell values are written back, the
    document recomputed, and a ValueError raised.
    """
    sheet = doc.getObject("Params")
    kinds = {alias: kind for alias, _, kind, _ in ROWS}
    for alias, value in overrides.items():
        kind = kinds.get(alias)
        if kind == "build":
            raise ValueError('%s is set when building; rebuild with build({"%s": %s})'
                             % (alias, alias, value))
        if kind != "param":
            raise ValueError("%s is not an editable parameter" % alias)
    previous = {alias: sheet.get(sheet.getCellFromAlias(alias)) for alias in overrides}
    for alias, value in overrides.items():
        sheet.set(sheet.getCellFromAlias(alias), str(value))
    doc.recompute()
    try:
        check_params(doc)
        failed = recompute_failures(doc)
        if failed:
            raise ValueError("recompute failed: %s" % ", ".join(failed))
    except ValueError:
        for alias, value in previous.items():
            sheet.set(sheet.getCellFromAlias(alias), str(value))
        doc.recompute()
        raise


def build(overrides=None, name="OpenLute"):
    overrides = dict(overrides or {})
    doc = App.newDocument(name)
    sheet = doc.addObject("Spreadsheet::Sheet", "Params")
    _write_params(sheet, ROWS, overrides)
    doc.recompute()
    values = reference_values(overrides=overrides)
    for _, builder in parts_for(values):
        builder(doc, values)
    doc.recompute()
    _show_tips(doc)
    # Showing only the tips touches the PartDesign Booleans whose Group members'
    # visibility changed (EnvelopeTrim, JointInlay); recompute so a finished build
    # leaves no object Touched.
    doc.recompute()
    return doc


HIDDEN_BODIES = ("BowlEnvelope", "BowlDoublers", "BowlCrownTab", "BowlLugs", "BowlBars",
                 "BowlTopBar", "BowlNeckTool", "StrapSlotTool",
                 # split layout: the whole halves the pieces are cut from, and the
                 # seam doublers the Bass pieces fuse
                 "BowlBottomWhole", "BowlTopWhole", "BowlBottomSeamOwn", "BowlBottomSeamLap", "BowlTopSeamOwn",
                 "BowlTopSeamLap", "NeckBlockSpigot")

# The part bodies that are actually printed: everything in PARTS except the
# helper bodies, in build order. The build CLI writes one STL per name here.
PRINTED_PARTS = tuple(name for name, _ in PARTS if name not in HIDDEN_BODIES)


def printed_parts(values):
    """PRINTED_PARTS for these Params values (the split layout's pieces in place)."""
    return tuple(name for name, _ in parts_for(values) if name not in HIDDEN_BODIES)


def _show_tips(doc):
    """Show only each body's final feature, as the GUI does after each feature.
    The helper bodies (envelope, inlay strips) stay hidden entirely."""
    for body in doc.findObjects("PartDesign::Body"):
        hidden = body.Name in HIDDEN_BODIES
        if hidden:
            body.Visibility = False
        for feature in body.Group:
            feature.Visibility = feature == body.Tip and not hidden


def shape_triangles(shape, tolerance=0.01):
    """Tessellate a shape into an (M, 3, 3) numpy triangle array."""
    import numpy as np
    verts, faces = shape.tessellate(tolerance)
    v = np.array([(p.x, p.y, p.z) for p in verts])
    return v[np.array(faces, dtype=int)]


def gui_document_xml(visibility):
    """GuiDocument.xml for [(object name, visible)]: the GUI section a headless save lacks.

    Without it FreeCAD 1.1 opens every object hidden, and showing a body doesn't show
    its tip, so the 3D view stays blank.
    """
    rows = "".join(
        f'<ViewProvider name={quoteattr(name)} expanded="0"><Properties Count="1">'
        f'<Property name="Visibility" type="App::PropertyBool">'
        f'<Bool value="{"true" if visible else "false"}"/></Property>'
        f'</Properties></ViewProvider>' for name, visible in visibility)
    return ("<?xml version='1.0' encoding='utf-8'?>\n<Document SchemaVersion=\"1\">"
            f'<ViewProviderData Count="{len(visibility)}">{rows}</ViewProviderData>'
            "</Document>\n")


# The licence recorded in the saved file; FreeCAD's default is "All rights reserved".
LICENSE = "CERN-OHL-S-2.0"
LICENSE_URL = "https://spdx.org/licenses/CERN-OHL-S-2.0.html"


def save(doc, out):
    """Save doc to out with the project's licence, adding the GUI section so it opens
    with the tips visible."""
    doc.License, doc.LicenseURL = LICENSE, LICENSE_URL
    doc.saveAs(out)
    with zipfile.ZipFile(out) as z:
        if "GuiDocument.xml" in z.namelist():
            return
    xml = gui_document_xml([(o.Name, o.Visibility) for o in doc.Objects])
    with zipfile.ZipFile(out, "a") as z:
        z.writestr("GuiDocument.xml", xml)


def main(argv):
    out = argv[0]
    overrides = {k: float(v) for k, v in (a.split("=", 1) for a in argv[1:])}
    doc = build(overrides)
    save(doc, out)
    print("saved", out)


if __name__ == "__main__":
    main(sys.argv[1:])
