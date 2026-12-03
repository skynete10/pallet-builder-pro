"""Editable pallet settings panel."""

from src.config.paths import ASSETS_DIR

from src.config.theme import theme_color, theme_css, STANDARD_STYLE
from pathlib import Path

import qtawesome as qta
from PySide6.QtCore import QSignalBlocker, QSize, Qt, Signal
from PySide6.QtWidgets import (QAbstractSpinBox, QFormLayout, QFrame, QHBoxLayout, QLabel, QSizePolicy, QSpinBox, QCheckBox, QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget)



from src.config.localization import tr, QComboBox


class PalletSettings(QFrame):
    customRequested = Signal()

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.setObjectName('palletSettings')
        self.setMinimumWidth(320)
        self.setMaximumWidth(380)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 14)
        tabs = QTabWidget()
        tabs.setDocumentMode(True)
        tabs.tabBar().setExpanding(True)
        tabs.tabBar().setDrawBase(False)
        layout.addWidget(tabs)
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(12, 12, 12, 12)
        page_layout.setSpacing(10)
        page_layout.addWidget(self.heading('Custom Panel', 'mdi6.cube-outline'))
        self.custom_panel_button = QPushButton(tr('Open Custom Panel…'))
        self.custom_panel_button.setMinimumHeight(42)
        self.custom_panel_button.setToolTip(tr('Configure and generate a custom panel or layer.'))
        self.custom_panel_button.clicked.connect(self.customRequested.emit)
        page_layout.addWidget(self.custom_panel_button)
        page_layout.addWidget(self.separator())
        page_layout.addWidget(self.heading('Pallet Type', 'mdi6.layers-outline'))
        kind = QComboBox()
        kind.addItem('EUR-style')
        kind.setToolTip(tr('A EUR-style reference layout; this does not indicate certification.'))
        kind.setMinimumHeight(42)
        page_layout.addWidget(kind)
        page_layout.addWidget(self.separator())
        page_layout.addWidget(self.heading('Construction', 'mdi6.wrench-outline'))
        construction = QFormLayout()
        construction.setVerticalSpacing(10)
        construction.setHorizontalSpacing(12)
        self.count_fields = {}
        for title, key in (('Top Deck Boards', 'top'), ('Bottom Deck Boards', 'bottom'), ('Blocks', 'block')):
            field = self.spinbox()
            field.setRange(0, 30)
            field.valueChanged.connect(lambda value, category=key: controller.set_component_count(category, value))
            self.count_fields[key] = field
            construction.addRow(tr(title), field)
        page_layout.addLayout(construction)
        page_layout.addStretch()
        scroll = QScrollArea()
        scroll.setObjectName('palletScroll')
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(page)
        tabs.addTab(scroll, tr('Pallet'))
        structure = QWidget()
        structure_layout = QVBoxLayout(structure)
        structure_layout.setContentsMargins(16, 18, 16, 16)
        self.sync_layers = QCheckBox(tr('Synchronize Objects in Layer'))
        self.sync_layers.setChecked(controller.synchronize_layers)
        self.sync_layers.toggled.connect(lambda value: setattr(controller, 'synchronize_layers', value))
        structure_layout.addWidget(self.sync_layers)
        self.auto_stack = QCheckBox(tr('Automatically Stack Layers'))
        self.auto_stack.setChecked(controller.auto_stack_layers)
        self.auto_stack.toggled.connect(lambda value: setattr(controller, 'auto_stack_layers', value))
        structure_layout.addWidget(self.auto_stack)
        self.anchor_layer = QCheckBox(tr('Anchor Selected Layer'))
        self.anchor_layer.setToolTip(tr('Keep the selected layer in place and stack layers above and below it.'))
        self.anchor_layer.setChecked(controller.anchor_selected_layer)
        self.anchor_layer.toggled.connect(lambda value: setattr(controller, 'anchor_selected_layer', value))
        structure_layout.addWidget(self.anchor_layer)
        undo = QPushButton(tr('Undo Resize'))
        redo = QPushButton(tr('Redo Resize'))
        undo.setEnabled(controller.undo_stack.canUndo())
        redo.setEnabled(controller.undo_stack.canRedo())
        undo.clicked.connect(controller.undo_stack.undo)
        redo.clicked.connect(controller.undo_stack.redo)
        controller.undo_stack.canUndoChanged.connect(undo.setEnabled)
        controller.undo_stack.canRedoChanged.connect(redo.setEnabled)
        structure_layout.addWidget(undo)
        structure_layout.addWidget(redo)
        structure_layout.addStretch()
        tabs.addTab(structure, tr('Structure'))
        materials = QWidget()
        materials_layout = QVBoxLayout(materials)
        materials_layout.setContentsMargins(16, 18, 16, 16)
        materials_layout.addWidget(QLabel(tr('Materials settings are not available yet.')))
        materials_layout.addStretch()
        tabs.addTab(materials, tr('Materials'))
        icon_path = (ASSETS_DIR / 'icons').as_posix()
        self.setStyleSheet(STANDARD_STYLE + theme_css('#sectionTitle { color: @text; font-weight: 600; } #palletScroll { background: transparent; }'))
        controller.partsChanged.connect(self.refresh)
        self.refresh()

    @staticmethod
    def spinbox():
        field = QSpinBox()
        field.setAlignment(Qt.AlignmentFlag.AlignRight)
        field.setKeyboardTracking(False)
        field.setMinimumWidth(125)
        return field

    @staticmethod
    def separator():
        line = QFrame()
        line.setObjectName('sectionSeparator')
        line.setFixedHeight(1)
        return line

    @staticmethod
    def heading(text, icon_name):
        widget = QWidget()
        row = QHBoxLayout(widget)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        icon = QLabel()
        icon.setPixmap(qta.icon(icon_name, color=theme_color('cyan')).pixmap(QSize(24, 24)))
        row.addWidget(icon)
        label = QLabel(tr(text))
        label.setObjectName('sectionTitle')
        row.addWidget(label)
        row.addStretch()
        return widget

    def refresh(self):
        parts = self.controller.parts
        for key, prefix in (('top', 'Top board '), ('bottom', 'Bottom board '), ('block', 'Block ')):
            self.count_fields[key].setEnabled(bool(parts))
            with QSignalBlocker(self.count_fields[key]):
                self.count_fields[key].setValue(sum(p['name'].startswith(prefix) for p in parts))

