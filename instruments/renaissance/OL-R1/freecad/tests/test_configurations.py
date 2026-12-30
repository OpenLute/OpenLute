"""The generated files in the configuration folders are complete and match the presets.

Reads the committed files only; builds nothing.

Run: python3 -m unittest tests.test_configurations
"""
import json
import os
import re
import unittest
import zipfile

from openlute.document import LICENSE, LICENSE_URL, printed_parts
from openlute.params import reference_values
from openlute.presets import resolve
from openlute.printability import bed_problems
from openlute.stl import read_stl, volume
from tests.test_document import licence
from tools.export_configurations import CONFIGS, LAYOUTS, OUT

def _exports():
    for config, (preset, layouts) in CONFIGS.items():
        for layout in layouts:
            folder, bed, suffix = LAYOUTS[layout]
            yield (config, preset, layout,
                   os.path.join(OUT, config, "printable", folder),
                   os.path.join(OUT, config, "cad", preset + suffix),
                   tuple(float(v) for v in bed.split("x")))


class Configurations(unittest.TestCase):
    def test_settings_match_the_presets(self):
        for config, preset, layout, _, cad, _ in _exports():
            with self.subTest(config=config, layout=layout):
                with open(cad + ".json") as f:
                    saved = json.load(f)
                self.assertEqual(saved, {"preset": preset, "layout": layout,
                                         "overrides": resolve(preset, layout=layout)})
                with zipfile.ZipFile(cad + ".FCStd") as z:
                    self.assertEqual(licence(z.read("Document.xml")),
                                     (LICENSE, LICENSE_URL))

    def test_every_part_is_there_and_fits_its_bed(self):
        for config, preset, layout, stls, _, bed in _exports():
            with self.subTest(config=config, layout=layout):
                parts = printed_parts(reference_values(
                    overrides=resolve(preset, layout=layout)))
                self.assertEqual(sorted(os.listdir(stls)),
                                 sorted("%s_%s.stl" % (preset, p) for p in parts))
                points = {}
                for part in parts:
                    tris = read_stl(os.path.join(stls, "%s_%s.stl" % (preset, part)))
                    self.assertGreater(volume(tris), 0.0, part)
                    points[part] = [tuple(v) for v in tris.reshape(-1, 3).tolist()]
                self.assertEqual(bed_problems(points, bed), [])

    def test_readme_links(self):
        folders = [(OUT, os.listdir(OUT))]
        for config in CONFIGS:
            folders += [(f, n) for f, _, n in os.walk(os.path.join(OUT, config))]
        for folder, names in folders:
            for name in names:
                if not name.endswith(".md"):
                    continue
                with open(os.path.join(folder, name)) as f:
                    links = re.findall(r"\]\(([^)#]+)\)", f.read())
                for link in links:
                    if "://" in link:
                        continue
                    path = os.path.normpath(os.path.join(folder, link))
                    with self.subTest(readme=os.path.join(folder, name), link=link):
                        self.assertTrue(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
