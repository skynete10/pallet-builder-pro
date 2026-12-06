import unittest
from PySide6.QtCore import Qt
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QDialog, QScrollArea
from src.ui.custom_panel_dialog import CustomPanelDialog


class CustomPanelUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.panel=CustomPanelDialog(embedded=True)
        self.panel.resize(452,740)
        self.panel.show()
        self.app.processEvents()

    def tearDown(self):
        self.panel.close()
        self.panel.deleteLater()

    def test_panel_editing_reset_and_ranges(self):
        p=self.panel
        self.assertEqual(p.configuration(),(1200,800,144,9,0))
        self.assertEqual((p.length.minimum(),p.length.maximum()),(300,10000))
<<<<<<< HEAD
        self.assertEqual((p.height.minimum(),p.height.maximum()),(80,1000))
=======
        self.assertEqual((p.height.minimum(),p.height.maximum()),(1,1000))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        p.length.setFocus();p.length.selectAll();QTest.keyClicks(p.length,'1500');QTest.keyClick(p.length,Qt.Key.Key_Tab)
        self.assertEqual(p.configuration(),(1500,800,144,9,0))
        p.layer_orientation.setCurrentIndex(p.layer_orientation.findData(90))
        self.assertEqual(p.configuration(),(1500,800,144,9,0))
        p.tabs.setCurrentIndex(1)
        self.assertEqual(p.configuration()[-1],90)
        p.tabs.setCurrentIndex(0)
        p.reset_button.click()
        self.assertEqual(p.configuration(),(1200,800,144,9,0))

    def test_generation_signals_and_alignment_actions(self):
        p=self.panel
        panel_signal=QSignalSpy(p.panelGenerationRequested)
        layer_signal=QSignalSpy(p.layerGenerationRequested)
        p.generate_button.click();self.assertEqual(panel_signal.count(),1)
        p.tabs.setCurrentIndex(1);p.generate_button.click();self.assertEqual(layer_signal.count(),1)
        for signal,button in ((p.alignLeftRequested,p.align_left_button),(p.alignRightRequested,p.align_right_button),
                              (p.alignFrontRequested,p.align_front_button),(p.alignBackRequested,p.align_back_button)):
            spy=QSignalSpy(signal);button.click();self.assertEqual(spy.count(),1)

    def test_pallet_edit_mode_uses_apply_and_cancel(self):
        p = self.panel
        apply = QSignalSpy(p.palletEditRequested)
        cancel = QSignalSpy(p.palletEditCanceled)
        p.set_pallet_editing((250, 800, 50))
        self.assertEqual((p.length.value(), p.width.value(), p.height.value()), (250, 800, 50))
        self.assertEqual(p.tabs.currentIndex(), 0)
        self.assertFalse(p.tabs.isTabEnabled(1))
        p.generate_button.click()
        p.cancel_button.click()
        self.assertEqual((apply.count(), cancel.count()), (1, 1))
        p.set_pallet_editing()
        self.assertTrue(p.tabs.isTabEnabled(1))
        self.assertEqual(p.length.minimum(), 300)

    def test_layer_counts_selection_and_alignment_reference(self):
        p=self.panel;p.tabs.setCurrentIndex(1)
        p.layer_types.button(0).click();p.layer_blocks.setValue(5)
        p.layer_types.button(2).click();p.layer_blocks.setValue(3)
        p.layer_types.button(0).click();self.assertEqual(p.layer_blocks.value(),5)
        p.select_component_type({'kind':'stringer','length':1200,'width':45})
        self.assertEqual(p.layer_types.checkedId(),2)
        self.assertEqual((p.layer_length.value(),p.layer_width.value()),(1200,45))
        p.set_alignment_references({'above':{},'below':{}})
        self.assertTrue(p.alignment_reference_row.isVisible())
        p.alignment_reference.setCurrentIndex(p.alignment_reference.findData('below'))
        p.set_alignment_references({'above':{},'below':{}})
        self.assertEqual(p.alignment_reference.currentData(),'below')
        p.set_alignment_references({'above':{}})
        self.assertFalse(p.alignment_reference_row.isVisible())

    def test_horizontal_layer_length_follows_panel_length(self):
        p = self.panel
        p.layer_types.button(0).click()
        p.length.setValue(1500)
        self.assertEqual(p.layer_length.value(), 1500)
        p.layer_length.setValue(1000)
        p.layer_orientation.setCurrentIndex(p.layer_orientation.findData(90))
        self.assertEqual((p.layer_length.value(), p.layer_width.value()), (1000, 144))
        p.length.setValue(1600)
        self.assertEqual(p.layer_length.value(), 1000)
        p.layer_orientation.setCurrentIndex(p.layer_orientation.findData(0))
        self.assertEqual((p.layer_length.value(), p.layer_width.value()), (1600, 144))
        p.layer_types.button(1).click()
        block_length = p.layer_length.value()
        p.length.setValue(1700)
        self.assertEqual(p.layer_length.value(), block_length)
        p.layer_types.button(2).click()
        stringer_length = p.layer_length.value()
        p.length.setValue(1800)
        self.assertEqual(p.layer_length.value(), stringer_length)
        p.layer_types.button(0).click()
        self.assertEqual(p.layer_length.value(), 1800)
        p.layer_orientation.setCurrentIndex(p.layer_orientation.findData(90))
        p.layer_types.button(1).click()
        p.layer_types.button(0).click()
        self.assertEqual((p.layer_length.value(), p.layer_width.value()), (1200, 144))

    def test_short_sidebar_scrolls_content_keeps_actions_visible(self):
        p=self.panel;p.resize(440,410);p.tabs.setCurrentIndex(1);self.app.processEvents()
        area=p.tabs.currentWidget()
        self.assertIsInstance(area,QScrollArea)
        self.assertGreater(area.verticalScrollBar().maximum(),0)
        self.assertTrue(p.generate_button.isVisible())
        self.assertLess(p.generate_button.mapTo(p,p.generate_button.rect().bottomRight()).y(),p.size().height())
        area.verticalScrollBar().setValue(area.verticalScrollBar().maximum())
        self.assertTrue(p.reset_button.isVisible())

    def test_standalone_generate_accepts_configuration(self):
        dialog=CustomPanelDialog()
        dialog.length.setValue(1600)
        dialog.generate_button.click()
        self.assertEqual(dialog.result(),QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.configuration()[0],1600)
        dialog.deleteLater()
