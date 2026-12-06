import unittest

from src.geometry.planar import rotate_parts, rotate_xz
from src.controllers.scene_controller import SceneController


class BoardResizeTests(unittest.TestCase):
    def test_outer_edge_and_equal_gaps_after_resize_for_rotations(self):
        for angle in (0, 90, 37):
            with self.subTest(angle=angle):
                c = SceneController()
                rotate_parts(c._parts, angle)
                boards = [p for p in c._parts if p.layer == 'top']
                boards.sort(key=lambda p: rotate_xz(p.x, p.z, -angle)[1])
                before = c.parts
                old_edge = rotate_xz(boards[-1].x, boards[-1].z, -angle)[1] + boards[-1].width / 2
                self.assertTrue(c.resize_selected_dimension(boards[-1].id, 'width', 165))
                positions = [rotate_xz(p.x, p.z, -angle)[1] for p in boards]
                self.assertAlmostEqual(positions[-1] + boards[-1].width / 2, old_edge)
                gaps = [positions[i+1] - boards[i+1].width/2 - positions[i] - boards[i].width/2
                        for i in range(len(boards)-1)]
                for gap in gaps:
                    self.assertAlmostEqual(gap, gaps[0])
                    self.assertGreaterEqual(gap, 0)
                self.assertEqual([p['y'] for p in c.parts], [p['y'] for p in before])
                after = c.parts
                c.undo_stack.undo()
                self.assertEqual(c.parts, before)
                c.undo_stack.redo()
                self.assertEqual(c.parts, after)

    def test_overlap_rejection_is_atomic(self):
        c = SceneController()
<<<<<<< HEAD
        board = next(p for p in c._parts if p.layer == 'top')
=======
        board = min((p for p in c._parts if p.layer == 'top'), key=lambda p: abs(p.z))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        before = c.parts
        self.assertFalse(c.resize_selected_dimension(board.id, 'width', 900))
        self.assertEqual(c.parts, before)
        self.assertFalse(c.undo_stack.canUndo())

<<<<<<< HEAD
=======
    def test_edge_board_can_grow_outward(self):
        c = SceneController()
        board = min((p for p in c._parts if p.layer == 'top'), key=lambda p: p.z)
        inner_edge = board.z + board.width / 2
        before = c.parts
        self.assertTrue(c.resize_selected_dimension(board.id, 'width', 900))
        self.assertAlmostEqual(board.z + board.width / 2, inner_edge)
        self.assertEqual(board.width, 900)
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)

>>>>>>> 033156a (Update nail placement settings and improve UI design)

if __name__ == '__main__':
    unittest.main()
