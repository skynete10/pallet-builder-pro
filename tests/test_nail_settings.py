from dataclasses import replace
from pathlib import Path
from itertools import combinations as pairs
from math import hypot
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QObject, QPoint, QMetaObject, Q_ARG, Q_RETURN_ARG, Qt
from PySide6.QtGui import QVector3D
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog

from src.controllers.scene_controller import SceneController
from src.core.nail_patterns import NailPattern, plan_nail_batch
from src.core.nails import NailSettings, NailingAssembly, combinations
from src.core.xml_pallet import save_pallet_xml
from src.geometry.cutting import preview_cut
from src.geometry.planar import rotate_xz
from src.models.pallet import Component
from src.rendering.viewer_3d import PalletViewer
from src.ui.nail_settings import NailPlacementDialog


def plank(identifier, layer, bottom, thickness, *, x=0, length=140):
    return Component(identifier, identifier, 'board', length, 96, thickness,
                     x, bottom + thickness / 2, 0, layer=layer)


def assembly():
    return [plank('middle', 'core', 38, 24), plank('base', 'base', 0, 28),
            plank('deck', 'deck', 70, 16)]


class NailPlacementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_layer_order_and_exact_paths_with_gaps_and_different_thickness(self):
        engine = NailingAssembly(assembly())
        top = combinations(engine.layers, 'top')
        bottom = combinations(engine.layers, 'bottom')
        self.assertEqual([[p.id for p in row] for row in top], [['deck', 'core'], ['deck', 'core', 'base']])
        self.assertEqual([[p.id for p in row] for row in bottom], [['base', 'core'], ['base', 'core', 'deck']])
        self.assertEqual([p.thickness for p in top[-1]], [16, 24, 28])
        for direction, layers, entry, y, normal, expected in (
                ('top', ('deck', 'core', 'base'), 'deck', 86, 1, 66),
                ('bottom', ('base', 'core', 'deck'), 'base', 0, -1, 78)):
            with self.subTest(direction=direction):
                config = NailSettings(direction, layers, final_depth=8)
                resolved = engine.resolve(entry, 0, y, 0, normal, config)
                self.assertEqual(resolved['length'], expected)
                self.assertEqual(resolved['ny'], normal)
                with self.assertRaisesRegex(ValueError, 'too short'):
                    engine.resolve(entry, 0, y, 0, normal, replace(config, automatic=False, length=expected - 1))
                with self.assertRaisesRegex(ValueError, 'extend past'):
                    engine.resolve(entry, 0, y, 0, normal, replace(config, automatic=False, length=95))
                with self.assertRaisesRegex(ValueError, 'exposed face'):
                    engine.resolve(entry, 0, y, 0, -normal, config)

    def test_rejects_missing_wood_and_paths_through_a_cut(self):
        config = NailSettings('top', ('deck', 'core', 'base'))
        parts = assembly()
        engine = NailingAssembly([replace(parts[0], length=30), *parts[1:]])
        with self.assertRaisesRegex(ValueError, 'misses a selected layer'):
            engine.resolve('deck', 45, 86, 0, 1, config)
        spec = dict(face='Top', mode='circle', x=0, y=0, length=20, width=20, depth=8,
                    diameter=16, angle=0, through=True)
        cut, _ = preview_cut(parts[0], spec)
        engine = NailingAssembly([cut, *parts[1:]])
        with self.assertRaisesRegex(ValueError, 'misses a selected layer'):
            engine.resolve('deck', 0, 86, 0, 1, config)
        self.assertEqual(engine.resolve('deck', 25, 86, 0, 1, config)['length'], 66)
        cut_top, _ = preview_cut(parts[-1], spec)
        cut_engine = NailingAssembly([*parts[:-1], cut_top])
        self.assertEqual(cut_engine.pick((0, 400, 0), (0, -1, 0))[0], 'middle')
        self.assertEqual(cut_engine.pick((25, 400, 0), (0, -1, 0))[0], 'deck')

    def test_nail_undo_redo_and_xml_roundtrip(self):
        controller = SceneController()
        controller._parts = assembly()
        controller.nailing_settings = NailSettings('bottom', ('base', 'core', 'deck'))
        self.assertTrue(controller.addPlannedNail('base', 0, 0, 0, -1))
        self.assertFalse(controller.addPlannedNail('base', 0, 0, 0, -1))
        self.assertTrue(controller.addPlannedNail('base', 25, 0, 0, -1))
        before = controller.nails
        controller.undo_stack.undo()
        self.assertEqual(len(controller.nails), 1)
        controller.undo_stack.redo()
        self.assertEqual(controller.nails, before)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'nails.xml'
            save_pallet_xml(path, controller.parts, nails=controller._nails)
            loaded = SceneController()
            loaded.load_project(path)
        self.assertEqual(loaded.nails, before)
        self.assertEqual(loaded.nails[0]['connected_layers'], ('base', 'core', 'deck'))
        loaded.undo_stack.undo()
        self.assertFalse(loaded.nails)
        loaded.undo_stack.redo()
        self.assertEqual(loaded.nails, before)

    def test_batch_patterns_intersect_rotated_parts_and_keep_a_single_undo_step(self):
        controller = SceneController()
        base = replace(plank('base', 'base', 0, 20, length=150), width=65, angle=90, kind='block')
        core = replace(plank('core', 'core', 20, 24), width=90, kind='stringer')
        deck = replace(plank('deck', 'deck', 44, 16), width=45, z=-35)
        controller._parts = [core, deck, base]
        top = NailPattern(NailSettings('top', ('deck', 'core', 'base')), 3, 'triangle', 5, True)
        bottom = NailPattern(NailSettings('bottom', ('base', 'core')), 2, 'horizontal', 7, True)
        batch = controller.auto_nail_pallet((top, bottom))
        self.assertEqual(len(batch.intersections), 2)
        self.assertEqual([area.warning for area in batch.intersections], ['', ''])
        self.assertEqual(len(batch.nails), 5)
        self.assertEqual(controller.undo_stack.count(), 1)
        triangle = [nail for nail in controller.nails if nail['ny'] == 1]
        self.assertEqual(len(triangle), 3)
        self.assertAlmostEqual(triangle[0]['x'], 0)
        self.assertLess(triangle[0]['z'], triangle[1]['z'])
        self.assertAlmostEqual(triangle[1]['x'], -triangle[2]['x'])
        self.assertTrue(all(nail['length'] == 48 for nail in triangle))
        self.assertFalse(controller.auto_nail_pallet((top, bottom)).nails)
        controller.undo_stack.undo()
        self.assertFalse(controller.nails)
        controller.undo_stack.redo()
        self.assertEqual(len(controller.nails), 5)

    def test_batch_recognizes_separated_cut_regions_and_rejects_whole_invalid_patterns(self):
        core, base, deck = assembly()
        cut, _ = preview_cut(core, dict(face='Top', mode='rectangle', x=0, y=0, length=24,
                                       width=150, depth=24, diameter=24, angle=0, through=True))
        engine = NailingAssembly([cut, base, deck])
        profile = NailPattern(NailSettings('top', ('deck', 'core', 'base')), 2, 'vertical', 5, True)
        batch = plan_nail_batch(engine, (profile,))
        self.assertEqual(len(batch.intersections), 2)
        self.assertEqual(len(batch.nails), 4)
        self.assertTrue(all(abs(nail.as_dict(deck)['x']) > 12 for nail in batch.nails))
        crowded = plan_nail_batch(engine, (replace(profile, count=30),))
        self.assertEqual(len(crowded.intersections), 2)
        self.assertFalse(crowded.nails)
        self.assertTrue(all(area.warning for area in crowded.intersections))
        bad_triangle = plan_nail_batch(engine, (replace(profile, arrangement='triangle'),))
        self.assertTrue(all('at least three' in area.warning for area in bad_triangle.intersections))

    def test_zone_classification_ignores_fourth_layer_in_both_directions(self):
        parts = [plank(f'l{i}', f'l{i}', (4 - i) * 20, 20, x=x, length=length)
                 for i, x, length in ((1, 0, 360), (2, 0, 320), (3, 30, 190), (4, 70, 70))]
        engine = NailingAssembly(parts)
        for side in ('top', 'bottom'):
            ordered = combinations(engine.layers, side)
            profiles = [NailPattern(NailSettings(side, tuple(layer.id for layer in row)),
                                    2, 'vertical', 4, True, 15) for row in ordered]
            expected = {'top': (2, 1, 0), 'bottom': (0, 1, 0)}[side]
            batch = plan_nail_batch(engine, profiles)
            self.assertEqual(tuple(sum(a.zone[1] == p.settings.layer_ids for a in batch.intersections)
                                   for p in profiles), expected)
            self.assertEqual(len(batch.nails), 2 * sum(expected))
            for nail in batch.nails:
                parent = engine.parts[nail.parent_id]
                world = nail.as_dict(parent)
                x = world['x']
                if side == 'top':
                    self.assertEqual(len(nail.connected_layers), 3 if -65 < x < 125 else 2)
                else:
                    self.assertEqual(len(nail.connected_layers), 3)
            shallow_only = plan_nail_batch(engine, [profiles[0], *(replace(p, enabled=False) for p in profiles[1:])])
            self.assertEqual(len(shallow_only.nails), 2 * expected[0])

    def test_three_layer_pattern_crosses_the_fourth_footprint_without_penetrating_it(self):
        parts = [plank(f'l{i}', f'l{i}', (4 - i) * 20, 20) for i in range(1, 5)]
        engine = NailingAssembly(parts)
        for direction in ('top', 'bottom'):
            profiles = [NailPattern(NailSettings(direction, tuple(layer.id for layer in row)),
                                    1, enabled=True) for row in combinations(engine.layers, direction)]
            batch = plan_nail_batch(engine, profiles)
            self.assertEqual(len(batch.nails), 1)
            nail = batch.nails[0]
            self.assertEqual(nail.connected_layers, profiles[1].settings.layer_ids)
            self.assertEqual(nail.length, 48)
            self.assertEqual(batch.intersections[0].color, '#28ddf3')
            oversized = replace(profiles[1], settings=replace(profiles[1].settings, automatic=False, length=61))
            blocked = plan_nail_batch(engine, [oversized])
            self.assertFalse(blocked.nails)
            self.assertIn('extend past', blocked.intersections[0].warning)

    def test_fourth_layer_under_a_shallow_zone_does_not_change_its_outline(self):
        top = plank('l1', 'l1', 60, 20)
        second = plank('l2', 'l2', 40, 20)
        third = plank('l3', 'l3', 20, 20, x=50, length=40)
        fourth = plank('l4', 'l4', 0, 20, x=-20, length=80)
        profiles = [NailPattern(NailSettings('top', ids), 1, enabled=True)
                    for ids in (('l1', 'l2'), ('l1', 'l2', 'l3'))]
        baseline = plan_nail_batch(NailingAssembly([top, second, third]), profiles)
        with_fourth = plan_nail_batch(NailingAssembly([top, second, third, fourth]), profiles)
        self.assertEqual(with_fourth.intersections, baseline.intersections)
        self.assertEqual([(nail.x, nail.z, nail.length) for nail in baseline.nails],
                         [(nail.x, nail.z, nail.length) for nail in with_fourth.nails])
        self.assertEqual(with_fourth.intersections[0].color, '#45ed65')

    def test_every_requested_material_combination_classifies_independently(self):
        # Separate columns use every requested material mask. The full column
        # also keeps all four layer IDs present in the assembly.
        masks = ('1100', '1101', '1110', '1111', '1010', '1000',
                 '0011', '1011', '0111', '0101')
        expected_top = {0: 'A', 1: 'A', 2: 'B', 3: 'B'}
        expected_bottom = {3: 'B', 6: 'A', 7: 'A', 8: 'B'}
        parts = []
        for index, mask in enumerate(masks):
            for layer, present in enumerate(mask, 1):
                if present == '1':
                    part = plank(f'{index}-l{layer}', f'l{layer}', (4 - layer) * 20, 20,
                                 x=index * 150, length=80)
                    parts.append(replace(part, width=72, angle=9 if layer % 2 == 0 else 0))
        engine = NailingAssembly(parts)
        profiles = [NailPattern(NailSettings(side, tuple(layer.id for layer in row)), 1, enabled=True)
                    for side in ('top', 'bottom') for row in combinations(engine.layers, side)]
        batch = plan_nail_batch(engine, profiles)
        found = {'top': {}, 'bottom': {}}
        for area in batch.intersections:
            side, layers = area.zone
            index = int(area.object_ids[0].split('-')[0])
            self.assertNotIn(index, found[side])
            found[side][index] = 'A' if len(layers) == 2 else 'B'
            self.assertTrue(all(object_id.startswith(f'{index}-') for object_id in area.object_ids))
            self.assertGreater(area.area_mm2, 0)
            self.assertFalse(area.warning)
            self.assertEqual(len(area.nail_positions), 1)
        self.assertEqual(found['top'], expected_top)
        self.assertEqual(found['bottom'], expected_bottom)
        self.assertEqual(len(batch.nails), 8)
        full_column = [n for n in batch.nails if n.parent_id.startswith('3-')]
        self.assertEqual(len(full_column), 2)
        entries = [n.as_dict(engine.parts[n.parent_id]) for n in full_column]
        self.assertNotEqual((entries[0]['x'], entries[0]['z']), (entries[1]['x'], entries[1]['z']))

    def test_bottom_order_uses_lower_surfaces_even_when_top_order_differs(self):
        tall = replace(plank('tall', 'tall', 0, 100), x=-170)
        short = plank('short', 'short', 20, 15)
        middle = plank('middle', 'middle', 35, 20)
        engine = NailingAssembly([short, tall, middle])
        self.assertEqual([layer.id for layer in engine.layers], ['tall', 'middle', 'short'])
        bottom = combinations(engine.layers, 'bottom')
        self.assertEqual([layer.id for layer in bottom[0]], ['tall', 'short'])
        self.assertTrue(engine.allows(NailSettings('bottom', ('tall', 'short'))))
        self.assertFalse(plan_nail_batch(engine, [NailPattern(NailSettings('bottom', ('tall', 'short')),
                                                             enabled=True)]).intersections)

    def test_cut_hole_opens_exclusive_zone_but_partial_recess_does_not(self):
        core, base, deck = assembly()
        profile = NailPattern(NailSettings('top', ('deck', 'core')), 1, enabled=True)
        spec = dict(face='Top', mode='circle', x=0, y=0, length=42, width=42, depth=6,
                    diameter=42, angle=0)
        through, _ = preview_cut(base, dict(spec, through=True))
        pocket, _ = preview_cut(base, dict(spec, through=False))
        batch = plan_nail_batch(NailingAssembly([core, through, deck]), [profile])
        self.assertEqual(len(batch.intersections), 1)
        self.assertEqual(len(batch.nails), 1)
        self.assertAlmostEqual(batch.nails[0].as_dict(deck)['x'], 0, delta=1)
        self.assertFalse(plan_nail_batch(NailingAssembly([core, pocket, deck]), [profile]).intersections)

    def test_reserved_material_inside_an_overlap_leaves_a_nailable_ring(self):
        deck = replace(plank('deck', 'deck', 40, 20, length=160), width=140)
        core = replace(deck, id='core', layer='core', y=30)
        block = replace(core, id='block', layer='lower', y=10, length=126, width=106, kind='block')
        top = NailPattern(NailSettings('top', ('deck', 'core')), 1, enabled=True)
        batch = plan_nail_batch(NailingAssembly([deck, core, block]), [top])
        self.assertEqual(len(batch.intersections), 1)
        self.assertEqual(len(batch.intersections[0].outlines), 2)
        self.assertAlmostEqual(batch.intersections[0].area_mm2, 160 * 140 - 126 * 106)
        self.assertEqual(len(batch.nails), 1)
        point = batch.nails[0].as_dict(deck)
        self.assertTrue(abs(point['x']) >= 67 or abs(point['z']) >= 57)

    def test_opposite_shafts_and_minimum_spacing_are_validated(self):
        parts = [replace(plank('top', 'top', 20, 20, length=16.5), width=16.5),
                 replace(plank('bottom', 'bottom', 0, 20, length=16.5), width=16.5)]
        engine = NailingAssembly(parts)
        top = NailPattern(NailSettings('top', ('top', 'bottom')), 1, enabled=True)
        bottom = NailPattern(NailSettings('bottom', ('bottom', 'top')), 1, enabled=True)
        batch = plan_nail_batch(engine, [top, bottom])
        self.assertEqual(len(batch.nails), 1)
        self.assertTrue(batch.intersections[1].warning)
        wide_parts = [replace(p, length=40, width=40) for p in parts]
        crowded = plan_nail_batch(NailingAssembly(wide_parts), [replace(top, count=2, spacing=35)])
        self.assertFalse(crowded.nails)
        self.assertTrue(crowded.intersections[0].warning)

    def test_opposite_triangles_mirror_in_the_shared_rotated_plan_frame(self):
        upper = replace(plank('upper', 'upper', 20, 20, length=120), width=120, angle=37)
        lower = replace(plank('lower', 'lower', 0, 20, length=120), width=120, angle=-53)
        engine = NailingAssembly([lower, upper])
        top = NailPattern(NailSettings('top', ('upper', 'lower')), 3, 'triangle', enabled=True)
        bottom = NailPattern(NailSettings('bottom', ('lower', 'upper')), 3, 'triangle', enabled=True)
        for orientation in (1, 2):
            source = replace(top, triangle_orientation=orientation)
            batch = plan_nail_batch(engine, [bottom, source])
            self.assertEqual(len(batch.nails), 6)
            self.assertEqual({a.zone[0]: a.triangle_orientation for a in batch.intersections},
                             {'top': orientation, 'bottom': 3 - orientation})
            xy = {1: [], -1: []}
            for nail in batch.nails:
                world = nail.as_dict(engine.parts[nail.parent_id])
                xy[nail.ny].append(rotate_xz(world['x'], world['z'], -upper.angle))
            for (x, z), (opposite_x, opposite_z) in zip(xy[1], xy[-1]):
                self.assertAlmostEqual(x, opposite_x, places=3)
                self.assertAlmostEqual(z, -opposite_z, places=3)
            for (a, b), (c, d) in zip(pairs(xy[1], 2), pairs(xy[-1], 2)):
                self.assertAlmostEqual(hypot(a[0] - b[0], a[1] - b[1]), hypot(c[0] - d[0], c[1] - d[1]), places=3)
        bottom_reference = replace(bottom, triangle_orientation=2, triangle_precedence=3)
        batch = plan_nail_batch(engine, [top, bottom_reference])
        self.assertEqual({a.zone[0]: (a.triangle_orientation, a.triangle_mirrored) for a in batch.intersections},
                         {'top': (1, True), 'bottom': (2, False)})
        independent = plan_nail_batch(engine, [replace(top, reverse_triangle=False), bottom])
        self.assertEqual([a.triangle_orientation for a in independent.intersections], [1, 1])

    def test_disjoint_top_and_bottom_triangles_keep_independent_orientation(self):
        parts = [plank(f'l{i}', f'l{i}', (4 - i) * 20, 20, x=x, length=140)
                 for i, x in ((1, -100), (2, -100), (3, 100), (4, 100))]
        top = NailPattern(NailSettings('top', ('l1', 'l2')), 3, 'triangle', enabled=True)
        bottom = NailPattern(NailSettings('bottom', ('l4', 'l3')), 3, 'triangle', enabled=True)
        batch = plan_nail_batch(NailingAssembly(parts), [top, bottom])
        self.assertEqual(len(batch.nails), 6)
        self.assertEqual([area.triangle_orientation for area in batch.intersections], [1, 1])

    def test_triangle_controls_and_project_roundtrip(self):
        controller = SceneController()
        upper = plank('upper', 'upper', 20, 20)
        lower = plank('lower', 'lower', 0, 20)
        controller._parts = [upper, lower]
        dialog = NailPlacementDialog(controller)
        self.addCleanup(dialog.deleteLater)
        self.assertTrue(dialog.triangle_options.isHidden())
        dialog.count.setValue(3)
        dialog.arrangement.setCurrentIndex(dialog.arrangement.findData('triangle'))
        self.assertFalse(dialog.triangle_options.isHidden())
        self.assertTrue(dialog.reverse_triangle.isChecked())
        dialog.triangle_group.button(2).click()
        dialog.reverse_triangle.setChecked(False)
        self.assertEqual(dialog.profiles['top', ('upper', 'lower')].triangle_orientation, 2)
        dialog.save_settings()
        self.assertTrue(dialog.settings_only)
        controller.set_nail_profiles(dialog.profiles)
        self.assertFalse(controller.nails)
        controller.undo_stack.undo()
        self.assertFalse(controller.nail_profiles)
        controller.undo_stack.redo()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'profile.xml'
            save_pallet_xml(path, controller.parts, nail_patterns=controller.nail_profiles.values())
            reopened = SceneController()
            reopened.load_project(path)
        profile = reopened.nail_profiles['top', ('upper', 'lower')]
        self.assertEqual(profile, dialog.profiles['top', ('upper', 'lower')])
        self.assertEqual(profile.triangle_orientation, 2)
        self.assertFalse(profile.reverse_triangle)
        reopened.undo_stack.undo()
        self.assertFalse(reopened.nail_profiles)
        reopened.undo_stack.redo()
        self.assertEqual(reopened.nail_profiles['top', ('upper', 'lower')], profile)

    def test_zone_selection_updates_opposite_triangle_preview_without_generating(self):
        controller = SceneController()
        controller._parts = [plank('upper', 'upper', 20, 20), plank('lower', 'lower', 0, 20)]
        top_key, bottom_key = ('top', ('upper', 'lower')), ('bottom', ('lower', 'upper'))
        profiles = {key: NailPattern(NailSettings(*key), 3, 'triangle', enabled=True)
                    for key in (top_key, bottom_key)}
        dialog = NailPlacementDialog(controller, profiles=profiles)
        self.addCleanup(dialog.deleteLater)
        dialog.triangle_group.button(2).click()
        dialog.refresh_summary()
        self.assertEqual(dialog.zone_orientations[bottom_key], {1})
        dialog.lists['bottom'].setCurrentRow(0)
        dialog.triangle_group.button(1).click()
        dialog.refresh_summary()
        self.assertEqual(dialog.zone_orientations[top_key], {2})
        dialog.triangle_group.button(2).click()
        dialog.refresh_summary()
        self.assertEqual(dialog.zone_orientations[top_key], {1})
        self.assertFalse(controller.nails)

    def test_head_rim_clears_the_wood_edge_and_small_joints_warn(self):
        upper = replace(plank('upper', 'upper', 22, 22, length=38), width=18)
        lower = replace(upper, id='lower', layer='lower', y=11)
        profile = NailPattern(NailSettings('top', ('upper', 'lower'), head=8),
                              2, 'horizontal', 4, True, 12)
        controller = SceneController()
        controller._parts = [upper, lower]
        plan = controller.plan_nail_batch([profile])
        self.assertEqual(len(plan.nails), 2)
        world = [nail.as_dict(upper) for nail in plan.nails]
        self.assertAlmostEqual(world[0]['x'], -world[1]['x'])
        self.assertAlmostEqual(world[0]['z'], 0)
        self.assertGreaterEqual(world[1]['x'] - world[0]['x'], 12)
        self.assertTrue(all(19 - abs(nail['x']) >= 8 for nail in world))
        self.assertTrue(all(nail['length'] == 30 for nail in world))
        snapshot = controller.nail_plan_state()
        batch = controller.auto_nail_pallet([profile], preview=(snapshot, plan))
        self.assertIs(batch, plan)
        self.assertEqual(controller.nails, world)
        repeat = controller.plan_nail_batch([profile])
        self.assertEqual(repeat.intersections[0].existing_count, 2)
        self.assertFalse(repeat.nails)

        controller._parts = [replace(part, width=14) for part in (upper, lower)]
        rejected = controller.plan_nail_batch([replace(profile, arrangement='vertical')])
        self.assertFalse(rejected.nails)
        self.assertTrue(rejected.intersections[0].warning)

    def test_redesigned_zone_card_checkbox_enables_the_live_plan(self):
        controller = SceneController()
        controller._parts = assembly()
        dialog = NailPlacementDialog(controller)
        self.addCleanup(dialog.deleteLater)
        dialog.show()
        self.addCleanup(dialog.close)
        self.app.processEvents()
        widget = dialog.lists['top']
        item = widget.item(1)
        self.assertEqual(item.checkState(), Qt.CheckState.Unchecked)
        rect = widget.visualItemRect(item)
        QTest.mouseClick(widget.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(rect.left() + 23, rect.center().y()))
        self.assertEqual(item.checkState(), Qt.CheckState.Checked)
        dialog.refresh_summary()
        self.assertTrue(dialog.start_button.isEnabled())

    def test_dialog_2d_profile_updates_with_nail_dimensions_and_head_style(self):
        controller = SceneController()
        controller._parts = assembly()
        dialog = NailPlacementDialog(controller)
        self.addCleanup(dialog.deleteLater)
        preview = dialog.nail_preview
        dialog.automatic.setChecked(False)
        for name, value in (('length', 62), ('diameter', 3.4), ('head', 9), ('head_thickness', 1.7)):
            dialog.fields[name].setValue(value)
        dialog.head_type.setCurrentIndex(dialog.head_type.findData('countersunk'))
        self.assertEqual(preview.specification, (62, 3.4, 9, 1.7, 'countersunk'))
        image = preview.grab().toImage()
        self.assertNotEqual(image.pixelColor(image.width() // 2, (image.height() - 24) // 2),
                            image.pixelColor(0, 0))
        dialog.automatic.setChecked(True)
        dialog.refresh_summary()
        self.assertGreater(preview.specification[0], 0)
        self.assertEqual(preview.specification[0], dialog.fields['length'].value())

    def test_geometry_debug_reports_rejected_polygons_and_physical_ids(self):
        controller = SceneController()
        upper = replace(plank('actual-upper', 'deck', 20, 20, length=10), width=10)
        lower = replace(upper, id='actual-lower', layer='base', y=10)
        controller._parts = [upper, lower]
        dialog = NailPlacementDialog(controller)
        self.addCleanup(dialog.deleteLater)
        dialog.refresh_summary()
        self.assertFalse(dialog.pallet_preview.areas)
        dialog.debug_zones.setChecked(True)
        self.assertEqual(len(dialog.pallet_preview.areas), 1)
        area = dialog.pallet_preview.areas[0]
        self.assertEqual(area['object_ids'], ['actual-upper', 'actual-lower'])
        self.assertAlmostEqual(area['area_mm2'], 100)
        self.assertFalse(area['valid'])
        details = dialog.geometry_details()
        for text in ('Zone A', 'deck, base', 'actual-upper, actual-lower', '100.00', 'Polygon loops', 'Rejected'):
            self.assertIn(text, details)
        self.assertFalse(controller.nails)

    def test_dialog_pallet_preview_tracks_the_selected_combination_and_direction(self):
        controller = SceneController()
        core, _, deck = assembly()
        controller._parts = [core, deck]
        dialog = NailPlacementDialog(controller)
        self.addCleanup(dialog.deleteLater)
        preview = dialog.pallet_preview
        dialog.refresh_summary()
        self.assertEqual(len(preview.pallet), 2)
        self.assertEqual(len(preview.nails), 2)
        self.assertFalse(preview.underside)
        image = preview.grab().toImage()
        self.assertNotEqual(image.pixelColor(image.width() // 2, image.height() // 2),
                            image.pixelColor(0, 0))

        dialog.lists['bottom'].setCurrentRow(0)
        dialog.refresh_summary()
        self.assertTrue(preview.underside)
        self.assertEqual(len(preview.areas), 1)
        self.assertEqual([nail['ny'] for nail in preview.nails], [-1, -1])
        self.assertFalse(dialog.lists['bottom'].item(0).checkState() == Qt.CheckState.Checked)
        self.assertIn('Enable this combination', dialog.pallet_preview_status.text())
        dialog.lists['top'].item(0).setCheckState(Qt.CheckState.Unchecked)
        dialog.lists['bottom'].item(0).setCheckState(Qt.CheckState.Checked)
        dialog.count.setValue(1)
        dialog.refresh_summary()
        self.assertEqual([nail['ny'] for nail in preview.nails], [-1])
        dialog.preview.setChecked(False)
        dialog.refresh_summary()
        self.assertFalse(preview.areas)
        self.assertFalse(preview.nails)
        self.assertFalse(controller.nails)

    def test_dialog_previews_unchecked_three_layer_combination_and_explains_reserved_zone(self):
        controller = SceneController()
        core, base, deck = assembly()
        controller._parts = [core, base, deck]
        dialog = NailPlacementDialog(controller)
        self.addCleanup(dialog.deleteLater)
        dialog.refresh_summary()
        self.assertIn('No exclusive intersections', dialog.pallet_preview_status.text())
        dialog.lists['top'].setCurrentRow(1)
        dialog.refresh_summary()
        item = dialog.lists['top'].item(1)
        self.assertEqual(item.text(), dialog.zone_title(dialog.rows['top'][1]))
        self.assertNotIn('\n', item.text())
        self.assertEqual(len(dialog.pallet_preview.nails), 2)
        self.assertFalse(dialog.start_button.isEnabled())
        self.assertIn('Enable this combination', dialog.pallet_preview_status.text())
        self.assertFalse(controller.nails)

    def test_dialog_edits_enabled_profiles_independently(self):
        controller = SceneController()
        core, base, deck = assembly()
        controller._parts = [core, replace(base, x=-40), replace(deck, x=40)]
        dialog = NailPlacementDialog(controller)
        self.addCleanup(dialog.deleteLater)
        dialog.count.setValue(3)
        dialog.arrangement.setCurrentIndex(dialog.arrangement.findData('triangle'))
        bottom = dialog.lists['bottom']
        bottom.setCurrentRow(0)
        bottom.item(0).setCheckState(Qt.CheckState.Checked)
        dialog.count.setValue(1)
        dialog.margin.setValue(10)
        preview = []
        dialog.previewChanged.connect(lambda batch, visible: preview.append((batch, visible)))
        dialog.refresh_summary()
        self.assertTrue(preview[-1][1])
        self.assertEqual(len(preview[-1][0].intersections), 1)
        dialog.hover_row('top', dialog.lists['top'].item(0))
        dialog.refresh_summary()
        self.assertEqual(preview[-1][0].zone[0], 'top')
        self.assertEqual(dialog.selection[0], 'bottom')
        dialog.hover_zone = None
        dialog.spacing.setValue(12.5)
        dialog.refresh_summary()
        self.assertEqual({area.zone[0] for area in preview[-1][0].intersections}, {'bottom'})
        self.assertEqual(dialog.zone_counts['bottom', ('base', 'core')], (1, 1))
        dialog.start()
        self.assertEqual([(p.count, p.arrangement, p.margin, p.spacing) for p in dialog.result_patterns],
                         [(3, 'triangle', 4, 0), (1, 'vertical', 10, 12.5)])

    def test_dialog_refresh_and_bottom_activation(self):
        viewer = PalletViewer()
        self.addCleanup(viewer.deleteLater)
        self.addCleanup(viewer.close)
        viewer.resize(1100, 740)
        viewer.show()
        viewer.controller._parts = assembly()
        viewer.controller.partsChanged.emit()
        root = viewer.view.rootObject()

        def select_bottom(dialog):
            self.assertFalse(root.property('nailMode'))
            self.assertEqual(dialog.lists['top'].count(), 2)
            viewer.controller._parts.append(plank('extra', 'cap', 90, 12))
            viewer.controller.partsChanged.emit()
            self.assertEqual(dialog.lists['top'].count(), 2)
            self.assertEqual(dialog.lists['bottom'].count(), 2)
            dialog.lists['bottom'].setCurrentRow(1)
            self.assertEqual(dialog.manual_layers.count(), 3)
            dialog.manual_layers.setCurrentIndex(2)
            dialog.start(automatic=False)
            return dialog.result()

        with patch.object(NailPlacementDialog, 'exec', select_bottom):
            viewer.nail_button.click()
        self.assertEqual(root.property('orientation'), 'Bottom')
        self.assertFalse(root.property('showPresentationFloor'))
        self.assertTrue(root.property('nailMode'))
        self.assertEqual(viewer.controller.nailing_settings.layer_ids, ('base', 'core', 'deck', 'cap'))
        viewer.activateWindow()
        QTest.qWait(520)
        viewport = root.findChild(QObject, 'palletScene')

        def bottom_point(x):
            projection = QMetaObject.invokeMethod(viewport, 'mapFrom3DScene', Q_RETURN_ARG(QVector3D),
                                                   Q_ARG(QVector3D, QVector3D(x, 0, 0)))
            return QPoint(round(projection.x()), round(projection.y()))

        point = bottom_point(0)
        QTest.mouseMove(viewer.view, point)
        QTest.qWait(20)
        QTest.mouseClick(viewer.view, Qt.MouseButton.LeftButton, pos=point)
        self.assertEqual(len(viewer.controller.nails), 1)
        self.assertEqual(viewer.controller.nails[0]['ny'], -1)
        second = bottom_point(25)
        QTest.mouseMove(viewer.view, second)
        QTest.qWait(60)
        draft = root.property('nailPlacement')
        draft = draft.toVariant() if hasattr(draft, 'toVariant') else draft
        self.assertTrue(draft)
        self.assertFalse(draft.get('error', ''), draft)
        QTest.mouseClick(viewer.view, Qt.MouseButton.LeftButton, pos=second)
        self.assertEqual(len(viewer.controller.nails), 2, draft)
        QTest.keyClick(viewer.view, Qt.Key.Key_Escape)
        self.assertFalse(root.property('nailMode'))
        self.assertIsNone(viewer.controller.nailing_settings)

    def test_generate_from_dialog_shows_and_clears_batch_preview(self):
        viewer = PalletViewer()
        self.addCleanup(viewer.deleteLater)
        self.addCleanup(viewer.close)
        core, _, deck = assembly()
        viewer.controller._parts = [core, deck]
        viewer.controller.partsChanged.emit()
        root = viewer.view.rootObject()

        def preview_and_generate(dialog):
            preview = root.property('batchNailPreview')
            self.assertEqual(len(preview['areas']), 1)
            self.assertEqual([layer['label'] for layer in preview['layers']], ['L1', 'L2'])
            self.assertEqual(len(preview['nails']), 2)
            self.assertEqual(viewer.top_view.nail_zone_areas, preview['areas'])
            self.assertEqual(len(viewer.top_view.nail_zone_nails), 2)
            dialog.preview.setChecked(False)
            dialog.refresh_summary()
            self.assertEqual(root.property('batchNailPreview')['nails'], [])
            dialog.start()
            return dialog.result()

        with patch.object(NailPlacementDialog, 'exec', preview_and_generate):
            viewer.nail_button.click()
        self.assertFalse(viewer.nail_button.isChecked())
        self.assertFalse(root.property('nailMode'))
        self.assertEqual(root.property('batchNailPreview')['areas'], [])
        self.assertFalse(viewer.top_view.nail_zone_areas)
        self.assertFalse(viewer.top_view_button.isChecked())
        self.assertEqual(len(viewer.controller.nails), 2)
        self.assertEqual(viewer.controller.undo_stack.count(), 1)

    def test_cancel_does_not_activate_tool(self):
        viewer = PalletViewer()
        self.addCleanup(viewer.deleteLater)
        self.addCleanup(viewer.close)
        with patch.object(NailPlacementDialog, 'exec', return_value=QDialog.DialogCode.Rejected):
            viewer.nail_button.click()
        self.assertFalse(viewer.nail_button.isChecked())
        self.assertFalse(viewer.view.rootObject().property('nailMode'))
