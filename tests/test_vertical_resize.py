import unittest

from src.models.pallet import Component
from src.controllers.scene_controller import SceneController


def obj(identifier, kind, y, height, x=0, z=0, angle=0, layer=None):
    return Component(identifier, identifier, kind, 100, 100, height, x, y, z,
                     layer=layer or identifier, angle=angle)


class VerticalResizeTests(unittest.TestCase):
    def controller(self):
        c = SceneController()
        c._parts = [obj('lower', 'board', 10, 20), obj('block', 'block', 70, 100),
                    obj('upper', 'board', 130, 20)]
        c.select('block')
        return c

    def test_shorter_block_snaps_below_and_keeps_others_fixed(self):
        c = self.controller()
        before = c.parts
        self.assertTrue(c.resize_selected_dimension('block', 'thickness', 60))
        block = c.parts[1]
        self.assertEqual(block['thickness'], 60)
        self.assertEqual(block['y'] - block['thickness']/2, 20)
        self.assertEqual(c.parts[0], before[0])
        self.assertEqual(c.parts[2], before[2])
        after = c.parts
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.undo_stack.redo()
        self.assertEqual(c.parts, after)

    def test_only_upper_board_and_rotated_footprint(self):
        c = self.controller()
        c._parts.pop(0)
        c._parts[0].angle = 45
        self.assertTrue(c.resize_selected_dimension('block', 'thickness', 60))
        self.assertEqual(c._parts[0].y + 30, c._parts[1].y - 10)
        self.assertEqual(c._parts[0].angle, 45)

    def test_nearest_overlapping_board_not_layer_bounds(self):
        c = self.controller()
        c._parts.insert(1, obj('unrelated', 'board', 40, 20, x=300, layer='lower'))
        self.assertTrue(c.resize_selected_dimension('block', 'thickness', 60))
        block = next(p for p in c._parts if p.id == 'block')
        self.assertEqual(block.y - block.thickness/2, 20)

    def test_collision_rejects_change_atomically(self):
        c = self.controller()
        before = c.parts
        errors = []
        c.geometryError.connect(errors.append)
        self.assertFalse(c.resize_selected_dimension('block', 'thickness', 120))
        self.assertEqual(c.parts, before)
        self.assertTrue(errors)

    def test_multiple_selection_and_layer_resize(self):
        for mode in ('selection', 'layer'):
            with self.subTest(mode=mode):
                c = self.controller()
                c._parts.extend([obj('lower2', 'board', 10, 20, x=200),
                                 obj('block2', 'block', 70, 100, x=200, layer='block'),
                                 obj('upper2', 'board', 130, 20, x=200)])
                c.select('block')
                if mode == 'selection':
                    c.toggleSelection('block2')
                    success = c.resize_selection('thickness', 60)
                else:
                    success = c.resize_layer_dimension('block', 'thickness', 60)
                self.assertTrue(success)
                for p in c._parts:
                    if p.kind == 'block':
                        self.assertEqual((p.thickness, p.y), (60, 50))
                self.assertEqual([p.y for p in c._parts if p.kind == 'board'], [10, 130, 10, 130])

    def test_intervening_block_prevents_snap_through_it(self):
        c = self.controller()
        c.select('lower')
        self.assertTrue(c.resize_selected_dimension('lower', 'thickness', 10))
        self.assertEqual(c._parts[0].y, 10)


if __name__ == '__main__':
    unittest.main()
