import tempfile
import unittest
from pathlib import Path
from string import Formatter

from PySide6.QtCore import QSettings, QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QPushButton, QWidget

from src.config.localization import CATALOG, QComboBox, install_language, tr
from src.ui.settings_dialog import SettingsDialog


class LocalizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.manager = install_language(cls.app)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.previous_settings = self.manager.settings
        self.manager.settings = QSettings(str(Path(self.tmp.name) / 'settings.ini'), QSettings.Format.IniFormat)
        self.manager.set_language('en')

    def tearDown(self):
        self.manager.set_language('en')
        self.manager.settings = self.previous_settings
        self.tmp.cleanup()

    def test_catalogs_have_matching_keys_and_placeholders(self):
        for language in ('it', 'fr'):
            self.assertEqual(CATALOG['en'].keys(), CATALOG[language].keys())
            for source, target in CATALOG[language].items():
                fields = lambda text: {field for _, field, _, _ in Formatter().parse(text) if field is not None}
                self.assertEqual(fields(source), fields(target), source)
                self.assertTrue(target.strip())

    def test_live_switch_updates_existing_and_new_captions(self):
        button = QPushButton('Settings')
        label = QLabel('Project name')
        for code, title, caption in [('it', 'Impostazioni', 'Nome progetto'),
                                     ('fr', 'Paramètres', 'Nom du projet'),
                                     ('en', 'Settings', 'Project name')]:
            self.manager.set_language(code)
            self.assertEqual(button.text(), title)
            self.assertEqual(label.text(), caption)
            dialog = SettingsDialog()
            self.assertEqual(dialog.windowTitle(), title)
            dialog.deleteLater()
        button.deleteLater()
        label.deleteLater()

    def test_combo_keeps_internal_values_and_settings_persist(self):
        combo = QComboBox()
        combo.addItem('Exploded', 'exploded')
        self.manager.set_language('fr')
        self.assertEqual(tr(combo.currentText()), 'Éclaté')
        self.assertEqual(combo.currentText(), 'Exploded')
        self.assertEqual(combo.currentData(), 'exploded')
        self.manager.settings.sync()
        persisted = QSettings(self.manager.settings.fileName(), QSettings.Format.IniFormat)
        self.assertEqual(persisted.value('language'), 'fr')
        combo.deleteLater()

    def test_dynamic_captions_and_component_names(self):
        self.manager.set_language('it')
        self.assertEqual(tr('Saved in pallets_lib / 2026-12-01'), 'Salvato in pallets_lib / 2026-12-01')
        self.assertEqual(tr('Selected: Top board 2'), 'Selezionato: Tavola superiore 2')
        self.manager.set_language('fr')
        self.assertEqual(tr('Delete project "Test"?'), 'Supprimer le projet «Test» ?')

    def test_settings_apply_persists_and_closes_close_discards(self):
        dialog = SettingsDialog()
        dialog.show()
        self.app.processEvents()
        dialog.language.setCurrentIndex(dialog.language.findData('it'))
        QTest.mouseClick(dialog.findChild(QPushButton, 'settingsApply'), Qt.MouseButton.LeftButton)
        self.assertEqual(self.manager.language, 'it')
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertFalse(dialog.isVisible())
        self.manager.settings.sync()
        persisted = QSettings(self.manager.settings.fileName(), QSettings.Format.IniFormat)
        self.assertEqual(persisted.value('language'), 'it')
        other = SettingsDialog()
        other.show()
        other.language.setCurrentIndex(other.language.findData('fr'))
        QTest.mouseClick(other.findChild(QPushButton, 'settingsClose'), Qt.MouseButton.LeftButton)
        self.assertEqual(self.manager.language, 'it')
        self.assertEqual(other.result(), QDialog.DialogCode.Rejected)

    def test_settings_frame_navigation_dragging_and_button_order(self):
        parent = QWidget()
        parent.setGeometry(0, 0, 800, 700)
        parent.show()
        dialog = SettingsDialog(parent)
        dialog.show()
        self.app.processEvents()
        self.assertTrue(dialog.windowFlags() & Qt.WindowType.FramelessWindowHint)
        self.assertTrue(dialog.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground))
        self.assertLess((dialog.frameGeometry().center()-parent.frameGeometry().center()).manhattanLength(), 5)
        apply = dialog.findChild(QPushButton, 'settingsApply')
        close = dialog.findChild(QPushButton, 'settingsClose')
        self.assertLess(apply.x(), close.x())
        self.assertGreater(dialog.buttons.geometry().center().x(), dialog.panel.width()/2)
        before = dialog.pos()
        QTest.mousePress(dialog.title, Qt.MouseButton.LeftButton, pos=QPoint(10, 10))
        QTest.mouseMove(dialog.title, QPoint(30, 20))
        QTest.mouseRelease(dialog.title, Qt.MouseButton.LeftButton, pos=QPoint(30, 20))
        self.assertNotEqual(dialog.pos(), before)
        dialog.language.setFocus()
        QTest.keyClick(dialog.language, Qt.Key.Key_Down)
        self.assertEqual(dialog.language.currentData(), 'it')
        dialog.language.showPopup()
        self.app.processEvents()
        self.assertTrue(dialog.language.view().isVisible())
        dialog.language.hidePopup()
        dialog.reject()
        parent.close()


if __name__ == '__main__':
    unittest.main()
