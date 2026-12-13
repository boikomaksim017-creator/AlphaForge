"""Regression test for the actual mouse move handler without a Qt runtime."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest


class Point:
    def __init__(self, x, y):
        self.x, self.y = x, y

    def __sub__(self, other):
        return Point(self.x - other.x, self.y - other.y)


class Rectangle:
    def __init__(self, other):
        self.coordinates = list(other.coordinates)

    def translated(self, delta):
        result = Rectangle(self)
        result.translate(delta)
        return result

    def translate(self, delta):
        self.coordinates[0] += delta.x
        self.coordinates[1] += delta.y

    def x(self):
        return self.coordinates[0]

    def y(self):
        return self.coordinates[1]

    def width(self):
        return self.coordinates[2]

    def height(self):
        return self.coordinates[3]


class TransformDragTests(unittest.TestCase):
    def test_move_is_relative_to_press_at_multiple_zooms(self):
        source = Path(__file__).resolve().parents[1] / 'alphaforge/transform.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        view = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                    and node.name == 'TransformView')
        handler = next(node for node in view.body if isinstance(node, ast.FunctionDef)
                       and node.name == 'mouseMoveEvent')
        namespace = {'QRectF': Rectangle}
        exec(compile(ast.Module(body=[handler], type_ignores=[]), str(source), 'exec'), namespace)
        for zoom in (0.5, 1, 2, 4):
            with self.subTest(zoom=zoom):
                initial = Rectangle(SimpleNamespace(coordinates=[15, -3, 120, 80]))
                results = []
                fake_view = SimpleNamespace(
                    pan=None, drag=(Point(100, 100), initial, None),
                    base=(120, 80, 10, 2),
                    mapToScene=lambda point: Point(100 + point.x / zoom, 100 + point.y / zoom),
                    dialog=SimpleNamespace(set_values=results.append),
                )
                for x, y in ((10, 20), (20, 40), (20, 40), (-10, -20), (0, 0)):
                    event = SimpleNamespace(position=lambda: SimpleNamespace(toPoint=lambda: Point(x, y)))
                    namespace['mouseMoveEvent'](fake_view, event)
                    self.assertEqual(results[-1], (100, 100, round(5 + x / zoom), round(-5 + y / zoom)))
                    self.assertEqual(initial.coordinates, [15, -3, 120, 80])
