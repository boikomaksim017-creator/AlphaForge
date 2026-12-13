import unittest
from alphaforge.transform_history import TransformHistory


class TransformHistoryTests(unittest.TestCase):
    def setUp(self):
        self.initial = (100, 100, 0, 0)
        self.changed = (120, 80, 10, -5)
        self.history = TransformHistory(self.initial)

    def test_undo_redo(self):
        self.history.record(self.changed)
        self.assertEqual(self.history.undo(), self.initial)
        self.assertEqual(self.history.redo(), self.changed)

    def test_noop_preserves_redo(self):
        self.history.record(self.changed)
        self.history.undo()
        self.history.record(self.initial)
        self.assertEqual(self.history.redo(), self.changed)

    def test_new_edit_clears_redo(self):
        self.history.record(self.changed)
        self.history.undo()
        new = (90, 90, 0, 0)
        self.history.record(new)
        self.assertEqual(self.history.redo(), new)

    def test_reset_is_undoable(self):
        self.history.record(self.changed)
        self.history.record(self.initial)
        self.assertEqual(self.history.undo(), self.changed)

    def test_limit(self):
        history = TransformHistory(self.initial, limit=1)
        history.record(self.changed)
        history.record(self.initial)
        self.assertEqual(history.undo(), self.changed)
        self.assertEqual(history.undo(), self.changed)
