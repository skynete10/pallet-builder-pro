"""Pallet Builder Pro's frameless main window."""

from src.config.paths import PROJECT_ROOT, ASSETS_DIR

from src.config.theme import theme_color, theme_css, install_theme

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QHBoxLayout, QLabel, QPushButton,
<<<<<<< HEAD
    QSizePolicy, QToolButton, QVBoxLayout, QWidget,
=======
    QSizePolicy, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
>>>>>>> 033156a (Update nail placement settings and improve UI design)
)

from src.ui.menu import SideMenu
from src.rendering.viewer_3d import PalletViewer

ROOT = PROJECT_ROOT
ICONS = ROOT / 'assets' / 'icons'


from src.config.localization import tr

class TitleBar(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.drag_position = None
        self.setObjectName("titleBar")
        self.setFixedHeight(82)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(30, 4, 10, 4)
        layout.setSpacing(5)

        logo = QLabel()
        logo.setPixmap(QIcon(str(ASSETS_DIR / 'images' / 'logo.png')).pixmap(QSize(60, 60), self.devicePixelRatioF()))
        logo.setObjectName('logo')
        layout.addWidget(logo)
        brand = QVBoxLayout()
        brand.setContentsMargins(14, 0, 0, 0)
        brand.setSpacing(2)
        name = QLabel(tr('Pallet Builder Pro'))
        name.setObjectName("brandName")
        tagline = QLabel(tr("Design · Customize · Manufacture"))
        tagline.setObjectName("tagline")
        brand.addStretch()
        brand.addWidget(name)
        brand.addWidget(tagline)
        brand.addStretch()
        layout.addLayout(brand)
        layout.addStretch(1)

        self.navigation = QButtonGroup(self)
        self.navigation.setExclusive(True)
        for index, (label, icon_name) in enumerate((
            ("Designer", "viewer/cube"),
            ("Library", "toolbar/open"),
            ("Optimization", "header/optimization"),
            ("Simulation", "header/simulation"),
            ("Reports", "header/reports"),
            ("Settings", "settings/gear"),
        )):
            button = QToolButton()
            button.setText(tr(label))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setIconSize(QSize(24, 24))
            button.setIcon(QIcon(str(ICONS / f'{icon_name}.svg')))
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setToolTip(tr(label))
            button.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
            button.setFixedHeight(66)
            self.navigation.addButton(button, index)
            layout.addWidget(button)
            if index == 0:
                button.setChecked(True)
        layout.addStretch(1)

        for icon, tip, action in (
            ("minimize", "Minimize", window.showMinimized),
            ("maximize", "Maximize or restore", self.toggle_maximized),
            ("close", "Close", window.close),
        ):
            button = QPushButton()
            button.setIcon(QIcon(str(ICONS / 'header' / f'{icon}.svg')))
            button.setIconSize(QSize(17, 17))
            button.setAccessibleName(tr(tip))
            button.setObjectName("closeButton" if tip == "Close" else "windowButton")
            button.setToolTip(tr(tip))
            button.setFixedSize(34, 32)
            button.clicked.connect(action)
            layout.addWidget(button, 0, Qt.AlignmentFlag.AlignTop)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width, height = self.width(), self.height()
        painter.fillRect(self.rect(), QColor(theme_color('background')))
        for center, radius in ((width * .24, width * .24), (width * .84, width * .25)):
            light = QRadialGradient(center, height, radius)
            light.setColorAt(0, QColor(21, 89, 147, 170))
            light.setColorAt(1, QColor(21, 89, 147, 0))
            painter.fillRect(self.rect(), light)
        wave = QPainterPath()
        wave.moveTo(width * .25, height)
        wave.cubicTo(width * .52, -height * 2.3, width * .69, height * 2.55, width * .92, 0)
        painter.setPen(QPen(QColor(65, 149, 207, 100), 1))
        painter.drawPath(wave)
        painter.setPen(QColor(theme_color('border')))
        painter.drawLine(0, height - 1, width, height - 1)

    def toggle_maximized(self):
        if self.window.isMaximized():
            self.window.showNormal()
        else:
            self.window.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_position is not None and event.buttons() & Qt.MouseButton.LeftButton and not self.window.isMaximized():
            self.window.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_position = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggle_maximized()
            event.accept()


class StatusBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("statusBar")
        self.setFixedHeight(46)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(32, 0, 30, 0)
        layout.setSpacing(10)
        indicator = QLabel()
        indicator.setFixedSize(14, 14)
        indicator.setObjectName("readyIndicator")
        indicator.setAccessibleName(tr("Ready"))
        layout.addWidget(indicator)
        ready = QLabel(tr("Ready"))
        layout.addWidget(ready)
        layout.addStretch()
        layout.addWidget(QLabel(tr("Units: mm")))
        separator = QLabel(tr("│"))
        separator.setObjectName("statusSeparator")
        layout.addWidget(separator)
        folder = QLabel()
        folder.setPixmap(QIcon(str(ICONS / 'toolbar' / 'open.svg')).pixmap(QSize(22, 22), self.devicePixelRatioF()))
        layout.addWidget(folder)
        self.project_label = QLabel()
        self.project_label.setTextFormat(Qt.TextFormat.PlainText)
        self.set_project_name('')
        layout.addWidget(self.project_label)
        self.setStyleSheet(theme_css("""
            #statusBar { background: transparent; border: none; }
            #statusBar QLabel { color: white; background: transparent; font-size: 15px; font-weight: 500; }
            #statusBar #readyIndicator { background: @success; border-radius: 7px; }
            #statusBar #statusSeparator { color: @border; font-size: 20px; padding: 0 5px; }
        """))

    def set_project_name(self, name):
        label = tr('Project: {name}', name=name) if name else tr('Project: New Pallet')
        text = self.project_label.fontMetrics().elidedText(label, Qt.TextElideMode.ElideRight, 350)
        self.project_label.setText(text)
        self.project_label.setToolTip(label if text != label else '')

    def paintEvent(self, event):
        painter = QPainter(self)
        gradient = QLinearGradient(0,0,self.width(),0)
        gradient.setColorAt(0,QColor(theme_color('status')))
        gradient.setColorAt(1,QColor(theme_color('statusEnd')))
        painter.fillRect(self.rect(),gradient)
        painter.setPen(QColor(theme_color('bevel')))
        painter.drawLine(0, 0, self.width(), 0)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        install_theme(QApplication.instance())
        from src.config.localization import install_language
        install_language(QApplication.instance())
        self.setWindowTitle(tr("Pallet Builder Pro"))
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.resize(1480, 860)
        self.setMinimumSize(1100, 600)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.title_bar = TitleBar(self)
        layout.addWidget(self.title_bar)
<<<<<<< HEAD
        content = QHBoxLayout()
        content.setContentsMargins(3, 0, 6, 8)
        content.setSpacing(0)
        self.side_menu = SideMenu(self)
        content.addWidget(self.side_menu)
        self.viewer = PalletViewer(self)
        content.addWidget(self.viewer, 1)
        self.side_menu.page_selected.connect(
            lambda page: self.viewer.show_pallet_library() if page == 'Pallet Library' else None)
        self.title_bar.navigation.button(1).clicked.connect(self.viewer.show_pallet_library)
        self.title_bar.navigation.button(4).clicked.connect(self.viewer.export_report)
        self.title_bar.navigation.button(5).clicked.connect(self.show_settings)
        layout.addLayout(content, 1)
=======
        self.pages = QStackedWidget(self)
        layout.addWidget(self.pages, 1)
        designer = QWidget(self.pages)
        self.pages.addWidget(designer)
        self.robot_simulation = None
        content = QHBoxLayout(designer)
        content.setContentsMargins(3, 0, 6, 8)
        content.setSpacing(0)
        self.side_menu = SideMenu(self)
        self.viewer = PalletViewer(self, nail_button=self.side_menu.nail_button)
        content.addWidget(self.side_menu)
        content.addWidget(self.viewer, 1)
        self.side_menu.page_selected.connect(self.open_sidebar_page)
        self.title_bar.navigation.button(1).clicked.connect(self.show_designer)
        self.title_bar.navigation.button(1).clicked.connect(self.viewer.show_pallet_library)
        self.title_bar.navigation.button(4).clicked.connect(self.show_designer)
        self.title_bar.navigation.button(4).clicked.connect(self.viewer.export_report)
        self.title_bar.navigation.button(5).clicked.connect(self.show_settings)
        self.title_bar.navigation.button(0).clicked.connect(self.show_designer)
        self.title_bar.navigation.button(3).clicked.connect(self.show_simulation)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.status_bar = StatusBar(self)
        self.viewer.projectNameChanged.connect(self.status_bar.set_project_name)
        layout.addWidget(self.status_bar)
        self.setStyleSheet(theme_css("""
            #titleBar { background: transparent; }
            QLabel { color: @text; background: transparent; }
            #logo { font-size: 31px; }
            #brandName { font-family: "Segoe UI", sans-serif; font-size: 22px; font-weight: 700; }
            #tagline { font-family: "Segoe UI", sans-serif; font-size: 13px; color: @muted; }
            #navButton { color: @text; background: transparent; border: none; min-width: 94px; padding: 0 5px; }
            #navButton:hover { background: @border; border-radius: 8px; }
            #navButton:checked { color: white; background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @activeTop,stop:1 @activeBottom); border-radius: 10px; border: 1px solid @cyan; }
            #windowButton, #closeButton { color: @text; background: transparent; border: 0; font-size: 22px; }
            #windowButton:hover { background: @border; }
            #closeButton:hover { background: @danger; }
        """))

<<<<<<< HEAD
=======
    def show_designer(self):
        if self.robot_simulation:
            self.robot_simulation.pause()
        self.pages.setCurrentIndex(0)

    def show_simulation(self):
        if self.robot_simulation is None:
            from src.robotics.workspace import SimulationWorkspace
            self.robot_simulation = SimulationWorkspace(self.viewer.controller, self.pages)
            self.pages.addWidget(self.robot_simulation)
        self.pages.setCurrentWidget(self.robot_simulation)

    def open_sidebar_page(self, page):
        if page == 'Pallet Library':
            self.viewer.show_pallet_library()
        elif page == 'Layouts':
            self.viewer.show_wood_layouts()

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def show_settings(self):
        from src.ui.settings_dialog import SettingsDialog
        dialog = SettingsDialog(self)
        dialog.exec()
        if dialog.layer_defaults_changed:
            self.viewer.finish_current_layer_edit()
            self.viewer.custom_panel.reload_layer_defaults()
            self.viewer.sync_selected_component_dimensions()

    def paintEvent(self, event):
        painter = QPainter(self)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor(theme_color('highlight')))
        gradient.setColorAt(1, QColor(theme_color('background')))
        painter.fillRect(self.rect(), gradient)



def main():
    app = QApplication(sys.argv)
    install_theme(app)
    window = MainWindow()
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
