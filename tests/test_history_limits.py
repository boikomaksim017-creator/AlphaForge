import unittest
from alphaforge.history_core import History


class HistoryLimitTests(unittest.TestCase):
    def test_reduce_with_redo(self):
        history = History()
        for value in range(6):
            history.record({'value': value})
        history.step()
        history.step()
        history.configure(1, 100000)
        self.assertEqual(history.current, {'value': 3})
        self.assertEqual(history.step(redo=True), {'value': 4})
        self.assertIsNone(history.step(redo=True))

    def test_budget_and_current(self):
        history = History()
        history.record({'value': 0})
        history.record({'value': 1})
        history.configure(10, 1)
        self.assertEqual(history.used, 0)
        self.assertEqual(history.current, {'value': 1})
        self.assertIsNone(history.step())

    def test_increase_preserves_entries(self):
        history = History(limit=1)
        history.record({'value': 0})
        history.record({'value': 1})
        history.configure(10, 100000)
        self.assertEqual(history.step(), {'value': 0})
        self.assertEqual(history.step(redo=True), {'value': 1})
        self.assertEqual(history.used, sum(map(len, history.past + history.future)))
