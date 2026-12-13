import unittest
from alphaforge.history_core import History


class EditorHistoryTests(unittest.TestCase):
    def test_composite_transform_and_reference(self):
        history = History()
        initial = {'values': (100, 100, 0, 0), 'alignment': {'reference': None, 'pivot': (50, 100)}}
        changed = {'values': (120, 100, 8, 0), 'alignment': {'reference': b'png', 'pivot': (40, 80)}}
        history.record(initial)
        history.record(changed)
        self.assertEqual(history.step(), initial)
        self.assertEqual(history.step(redo=True), changed)

    def test_crop_rectangle_and_options(self):
        history = History()
        initial = {'crop': {'rect': None, 'lock': False}}
        selected = {'crop': {'rect': [10, 20, 64, 64], 'lock': True}}
        moved = {'crop': {'rect': [30, 20, 64, 64], 'lock': True}}
        for state in (initial, selected, moved):
            history.record(state)
        self.assertEqual(history.step(), selected)
        self.assertEqual(history.step(), initial)
        self.assertEqual(history.step(redo=True), selected)

    def test_reference_respects_budget(self):
        history = History(budget=128)
        history.record({'reference': None})
        history.record({'reference': b'x' * 1024})
        self.assertFalse(history.past)
        self.assertLessEqual(history.used, 128)
