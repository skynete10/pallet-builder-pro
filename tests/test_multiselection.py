import unittest
from src.controllers.scene_controller import SceneController


class MultiSelectionTests(unittest.TestCase):
    def test_toggle_select_all_and_clear(self):
        c = SceneController()
        a, b = c.parts[:2]
        c.select(a['id'])
        c.toggleSelection(b['id'])
        self.assertEqual(c.selectedIds, [a['id'], b['id']])
        c.toggleSelection(a['id'])
        self.assertEqual(c.selectedId, b['id'])
        c.selectAll()
        self.assertEqual(len(c.selectedIds), len(c.parts))
        c.select('')
        self.assertEqual(c.selectedIds, [])

    def test_group_resize_and_undo(self):
        c = SceneController()
        boards = [p for p in c.parts if p['layer'] == 'top']
        c.select(boards[0]['id'])
        c.toggleSelection(boards[-1]['id'])
        before = c.parts
        self.assertTrue(c.resize_selection('width', 150))
        self.assertEqual([p['width'] for p in c.parts if p['id'] in c.selectedIds], [150, 150])
        after = c.parts
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.undo_stack.redo()
        self.assertEqual(c.parts, after)

    def test_copy_paste_delete_and_undo(self):
        c = SceneController()
        c.select(c.parts[0]['id'])
        c.toggleSelection(c.parts[1]['id'])
        c.copy_selection()
        original = c.parts
        c.paste_selection()
        self.assertEqual(len(c.parts), len(original)+2)
        self.assertEqual(len(c.selectedIds), 2)
        pasted = c.parts
        c.delete_selection()
        self.assertEqual(c.parts, original)
        c.undo_stack.undo()
        self.assertEqual(c.parts, pasted)
        self.assertEqual(len(c.selectedIds), 2)
        c.undo_stack.undo()
        self.assertEqual(c.parts, original)

    def test_appearance_is_undoable(self):
        c = SceneController()
        c.selectAll()
        before = c.parts
        c.set_selection_appearance(material='solid', color='#123456')
        self.assertTrue(all(p['color'] == '#123456' for p in c.parts))
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)


if __name__ == '__main__':
    unittest.main()
