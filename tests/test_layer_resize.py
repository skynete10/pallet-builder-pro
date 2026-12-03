import unittest

from PySide6.QtCore import QCoreApplication
from src.core.layers import bounds, grouped_layers
from src.controllers.scene_controller import SceneController


class LayerResizeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def test_each_layer_each_dimension_increase_and_decrease(self):
        for layer_name in ('bottom', 'blocks', 'crossboards', 'top'):
            for dimension in ('length', 'width'):
                for factor in (0.8, 1.2):
                    with self.subTest(layer=layer_name, dimension=dimension, factor=factor):
                        c = SceneController()
                        part = next(p for p in c.parts if p['layer'] == layer_name)
                        c.select(part['id'])
                        original = c.parts
                        anchor = min(p['y']-p['thickness']/2 for p in original)
                        new_value = part[dimension]*factor
                        self.assertTrue(c.resize_layer_dimension(part['id'], dimension, new_value))
                        self.assertEqual(c.selectedId, part['id'])
                        for changed in (p for p in c.parts if p['layer'] == layer_name):
                            self.assertAlmostEqual(changed[dimension], new_value)
                        layers = grouped_layers(c._parts)
                        self.assertAlmostEqual(bounds(layers[0])[0], anchor)
                        for lower, upper in zip(layers, layers[1:]):
                            self.assertAlmostEqual(bounds(lower)[1], bounds(upper)[0])
                        after = c.parts
                        c.undo_stack.undo()
                        self.assertEqual(c.parts, original)
                        c.undo_stack.redo()
                        self.assertEqual(c.parts, after)

    def test_length_resize_aligns_layer_edge_with_touching_layer(self):
        c = SceneController()
        part = next(p for p in c.parts if p['layer'] == 'top')
        before = c.parts
        self.assertTrue(c.resize_layer_dimension(part['id'], 'length', part['length'] * 0.8))
        layers = grouped_layers(c._parts)
        top = next(layer for layer in layers if layer[0].layer == 'top')
        below = layers[layers.index(top) - 1]
        self.assertAlmostEqual(min(p.x - p.length / 2 for p in top),
                               min(p.x - p.length / 2 for p in below))
        after = c.parts
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.undo_stack.redo()
        self.assertEqual(c.parts, after)

    def test_individual_resize_and_selected_layer_anchor(self):
        c = SceneController()
        c.synchronize_layers = False
        c.anchor_selected_layer = True
        part = next(p for p in c.parts if p['layer'] == 'blocks')
        before = c.parts
        layer_bottom = min(p['y']-p['thickness']/2 for p in before if p['layer'] == 'blocks')
        c.resize_layer_dimension(part['id'], 'thickness', 60)
        after = c.parts
        self.assertEqual(sum(p['thickness'] == 60 for p in after if p['layer'] == 'blocks'), 1)
        self.assertAlmostEqual(min(p['y']-p['thickness']/2 for p in after if p['layer'] == 'blocks'), layer_bottom)
        layers = grouped_layers(c._parts)
        for lower, upper in zip(layers, layers[1:]):
            self.assertAlmostEqual(bounds(lower)[1], bounds(upper)[0])
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)

    def test_no_stacking_preserves_positions(self):
        c = SceneController()
        c.auto_stack_layers = False
        part = c.parts[0]
        positions = {p['id']: p['y'] for p in c.parts}
        c.resize_layer_dimension(part['id'], 'thickness', 40)
        self.assertEqual(positions, {p['id']: p['y'] for p in c.parts})

    def test_width_change_preserves_deck_gaps(self):
        c = SceneController()
        boards = sorted((p for p in c.parts if p['layer'] == 'top'), key=lambda p: p['z'])
        gap = boards[1]['z'] - boards[1]['width']/2 - boards[0]['z'] - boards[0]['width']/2
        c.resize_layer_dimension(boards[2]['id'], 'width', 160)
        after = sorted((p for p in c.parts if p['layer'] == 'top'), key=lambda p: p['z'])
        for a,b in zip(after, after[1:]):
            self.assertAlmostEqual(b['z'] - b['width']/2 - a['z'] - a['width']/2, gap)


if __name__ == '__main__':
    unittest.main()
