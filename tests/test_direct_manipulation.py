import tempfile
import unittest
from dataclasses import replace
from math import cos, radians, sin
from pathlib import Path

from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.controllers.scene_controller import SceneController
from src.core.xml_pallet import save_pallet_xml
from src.geometry.positioning.smart_placement import SmartPlacementEngine
from src.geometry.planar import rotate_xz
from src.models.pallet import Component
from src.rendering.viewer_3d import PalletViewer
from src.ui.component_editor import ComponentEditor


def component(identifier, x, z=0, y=10, *, length=110, width=65, kind='board', layer='source'):
    return Component(identifier, identifier, kind, length, width, 20, x, y, z,
                     layer=layer, material='solid', color='#cc4422')


class DirectManipulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_board_position_fields_use_projected_edges_from_pallet_origin(self):
        controller = SceneController()
        corner = component('corner', -150, z=100, length=60, width=80)
        rotated = replace(component('rotated', 20, z=30, length=100, width=30), angle=90)
        controller._parts = [corner, rotated]
        editor = ComponentEditor(controller)
        self.addCleanup(editor.deleteLater)

        controller.select('corner')
        self.assertEqual([field.value() for field in editor.position_fields.values()], [0, 0])
        controller.select('rotated')
        self.assertEqual([field.value() for field in editor.position_fields.values()], [185, 60])
        editor.position_fields['x'].setValue(200)
        editor.position_fields['z'].setValue(75)
        self.assertAlmostEqual(controller.selectedPart['x'], 35)
        self.assertAlmostEqual(controller.selectedPart['z'], 15)
        controller.undo_stack.undo()
        self.assertEqual(editor.position_fields['z'].value(), 60)

    def test_3d_origin_marker_matches_selected_board_coordinates(self):
        viewer = PalletViewer()
        self.addCleanup(viewer.deleteLater)
        corner = component('corner', -150, z=100, length=60, width=80)
        viewer.controller._parts = [corner]
        viewer.controller.partsChanged.emit()
        viewer.controller.select('corner')
        marker = viewer.view.rootObject().findChild(QObject, 'palletOriginMarker')
        self.assertEqual(marker.property('origin').toTuple(), (-180, 0, 140))
        self.assertEqual([field.value() for field in viewer.component_editor.position_fields.values()], [0, 0])
        viewer.controller._parts = [replace(corner, x=-200, z=120)]
        viewer.controller.partsChanged.emit()
        self.assertEqual(marker.property('origin').toTuple(), (-230, 0, 160))

    def test_rigid_group_moves_to_support_rotates_and_keeps_identity(self):
        controller = SceneController()
        a = component('a', -80, kind='block')
        b = component('b', 80, kind='stringer')
        support = component('support', 350, length=250, width=400, layer='base')
        controller._parts = [a, b, support]
        controller.select('a')
        controller.toggleSelection('b')
        before = controller.parts
        engine = SmartPlacementEngine([support], floor=0)
        placement = engine.solve_move((a, b), (350, 600, 0), (0, -1, 0), 90,
                                      hit_id='support', snap=False)[0]
        self.assertTrue(placement.valid, placement.reason)
        self.assertEqual(placement.support_ids, ('support',))
        self.assertTrue(controller.commit_smart_move(placement))
        self.assertEqual(controller.undo_stack.count(), 1)
        self.assertEqual(set(controller.selectedIds), {'a', 'b'})
        after = controller.parts
        self.assertEqual(after[-1], before[-1])
        self.assertEqual([record['id'] for record in after[:2]], ['a', 'b'])
        for record, original, z in zip(after, (a, b), (-80, 80)):
            self.assertEqual((record['x'], record['y'], record['z'], record['angle']), (350, 30, z, 90))
            self.assertEqual((record['kind'], record['length'], record['width'], record['material'], record['color']),
                             (original.kind, original.length, original.width, original.material, original.color))
        controller.undo_stack.undo()
        self.assertEqual(controller.parts, before)
        controller.undo_stack.redo()
        self.assertEqual(controller.parts, after)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'moved.xml'
            save_pallet_xml(path, after)
            project = SceneController()
            project.load_project(path)
        reloaded = {p['id']: p for p in project.parts}
        for original in after:
            for field in ('x', 'y', 'z', 'angle', 'layer', 'material'):
                self.assertEqual(reloaded[original['id']][field], original[field])

    def test_axis_constraints_reject_floating_and_stationary_dependents(self):
        moving = component('moving', 0)
        above = component('above', 0, y=30, layer='top')
        engine = SmartPlacementEngine([above], floor=0)
        dependents = engine.move_dependents((moving,))
        placement = engine.solve_move((moving,), (0, 100, 0), (0, -1, 0), 0,
                                      axis='x', distance=150, snap=False, dependents=dependents)[0]
        self.assertFalse(placement.valid)
        self.assertEqual(placement.objects[0].z, moving.z)
        self.assertIn('unsupported', placement.reason)
        floating = SmartPlacementEngine([], floor=0).solve_move(
            (moving,), (0, 100, 0), (0, -1, 0), 0, axis='y', distance=40, snap=False)[0]
        self.assertFalse(floating.valid)

    def test_drop_reuses_existing_destination_layer(self):
        controller = SceneController()
        moving = component('moving', -250)
        support = component('support', 250, length=300, width=360, layer='base')
        deck = [component('front', 250, -120, y=30, layer='deck'),
                component('back', 250, 120, y=30, layer='deck')]
        controller._parts = [moving, support, *deck]
        engine = SmartPlacementEngine([support, *deck], floor=0)
        result = engine.solve_move([moving], (250, 500, 0), (0, -1, 0), 0,
                                   hit_id='support', snap=False)[0]
        self.assertTrue(controller.commit_smart_move(result))
        self.assertEqual((controller._parts[0].id, controller._parts[0].layer), ('moving', 'deck'))
        self.assertEqual(controller._parts[1:], [support, *deck])

    def test_resize_local_edges_and_snap_without_moving_neighbors(self):
        controller = SceneController()
        original = replace(component('moving', 20, 35), angle=37)
        controller._parts = [original]
        engine = SmartPlacementEngine([], floor=0)
        for handle, distance, length, width, shift in (
                ('resize-left', -30, 140, 65, (-15, 0)), ('resize-right', 20, 130, 65, (10, 0)),
                ('resize-front', -20, 110, 85, (0, -10)), ('resize-back', 35, 110, 100, (0, 17.5))):
            with self.subTest(handle=handle):
                result = engine.solve_resize(original, handle, distance, snap=False)[0]
                self.assertTrue(result.valid)
                draft = result.board
                self.assertEqual((draft.length, draft.width, draft.thickness, draft.angle), (length, width, 20, 37))
                dx, dz = rotate_xz(*shift, 37)
                self.assertAlmostEqual(draft.x, original.x + dx)
                self.assertAlmostEqual(draft.z, original.z + dz)
        support = component('support', 0, length=200, width=180, layer='base')
        original = replace(component('moving', 0, y=30), length=100)
        controller._parts = [original, support]
        engine = SmartPlacementEngine([support], floor=0)
        result = engine.solve_resize(original, 'resize-right', 65, offsets=(0, 17, 0, 0), tolerance=5)[0]
        self.assertTrue(controller.commit_smart_move(result, transform='resize'))
        moved = controller._parts[0]
        self.assertAlmostEqual(moved.x + moved.length / 2, 117)
        self.assertAlmostEqual(moved.x - moved.length / 2, -50)
        self.assertEqual((moved.id, moved.layer, moved.thickness, controller._parts[1]),
                         (original.id, original.layer, original.thickness, support))
        controller.undo_stack.undo()
        self.assertEqual(controller._parts, [original, support])
        self.assertFalse(engine.solve_resize(original, 'resize-right', -101, snap=False)[0].valid)
        neighbor = component('neighbor', 100, y=30, length=50)
        blocked = SmartPlacementEngine([support, neighbor], floor=0).solve_resize(
            original, 'resize-right', 65, snap=False)[0]
        self.assertFalse(blocked.valid)
        self.assertIn('overlaps', blocked.reason)

    def test_mouse_resize_and_rotation_preview_synchronize_and_cancel(self):
        viewer = PalletViewer()
        self.addCleanup(viewer.deleteLater)
        self.addCleanup(viewer.close)
        viewer.resize(1150, 760)
        viewer.show()
        controller = viewer.controller
        original = component('moving', 0, length=280, width=140)
        controller._parts = [original]
        controller.partsChanged.emit()
        root = viewer.view.rootObject()
        root.orient('Top')
        controller.select('moving')
        viewer.view.setFocus()
        QTest.qWait(550)
        gizmo = root.findChild(QObject, 'transformGizmo')

        def variant(value):
            return value.toVariant() if hasattr(value, 'toVariant') else value

        right = variant(gizmo.resizeInfo('resize-right'))
        start = QPoint(round(right['px']) + 2, round(right['py']) + 2)
        end = start + QPoint(round(33 * right['x']), round(33 * right['y']))
        self.assertEqual(gizmo.handleAt(start.x()-2, start.y()-2), 'resize-right')
        QTest.mousePress(viewer.view, Qt.MouseButton.LeftButton, pos=start)
        self.assertEqual(viewer.view.cursor().shape(), Qt.CursorShape.SizeHorCursor)
        QTest.mouseMove(viewer.view, end)
        QTest.qWait(35)
        draft = viewer.smart_candidates[0].board
        self.assertGreater(draft.length, original.length)
        self.assertEqual(controller.selectedPart['length'], original.length)
        self.assertAlmostEqual(draft.x - draft.length / 2, -original.length / 2)
        self.assertAlmostEqual(viewer.component_editor.fields['length'].value(), draft.length, places=1)
        self.assertEqual(viewer.top_view.transform_preview['moving']['length'], draft.length)
        QTest.mouseRelease(viewer.view, Qt.MouseButton.LeftButton, pos=end)
        self.assertAlmostEqual(controller.selectedPart['length'], draft.length)
        self.assertEqual(controller.undo_stack.count(), 1)
        controller.undo_stack.undo()
        self.assertEqual(controller.selectedPart['length'], original.length)

        handle = variant(gizmo.rotationPosition())
        center = gizmo.projectedCenter()
        dx, dy = handle['x'] - center.x(), handle['y'] - center.y()
        angle = radians(42)
        start = QPoint(round(handle['x']) + 2, round(handle['y']) + 2)
        end = QPoint(round(center.x()+dx*cos(angle)-dy*sin(angle))+2,
                     round(center.y()+dx*sin(angle)+dy*cos(angle))+2)
        self.assertEqual(gizmo.handleAt(start.x()-2, start.y()-2), 'arc')
        QTest.mousePress(viewer.view, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(viewer.view, end)
        QTest.qWait(35)
        self.assertEqual(viewer.smart_candidates[0].board.angle, 45)
        QTest.keyPress(viewer.view, Qt.Key.Key_Alt)
        self.assertAlmostEqual(viewer.smart_candidates[0].board.angle, 42, delta=1.5)
        QTest.keyClick(viewer.view, Qt.Key.Key_Escape)
        QTest.keyRelease(viewer.view, Qt.Key.Key_Alt)
        QTest.mouseRelease(viewer.view, Qt.MouseButton.LeftButton, pos=end)
        self.assertEqual(controller.selectedPart['angle'], 0)
        self.assertFalse(viewer.top_view.transform_preview)
        QTest.mousePress(viewer.view, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(viewer.view, end)
        QTest.qWait(35)
        QTest.mouseRelease(viewer.view, Qt.MouseButton.LeftButton, pos=end)
        self.assertEqual(controller.selectedPart['angle'], 45)
        self.assertFalse(viewer.component_editor.transform_preview)

    def test_gizmo_drag_keyboard_rotation_cancel_and_empty_camera_navigation(self):
        viewer = PalletViewer()
        self.addCleanup(viewer.deleteLater)
        self.addCleanup(viewer.close)
        viewer.resize(1100, 750)
        viewer.show()
        controller = viewer.controller
        controller._parts = [component('moving', -150), component('fixed', 150)]
        controller.partsChanged.emit()
        root = viewer.view.rootObject()
        root.orient('Top')
        controller.select('moving')
        viewer.view.setFocus()
        QTest.qWait(400)
        gizmo = root.findChild(QObject, 'transformGizmo')

        def center():
            point = gizmo.projectedCenter()
            return QPoint(round(point.x()) + 2, round(point.y()) + 2)

        initial = controller.parts
        direction = gizmo.axisInfo('x')
        axis = direction.toVariant() if hasattr(direction, 'toVariant') else direction
        handle = center() + QPoint(round(axis['x'] * 57), round(axis['y'] * 57))
        self.assertEqual(gizmo.handleAt(handle.x() - 2, handle.y() - 2), 'x')
        QTest.mousePress(viewer.view, Qt.MouseButton.LeftButton, pos=handle)
        end = handle + QPoint(round(-60 * axis['x'] - 22 * axis['y']),
                             round(-60 * axis['y'] + 22 * axis['x']))
        QTest.mouseMove(viewer.view, end)
        QTest.qWait(35)
        self.assertEqual(controller.parts, initial)
        self.assertTrue(viewer.moving_parts)
        self.assertEqual(viewer.move_axis, 'x')
        QTest.keyPress(viewer.view, Qt.Key.Key_Alt)
        self.assertTrue(viewer.move_manual)
        QTest.keyRelease(viewer.view, Qt.Key.Key_Alt)
        QTest.mouseRelease(viewer.view, Qt.MouseButton.LeftButton, pos=end)
        self.assertLess(controller.selectedPart['x'], initial[0]['x'])
        self.assertEqual(controller.selectedPart['z'], initial[0]['z'])
        self.assertEqual(controller.parts[1], initial[1])

        QTest.keyClick(viewer.view, Qt.Key.Key_R, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(viewer.smart_candidates[0].objects[0].angle, 270)
        QTest.keyClick(viewer.view, Qt.Key.Key_Escape)
        self.assertEqual(controller.selectedPart['angle'], 0)
        QTest.keyClick(viewer.view, Qt.Key.Key_R)
        QTest.mouseClick(viewer.view, Qt.MouseButton.LeftButton, pos=center())
        self.assertEqual(controller.selectedPart['angle'], 90)
        self.assertEqual(controller.undo_stack.count(), 2)

        position = center()
        wheel = QWheelEvent(QPointF(position), QPointF(viewer.view.mapToGlobal(position)),
                            QPoint(), QPoint(0, 120), Qt.MouseButton.NoButton,
                            Qt.KeyboardModifier.ShiftModifier, Qt.ScrollPhase.NoScrollPhase, False)
        QApplication.sendEvent(viewer.view, wheel)
        self.assertEqual(viewer.smart_candidates[0].objects[0].angle, 95)
        QTest.keyClick(viewer.view, Qt.Key.Key_Escape)

        # Leave the selected object's handles and verify an empty-space drag still orbits.
        blank = QPoint(viewer.view.width() - 75, viewer.view.height() - 110)
        yaw = root.property('yaw')
        QTest.mousePress(viewer.view, Qt.MouseButton.LeftButton, pos=blank)
        QTest.mouseMove(viewer.view, blank + QPoint(25, 0))
        QTest.mouseRelease(viewer.view, Qt.MouseButton.LeftButton, pos=blank + QPoint(25, 0))
        self.assertNotEqual(root.property('yaw'), yaw)
