import unittest

from src.models.pallet import Component
from src.controllers.scene_controller import SceneController


def part(identifier, x, y, z, length, width, layer):
    return Component(identifier, identifier, 'board', length, width, 20, x, y, z, layer=layer)


class CustomLayerAlignmentTests(unittest.TestCase):
    def build(self):
        c = SceneController()
        c._parts = [part('below', 50, 10, 0, 800, 600, 'below'),
                    part('selected', 0, 30, -100, 200, 100, 'selected'),
                    part('peer', 200, 30, 150, 100, 100, 'selected'),
                    part('above', 100, 50, 0, 1000, 600, 'above'),
                    part('far', 500, 90, 0, 1400, 600, 'far')]
        c.select('selected')
        return c

    def test_adjacent_layers_and_single_object_alignment(self):
        for direction in ('above', 'below'):
            for side in ('left', 'right'):
                with self.subTest(direction=direction, side=side):
                    c = self.build()
                    before = c.parts
                    self.assertEqual(c.adjacent_layers()[direction][0].id, direction)
                    self.assertTrue(c.align_custom_layer(side, direction))
                    after = c.parts
                    self.assertEqual(after[0], before[0])
                    self.assertEqual(after[2:], before[2:])
                    sign = -1 if side == 'left' else 1
                    reference = next(p for p in c._parts if p.id == direction)
                    selected = c._parts[1]
                    self.assertAlmostEqual(selected.x + sign*selected.length/2,
                                           reference.x + sign*reference.length/2)
                    for field in ('y', 'z', 'length', 'width', 'thickness'):
                        self.assertEqual(before[1][field], after[1][field])
                    c.undo_stack.undo()
                    self.assertEqual(c.parts, before)
                    c.undo_stack.redo()
                    self.assertEqual(c.parts, after)

    def test_single_reference_is_automatic(self):
        c = self.build()
        c._parts = [p for p in c._parts if p.layer in ('selected', 'above')]
        self.assertTrue(c.align_custom_layer('left'))
        self.assertEqual(c._parts[0].x - c._parts[0].length/2, -400)

    def test_adjacent_objects_are_found_in_mixed_height_layers(self):
        c = self.build()
        c._parts[0].layer = 'selected'
        c._parts[3].layer = 'selected'
        c._parts[1].thickness = 60
        references = c.adjacent_layers()
        self.assertEqual([p.id for p in references['below']], ['below'])
        self.assertEqual([p.id for p in references['above']], ['above'])

    def test_front_and_back_move_only_depth_and_support_undo(self):
        for side in ('front', 'back'):
            with self.subTest(side=side):
                c = self.build()
                before = c.parts
                self.assertTrue(c.align_custom_layer(side, 'above'))
                after = c.parts
                sign = -1 if side == 'front' else 1
                selected = c._parts[1]
                reference = c._parts[3]
                self.assertAlmostEqual(selected.z + sign * selected.width / 2,
                                       reference.z + sign * reference.width / 2)
                self.assertEqual(after[1]['x'], before[1]['x'])
                self.assertEqual(after[1]['y'], before[1]['y'])
                self.assertEqual(after[:1] + after[2:], before[:1] + before[2:])
                c.undo_stack.undo()
                self.assertEqual(c.parts, before)
                c.undo_stack.redo()
                self.assertEqual(c.parts, after)

    def test_block_uses_panel_directly_above_or_below_not_layer_extremes(self):
        for direction in ('above', 'below'):
            for side in ('left', 'right'):
                with self.subTest(direction=direction, side=side):
                    c = self.build()
                    c._parts[1].kind = 'block'
                    c._parts.extend([part('other-above', -1000, 50, 1200, 500, 100, 'above'),
                                     part('other-below', 1200, 10, 1200, 500, 100, 'below')])
                    before = c.parts
                    self.assertTrue(c.align_custom_layer(side, direction))
                    selected = c._parts[1]
                    panel = next(p for p in c._parts if p.id == direction)
                    sign = -1 if side == 'left' else 1
                    self.assertAlmostEqual(selected.x + sign * selected.length / 2,
                                           panel.x + sign * panel.length / 2)
                    self.assertEqual(c.parts[:1] + c.parts[2:], before[:1] + before[2:])
                    after = c.parts
                    c.undo_stack.undo()
                    self.assertEqual(c.parts, before)
                    c.undo_stack.redo()
                    self.assertEqual(c.parts, after)

    def test_block_aligns_to_panel_corner_with_separate_undo_steps(self):
        c = self.build()
        c._parts[1].kind = 'block'
        c._parts.extend([part('other-above', -1000, 50, 1200, 500, 100, 'above'),
                         part('other-below', 1200, 10, 1200, 500, 100, 'below')])
        before = c.parts
        self.assertTrue(c.align_custom_layer('left', 'above'))
        after_left = c.parts
        self.assertTrue(c.align_custom_layer('front', 'above'))
        after_front = c.parts
        block = c._parts[1]
        panel = c._parts[3]
        self.assertAlmostEqual(block.x - block.length / 2, panel.x - panel.length / 2)
        self.assertAlmostEqual(block.z - block.width / 2, panel.z - panel.width / 2)
        self.assertEqual(after_front[:1] + after_front[2:], before[:1] + before[2:])
        c.undo_stack.undo()
        self.assertEqual(c.parts, after_left)
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.undo_stack.redo()
        c.undo_stack.redo()
        self.assertEqual(c.parts, after_front)

    def test_collision_prevents_any_change(self):
        c = self.build()
        c._parts.append(part('obstacle', -300, 30, -100, 100, 100, 'selected'))
        before = c.parts
        errors = []
        c.geometryError.connect(errors.append)
        self.assertFalse(c.align_custom_layer('left', 'above'))
        self.assertEqual(c.parts, before)
        self.assertTrue(errors)

    def test_missing_selection_reference_or_choice_warns(self):
        c = self.build()
        errors = []
        c.geometryError.connect(errors.append)
        self.assertFalse(c.align_custom_layer('left'))
        c._parts = [p for p in c._parts if p.layer == 'selected']
        self.assertFalse(c.align_custom_layer('left'))
        c.select('')
        self.assertFalse(c.align_custom_layer('left'))
        self.assertEqual(len(errors), 3)

    def test_already_aligned_reports_why_nothing_moves(self):
        c = self.build()
        self.assertTrue(c.align_custom_layer('left', 'above'))
        before = c.parts
        messages = []
        c.alignmentInfo.connect(messages.append)
        self.assertTrue(c.align_custom_layer('left', 'above'))
        self.assertEqual(c.parts, before)
        self.assertIn('already aligned', messages[0])

    def test_generation_records_relationship(self):
        c = SceneController()
        c.select('')
        reference = c._parts[-1].layer
        c.add_custom_layer(1200, 800, 144, 2, layer_type='stringer')
        generated = [p for p in c._parts if p.custom_group]
        self.assertEqual(len(generated), 2)
        self.assertEqual(len({p.custom_group for p in generated}), 1)
        self.assertTrue(all(p.reference_layer == reference for p in generated))


if __name__ == '__main__':
    unittest.main()
