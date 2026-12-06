"""Inline editor for the selected pallet component."""

from src.config.theme import theme_color, theme_css, STANDARD_STYLE, add_soft_shadow
from PySide6.QtCore import QSignalBlocker
<<<<<<< HEAD
from PySide6.QtWidgets import QColorDialog, QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QLabel, QPushButton, QVBoxLayout


from src.config.localization import tr
=======
from PySide6.QtWidgets import QColorDialog, QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


from src.config.localization import QComboBox as TranslatedComboBox, tr
from src.ui.custom_panel_style import ORIENTATION_OPTIONS
from src.geometry.planar import projected_size
>>>>>>> 033156a (Update nail placement settings and improve UI design)


class ComponentEditor(QFrame):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
<<<<<<< HEAD
=======
        self.transform_preview = {}
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.setObjectName('componentEditor')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)
        self.name_label = QLabel()
        self.name_label.setObjectName('componentName')
        layout.addWidget(self.name_label)
<<<<<<< HEAD
        form = QFormLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(6)
=======
        sections = QHBoxLayout()
        sections.setSpacing(18)
        appearance_form = QFormLayout()
        self.placement_form = QFormLayout()
        for form in (appearance_form, self.placement_form):
            form.setHorizontalSpacing(10)
            form.setVerticalSpacing(6)
            sections.addLayout(form, 1)
        layout.addLayout(sections)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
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
<<<<<<< HEAD
            form.addRow(tr(title), field)
        layout.addLayout(form)
=======
            appearance_form.addRow(tr(title), field)
        self.position_fields = {}
        # The viewer labels the horizontal plane X/Y and the vertical axis Z.
        for axis, label in (('x', 'X'), ('z', 'Y')):
            field = QDoubleSpinBox()
            field.setRange(-1_000_000, 1_000_000)
            field.setDecimals(2)
            field.setSuffix(' mm')
            field.setToolTip(tr('Distance from the pallet origin to the nearest edge along this axis.'))
            field.setKeyboardTracking(False)
            field.valueChanged.connect(lambda value, axis=axis: self.apply_position(axis, value))
            self.position_fields[axis] = field
            self.placement_form.addRow(label, field)
        self.orientation = TranslatedComboBox()
        for label, value in ORIENTATION_OPTIONS:
            self.orientation.addItem(label, value)
        self.orientation.activated.connect(self.change_orientation_mode)
        self.placement_form.addRow(tr('Orientation'), self.orientation)
        self.orientation_angle = QDoubleSpinBox()
        self.orientation_angle.setRange(-360, 360)
        self.orientation_angle.setDecimals(3)
        self.orientation_angle.setSuffix('°')
        self.orientation_angle.setKeyboardTracking(False)
        self.orientation_angle.valueChanged.connect(self.apply_orientation)
        self.placement_form.addRow(tr('Orientation angle'), self.orientation_angle)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.material = QComboBox()
        self.material.addItem(tr('Pine'), 'pine')
        self.material.addItem(tr('Solid color'), 'solid')
        self.material.activated.connect(lambda index: controller.set_selection_appearance(material=self.material.itemData(index)))
<<<<<<< HEAD
        form.addRow(tr('Material'), self.material)
        self.color_button = QPushButton(tr('Choose color…'))
        self.color_button.clicked.connect(self.choose_color)
        form.addRow(tr('Color'), self.color_button)
=======
        appearance_form.addRow(tr('Material'), self.material)
        self.color_button = QPushButton(tr('Choose color…'))
        self.color_button.clicked.connect(self.choose_color)
        appearance_form.addRow(tr('Color'), self.color_button)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.setStyleSheet(STANDARD_STYLE + theme_css('#componentName { font-weight: 600; }'))
        controller.selectedChanged.connect(self.refresh)
        controller.partsChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        part = next((p for p in self.controller.parts
                     if p['id'] == self.controller.selectedId and p['visible']), None)
        count = len(self.controller.selectedIds)
<<<<<<< HEAD
        self.name_label.setText(tr('{count} objects selected', count=count) if count > 1 else
                                tr('Selected: ' + part['name'] if part else 'Select an object to edit'))
        for key, field in self.fields.items():
            field.setEnabled(part is not None)
            with QSignalBlocker(field):
                field.setValue(part[key] if part else field.minimum())
=======
        preview = self.transform_preview.get(part['id']) if part else None
        if preview:
            part = preview
        self.name_label.setText(tr('{count} objects selected', count=count) if count > 1 else
                                tr('Selected: ' + part['name'] if part else 'Select an object to edit'))
        for key, field in self.fields.items():
            field.setEnabled(part is not None and not self.transform_preview)
            with QSignalBlocker(field):
                field.setMaximum(max(10000, part[key]) if part else 10000)
                field.setValue(part[key] if part else field.minimum())
        single = part is not None and count == 1
        origin_x, origin_z = self.controller.plan_origin()
        coordinates = {}
        if single:
            offset_x, offset_z = self.position_edge_offsets(part)
            coordinates = {'x': part['x'] + offset_x - origin_x, 'z': origin_z - (part['z'] + offset_z)}
        for axis, field in self.position_fields.items():
            field.setEnabled(single and not self.transform_preview)
            with QSignalBlocker(field):
                field.setValue(coordinates.get(axis, 0))
        self.orientation.setEnabled(single and not self.transform_preview)
        self.orientation_angle.setEnabled(single and not self.transform_preview)
        angle = (part['angle'] + (90 if part['width'] > part['length'] else 0)) % 360 if single else 0
        preset = self.orientation.findData(angle)
        with QSignalBlocker(self.orientation), QSignalBlocker(self.orientation_angle):
            self.orientation.setCurrentIndex(preset if preset >= 0 else self.orientation.findData('custom'))
            self.orientation_angle.setValue(angle)
        self.placement_form.setRowVisible(self.orientation_angle, single and preset < 0)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.material.setEnabled(part is not None)
        self.color_button.setEnabled(part is not None)
        with QSignalBlocker(self.material):
            self.material.setCurrentIndex(max(0, self.material.findData(part.get('material', 'pine') if part else 'pine')))

<<<<<<< HEAD
=======
    def set_transform_preview(self, parts):
        self.transform_preview = parts
        self.refresh()

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def choose_color(self):
        color = QColorDialog.getColor(parent=self)
        if color.isValid():
            self.controller.set_selection_appearance(color=color.name(), material='solid')

    def apply_dimension(self, dimension, value):
        if self.controller.selectedId:
            self.controller.resize_selection(dimension, value)
<<<<<<< HEAD
=======

    def change_orientation_mode(self, index):
        value = self.orientation.itemData(index)
        if value == 'custom':
            self.placement_form.setRowVisible(self.orientation_angle, True)
            self.orientation_angle.setFocus()
            self.orientation_angle.selectAll()
        else:
            self.placement_form.setRowVisible(self.orientation_angle, False)
            self.apply_orientation(value)

    @staticmethod
    def position_edge_offsets(part):
        bounds = part.get('cutBounds')
        if bounds:
            return bounds[0][0], bounds[2][1]
        length, width = projected_size(part['length'], part['width'], part['angle'])
        return -length / 2, width / 2

    def apply_position(self, axis, value):
        if len(self.controller.selectedIds) != 1:
            return
        part = self.controller.selectedPart
        position = {'x': part['x'], 'z': part['z']}
        origin_x, origin_z = self.controller.plan_origin()
        offset_x, offset_z = self.position_edge_offsets(part)
        position[axis] = origin_z - value - offset_z if axis == 'z' else origin_x + value - offset_x
        if not self.controller.move_horizontal(part['id'], **position):
            self.refresh()

    def apply_orientation(self, value):
        if not self.controller.set_selected_orientation(value):
            self.refresh()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
