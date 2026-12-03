"""Cross-renderer theme and dialog interaction regressions."""
import re
import tempfile
import unittest
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QDialog
from src.config.theme import PALETTE,install_theme
from src.ui.pallet_library import SaveProjectDialog,PalletLibraryDialog
from src.core.xml_pallet import load_pallet_xml
from src.controllers.scene_controller import SceneController

class LightThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        install_theme(cls.app)

    def test_qml_uses_existing_shared_tokens(self):
        for path in (Path(__file__).resolve().parents[1]/'ui'/'qml').rglob('*.qml'):
            keys=set(re.findall(r'uiTheme\.(\w+)',path.read_text()))
            self.assertFalse(keys-PALETTE.keys(),str(path))

    def test_save_dialog_keyboard_accept_and_library_discovery(self):
        with tempfile.TemporaryDirectory() as directory:
            controller=SceneController()
            parts=controller.parts
            dialog=SaveProjectDialog(parts,library_dir=directory)
            dialog.show();self.app.processEvents()
            self.assertTrue(dialog.windowFlags() & Qt.WindowType.FramelessWindowHint)
            self.assertFalse(dialog.save_button.isEnabled())
            dialog.name_field.setText('Light theme project')
            dialog.save_button.setFocus();QTest.keyClick(dialog.save_button,Qt.Key.Key_Space)
            self.assertEqual(dialog.result(),QDialog.DialogCode.Accepted)
            self.assertTrue(dialog.saved_path.exists())
            self.assertEqual(len(load_pallet_xml(dialog.saved_path)),len(parts))
            library=PalletLibraryDialog(library_dir=directory)
            library.show();self.app.processEvents()
            QTest.keyClick(library,Qt.Key.Key_Escape)
            self.assertFalse(library.isVisible())
            self.assertTrue(dialog.saved_path.exists())
