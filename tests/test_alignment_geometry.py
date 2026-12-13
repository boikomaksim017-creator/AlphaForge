import unittest
from alphaforge.alignment_geometry import reference_origin


class AlignmentGeometryTests(unittest.TestCase):
    def test_equal_sizes(self):
        self.assertEqual(reference_origin((256, 384), (256, 384), (50, 100)), (0, 0))

    def test_bottom_center(self):
        self.assertEqual(reference_origin((256, 384), (128, 192), (50, 100)), (64, 192))

    def test_larger_reference(self):
        self.assertEqual(reference_origin((128, 192), (256, 384), (50, 100)), (-64, -192))
