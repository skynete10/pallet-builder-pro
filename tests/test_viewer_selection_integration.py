import unittest

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.controllers.scene_controller import SceneController
from src.rendering.viewer_2d import PalletTopView


class ViewerSelectionIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_click_and_shift_click_use_shared_selection(self):
        controller = SceneController()
        view = PalletTopView(controller)
        view.resize(700, 500)
        view.show()
        self.app.processEvents()
        try:
            targets = [(identifier, path.boundingRect().center().toPoint())
                       for identifier, path in view.hit_paths]
            first, second = targets[-1], targets[-2]
            QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=first[1])
            self.assertEqual(controller.selectedIds, [first[0]])
            QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                             Qt.KeyboardModifier.ShiftModifier, second[1])
            self.assertEqual(controller.selectedIds, [first[0], second[0]])
            QTest.mouseClick(view, Qt.MouseButton.LeftButton,
                             Qt.KeyboardModifier.ShiftModifier, second[1])
            self.assertEqual(controller.selectedIds, [first[0]])
        finally:
            view.close()
            view.deleteLater()
            self.app.processEvents()


if __name__ == '__main__':
    unittest.main()
