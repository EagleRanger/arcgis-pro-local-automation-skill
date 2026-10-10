"""Offline AddIn check; no ArcPy, GIS session, or private data."""
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1] / 'arcgis-pro-local-automation'


class AssetTests(unittest.TestCase):
    def test_addin_archive(self):
        with zipfile.ZipFile(ROOT / 'assets/ArcGISProMCP.esriAddinX') as z:
            self.assertEqual(set(z.namelist()), {'Config.daml', 'Install/ArcGISProMCP.dll'})
            for name in z.namelist():
                raw = z.read(name)
                for codec in ('latin1', 'utf-16-le'):
                    text = raw.decode(codec, errors='ignore').lower()
                    self.assertNotIn('administrator', text)
                    self.assertNotIn('local_pro343', text)
                    self.assertNotIn('c:\\users\\', text)


if __name__ == '__main__':
    unittest.main()
