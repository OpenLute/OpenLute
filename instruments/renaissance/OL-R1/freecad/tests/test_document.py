"""Saved documents carry the GUI section, so FreeCAD opens them with the tips shown."""
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from openlute.document import App, gui_document_xml, save


def visibility(xml):
    root = ET.fromstring(xml)
    return {vp.get("name"): vp.find(".//Bool").get("value")
            for vp in root.iter("ViewProvider")}


class TestGuiDocument(unittest.TestCase):
    def test_xml(self):
        xml = gui_document_xml([("Neck", True), ("Pad", False), ('a"<b', True)])
        self.assertEqual(visibility(xml), {"Neck": "true", "Pad": "false", 'a"<b': "true"})
        self.assertEqual(ET.fromstring(xml).find("ViewProviderData").get("Count"), "3")

    def test_save(self):
        doc = App.newDocument("SaveGuiTest")
        try:
            body = doc.addObject("PartDesign::Body", "Body")
            box = doc.addObject("PartDesign::AdditiveBox", "Box")
            body.addObject(box)
            doc.recompute()
            body.Visibility, box.Visibility = True, True
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, "t.FCStd")
                save(doc, out)
                with zipfile.ZipFile(out) as z:
                    vis = visibility(z.read("GuiDocument.xml"))
                    self.assertIn("Document.xml", z.namelist())
                self.assertEqual(vis["Body"], "true")
                self.assertEqual(vis["Box"], "true")
                self.assertEqual(set(vis), {o.Name for o in doc.Objects})
        finally:
            App.closeDocument(doc.Name)


if __name__ == "__main__":
    unittest.main()
