import tempfile
import unittest
from pathlib import Path
from PIL import Image
from alphaforge.frame_names import validate_name, export_stem, save_unique_png
from alphaforge.history_core import History


class FrameNamesTests(unittest.TestCase):
    def test_validation(self):
        self.assertEqual(validate_name(' walk_01.png '), 'walk_01')
        for name in ('', '../escape', 'CON.png', 'a:b', 'name.', 'LPT1'):
            with self.assertRaises(ValueError):
                validate_name(name)

    def test_export(self):
        self.assertEqual(export_stem('a.png', {}), 'a_processed')
        self.assertEqual(export_stem('a.png', {'a.png': 'walk'}), 'walk')
        with tempfile.TemporaryDirectory() as folder:
            image = Image.new('RGBA', (2, 2))
            first = save_unique_png(image, folder, 'walk')
            second = save_unique_png(image, folder, 'walk')
            self.assertEqual(first.name, 'walk.png')
            self.assertEqual(second.name, 'walk_2.png')
            self.assertTrue(first.exists())

    def test_history(self):
        history = History()
        original = {'paths': ['a', 'b'], 'frame_names': {}}
        changed = {'paths': ['b', 'a'], 'frame_names': {'a': 'walk'}}
        history.record(original)
        history.record(changed)
        self.assertEqual(history.step(), original)
        self.assertEqual(history.step(True), changed)
