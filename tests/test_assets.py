"""Offline asset checks; no ArcPy, GIS session, or private data."""
import importlib.util
import json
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

    def test_presets(self):
        for folder in (ROOT / 'assets/terrain-presets').iterdir():
            p = json.loads((folder / 'preset.json').read_text(encoding='utf-8'))
            self.assertEqual(len(p['palette']), len(p['height_stops_m']))
            self.assertEqual(sorted(p['height_stops_m']), p['height_stops_m'])
            self.assertNotIn('source_dependencies', p)
            self.assertNotIn('accepted_example', p)
            self.assertNotIn('quote', p['approval'])

    def test_terrain_synthetic(self):
        try:
            import numpy as np
            import scipy  # noqa: F401
        except ImportError:
            self.skipTest('NumPy/SciPy absent; use an existing compatible environment')
        z = np.linspace(0, 2191, 24*32, dtype='float32').reshape(24, 32)
        slope = np.full(z.shape, 7, dtype='float32')
        shade = np.full(z.shape, 180, dtype='float32')
        valid = np.ones(z.shape, dtype=bool)
        valid[:2] = False
        for folder in (ROOT / 'assets/terrain-presets').iterdir():
            spec = importlib.util.spec_from_file_location(folder.name, folder / 'terrain_colour.py')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            result = module.render(z, slope, shade, valid=valid)
            self.assertEqual(result.shape, (3, 24, 32))
            self.assertEqual(result.dtype, np.dtype('uint8'))
            self.assertTrue(np.all(result[:, ~valid] == 0))
            self.assertTrue(np.all(result[:, valid] > 0))
            self.assertTrue(np.array_equal(result, module.render(z, slope, shade, valid=valid)))


if __name__ == '__main__':
    unittest.main()
