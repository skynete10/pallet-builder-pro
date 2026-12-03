import unittest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from src.ui.viewer_toolbar import ViewerToolbar, ToolbarButton


class ViewerToolbarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.toolbar = ViewerToolbar()
        self.toolbar.resize(1300,72)
        self.toolbar.show()
        self.app.processEvents()

    def tearDown(self):
        self.toolbar.close()
        self.toolbar.deleteLater()

    def test_order_dimensions_and_icons(self):
        t = self.toolbar
        items = [t.top_view_button,t.clear_button,t.nail_button,t.show_nails,
                 t.rendering,t.table_button,t.environment_button,t.open_xml_button,t.save_xml_button]
        self.assertEqual([widget.x() for widget in items],sorted(widget.x() for widget in items))
        for left, right in zip(items, items[1:]):
            self.assertLess(left.geometry().right(), right.geometry().left())
        for widget in items:
            self.assertTrue(t.rect().contains(widget.geometry()))
        for button in t.findChildren(ToolbarButton):
            self.assertFalse(button.icon().pixmap(24,24).isNull())

    def test_toggle_keyboard_mouse_and_animation(self):
        toggle = self.toolbar.show_nails
        self.assertTrue(toggle.isChecked())
        QTest.mouseClick(toggle,Qt.MouseButton.LeftButton)
        self.assertFalse(toggle.isChecked())
        QTest.qWait(220)
        self.assertAlmostEqual(toggle.position,0.)
        toggle.setFocus()
        QTest.keyClick(toggle,Qt.Key.Key_Space)
        QTest.qWait(220)
        self.assertTrue(toggle.isChecked())
        self.assertAlmostEqual(toggle.position,1.)
        self.toolbar.nail_button.click()
        QTest.qWait(220)
        self.assertTrue(self.toolbar.nail_button.isChecked())
        self.assertAlmostEqual(self.toolbar.nail_button.active_progress,1.)

    def test_rendering_model_values_and_popup(self):
        combo = self.toolbar.rendering
        self.assertEqual([combo.itemText(i) for i in range(combo.count())],['Realistic','CAD','Exploded'])
        combo.setCurrentIndex(1)
        self.assertEqual(combo.currentText(),'CAD')
        combo.showPopup()
        self.app.processEvents()
        self.assertTrue(combo.view().isVisible())
        combo.hidePopup()
