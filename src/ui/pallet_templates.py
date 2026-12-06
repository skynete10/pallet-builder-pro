"""Pallet size presets for the live component model."""

from src.config.paths import ASSETS_DIR

from src.config.theme import theme_color, theme_css, STANDARD_STYLE
from src.ui.viewer_toolbar import HoverAnimation, button_surface
from pathlib import Path

import qtawesome as qta
from PySide6.QtCore import QRectF, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap, QPainter, QFont
from PySide6.QtWidgets import (QButtonGroup, QFrame, QGraphicsDropShadowEffect, QGridLayout, QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QSizePolicy)

ICON_DIR = ASSETS_DIR / 'icons'


from src.config.localization import tr


class PalletTemplateButton(HoverAnimation, QToolButton):
    def __init__(self, text, image, parent=None):
        super().__init__(parent)
        self.setText(tr(text))
        self.setIcon(QIcon(str(ICON_DIR / image)))
        self.setIconSize(QSize(112, 64))
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.setCheckable(True)
        self.init_hover()
        self.setMinimumSize(55, 110)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.glow = QGraphicsDropShadowEffect(self)
        self.glow.setBlurRadius(18)
        self.glow.setOffset(0, 0)
        self.glow.setColor(QColor(theme_color('cyan')))
        self.glow.setEnabled(False)
        self.setGraphicsEffect(self.glow)
        self.toggled.connect(self.glow.setEnabled)

    def paintEvent(self, event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        button_surface(painter,QRectF(self.rect()).adjusted(2,2,-2,-2),
                       self.hover_progress,self.isChecked(),pressed=self.isDown())
        side=min(112,self.width()-10)
        self.icon().paint(painter,QRect((self.width()-side)//2,8,side,58))
        font=QFont('Segoe UI');font.setPixelSize(11 if self.width()<100 else 13);font.setBold(True)
        painter.setFont(font);painter.setPen(QColor(theme_color('white' if self.isChecked() else 'text')))
        painter.drawText(QRectF(4,66,self.width()-8,self.height()-68),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,self.text())
        if self.hasFocus():
            painter.setPen(QColor(theme_color('blue')));painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(5,5,-5,-5),8,8)


class PalletTemplates(QFrame):
    customRequested = Signal()

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.setObjectName('templateCard')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)
        heading = QHBoxLayout()
        icon = QLabel()
        header = ICON_DIR / 'templates.png'
        icon.setPixmap(QPixmap(str(header)).scaled(24, 24, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation) if header.exists() else qta.icon('mdi6.layers-outline', color=theme_color('cyan')).pixmap(QSize(24, 24)))
        heading.addWidget(icon)
        title = QLabel(tr('Pallet Templates'))
        title.setObjectName('templateTitle')
        heading.addWidget(title)
        heading.addStretch()
        layout.addLayout(heading)
        buttons = QGridLayout()
        self.template_grid = buttons
<<<<<<< HEAD
        self._grid_columns = 4
=======
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.setMinimumWidth(280)
        buttons.setContentsMargins(5, 5, 5, 5)
        buttons.setSpacing(12)
        self.previous_selection = 0
        self.custom_mode = False
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.template_ids = ('four_way', 'two_way', 'perimeter', 'reversible_two_way')
        for index, (name, template_id) in enumerate(zip(
                ('Four-Way', 'Two-Way', 'Perimeter', 'Reversible 2-Way'), self.template_ids)):
            button = PalletTemplateButton(name, f'template-{template_id}.png')
            button.setToolTip(tr('Load the default XML layout'))
            button.pressed.connect(lambda: setattr(self, 'previous_selection', self.group.checkedId()))
            button.clicked.connect(lambda checked=False, i=index: self.select_preset(i))
            self.group.addButton(button, index)
            buttons.addWidget(button, 0, index)
<<<<<<< HEAD
=======
        self.custom_button = PalletTemplateButton('Custom', 'custom.png')
        self.custom_button.setCheckable(False)
        self.custom_button.clicked.connect(self.customRequested)
        buttons.addWidget(self.custom_button, 0, len(self.template_ids))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        layout.addLayout(buttons)
        self.group.button(0).setChecked(True)
        self.setStyleSheet(STANDARD_STYLE + theme_css('#templateTitle { font-size: 16px; font-weight: 700; }\n#templateCard QToolButton { color: @text; background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @panel,stop:1 @highlight);\n    border: 1px solid @border; border-radius: 12px; padding: 6px; font-size: 13px; font-weight: 600; }\n#templateCard QToolButton:hover { border-color: @cyan; background: @secondary; }\n#templateCard QToolButton:checked { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @activeTop,stop:1 @activeBottom); color: white; border-color: @cyan; }'))
        controller.partsChanged.connect(self.sync_selection)
        self.sync_selection()

    def select_preset(self, index):
        previous_mode = self.custom_mode
        self.custom_mode = False
        try:
            self.controller.load_template(self.template_ids[index])
        except ValueError as exc:
            self.custom_mode = previous_mode
            self._set_selection(self.previous_selection)
            self.controller.geometryError.emit(str(exc))

    def _set_selection(self, index):
        self.group.setExclusive(False)
        for button in self.group.buttons():
            button.setChecked(self.group.id(button) == index)
        self.group.setExclusive(True)

    def sync_selection(self):
        parts = self.controller.parts
        if self.custom_mode or not parts:
            self._set_selection(-1)
            return
        template = self.controller.template_id
        # Identify the loaded template by source; XML dimensions can change.
        if template in self.template_ids:
            self._set_selection(self.template_ids.index(template))
        else:
            self._set_selection(-1)
