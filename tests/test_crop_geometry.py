import unittest
from alphaforge.crop_geometry import place_crop


class CropGeometryTests(unittest.TestCase):
    def test_move(self):
        self.assertEqual(place_crop(20, 30, 64, 96, 512, 512), (20, 30, 84, 126))

    def test_edges(self):
        self.assertEqual(place_crop(-5, 500, 64, 96, 512, 512), (0, 416, 64, 512))

    def test_oversized(self):
        with self.assertRaises(ValueError):
            place_crop(0, 0, 513, 96, 512, 512)

    def test_repeated_moves_preserve_dimensions(self):
        for x in range(-10, 600):
            left, top, right, bottom = place_crop(x, 12, 64, 96, 512, 512)
            self.assertEqual((right-left, bottom-top), (64, 96))
