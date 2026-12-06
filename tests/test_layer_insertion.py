import unittest

from src.models.pallet import Component
from src.controllers.scene_controller import SceneController


def component(identifier, x, z, length, width, y=11, thickness=22, layer='target', visible=True):
    return Component(identifier, identifier, 'board', length, width, thickness,
                     x, y, z, layer=layer, visible=visible)


class LayerInsertionTests(unittest.TestCase):
    def build(self):
        controller = SceneController()
        controller._parts = [component('existing', -450, -325, 300, 150),
                             component('footprint', 0, 0, 1200, 800, y=-11, layer='base')]
        controller.select('existing')
        return controller

    def test_blocks_per_board_placement_and_undo(self):
        for selected in (False, True):
            for placement in ('top', 'bottom'):
                with self.subTest(selected=selected, placement=placement):
                    c = SceneController()
                    c._parts = [component(str(i), 0, 150 * i, 1000, 120) for i in range(5)]
                    if selected:
                        c._parts.extend([
                            component('lower', 0, 0, 1000, 750, y=-11, layer='lower'),
                            component('upper', 0, 0, 1000, 750, y=33, layer='upper'),
                        ])
                        c.select('0')
                    before = c.parts
                    c.add_custom_layer(1200, 800, 144, 3, layer_type='block',
                                       placement=placement, object_dimensions=(100, 120))
                    after = c.parts
                    added = c._parts[len(before):]
                    self.assertEqual(len(added), 15)
                    self.assertTrue(all(p.layer != 'target' and p.reference_layer == 'target' for p in added))
                    self.assertEqual({p.y for p in added}, {61 if placement == 'top' else 39})
                    for i in range(5):
                        self.assertEqual({p.x for p in added if p.z == 150 * i}, {-450, 0, 450})
                    c.undo_stack.undo()
                    self.assertEqual(c.parts, before)
                    c.undo_stack.redo()
                    self.assertEqual(c.parts, after)

    def test_insufficient_space_is_atomic_including_hidden_objects(self):
        c = self.build()
        c._parts.append(component('hidden', 0, 0, 1200, 800, visible=False))
        before = c.parts
        with self.assertRaisesRegex(ValueError, 'free space'):
            c.add_custom_layer(300, 300, 144, 1, layer_type='top')
        self.assertEqual(c.parts, before)
        self.assertFalse(c.undo_stack.canUndo())

    def test_blocks_must_fit_along_each_board(self):
        c = self.build()
        before = c.parts
        with self.assertRaisesRegex(ValueError, 'fit along each board'):
            c.add_custom_layer(300, 300, 144, 3, layer_type='block', object_dimensions=(120, 100))
        self.assertEqual(c.parts, before)

    def test_selected_layer_bounds_are_enforced_atomically(self):
        c = self.build()
        before = c.parts
        with self.assertRaises(ValueError):
            c.add_custom_layer(1200, 800, 144, 3, layer_type='top', object_dimensions=(200, 80))
        self.assertEqual(c.parts, before)
        self.assertFalse(c.undo_stack.canUndo())

    def test_other_layer_intersecting_elevation_is_obstacle(self):
        c = self.build()
        c._parts.append(component('intruding', 0, 0, 1200, 800, y=15, layer='other'))
        before = c.parts
        with self.assertRaisesRegex(ValueError, 'free space'):
            c.add_custom_layer(300, 300, 144, 1, layer_type='top')
        self.assertEqual(c.parts, before)

    def test_no_selection_adds_outer_layer(self):
        c = self.build()
        c.select('')
        c.add_custom_layer(300, 300, 144, 1, layer_type='top')
        self.assertNotEqual(c._parts[-1].layer, 'target')
        self.assertAlmostEqual(c._parts[-1].y - c._parts[-1].thickness / 2, 22)

    def test_requested_object_dimensions_and_orientation(self):
        for selected in (False,):
            for orientation in (0, 90):
                with self.subTest(selected=selected, orientation=orientation):
                    c = self.build()
                    if not selected:
                        c.select('')
                    c.add_custom_layer(1200, 800, 144, 3, orientation,
                                       layer_type='top', object_dimensions=(200, 80))
                    added = c._parts[2:]
                    self.assertEqual(len(added), 3)
                    expected = (200, 80) if orientation == 0 else (80, 200)
                    self.assertTrue(all((p.length, p.width) == expected for p in added))

    def test_rotated_stringers_fit_the_actual_reference_footprint(self):
        c = SceneController()
        c._parts = [component('offset-board', 250, -100, 1200, 800)]
        c.add_custom_layer(1200, 800, 144, 3, 90, layer_type='stringer',
                           object_dimensions=(780, 350))
        added = c._parts[1:]
        self.assertEqual(len(added), 3)
        self.assertEqual([(p.x, p.z) for p in added], [(-175, -100), (250, -100), (675, -100)])
        self.assertTrue(all((p.length, p.width) == (350, 780) for p in added))

    def test_new_board_redistributes_selected_layer_to_its_borders(self):
        c = SceneController()
        c._parts = [component(str(i), 0, z, 1200, 100) for i, z in enumerate((-125, 0, 125))]
        c.select('1')
        before = c.parts
        c.add_custom_layer(1200, 800, 144, 1, layer_type='top', object_dimensions=(1200, 50))
        self.assertEqual([p.z for p in c._parts], [-125, -25, 75, 150])
        self.assertTrue(all(p.layer == 'target' for p in c._parts))
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)

    def test_edit_layer_count_changes_only_the_selected_layer_and_is_undoable(self):
        c = SceneController()
        c._parts = [component('a', 0, -200, 1200, 100),
                    component('b', 0, 200, 1200, 100),
                    component('base', 0, 0, 1200, 500, y=-11, layer='base')]
        c.select('b')
        before = c.parts
        c.edit_layer_count(3)
        self.assertEqual(sorted(p.z for p in c.editable_layer_members()), [-200, 0, 200])
        self.assertEqual(next(p for p in c.parts if p['layer'] == 'base'), before[-1])
        self.assertEqual(c.selectedId, 'b')
        after = c.parts
        with self.assertRaisesRegex(ValueError, 'does not fit'):
            c.edit_layer_count(8)
        self.assertEqual(c.parts, after)
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.undo_stack.redo()
        self.assertEqual(c.parts, after)

    def test_edit_members_match_height_and_orientation(self):
        c = SceneController()
        c._parts = [component('selected', 0, -200, 1200, 100),
                    component('aligned', 0, 200, 1200, 100),
                    component('higher', 0, 0, 1200, 100, y=33),
                    component('rotated', 3000, 0, 1200, 100),
                    component('hidden', 3000, 400, 1200, 100, visible=False)]
        c._parts[3].angle = 90
        c.select('selected')
        self.assertEqual({p.id for p in c.editable_layer_members()}, {'selected', 'aligned'})
        before = {p.id: (p.x, p.y, p.z) for p in c._parts[2:]}
        c.edit_layer_count(1)
        self.assertEqual({p.id: (p.x, p.y, p.z) for p in c._parts if p.id in before}, before)

    def test_edit_block_layer_count_is_per_reference_board(self):
        c = SceneController()
        c._parts = [component(str(i), 0, 150 * i, 1200, 100) for i in range(5)]
        c.add_custom_layer(1200, 800, 144, 3, layer_type='block', object_dimensions=(100, 100))
        c.select(c._parts[-1].id)
        before = c.parts
        self.assertEqual(c.layer_edit_count(c.editable_layer_members()), (3, True))
        c.edit_layer_count(4)
        blocks = c.editable_layer_members()
        self.assertEqual(len(blocks), 20)
        for board in c._parts[:5]:
            self.assertEqual(len([block for block in blocks if block.z == board.z]), 4)
        self.assertEqual(c.parts[:5], before[:5])
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)

    def test_block_reference_uses_adjacent_boards_within_mixed_height_layer(self):
        c = SceneController()
        c._parts = [component('lower', 0, 0, 1000, 100, y=11, layer='boards'),
                    component('upper', 0, 0, 1000, 100, y=133, layer='boards'),
                    Component('block', 'Block', 'block', 100, 100, 100,
                              0, 72, 0, layer='blocks')]
        c.select('block')
        members = c.editable_layer_members()
        self.assertEqual([p.id for p in c.block_reference_boards(members)], ['lower'])
        self.assertEqual(c.layer_edit_count(members), (1, True))

    def test_resize_selected_dimension_is_individual_and_undoable(self):
        c = self.build()
        c._parts.append(component('neighbor', 200, 200, 200, 100))
        before = c.parts
        self.assertTrue(c.resize_selected_dimension('existing', 'length', 275.5))
        self.assertEqual(c._parts[0].length, 275.5)
        self.assertEqual(c.parts[1:], before[1:])
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.undo_stack.redo()
        self.assertEqual(c._parts[0].length, 275.5)

<<<<<<< HEAD
    def test_individual_resize_rejects_overhang(self):
        c = self.build()
        before = c.parts
        self.assertFalse(c.resize_selected_dimension('existing', 'length', 2000))
=======
    def test_individual_resize_allows_overhang(self):
        c = self.build()
        before = c.parts
        self.assertTrue(c.resize_selected_dimension('existing', 'length', 2000))
        self.assertEqual(c._parts[0].length, 2000)
        c.undo_stack.undo()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.assertEqual(c.parts, before)


if __name__ == '__main__':
    unittest.main()
