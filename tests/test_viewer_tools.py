"""Viewport transforms must preserve undo history and attached nails."""
import unittest

from src.models.pallet import Component
from src.core.nails import Nail
from src.controllers.scene_controller import SceneController


class ViewerToolTests(unittest.TestCase):
    def setUp(self):
        self.controller = SceneController()
        self.controller._parts = [Component('board', 'Top board 1', 'board', 400, 100, 22,
                                            0, 11, 0, layer='top')]
        self.controller.select('board')

    def test_movement_is_one_undoable_gesture(self):
        c = self.controller
        before = c.parts
        self.assertTrue(c.transformSelected('move', 45, -30))
        self.assertEqual((c.parts[0]['x'], c.parts[0]['z']), (45, -30))
        self.assertEqual(c.undo_stack.count(), 1)
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.undo_stack.redo()
        self.assertEqual(c.parts[0]['x'], 45)

    def test_rotation_rotates_attached_nails_and_undo_restores_both(self):
        c = self.controller
        c._nails = [Nail('nail', 'board', .2, .5, -.3, 1, 0, 0)]
        before, nail_before = c.parts, c.nails
        self.assertTrue(c.transformSelected('rotate', 1, 0))
        self.assertEqual((c.parts[0]['length'], c.parts[0]['width']), (100, 400))
        self.assertEqual((c._nails[0].x, c._nails[0].z), (-.3, -.2))
        self.assertEqual((c._nails[0].nx, c._nails[0].nz), (0, -1))
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        self.assertEqual(c.nails, nail_before)
        c.undo_stack.redo()
        self.assertEqual(c.parts[0]['length'], 100)

    def test_resize_is_undoable_and_empty_selection_is_safe(self):
        c = self.controller
        before = c.parts
        self.assertTrue(c.transformSelected('resize', 20, 10))
        self.assertEqual((c.parts[0]['length'], c.parts[0]['width']), (420, 110))
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.select('')
        self.assertFalse(c.transformSelected('move', 10, 10))
        self.assertFalse(c.transformSelected('rotate', 1, 0))


if __name__ == '__main__':
    unittest.main()
