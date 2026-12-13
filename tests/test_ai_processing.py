"""Exercise real preparation and cache paths with a deterministic fake model."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
from alphaforge.processing import ImageProcessor


class AIProcessingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.path = self.root / 'frame.png'
        image = Image.new('RGBA', (3, 1), (20, 30, 40, 255))
        image.putalpha(Image.frombytes('L', (3, 1), bytes([0, 128, 255])))
        image.save(self.path)
        self.calls = 0
        self.events = []
        self.settings = dict(bg=True, force=False, solid=0, cut=0, edge=0, bg_method=2)
        self.processor = ImageProcessor(ai=SimpleNamespace(infer=lambda image, model, notify: self.remove(image, model)))
        fake = SimpleNamespace(remove=self.remove, new_session=lambda model: model)
        for context in (patch.dict(sys.modules, {'rembg': fake}),
                        patch('alphaforge.processing.AI_CACHE', self.root)):
            context.start()
            self.addCleanup(context.stop)

    def remove(self, image, session):
        self.calls += 1
        result = image.convert('RGBA')
        result.putalpha(128)
        return result

    def prepare(self, **kwargs):
        return self.processor.prepare(self.path, self.settings, [],
                                      lambda stage, model: self.events.append(stage), **kwargs)[1]

    def test_partial_alpha_runs_model_and_preserves_coverage(self):
        self.assertEqual(list(self.prepare().getchannel('A').getdata()), [0, 64, 128])
        self.assertEqual(self.calls, 1)

    def test_prepared_cache_and_forced_refresh(self):
        self.prepare()
        self.prepare()
        self.assertIn('prepared_cache', self.events)
        self.prepare(bypass_cache=True)
        self.assertEqual(self.calls, 2)
        self.assertEqual(self.processor.prepared_bytes, 24)

    def test_ram_and_disk_cache(self):
        self.prepare()
        self.settings['cut'] = 1
        self.prepare()
        self.assertIn('ram_cache', self.events)
        self.processor = ImageProcessor(ai=SimpleNamespace(infer=lambda image, model, notify: self.remove(image, model)))
        self.prepare()
        self.assertIn('disk_cache', self.events)
        self.assertEqual(self.calls, 1)

    def test_disabled_does_not_infer(self):
        self.settings['bg'] = False
        self.prepare(bypass_cache=True)
        self.assertEqual(self.calls, 0)

    def test_different_content_has_different_cache(self):
        self.prepare()
        self.path = self.root / 'other.png'
        Image.new('RGBA', (3, 1), (80, 90, 100, 255)).save(self.path)
        self.prepare()
        self.assertEqual(self.calls, 2)
