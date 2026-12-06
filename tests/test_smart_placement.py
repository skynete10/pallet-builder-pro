import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.core.xml_pallet import load_pallet_xml, save_pallet_xml
from src.geometry.positioning.smart_placement import SmartPlacementEngine
from src.models.pallet import Component
from src.rendering.viewer_3d import PalletViewer


def part(identifier, *, x=0, z=0, y=10, length=300, width=80, height=20, layer='base', angle=0):
    return Component(identifier, identifier, 'board', length, width, height, x, y, z, layer=layer, angle=angle)


class SmartPlacementEngineTests(unittest.TestCase):
    def test_snaps_into_existing_layer_and_respects_tolerance(self):
        engine = SmartPlacementEngine([
            part('support', width=200),
            part('front', z=-65, y=30, width=60, layer='deck'),
            part('back', z=65, y=30, width=60, layer='deck'),
        ])
        options = dict(hit_id='front', target_id='front', tolerance=15)
        origin, direction = (8, 200, 8), (0, -1, 0)
        choices = engine.solve(origin, direction, (180, 50, 20), 0, **options)
        self.assertGreater(len(choices), 1)
        chosen = choices[0]
        self.assertEqual(chosen.status, 'valid')
        self.assertEqual((chosen.surface.layer, chosen.board.y), ('deck', 30))
        self.assertEqual(chosen.support_ids, ('support',))
        self.assertLessEqual(abs(chosen.board.z - origin[2]), 15)
        self.assertEqual(dict(engine.nearest_gaps(chosen)), {'Front': 20, 'Back': 0})
        manual = engine.solve(origin, direction, (180, 50, 20), 0, snap=False, **options)
        self.assertEqual((manual[0].board.x, manual[0].board.z), (8, 8))
        automatic = engine.solve(origin, direction, (180, 50, 20), 0, hit_id='front', tolerance=15)
        self.assertEqual(automatic[0].surface.layer, 'deck')

    def test_rotated_support_and_explicit_boundary_overhang(self):
        engine = SmartPlacementEngine([part('support', width=120, angle=35)])
        choices = engine.solve((0, 200, 0), (0, -1, 0), (150, 60, 17), 35,
                               hit_id='support', offsets=(15, 20, 0, 0))
        placement = choices[0]
        self.assertEqual(placement.status, 'valid')
        self.assertEqual(placement.board.angle, 35)
        self.assertAlmostEqual(placement.surface.bounds.left, engine.extents['support'].left - 15)
        self.assertAlmostEqual(placement.board.y - 8.5, 20)

    def test_active_layer_rejects_intersections_and_unsupported_drop(self):
        engine = SmartPlacementEngine([part('support'), part('deck', y=30, layer='deck')])
        direction = (0, -1, 0)
        for origin, reason in (((0, 200, 0), 'Board overlaps an existing object.'),
                               ((0, 200, 110), 'No supporting surface at this position.')):
            placements = engine.solve(origin, direction, (150, 35, 17), 0,
                                      target_id='deck', hit_id='deck', snap=False)
            self.assertEqual(placements[0].status, 'invalid')
            self.assertEqual(placements[0].reason, reason)

    def test_overhang_with_limited_physical_contact_is_yellow(self):
        engine = SmartPlacementEngine([part('support')])
        result = engine.solve((0, 200, 55), (0, -1, 0), (160, 50, 17), 0,
                              hit_id='support', snap=False, tolerance=0)[0]
        self.assertEqual(result.status, 'warning')
        self.assertEqual(result.support_ids, ('support',))
        self.assertAlmostEqual(result.board.y - result.board.thickness / 2, 20)

    def test_side_view_uses_the_raycast_hit_when_ray_is_parallel_to_layer(self):
        engine = SmartPlacementEngine([part('support')])
        placement = engine.solve((0, 10, 500), (0, 0, -1), (160, 35, 17), 0,
                                 hit_id='support', hit_point=(0, 10, 40))[0]
        self.assertTrue(placement.valid)
        self.assertEqual(placement.surface.base, 20)


class SmartPlacementViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_pointer_keyboard_drop_and_xml(self):
        viewer = PalletViewer()
        self.addCleanup(viewer.deleteLater)
        self.addCleanup(viewer.close)
        viewer.resize(1100, 750)
        viewer.show()
        controller = viewer.controller
        controller._parts = [part('base', length=500, width=360)]
        controller.partsChanged.emit()
        viewer.custom_panel.layer_length.setValue(180)
        viewer.custom_panel.layer_width.setValue(60)
        viewer.custom_panel.layer_height.setValue(17)
        root = viewer.view.rootObject()
        root.orient('Top')
        viewer.toolbar.drag_board_button.click()
        QTest.qWait(200)
        point = QPoint(viewer.view.width() // 2 + 6, viewer.view.height() // 2 + 5)
        QTest.mouseMove(viewer.view, point)
        QTest.qWait(30)
        self.assertTrue(viewer.smart_candidates)
        QTest.keyClick(viewer.view, Qt.Key.Key_R)
        self.assertEqual(viewer.smart_candidates[0].board.angle, 90)
        self.assertGreater(len(viewer.smart_candidates), 1)
        QTest.keyClick(viewer.view, Qt.Key.Key_Tab)
        self.assertEqual(viewer.smart_index, 1)
        QTest.keyPress(viewer.view, Qt.Key.Key_Shift)
        self.assertTrue(viewer.smart_manual)
        QTest.keyRelease(viewer.view, Qt.Key.Key_Shift)
        self.assertFalse(viewer.smart_manual)
        QTest.keyClick(viewer.view, Qt.Key.Key_Tab)
        preview = viewer.smart_candidates[viewer.smart_index].board
        before = controller.parts
        QTest.mouseClick(viewer.view, Qt.MouseButton.LeftButton, pos=point)
        self.assertFalse(viewer.toolbar.drag_board_button.isChecked())
        self.assertEqual(len(controller.parts), 2)
        board = controller._parts[-1]
        self.assertEqual((board.x, board.y, board.z, board.angle), (preview.x, preview.y, preview.z, 90))
        self.assertEqual((board.length, board.width, board.thickness), (180, 60, 17))
        self.assertEqual(controller.parts[:1], before)
        self.assertNotEqual(board.layer, 'base')
        controller.undo_stack.undo()
        self.assertEqual(controller.parts, before)
        controller.undo_stack.redo()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'smart-board.xml'
            save_pallet_xml(path, controller.parts)
            loaded = load_pallet_xml(path)
        self.assertEqual((loaded[-1].layer, loaded[-1].angle), (board.layer, 90))

        viewer.add_to_current_layer('base')
        viewer.toolbar.drag_board_button.click()
        QTest.qWait(200)
        point = viewer.view.rect().center()
        QTest.mouseMove(viewer.view, point)
        QTest.qWait(30)
        self.assertTrue(viewer.smart_candidates and not viewer.smart_candidates[0].valid)
        QTest.mouseClick(viewer.view, Qt.MouseButton.LeftButton, pos=point)
        self.assertEqual(len(controller.parts), 2)
        self.assertTrue(viewer.toolbar.drag_board_button.isChecked())
        QTest.keyClick(viewer.view, Qt.Key.Key_Escape)
        self.assertFalse(viewer.toolbar.drag_board_button.isChecked())
