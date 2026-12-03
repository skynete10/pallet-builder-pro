import unittest

from PySide6.QtCore import QCoreApplication
from src.controllers.scene_controller import SceneController


class AutomaticAlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def test_adjustment_aligns_and_is_undoable(self):
        c = SceneController()
        for part in c._parts:
            if part.layer == 'top':
                part.x += 50
        before = c.parts
        self.assertTrue(c.adjust_layers())
        top = [p for p in c.parts if p['layer'] == 'top']
        blocks = [p for p in c.parts if p['layer'] == 'blocks']
        for axis, size in (('x', 'length'), ('z', 'width')):
            self.assertAlmostEqual(min(p[axis] - p[size]/2 for p in top),
                                   min(p[axis] - p[size]/2 for p in blocks))
            self.assertAlmostEqual(max(p[axis] + p[size]/2 for p in top),
                                   max(p[axis] + p[size]/2 for p in blocks))
        after = c.parts
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.undo_stack.redo()
        self.assertEqual(c.parts, after)

    def test_impossible_adjustment_restores_geometry(self):
        c = SceneController()
        for part in c._parts:
            if part.layer == 'top':
                part.width = 1000
        before = c.parts
        errors = []
        c.geometryError.connect(errors.append)
        self.assertFalse(c.adjust_layers())
        self.assertEqual(c.parts, before)
        self.assertTrue(errors)

    def test_linked_boards_remain_supported(self):
        c = SceneController()
        c.clear_all()
        c.add_custom_layer(1200, 800, 144, 9, 0, layer_type='block')
        c.add_custom_layer(1200, 800, 144, 5, 0, layer_type='top')
        self.assertTrue(c.adjust_layers())

    def test_support_edges_follow_deck_in_both_orientations(self):
        for orientation in (0, 90):
            for count in (4, 6, 9):
                with self.subTest(orientation=orientation, count=count):
                    c = SceneController()
                    c.clear_all()
                    c.add_custom_layer(1200, 800, 144, count, orientation, layer_type='block')
                    c.add_custom_layer(1200, 800, 144, 5, orientation, layer_type='top')
                    for part in c._parts:
                        if part.kind == 'block':
                            part.x += 37
                            part.z -= 23
                    deck_before = {p.id: (p.x, p.z, p.length, p.width) for p in c._parts if p.kind == 'board'}
                    self.assertTrue(c.adjust_layers())
                    deck = [p for p in c._parts if p.kind == 'board']
                    supports = [p for p in c._parts if p.kind == 'block']
                    for axis, dimension in (('x', 'length'), ('z', 'width')):
                        def edges(parts):
                            return (min(getattr(p, axis) - getattr(p, dimension)/2 for p in parts),
                                    max(getattr(p, axis) + getattr(p, dimension)/2 for p in parts))
                        for actual, expected in zip(edges(supports), edges(deck)):
                            self.assertAlmostEqual(actual, expected)
                        rows = {}
                        for p in supports:
                            rows.setdefault(round(getattr(p, axis), 6), []).append(p)
                        groups = [rows[key] for key in sorted(rows)]
                        spans = [(getattr(group[0], axis), max(getattr(p, dimension) for p in group)) for group in groups]
                        gaps = [b[0] - b[1]/2 - a[0] - a[1]/2 for a, b in zip(spans, spans[1:])]
                        for gap in gaps[1:]:
                            self.assertAlmostEqual(gap, gaps[0])
                    self.assertEqual(deck_before, {p.id: (p.x, p.z, p.length, p.width) for p in deck})

    def test_single_support_too_small_warns_and_restores(self):
        c = SceneController()
        c.clear_all()
        c.add_custom_layer(1200, 800, 144, 1, 0, layer_type='block')
        c.add_custom_layer(1200, 800, 144, 1, 0, layer_type='top')
        before = c.parts
        errors = []
        c.geometryError.connect(errors.append)
        self.assertFalse(c.adjust_layers())
        self.assertEqual(c.parts, before)
        self.assertIn('without resizing', errors[0])
