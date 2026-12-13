import unittest

from PIL import Image, ImageDraw

from alphaforge.processing import ImageProcessor


class BackgroundGeometryTests(unittest.TestCase):
    def test_mask_changes_do_not_move_output_geometry(self):
        for alpha in (0, 255):
            original = Image.new('RGBA', (100, 100), (255, 255, 255, alpha))
            ImageDraw.Draw(original).rectangle((10, 10, 90, 90), fill='white')
            masked = Image.new('RGBA', original.size)
            ImageDraw.Draw(masked).rectangle((40, 50, 70, 80), fill='red')
            for mode in range(4):
                for tile in (False, True):
                    with self.subTest(alpha=alpha, mode=mode, tile=tile):
                        settings = dict(size=(128, 192), resize=True, tile=tile,
                                        fit_mode=mode, bottom=True, filter='NEAREST',
                                        transform_dx=7, transform_dy=-4)
                        before = ImageProcessor.geometry(original, settings)
                        after = ImageProcessor.geometry(masked, settings, original=original)
                        self.assertEqual(before, after)
                        result = ImageProcessor.fit(masked, settings, original=original)
                        self.assertEqual(result.size, (128, 192))
                        self.assertIsNotNone(result.getbbox())

    def test_empty_mask_preserves_geometry(self):
        original = Image.new('RGBA', (100, 100), 'white')
        masked = Image.new('RGBA', original.size)
        settings = dict(size=(128, 192), resize=True, tile=False,
                        fit_mode=1, bottom=True, filter='NEAREST')
        self.assertEqual(ImageProcessor.geometry(original, settings),
                         ImageProcessor.geometry(masked, settings, original=original))
        self.assertIsNone(ImageProcessor.fit(masked, settings, original=original).getbbox())
