"""Render the pictures in ../<configuration>/images/ from a built .FCStd.

FreeCAD's own window does the drawing, so this needs its GUI program (a virtual
display is enough) and Pillow. Arguments go in the environment, because FreeCAD
treats command line arguments as files to open:

    RENDER_IN=../6-course-travel/cad/R6-travel-split.FCStd \
    RENDER_OUT=../6-course-travel/images/split \
    xvfb-run -a freecad tools/render_views.py

It writes RENDER_OUT-assembled.png and, for a split layout, RENDER_OUT-exploded.png:
the playing side on the left, the back on the right.
"""
import math
import os
import sys
import tempfile
import traceback

import FreeCAD as App
import FreeCADGui as Gui

AZIMUTH, ELEVATION = 35.0, 20.0   # degrees: seen from the bass side and the tail
SIZE = 1600                       # pixels per view before cropping

WOOD, BRACE = (0.90, 0.78, 0.56), (0.78, 0.66, 0.48)
COLOURS = {
    "SoundboardBottomStrip": (0.93, 0.58, 0.33), "SoundboardTopStrip": (0.93, 0.58, 0.33),
    "BowlBottomBass": (0.42, 0.61, 0.82), "BowlTopBass": (0.52, 0.73, 0.89),
    "BowlBottomTreble": (0.38, 0.71, 0.58), "BowlTopTreble": (0.52, 0.81, 0.65),
    "BowlBottom": (0.42, 0.61, 0.82), "BowlTop": (0.52, 0.73, 0.89),
    "NeckBlock": (0.82, 0.34, 0.37), "Neck": (0.62, 0.45, 0.33),
    "Pegbox": (0.62, 0.45, 0.33), "Fretboard": (0.33, 0.30, 0.30),
    "Nut": (0.95, 0.94, 0.88)}

# How far each printed part moves in the exploded picture (x, y, z), mm.
EXPLODE = {
    "StrapHandle": (-60, 0, 0),
    "BowlBottomBass": (0, -70, 0), "BowlBottomTreble": (0, 70, 0),
    "BowlTopBass": (130, -70, 0), "BowlTopTreble": (130, 70, 0),
    "NeckBlock": (240, 0, 0), "Neck": (330, 0, 0), "Pegbox": (400, 0, 0),
    "Fretboard": (330, 0, -230), "Nut": (380, 0, -160),
    "SoundboardBottomMain": (0, 0, -370), "SoundboardBottomStrip": (0, 75, -370),
    "SoundboardTopMain": (150, 0, -370), "SoundboardTopStrip": (150, 75, -370),
    "SoundboardConnector": (75, 0, -120),
    "BottomBrace1": (0, 0, -120), "BottomBrace2": (0, 0, -120),
    "BottomBrace3": (0, 0, -120), "BottomBrace4": (0, 0, -120),
    "TopBrace1": (150, 0, -120), "TopBrace2": (150, 0, -120)}


def orientation(side):
    """Camera rotation with the neck up; side −1 sees the playing face, +1 the back."""
    a, e = math.radians(AZIMUTH), math.radians(ELEVATION)
    back = App.Vector(-math.sin(e), -math.sin(a) * math.cos(e),
                      side * math.cos(a) * math.cos(e))  # from the lute to the camera
    right = App.Vector(1, 0, 0).cross(back).normalize()
    return App.Rotation(right, back.cross(right), back, "ZXY")


def picture(view, path):
    """Both sides next to each other, cropped to the lute."""
    from PIL import Image, ImageChops
    crops = []
    with tempfile.TemporaryDirectory() as tmp:
        for side in (-1, 1):
            view.setCameraOrientation(orientation(side))
            view.fitAll()
            Gui.updateGui()
            shot = os.path.join(tmp, "view.png")
            view.saveImage(shot, SIZE, SIZE, "White")
            image = Image.open(shot).convert("RGB")
            white = Image.new("RGB", image.size, "white")
            crops.append(image.crop(ImageChops.difference(image, white).getbbox()))
    gap = 80
    height = max(c.height for c in crops) + gap
    sheet = Image.new("RGB", (sum(c.width for c in crops) + 3 * gap, height), "white")
    x = gap
    for crop in crops:
        sheet.paste(crop, (x, gap // 2))
        x += crop.width + gap
    sheet.save(path, optimize=True)


def main():
    source, out = os.environ["RENDER_IN"], os.environ["RENDER_OUT"]
    # Otherwise camera moves are animated and a picture can be taken halfway through.
    prefs = App.ParamGet("User parameter:BaseApp/Preferences/View")
    prefs.SetBool("UseNavigationAnimations", False)
    doc = App.openDocument(os.path.abspath(source))
    bodies = [b for b in doc.findObjects("PartDesign::Body") if b.Visibility]
    for body in bodies:
        colour = COLOURS.get(body.Name, BRACE if "Brace" in body.Name
                             or body.Name == "SoundboardConnector" else WOOD)
        for obj in (body, body.Tip):
            obj.ViewObject.ShapeColor = colour
            obj.ViewObject.LineWidth = 1
        for obj in body.Origin.OriginFeatures + [body.Origin]:
            obj.ViewObject.Visibility = False
    view = Gui.getDocument(doc.Name).activeView()
    view.setCameraType("Orthographic")
    view.setAxisCross(False)
    view.setAnimationEnabled(False)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    picture(view, out + "-assembled.png")
    if any(b.Name == "NeckBlock" for b in bodies):
        for body in bodies:
            body.Placement = App.Placement(App.Vector(*EXPLODE[body.Name]),
                                           App.Rotation()) * body.Placement
        picture(view, out + "-exploded.png")


status = 1
try:
    main()
    status = 0
except Exception:
    traceback.print_exc()
sys.stdout.flush()
sys.stderr.flush()
os._exit(status)  # closing the window normally would ask about unsaved changes
