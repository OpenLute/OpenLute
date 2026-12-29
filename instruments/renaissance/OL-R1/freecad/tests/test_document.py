"""Saved documents carry the licence and a GUI section that shows the tips on opening."""
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from openlute.document import LICENSE_URL, App, gui_document_xml, save


def visibility(xml):
    root = ET.fromstring(xml)
    return {vp.get("name"): vp.find(".//Bool").get("value")
            for vp in root.iter("ViewProvider")}


def licence(xml):
    props = {p.get("name"): p for p in ET.fromstring(xml).find("Properties")}
    return tuple(props[n].find("String").get("value") for n in ("License", "LicenseURL"))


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
                    self.assertEqual(licence(z.read("Document.xml")),
                                     ("CERN-OHL-S-2.0", LICENSE_URL))
                self.assertEqual(vis["Body"], "true")
                self.assertEqual(vis["Box"], "true")
                self.assertEqual(set(vis), {o.Name for o in doc.Objects})
        finally:
            App.closeDocument(doc.Name)


if __name__ == "__main__":
    unittest.main()
