# Print Settings

This directory is intended to hold recommended printing parameters for the OL-R1 7-course Renaissance lute.

The OL-R1 design is **experimental**. Printable files and any documented print guidance may change as the design is tested and refined.

The settings and sizes below are for the [Fusion original](../original-fusion/), the version that has been built and strung and the recommended print for now. Its STL files are in [`original-fusion/printable`](../original-fusion/printable/). The STL files from the FreeCAD model, in [`printable`](../printable/), have not been printed yet.

For assembly instructions, see the [`documentation`](../documentation/) directory.

## Tested Printing Environment

The original OL-R1 printable files have been developed and tested using a **Qidi Plus4** 3D printer with **Qidi Studio** slicing software.

Other printers and slicers may require adjustments to print settings.

## Minimum Print Bed Size

The sizes were measured from the files in the [`original-fusion/printable`](../original-fusion/printable/) directory.

The largest parts are **SndBrd-Bot** and **Bowl-Bot**. Their largest bounding-box dimensions are:

* `OL_R1_SndBrd-Bot.stl` — **291.6 mm**
* `OL_R1_Bowl-Bot.stl` — **291.6 mm**

With a small margin, a print bed of about **300 × 300 mm** is recommended as the minimum size for the current parts.

The STL files are stored in their assembled orientation, so the stored Z height is not necessarily the print height. Recommended print orientation has not been documented yet. Bed fit therefore depends on how each part is placed on the printer.

To check whether parts fit a given bed, use the configurator and 3D print-bed previewer on the official OpenLute website: [https://openlute.com/](https://openlute.com/).

## Part Bounding Boxes

The table below lists the axis-aligned bounding-box dimensions of each original STL file, in millimetres, as the files are stored.

These dimensions describe the stored geometry. They are not recommended print orientations, and the stored Z value should not be read as the required print height.

| Part | File | X (mm) | Y (mm) | Z (mm) |
|---|---|---:|---:|---:|
| Bowl bottom | `OL_R1_Bowl-Bot.stl` | 217.0 | 291.6 | 145.8 |
| Bowl top | `OL_R1_Bowl-Top.stl` | 243.2 | 288.5 | 143.2 |
| Fingerboard | `OL_R1_Fret-Board.stl` | 217.7 | 76.5 | 2.9 |
| Neck | `OL_R1_Neck.stl` | 238.6 | 76.8 | 29.6 |
| Nut | `OL_R1_Nut.stl` | 5.0 | 61.1 | 2.0 |
| Pegbox | `OL_R1_Pegbox.stl` | 20.0 | 56.7 | 185.0 |
| Soundboard bottom | `OL_R1_SndBrd-Bot.stl` | 200.0 | 291.6 | 9.5 |
| Soundboard top | `OL_R1_SndBrd-Top.stl` | 233.1 | 288.9 | 2.5 |
| Soundboard connector | `OL_R1_SndBrd-Connector.stl` | 7.0 | 250.0 | 8.0 |
| Soundboard bottom brace 1 | `OL_R1_SndBrd-Bot-Brace1.stl` | 3.0 | 260.0 | 8.0 |
| Soundboard bottom brace 2 | `OL_R1_SndBrd-Bot-Brace2.stl` | 3.0 | 260.0 | 8.0 |
| Soundboard bottom brace 3 | `OL_R1_SndBrd-Bot-Brace3.stl` | 100.0 | 3.0 | 8.0 |
| Soundboard bottom brace 4 | `OL_R1_SndBrd-Bot-Brace4.stl` | 51.6 | 51.6 | 8.0 |
| Soundboard top brace 1 | `OL_R1_SndBrd-Top-Brace1.stl` | 3.0 | 190.0 | 8.0 |
| Soundboard top brace 2 | `OL_R1_SndBrd-Top-Brace2.stl` | 3.0 | 150.0 | 8.0 |
| Strap handle | `OL_R1_Strap Handle.stl` | 14.0 | 20.0 | 50.0 |

## Print Guidance

The current build guide asks builders to take care when removing supports from the bowl halves. The dovetail features are somewhat fragile and may require additional strengthening in future revisions.

See the [build guide](../documentation/Build_Guide.md) for the current assembly notes.

## Recommended Slicer Settings

Recommended slicer settings have not been documented yet.

This repository does not currently document recommended values for:

* Filament type
* Layer height
* Infill
* Wall count
* Temperatures
* Print orientation

If you have tested slicer settings that work well for OL-R1, please share them so they can be documented for other builders. See [CONTRIBUTING.md](../../../../../CONTRIBUTING.md) for information about contributing.

## Current Status

Print settings for OL-R1 have not yet been fully documented.

As additional instruments are printed and tested, this directory may be updated with recommended parameters, printer notes, and lessons learned from physical builds.
