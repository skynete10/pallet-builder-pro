"""Inline editor for the selected pallet component."""

from src.config.theme import theme_color, theme_css, STANDARD_STYLE, add_soft_shadow
from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QColorDialog, QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QLabel, QPushButton, QVBoxLayout


from src.config.localization import tr


class ComponentEditor(QFrame):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.setObjectName('componentEditor')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)
        self.name_label = QLabel()
        self.name_label.setObjectName('componentName')
        layout.addWidget(self.name_label)
        form = QFormLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(6)
        self.fields = {}
        for key, title in (('length', 'Length'), ('width', 'Width'), ('thickness', 'Height')):
            field = QDoubleSpinBox()
            field.setRange(0.1, 10000)
            field.setDecimals(1)
            field.setSuffix(' mm')
            field.setKeyboardTracking(False)
            add_soft_shadow(field)
            field.setMinimumWidth(105)
            field.valueChanged.connect(lambda value, dimension=key: self.apply_dimension(dimension, value))
            self.fields[key] = field
            form.addRow(tr(title), field)
        layout.addLayout(form)
        self.material = QComboBox()
        self.material.addItem(tr('Pine'), 'pine')
        self.material.addItem(tr('Solid color'), 'solid')
        self.material.activated.connect(lambda index: controller.set_selection_appearance(material=self.material.itemData(index)))
        form.addRow(tr('Material'), self.material)
        self.color_button = QPushButton(tr('Choose color…'))
        self.color_button.clicked.connect(self.choose_color)
        form.addRow(tr('Color'), self.color_button)
        self.setStyleSheet(STANDARD_STYLE + theme_css('#componentName { font-weight: 600; }'))
        controller.selectedChanged.connect(self.refresh)
        controller.partsChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        part = next((p for p in self.controller.parts
                     if p['id'] == self.controller.selectedId and p['visible']), None)
        count = len(self.controller.selectedIds)
        self.name_label.setText(tr('{count} objects selected', count=count) if count > 1 else
                                tr('Selected: ' + part['name'] if part else 'Select an object to edit'))
        for key, field in self.fields.items():
            field.setEnabled(part is not None)
            with QSignalBlocker(field):
                field.setValue(part[key] if part else field.minimum())
        self.material.setEnabled(part is not None)
        self.color_button.setEnabled(part is not None)
        with QSignalBlocker(self.material):
            self.material.setCurrentIndex(max(0, self.material.findData(part.get('material', 'pine') if part else 'pine')))

    def choose_color(self):
        color = QColorDialog.getColor(parent=self)
        if color.isValid():
            self.controller.set_selection_appearance(color=color.name(), material='solid')

    def apply_dimension(self, dimension, value):
        if self.controller.selectedId:
            self.controller.resize_selection(dimension, value)
