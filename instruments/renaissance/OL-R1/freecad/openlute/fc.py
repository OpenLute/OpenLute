"""Make FreeCAD importable from the system Python (Arch's freecad package)."""
import os
import sys

FREECAD_LIB = os.environ.get("FREECAD_LIB", "/usr/lib/freecad/lib")
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD  # noqa: E402,F401
import Part  # noqa: E402,F401
import Sketcher  # noqa: E402,F401
