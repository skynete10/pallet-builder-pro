from dataclasses import replace
import json
from math import pi
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMenu

from src.controllers.scene_controller import SceneController
from src.core.xml_pallet import save_pallet_xml
from src.geometry.cutting import dimensions, preview_cut, solid_for, volume, world_bounds
from src.geometry.positioning.smart_placement import Bounds, SmartPlacementEngine, Surface
from src.models.pallet import Component
from src.rendering.cut_drawing import cut_paths
from src.rendering.viewer_3d import PalletViewer
from src.ui.cutting_dialog import CutObjectDialog


def board():
    return Component('board', 'Test board', 'board', 100, 40, 20, 37, 10, -20,
                     angle=23, layer='deck', material='solid', color='#aa713a')


def cut_spec(**changes):
    return dict(dict(face='Top', mode='rectangle', x=0, y=0, length=20, width=10, depth=5,
                     diameter=12, angle=0, through=True, side='both', sx=1, sy=1, points=[]), **changes)


class CutObjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_real_hole_recess_and_collision(self):
        original = replace(board(), angle=0)
        cut, removed = preview_cut(original, cut_spec(mode='circle'))
        self.assertAlmostEqual(removed.Volume(), pi * 6**2 * 20, places=3)
        path, _ = cut_paths(cut.cut_data, dimensions(cut), 'Top')
        self.assertTrue(path.contains(QPointF(-20, 0)))
        self.assertFalse(path.contains(QPointF()))
        engine = SmartPlacementEngine([cut])
        hole = Component('probe', 'Probe', 'block', 6, 6, 20, cut.x, cut.y, cut.z, layer='deck')
        surface = Surface(engine.floor, Bounds.of(cut), 'deck', 'deck', 0)
        self.assertTrue(engine.evaluate(hole, surface, [cut], []).valid)
        self.assertFalse(engine.evaluate(replace(hole, x=hole.x + 20), surface, [cut], []).valid)
        pocketed, pocket = preview_cut(cut, cut_spec(x=22, through=False))
        self.assertAlmostEqual(pocket.Volume(), 20 * 10 * 5, places=3)
        path, recess = cut_paths(pocketed.cut_data, dimensions(pocketed), 'Top')
        self.assertTrue(path.contains(QPointF(22, 0)))
        self.assertTrue(recess.contains(QPointF(22, 0)))
        self.assertAlmostEqual(volume(pocketed.cut_data, dimensions(pocketed)), 80000 - removed.Volume() - 1000)
        pocket_engine = SmartPlacementEngine([pocketed])
        center_x = pocketed.x + 22
        placements = pocket_engine.solve((center_x, 300, pocketed.z), (0, -1, 0), (5, 5, 3), 0,
                                         hit_id=pocketed.id, hit_point=(center_x, 15, pocketed.z), snap=False)
        self.assertTrue(placements[0].valid)
        self.assertEqual(placements[0].surface.base, 15)

    def test_cut_tools_validate_and_create_closed_solids(self):
        original = board()
        triangle = [(-.5, -.5), (.5, -.5), (0, .5)]
        for spec in (cut_spec(mode='polygon', points=triangle), cut_spec(mode='freehand', points=triangle, angle=27),
                     cut_spec(mode='corner', x=-50, y=-20), cut_spec(mode='notch', x=-50),
                     cut_spec(mode='notch', x=-50, points=triangle), cut_spec(mode='angled', angle=37),
                     cut_spec(face='Right', mode='circle', through=False)):
            with self.subTest(mode=spec['mode'], face=spec['face']):
                cut, removed = preview_cut(original, spec)
                self.assertGreater(removed.Volume(), 0)
                self.assertTrue(solid_for(cut.cut_data, dimensions(cut)).isValid())
        split, _ = preview_cut(original, cut_spec(mode='straight', angle=90, width=2))
        self.assertEqual(len(solid_for(split.cut_data, dimensions(split)).Solids()), 2)
        trim, _ = preview_cut(original, cut_spec(mode='straight', angle=90, side='left'))
        self.assertAlmostEqual(trim.length, 50)
        with self.assertRaisesRegex(ValueError, 'crosses itself'):
            preview_cut(original, cut_spec(mode='polygon', points=[(-.5, -.5), (.5, .5), (-.5, .5), (.5, -.5)]))
        with self.assertRaisesRegex(ValueError, 'depth'):
            preview_cut(original, cut_spec(through=False, depth=100))
        with self.assertRaisesRegex(ValueError, 'entire object'):
            preview_cut(original, cut_spec(length=200, width=100))

    def test_project_round_trip_after_trim_resize_and_rotation(self):
        original = board()
        trim, _ = preview_cut(original, cut_spec(mode='straight', angle=90, side='left'))
        trim, _ = preview_cut(trim, cut_spec(mode='circle', x=25))
        changed = replace(trim, length=70, width=45, x=112, z=42, angle=78)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cut.xml'
            save_pallet_xml(path, [changed.as_dict()])
            self.assertEqual(path.read_text(encoding='utf-8').count('<cut>'), 2)
            controller = SceneController()
            controller.load_project(path)
        loaded = controller._parts[0]
        self.assertEqual((loaded.id, loaded.layer, loaded.angle, loaded.material), ('board', 'deck', 78, 'solid'))
        self.assertAlmostEqual(loaded.x, 112)
        self.assertAlmostEqual(loaded.z, 42)
        self.assertEqual(loaded.length, 70)
        self.assertEqual(json.loads(loaded.cut_data), json.loads(changed.cut_data))
        for actual, expected in zip(world_bounds(loaded), world_bounds(changed)):
            for a, b in zip(actual, expected):
                self.assertAlmostEqual(a, b)
        self.assertTrue(solid_for(loaded.cut_data, dimensions(loaded)).isValid())
        identifier = controller.duplicate(loaded.id)
        self.assertNotEqual(identifier, loaded.id)
        self.assertEqual(controller._parts[-1].cut_data, loaded.cut_data)
        controller.select(loaded.id)
        controller.copy_selection()
        controller.paste_selection()
        self.assertEqual(len({part.id for part in controller._parts}), 3)
        self.assertTrue(all(part.cut_data == loaded.cut_data for part in controller._parts))

    def test_context_editor_preview_undo_and_apply(self):
        viewer = PalletViewer()
        self.addCleanup(viewer.deleteLater)
        self.addCleanup(viewer.close)
        original = board()
        viewer.controller._parts = [original]
        viewer.controller.partsChanged.emit()

        class CutMenu(QMenu):
            def exec(self, _position):
                action = next(action for action in self.actions() if action.text() == 'Cut Object')
                self_test.assertFalse(action.icon().isNull())
                return action

        self_test = self

        def use_editor(dialog):
            self.assertIsNotNone(dialog.preview.rootObject(), dialog.preview.errors())
            dialog.show()
            QTest.qWait(25)
            start = dialog.drawing.screen_point((-28, -10)).toPoint()
            end = dialog.drawing.screen_point((-10, 5)).toPoint()
            QTest.mousePress(dialog.drawing, Qt.MouseButton.LeftButton, pos=start)
            QTest.mouseMove(dialog.drawing, end)
            QTest.mouseRelease(dialog.drawing, Qt.MouseButton.LeftButton, pos=end)
            dialog.update_preview()
            self.assertIsNotNone(dialog.draft_result, dialog.status.text())
            self.assertEqual(viewer.controller._parts, [original])
            dialog.add_cut()
            dialog.step(-1)
            self.assertFalse(dialog.current.cut_data)
            dialog.step(1)
            self.assertTrue(dialog.current.cut_data)
            dialog.choose_tool('circle')
            dialog.view_mode.setCurrentIndex(dialog.view_mode.findData('Top'))
            dialog.draw_in_3d.setChecked(True)
            point = dialog.preview.rect().center() + QPoint(42, 0)
            QTest.mousePress(dialog.preview, Qt.MouseButton.LeftButton, pos=point)
            QTest.mouseMove(dialog.preview, point + QPoint(10, 0))
            QTest.mouseRelease(dialog.preview, Qt.MouseButton.LeftButton, pos=point + QPoint(10, 0))
            dialog.apply_cut()
            return dialog.result()

        with patch('src.rendering.viewer_3d.QMenu', CutMenu), patch.object(CutObjectDialog, 'exec', use_editor):
            viewer.show_layer_context_menu('board')
        cut = viewer.controller._parts[0]
        self.assertEqual(len(json.loads(cut.cut_data)['operations']), 2)
        self.assertEqual((cut.id, cut.x, cut.y, cut.z, cut.angle, cut.layer),
                         (original.id, original.x, original.y, original.z, original.angle, original.layer))
        self.assertEqual(viewer.controller.undo_stack.count(), 1)
        viewer.controller.undo_stack.undo()
        self.assertEqual(viewer.controller._parts, [original])
        viewer.controller.undo_stack.redo()
        self.assertEqual(viewer.controller._parts, [cut])
