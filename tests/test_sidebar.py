import tempfile
import unittest
from pathlib import Path
<<<<<<< HEAD
from PySide6.QtCore import QAbstractAnimation,QSettings,Qt
from PySide6.QtTest import QSignalSpy,QTest
from PySide6.QtWidgets import QApplication
=======
from unittest.mock import patch
from PySide6.QtCore import QAbstractAnimation,QSettings,Qt
from PySide6.QtTest import QSignalSpy,QTest
from PySide6.QtWidgets import QApplication, QDialog
>>>>>>> 033156a (Update nail placement settings and improve UI design)
from src.config.localization import install_language
from src.ui.menu import SideMenu


class SidebarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.language=install_language(cls.app)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.previous_settings=self.language.settings
        self.language.settings=QSettings(str(Path(self.tmp.name)/'test.ini'),QSettings.Format.IniFormat)
        self.language.set_language('en')
        self.sidebar=SideMenu();self.sidebar.resize(248,820);self.sidebar.show()
        self.app.processEvents()

    def tearDown(self):
        self.sidebar.close();self.sidebar.deleteLater()
        self.language.set_language('en');self.language.settings=self.previous_settings
        self.tmp.cleanup()

    def test_navigation_keeps_source_identifiers_and_exclusive_selection(self):
        spy=QSignalSpy(self.sidebar.page_selected)
        self.assertEqual(self.sidebar.currentPage,'Pallet Builder')
        self.language.set_language('fr')
        for page,button in self.sidebar.page_buttons.items():
            button.click()
            self.assertEqual(self.sidebar.currentPage,page)
            self.assertEqual(spy.at(spy.count()-1),[page])
            self.assertEqual(sum(b.isChecked() for b in self.sidebar.buttons.buttons()),1)
        self.assertEqual(spy.count(),6)
        self.assertEqual(self.sidebar.page_buttons['Home'].text(),'Accueil')

<<<<<<< HEAD
=======
    def test_add_nails_is_under_builder_and_opens_settings(self):
        from src.main import MainWindow
        from src.ui.nail_settings import NailPlacementDialog

        window = MainWindow()
        self.addCleanup(window.deleteLater)
        self.addCleanup(window.close)
        side = window.side_menu
        button = window.viewer.nail_button
        self.assertTrue(side.isAncestorOf(button))
        self.assertEqual(window.viewer.toolbar.layout().indexOf(button), -1)
        navigation = side.navigation_scroll.widget().layout()
        builder = side.page_buttons['Pallet Builder']
        self.assertEqual(navigation.indexOf(button), navigation.indexOf(builder) + 1)
        self.assertIs(type(button), type(builder))
        self.assertEqual(button.height(), builder.height())
        with patch.object(NailPlacementDialog, 'exec', return_value=QDialog.DialogCode.Rejected) as opened:
            button.click()
        opened.assert_called_once()
        self.assertFalse(button.isChecked())
        self.assertEqual(side.currentPage, 'Pallet Builder')

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def test_programmatic_selection_does_not_repeat_navigation(self):
        spy=QSignalSpy(self.sidebar.page_selected)
        self.sidebar.set_current_page('Layouts')
        self.assertEqual(self.sidebar.currentPage,'Layouts')
        self.assertEqual(spy.count(),0)
        button=self.sidebar.page_buttons['Layouts'];button.setFocus()
        QTest.keyClick(button,Qt.Key.Key_Space)
        self.assertEqual(spy.count(),1)
        QTest.qWait(220)
        self.assertAlmostEqual(button.selected_progress,1.)

    def test_status_is_unknown_until_updated_and_only_connecting_animates(self):
        side=self.sidebar;indicator=side.status_indicator
        self.assertEqual(side.connectionState,'unknown')
        self.assertEqual(indicator.animation.state(),QAbstractAnimation.State.Stopped)
        spy=QSignalSpy(side.connectionStateChanged)
        for state in ('connecting','connected','disconnected','unknown'):
            side.set_connection_state(state)
            self.assertEqual(side.connectionState,state)
            self.assertIn(state.capitalize(),indicator.toolTip())
            expected=QAbstractAnimation.State.Running if state=='connecting' else QAbstractAnimation.State.Stopped
            self.assertEqual(indicator.animation.state(),expected)
        self.assertEqual(spy.count(),4)
        side.set_opc_state('connecting');side.hide()
        self.assertEqual(indicator.animation.state(),QAbstractAnimation.State.Stopped)
        side.show();self.app.processEvents()
        self.assertEqual(indicator.animation.state(),QAbstractAnimation.State.Running)
        with self.assertRaises(ValueError):side.set_connection_state('invalid')
        side.set_connection_state('connected');self.language.set_language('it')
        self.assertEqual(indicator.toolTip(),'OPC UA: Connesso')

    def test_version_uses_application_configuration(self):
        previous=self.app.applicationVersion()
        try:
            self.app.setApplicationVersion('3.4.1')
            self.sidebar.refresh_version()
            self.assertEqual(self.sidebar.version_badge.text(),'v3.4.1')
        finally:self.app.setApplicationVersion(previous)

    def test_compact_sidebar_scrolls_navigation_keeps_version_visible(self):
        side=self.sidebar;side.resize(248,360);self.app.processEvents()
        self.assertGreater(side.navigation_scroll.verticalScrollBar().maximum(),0)
        self.assertTrue(side.version_badge.isVisible())
        self.assertLess(side.version_badge.geometry().bottom(),side.size().height())
        side.navigation_scroll.verticalScrollBar().setValue(side.navigation_scroll.verticalScrollBar().maximum())
        self.assertTrue(side.page_buttons['OPC UA'].isVisible())
        self.assertTrue(side.rect().contains(side.version_badge.geometry()))
