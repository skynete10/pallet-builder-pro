import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMenu
from src.ui.nail_settings import NailPlacementDialog

from src.core.nails import Nail
from src.core.xml_pallet import load_pallet_xml, save_pallet_xml
from src.geometry.planar import overlap_plan
from src.models.pallet import Component
from src.rendering.viewer_3d import PalletViewer


class AddToCurrentLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.viewer = PalletViewer()
        self.addCleanup(self.viewer.deleteLater)
        self.addCleanup(self.viewer.close)
        self.controller = self.viewer.controller
        self.panel = self.viewer.custom_panel
        self.controller._parts = [
            Component('left', 'Left board', 'board', 200, 30, 20, 0, 30, -85, layer='custom-deck'),
            Component('right', 'Right block', 'block', 200, 30, 25, 0, 32.5, 85, layer='custom-deck'),
            Component('upper', 'Upper board', 'board', 200, 30, 10, 0, 55, -85, layer='custom-deck'),
            Component('other', 'Other board', 'board', 20, 20, 20, 110, 30, 0, layer='other'),
            Component('support', 'Support', 'stringer', 240, 40, 20, 0, 10, 0, layer='supports'),
        ]
        self.controller.partsChanged.emit()

    def enter_mode(self):
        class ChooseAddMenu(QMenu):
            def exec(self, _position):
                return next(action for action in self.actions() if action.text() == 'Add to current layer')

        with patch('src.rendering.viewer_3d.QMenu', ChooseAddMenu):
            self.viewer.view.rootObject().objectContextMenuRequested.emit('left')

    def configure(self, index, count=2, length=30, width=10, height=12, angle=0):
        self.panel.layer_types.button(index).click()
        self.panel.layer_length.setValue(length)
        self.panel.layer_width.setValue(width)
        self.panel.layer_height.setValue(height)
        self.panel.layer_blocks.setValue(count)
        self.panel.layer_orientation.setCurrentIndex(self.panel.layer_orientation.findData('custom'))
        self.panel.layer_orientation_angle.setValue(angle)

    def test_edit_nails_context_action_opens_existing_nail_settings(self):
        class ChooseEditNailsMenu(QMenu):
            def exec(self, _position):
                return next(action for action in self.actions() if action.text() == 'Edit Nails')

        with (patch('src.rendering.viewer_3d.QMenu', ChooseEditNailsMenu),
              patch.object(NailPlacementDialog, 'exec', return_value=QDialog.DialogCode.Rejected) as opened):
            self.viewer.view.rootObject().objectContextMenuRequested.emit('left')
        opened.assert_called_once()
        self.assertFalse(self.viewer.nail_button.isChecked())
        self.assertFalse(self.controller.nails)

    def test_red_context_action_deletes_only_the_hit_layer_and_undo_restores_nails(self):
        self.controller._nails = [
            Nail('attached', 'left', 0, .5, 0, 0, 1, 0),
            Nail('crossing', 'upper', 0, .5, 0, 0, 1, 0,
                 length=32, depth=32, connected_layers=('custom-deck',)),
            Nail('unrelated', 'other', 0, .5, 0, 0, 1, 0),
        ]
        original_parts = self.controller.parts
        original_nails = self.controller.nails

        class ChooseDeleteMenu(QMenu):
            def exec(menu, _position):
                action = next(action for action in menu.actions() if action.text() == 'Delete current layer')
                button = action.defaultWidget()
                self.assertIn('#bd4d60', button.styleSheet())
                button.click()
                return None

        with patch('src.rendering.viewer_3d.QMenu', ChooseDeleteMenu):
            self.viewer.view.rootObject().objectContextMenuRequested.emit('left')
        self.assertEqual([part['id'] for part in self.controller.parts], ['upper', 'other', 'support'])
        self.assertEqual([nail['id'] for nail in self.controller.nails], ['unrelated'])
        self.assertEqual(self.controller.undo_stack.count(), 1)
        self.controller.undo_stack.undo()
        self.assertEqual(self.controller.parts, original_parts)
        self.assertEqual(self.controller.nails, original_nails)
        self.controller.undo_stack.redo()
        self.assertEqual([part['id'] for part in self.controller.parts], ['upper', 'other', 'support'])

    def test_mode_selects_coplanar_members_and_restores_controls_on_exit(self):
        self.enter_mode()
        self.assertEqual(set(self.controller.selectedIds), {'left', 'right'})
        self.assertFalse(self.panel.tabs.isTabVisible(0))
        self.assertEqual(self.panel.tabs.currentIndex(), 1)
        self.assertFalse(self.panel.layer_add_indicator.isHidden())
        self.assertEqual(self.panel.generate_button.text(), 'Add to Layer')
        self.controller.select('upper')
        self.assertEqual(set(self.controller.selectedIds), {'left', 'right'})
        self.panel.cancel_button.click()
        self.assertIsNone(self.viewer.add_layer_target)
        self.assertTrue(self.panel.tabs.isTabVisible(0))
        self.assertEqual(self.panel.generate_button.text(), 'Generate')

        self.enter_mode()
        self.viewer.show()
        self.viewer.activateWindow()
        self.panel.layer_width.setFocus()
        self.app.processEvents()
        QTest.keyClick(self.panel.layer_width, Qt.Key.Key_Escape)
        self.assertIsNone(self.viewer.add_layer_target)
        self.assertTrue(self.panel.tabs.isTabVisible(0))

    def test_adds_boards_blocks_and_stringers_on_same_plane_and_round_trips(self):
        original = self.controller.parts
        self.enter_mode()
        for index, kind in enumerate(('board', 'block', 'stringer')):
            with self.subTest(kind=kind):
                before = self.controller.parts
                self.configure(index, angle=index * 37.5)
                with patch('src.rendering.viewer_3d.AlertDialog.warning') as warning:
                    self.panel.generate_button.click()
                self.assertFalse(warning.called, warning.call_args)
                new = self.controller._parts[len(before):]
                self.assertEqual(self.controller.parts[:len(before)], before)
                self.assertEqual(len(new), 2)
                for part in new:
                    self.assertEqual((part.kind, part.layer, part.angle), (kind, 'custom-deck', index * 37.5))
                    self.assertAlmostEqual(part.y - part.thickness / 2, 20)
                    self.assertTrue(overlap_plan(part, self.controller._parts[4]))
                    for other in self.controller._parts:
                        if other is not part and abs(part.y - other.y) < (part.thickness + other.thickness) / 2:
                            self.assertFalse(overlap_plan(part, other))
                self.assertTrue({part.id for part in new}.issubset(self.controller.selectedIds))
                self.assertTrue(self.panel.adding_to_layer)

        after = self.controller.parts
        selected = self.controller.selectedIds
        self.controller.undo_stack.undo()
        self.assertEqual(len(self.controller.selectedIds), len(selected) - 2)
        self.controller.undo_stack.redo()
        self.assertEqual(self.controller.selectedIds, selected)
        self.assertEqual(self.controller.parts, after)
        self.assertEqual(after[:len(original)], original)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'layer.xml'
            save_pallet_xml(path, after)
            loaded = load_pallet_xml(path)
        additions = [part for part in loaded if part.layer == 'custom-deck' and part.thickness == 12]
        self.assertCountEqual([(part.kind, part.angle) for part in additions],
                              [('board', 0), ('block', 37.5), ('stringer', 75)] * 2)

    def test_full_layer_inserts_new_layer_above_selection(self):
        self.enter_mode()
        self.configure(0, length=200, width=200)
        before, selection = self.controller.parts, self.controller.selectedIds
        with patch('src.rendering.viewer_3d.AlertDialog.warning') as warning:
            self.panel.generate_button.click()
        self.assertFalse(warning.called, warning.call_args)
        after = self.controller.parts
        self.assertEqual(len(after), len(before) + 2)
        self.assertEqual(after[2]['y'], before[2]['y'] + 12)
        self.assertEqual(after[:2], before[:2])
        self.assertEqual(after[3:5], before[3:5])
        layer_ids = {part['layer'] for part in after[-2:]}
        self.assertEqual(len(layer_ids), 1)
        self.assertNotIn('custom-deck', layer_ids)
        self.assertTrue(all(part['y'] - part['thickness'] / 2 == 45 for part in after[-2:]))
        self.assertEqual(self.controller.selectedIds, selection)
        self.assertTrue(self.panel.adding_to_layer)
        self.controller.undo_stack.undo()
        self.assertEqual(self.controller.parts, before)
        self.controller.undo_stack.redo()
        self.assertEqual(self.controller.parts, after)

    def test_batch_fits_when_objects_need_to_be_packed_closer(self):
        self.controller._parts = [
            Component('left', 'Left board', 'board', 50, 20, 20, -75, 10, 0, layer='deck'),
            Component('right', 'Right board', 'board', 50, 20, 20, 75, 10, 0, layer='deck'),
        ]
        self.controller.partsChanged.emit()
        self.enter_mode()
        self.configure(0, length=49, width=20, height=20)
        with patch('src.rendering.viewer_3d.AlertDialog.warning') as warning:
            self.panel.generate_button.click()
        self.assertFalse(warning.called, warning.call_args)
        added = self.controller._parts[2:]
        self.assertEqual(len(added), 2)
        self.assertFalse(overlap_plan(*added))
