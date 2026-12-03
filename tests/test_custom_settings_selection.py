import importlib
import unittest

from PySide6.QtWidgets import QApplication


class CustomSettingsSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_generation_fields_do_not_edit_or_follow_selection(self):
        viewer = importlib.import_module('src.rendering.viewer_3d').PalletViewer()
        try:
            panel = viewer.custom_panel
            controller = viewer.controller
            block = next(p for p in controller.parts if p['kind'] == 'block')
            panel.layer_width.setValue(210)
            panel.layer_length.setValue(420)
            controller.select(block['id'])
            self.assertEqual((panel.layer_length.value(), panel.layer_width.value()), (420, 210))
            before = controller.parts
            panel.layer_width.setValue(180)
            panel.layer_width.editingFinished.emit()
            panel.layer_length.setValue(450)
            panel.layer_length.editingFinished.emit()
            panel.length.setValue(1500)
            panel.layer_height.setValue(70)
            self.assertEqual(controller.parts, before)
            self.assertFalse(controller.undo_stack.canUndo())
        finally:
            viewer.close()
            viewer.deleteLater()
            self.app.processEvents()


if __name__ == '__main__':
    unittest.main()
