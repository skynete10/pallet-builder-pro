"""Pallet model action card."""

from src.config.paths import ASSETS_DIR

from src.config.theme import theme_color, theme_css, STANDARD_STYLE

from pathlib import Path

import qtawesome as qta
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QPushButton, QSizePolicy, QVBoxLayout


from src.config.localization import tr


class ActionsCard(QFrame):
    adjustRequested = Signal()
    generateRequested = Signal()
    stepRequested = Signal()
    reportRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('actionsCard')
        self.setMinimumWidth(320)
        self.setMaximumWidth(380)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(9)
        for title, icon, signal in (
            ('Adjust Layers', None, self.adjustRequested),
            ('Generate Model', 'fa5s.play', self.generateRequested),
            ('Export STEP', 'fa5s.cube', self.stepRequested),
            ('Export Report', 'fa5s.file-alt', self.reportRequested),
        ):
            button_icon = (QIcon(str(ASSETS_DIR / 'icons' / 'adjust_layers.svg'))
                           if icon is None else qta.icon(icon, color=theme_color('text')))
            button = QPushButton(tr(button_icon), tr(title))
            button.setIconSize(QSize(32, 32) if icon is None else QSize(22, 22))
            if icon is None:
                button.setObjectName('adjustLayersAction')
                button.setToolTip(tr('Automatically align all layers to the pallet borders.'))
                animation = QPropertyAnimation(button, b'iconSize', button)
                animation.setDuration(120)
                animation.setEasingCurve(QEasingCurve.Type.OutCubic)
                def animate(size, anim=animation, target=button):
                    anim.stop()
                    anim.setStartValue(target.iconSize())
                    anim.setEndValue(QSize(size, size))
                    anim.start()
                button.pressed.connect(lambda animate=animate: animate(29))
                button.released.connect(lambda animate=animate: animate(32))
            button.setMinimumHeight(43)
            if icon is not None:
                button.setObjectName('generateAction' if title == 'Generate Model' else 'exportAction')
            button.clicked.connect(signal.emit)
            layout.addWidget(button)
        self.setStyleSheet(STANDARD_STYLE + theme_css('#generateAction { border-color: @activeTop; }'))
