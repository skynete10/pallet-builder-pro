"""Modal custom pallet configuration."""

from src.config.paths import LAYER_DEFAULTS_PATH

from src.config.theme import theme_color, theme_css
from pathlib import Path
import json
from PySide6.QtCore import QEvent, QPoint, QSize, Qt, QSignalBlocker, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QIcon, QColor
<<<<<<< HEAD
from PySide6.QtWidgets import (QButtonGroup, QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QTabWidget, QToolButton, QVBoxLayout, QWidget, QScrollArea, QSizePolicy)
=======
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QTabWidget, QToolButton, QVBoxLayout, QWidget, QScrollArea, QSizePolicy)
>>>>>>> 033156a (Update nail placement settings and improve UI design)


from src.config.localization import tr
from src.ui.custom_panel_style import (PanelBackground, FieldRow, PanelSpin, PanelDoubleSpin,
<<<<<<< HEAD
    PanelCombo, PanelTabs, PanelAction, LayerChoice, ICONS)
=======
    PanelCombo, PanelTabs, PanelAction, LayerChoice, ICONS, ORIENTATION_OPTIONS)
>>>>>>> 033156a (Update nail placement settings and improve UI design)



class CustomPanelDialog(QDialog):
    layerGenerationRequested = Signal()
<<<<<<< HEAD
    layerEditRequested = Signal()
    layerEditCanceled = Signal()
=======
    layerPreviewChanged = Signal()
    layerEditRequested = Signal()
    layerEditCanceled = Signal()
    layerAdditionCanceled = Signal()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    palletEditRequested = Signal()
    palletEditCanceled = Signal()
    panelGenerationRequested = Signal()
    alignLeftRequested = Signal()
    alignRightRequested = Signal()
    alignFrontRequested = Signal()
    alignBackRequested = Signal()
    DEFAULTS = (1200, 800, 144, 0, 9)

    def __init__(self, parent=None, *, embedded=False):
        super().__init__(parent)
        self.embedded = embedded
        self.editing_layer = False
        self.editing_pallet = False
<<<<<<< HEAD
=======
        self.adding_to_layer = False
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.anchor_widget = None
        self._drag_offset = None
        self._user_moved = False
        self.setWindowTitle(tr('Custom Panel'))
        self.setWindowFlags(Qt.WindowType.Widget if embedded else
                            Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, not embedded)
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.setMinimumWidth(338 if embedded else 366)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.panel = PanelBackground()
        self.panel.setObjectName('customPanel')
        outer.addWidget(self.panel)
        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(8)
        self.header_widget = QWidget()
        if not embedded:
            self.header_widget.setCursor(Qt.CursorShape.SizeAllCursor)
        header = QHBoxLayout(self.header_widget)
        header.setContentsMargins(4, 0, 0, 0)
        header.setSpacing(12)
        icon = QLabel()
        icon.setPixmap(QIcon(str(ICONS/'header.svg')).pixmap(QSize(30, 30), self.devicePixelRatioF()))
        icon_glow = QGraphicsDropShadowEffect(icon)
        icon_glow.setBlurRadius(10)
        icon_glow.setOffset(0,0)
        icon_glow.setColor(QColor(0,223,255,100))
        icon.setGraphicsEffect(icon_glow)
        header.addWidget(icon)
        title = QLabel(tr('Custom Panel'))
        title.setObjectName('dialogTitle')
        header.addWidget(title)
        header.addStretch()
        self.close_button = QToolButton()
        self.close_button.setObjectName('closeCustomDialog')
        self.close_button.setIcon(QIcon(str(ICONS/'close.svg')))
        self.close_button.setIconSize(QSize(20, 20))
        self.close_button.setFixedSize(28, 28)
        self.close_button.setToolTip(tr('Close'))
        self.close_button.setAccessibleName(tr('Close custom dialog'))
        self.close_button.clicked.connect(self.reject)
        header.addWidget(self.close_button)
        self.close_button.setVisible(not embedded)
        if not embedded:
            for widget in (self.header_widget, icon, title):
                widget.installEventFilter(self)
        layout.addWidget(self.header_widget)
<<<<<<< HEAD
=======
        self.layer_add_indicator = QLabel(tr('Adding to Current Layer'))
        self.layer_add_indicator.setObjectName('layerAddIndicator')
        self.layer_add_indicator.hide()
        layout.addWidget(self.layer_add_indicator)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.tabs = QTabWidget()
        self.tabs.setTabBar(PanelTabs())
        self.tabs.setDocumentMode(True)
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)

        def page():
            area = QScrollArea()
            area.setWidgetResizable(True)
            area.setFrameShape(QFrame.Shape.NoFrame)
            area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            area.setMinimumHeight(80)
            body = QWidget()
            rows = QVBoxLayout(body)
            rows.setContentsMargins(0, 5, 2, 0)
            rows.setSpacing(0)
            area.setWidget(body)
            return area, rows

        panel_page, form = page()
        self.length = self.number_field(300, 10000, ' mm')
        self.width = self.number_field(300, 10000, ' mm')
<<<<<<< HEAD
        self.height = self.number_field(80, 1000, ' mm')
=======
        self.height = self.number_field(1, 1000, ' mm')
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        for name, glyph, field in (('Width', 'width', self.width), ('Length', 'length', self.length),
                                   ('Height', 'height', self.height)):
            form.addWidget(FieldRow(name,glyph,field))
        form.addStretch(1)
        self.tabs.addTab(panel_page, tr('Panel'))
        layer_page, layer_form = page()
        type_row = QWidget()
        type_layout = QHBoxLayout(type_row)
        type_layout.setContentsMargins(0, 5, 0, 5)
        type_layout.setSpacing(8)
        self.layer_types = QButtonGroup(self)
        for index, (text, glyph) in enumerate((('Board', 'board'), ('Block', 'block'), ('Stringer', 'stringer'))):
            option = LayerChoice(text,glyph)
            option.setObjectName('layerChoice')
            option.setAccessibleName(tr(text))
            self.layer_types.addButton(option, index)
            type_layout.addWidget(option, 1)
        self.layer_types.button(1).setChecked(True)
        layer_form.addWidget(type_row)
        self.layer_length = self.dimension_field()
        self.layer_width = self.dimension_field()
        self.layer_height = self.dimension_field()
        self.layer_blocks = self.number_field(1, 30, '')
        self.layer_placement = PanelCombo()
        self.layer_placement.addItem('From top', 'top')
        self.layer_placement.addItem('From bottom', 'bottom')
        self.layer_orientation, self.layer_orientation_angle, layer_angle_row = self.orientation_controls()
        for caption, glyph, field in (('Object Width', 'width', self.layer_width), ('Object Length', 'length', self.layer_length),
                                     ('Object Height', 'height', self.layer_height),
                                     ('Orientation', 'orientation', self.layer_orientation), ('Placement', 'placement', self.layer_placement),
                                     ('Blocks per Board', 'cube', self.layer_blocks)):
            row = FieldRow(caption,glyph,field)
            layer_form.addWidget(row)
            if field is self.layer_orientation:
                layer_form.addWidget(layer_angle_row)
            if field is self.layer_blocks:
                self.layer_count_label = row.label
<<<<<<< HEAD
=======
            if field is self.layer_placement:
                self.layer_placement_row = row
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.layer_types.idToggled.connect(self.on_layer_type_changed)
        self.layer_blocks.valueChanged.connect(self.remember_layer_count)
        self.length.valueChanged.connect(self.sync_horizontal_layer_length)
        self.layer_orientation.currentIndexChanged.connect(self.sync_horizontal_layer_length)
        self.layer_orientation_angle.valueChanged.connect(self.sync_horizontal_layer_length)
        self.alignment_reference = PanelCombo()
        self.alignment_reference.setToolTip(tr('Choose the adjacent layer used as the alignment reference.'))
        reference_row = FieldRow('Reference layer','reference',self.alignment_reference)
        layer_form.addWidget(reference_row)
        self.alignment_reference_label = reference_row.label
        self.alignment_reference_row = reference_row
        self.alignment_reference_row.hide()
        for names, glyphs, signals in (
                (('Align Left', 'Align Right'), ('align-left', 'align-right'), (self.alignLeftRequested, self.alignRightRequested)),
                (('Align Front', 'Align Back'), ('align-front', 'align-back'), (self.alignFrontRequested, self.alignBackRequested))):
            actions = QHBoxLayout()
            actions.setSpacing(8)
            for name,glyph,signal in zip(names,glyphs,signals):
                button = PanelAction(name,glyph)
                button.setToolTip(tr({
                    'Align Left': 'Align the selected object’s left edge with the adjacent layer.',
                    'Align Right': 'Align the selected object’s right edge with the adjacent layer.',
                    'Align Front': 'Align the selected object’s front edge with the adjacent layer.',
                    'Align Back': 'Align the selected object’s back edge with the adjacent layer.'}[name]))
                button.clicked.connect(signal.emit)
                setattr(self,{'Align Left':'align_left_button','Align Right':'align_right_button',
                              'Align Front':'align_front_button','Align Back':'align_back_button'}[name],button)
                actions.addWidget(button)
            layer_form.addLayout(actions)
<<<<<<< HEAD
=======
        self.add_boundary_controls(layer_form)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.layer_note = QLabel()
        self.layer_note.setObjectName('layerNote')
        self.layer_note.setWordWrap(True)
        layer_form.addSpacing(8)
        layer_form.addWidget(self.layer_note)
        layer_form.addStretch(1)
        self.tabs.addTab(layer_page, tr('Layer'))
        layout.addWidget(self.tabs,1)
        buttons = QHBoxLayout()
        buttons.setSpacing(6)
        self.reset_button = PanelAction('Reset','reset')
        self.reset_button.clicked.connect(self.reset_values)
        self.cancel_button = PanelAction('Cancel')
        self.cancel_button.clicked.connect(self.cancel_edit if embedded else self.reject)
        self.generate_button = PanelAction('Generate','play',generate=True)
        self.generate_button.setObjectName('generateButton')
        self.generate_button.setAutoDefault(not embedded)
        self.generate_button.setDefault(not embedded)
        self.generate_button.clicked.connect(self.request_generation)
        buttons.addWidget(self.reset_button)
        buttons.addStretch()
        self.cancel_button.setVisible(not embedded)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.generate_button)
        layout.addLayout(buttons)
        self.setStyleSheet(theme_css("""
            QDialog { background: transparent; }
            QLabel { color: @text; font-size: 14px; background: transparent; }
            #dialogTitle { font-size: 20px; font-weight: 700; }
<<<<<<< HEAD
=======
            #layerAddIndicator { color: @muted; font-size: 12px; padding: 0 4px; }
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            #layerNote { color: @muted; font-size: 12px; padding: 8px 2px; }
            QTabWidget::pane { border: none; background: transparent; }
            QTabWidget, QTabBar, QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }
            QScrollBar:vertical { background: @highlight; width: 6px; margin: 3px 0; }
            QScrollBar::handle:vertical { background: @border; border-radius: 3px; min-height: 24px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
            #closeCustomDialog { background: transparent; border: none; }
            #closeCustomDialog:hover { background: @secondary; border-radius: 7px; }
        """))
        if not embedded:
            self.resize(452,650)
        self.reset_values()
<<<<<<< HEAD
=======
        self.tabs.currentChanged.connect(self.layerPreviewChanged)
        self.layer_types.idToggled.connect(self.layerPreviewChanged)
        for field in (self.length, self.width, self.layer_length, self.layer_width, self.layer_height,
                      self.layer_orientation_angle):
            field.valueChanged.connect(self.layerPreviewChanged)
        for combo in (self.layer_orientation, self.layer_placement):
            combo.currentIndexChanged.connect(self.layerPreviewChanged)

    def add_boundary_controls(self, form):
        self.boundary_toggle = QToolButton()
        self.boundary_toggle.setText(tr('Overhang / Offset Settings'))
        self.boundary_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.boundary_toggle.setArrowType(Qt.ArrowType.RightArrow)
        self.boundary_toggle.setCheckable(True)
        form.addWidget(self.boundary_toggle)
        self.boundary_controls = QWidget()
        rows = QVBoxLayout(self.boundary_controls)
        rows.setContentsMargins(0, 0, 0, 0)
        self.use_boundary = QCheckBox(tr('Use boundary settings'))
        self.use_boundary.toggled.connect(self.boundary_mode_changed)
        rows.addWidget(self.use_boundary)
        self.symmetric_offsets = QCheckBox(tr('Symmetric Offsets'))
        self.symmetric_offsets.toggled.connect(self.sync_symmetric_offsets)
        rows.addWidget(self.symmetric_offsets)
        self.offset_fields = []
        for index, label in enumerate(('Left Offset', 'Right Offset', 'Front Offset', 'Back Offset')):
            field = self.dimension_field()
            field.setDecimals(3)
            field.setRange(-100000, 100000)
            field.setKeyboardTracking(True)
            field.valueChanged.connect(lambda value, side=index: self.offset_changed(side, value))
            self.offset_fields.append(field)
            rows.addWidget(FieldRow(label, 'reference', field))
        self.distribution = PanelCombo()
        for label, mode in (('Equal Spacing', 'equal'), ('Align to Supporting Objects', 'supports'),
                            ('Custom Gaps', 'gaps')):
            self.distribution.addItem(label, mode)
        rows.addWidget(FieldRow('Distribution Mode', 'reference', self.distribution))
        self.gap_layout = rows
        self.gap_fields = []
        self.distribution.currentIndexChanged.connect(self.update_gap_fields)
        self.layer_blocks.valueChanged.connect(self.update_gap_fields)
        self.boundary_result = QLabel()
        self.boundary_result.setWordWrap(True)
        self.boundary_result.hide()
        form.addWidget(self.boundary_controls)
        form.addWidget(self.boundary_result)
        self.boundary_controls.hide()
        self.boundary_toggle.toggled.connect(self.toggle_boundary_controls)

    def toggle_boundary_controls(self, opened):
        self.boundary_toggle.setArrowType(Qt.ArrowType.DownArrow if opened else Qt.ArrowType.RightArrow)
        self.boundary_controls.setVisible(opened)
        if opened:
            self.use_boundary.setChecked(True)

    def sync_symmetric_offsets(self, enabled):
        if enabled:
            self.offset_changed(0, self.offset_fields[0].value())
            self.offset_changed(2, self.offset_fields[2].value())

    def boundary_mode_changed(self):
        if not self.editing_layer:
            self.update_layer_labels(self.layer_types.checkedId())
        self.layerPreviewChanged.emit()

    def offset_changed(self, side, value):
        if self.symmetric_offsets.isChecked():
            other = self.offset_fields[side ^ 1]
            with QSignalBlocker(other):
                other.setValue(value)
        self.layerPreviewChanged.emit()

    def update_gap_fields(self):
        count = self.layer_blocks.value() - 1 if self.distribution.currentData() == 'gaps' else 0
        count = min(count, 29)
        while len(self.gap_fields) < count:
            field = self.dimension_field()
            field.setDecimals(3)
            field.setRange(0, 100000)
            field.setKeyboardTracking(True)
            field.valueChanged.connect(self.layerPreviewChanged)
            row = FieldRow('Gap', 'width', field)
            row.label.setText(tr('Gap {number}', number=len(self.gap_fields) + 1))
            self.gap_layout.addWidget(row)
            self.gap_fields.append((field, row))
        for index, (_, row) in enumerate(self.gap_fields):
            row.setVisible(index < count)
        self.layerPreviewChanged.emit()

    def boundary_settings(self):
        if not self.use_boundary.isChecked():
            return None
        mode = self.distribution.currentData()
        gaps = tuple(field.value() for field, row in self.gap_fields if not row.isHidden()) if mode == 'gaps' else ()
        return tuple(field.value() for field in self.offset_fields), mode, gaps
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def request_generation(self):
        if self.editing_pallet:
            self.palletEditRequested.emit()
        elif self.editing_layer:
            self.layer_blocks.interpretText()
            self.layerEditRequested.emit()
        elif self.tabs.currentIndex() == 1:
            self.layerGenerationRequested.emit()
        elif self.embedded:
            self.panelGenerationRequested.emit()
        else:
            from src.ui.alert_dialog import AlertDialog

            try:
                self.configuration()
            except ValueError as exc:
                AlertDialog.warning(self, tr('Invalid pallet configuration'), tr(str(exc)))
                return
            self.accept()

    def cancel_edit(self):
<<<<<<< HEAD
        if self.editing_pallet:
=======
        if self.adding_to_layer:
            self.layerAdditionCanceled.emit()
        elif self.editing_pallet:
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            self.palletEditCanceled.emit()
        else:
            self.layerEditCanceled.emit()

<<<<<<< HEAD
=======
    def set_adding_to_layer(self, active):
        self.adding_to_layer = active
        self.layer_add_indicator.setVisible(active)
        self.layer_note.setVisible(not active)
        self.tabs.setTabVisible(0, not active)
        if active:
            self.tabs.setCurrentIndex(1)
        self.layer_placement_row.setVisible(not active)
        for button in (self.align_left_button, self.align_right_button,
                       self.align_front_button, self.align_back_button):
            button.setVisible(not active)
        self.alignment_reference_row.setVisible(not active and self.alignment_reference.count() == 2)
        self.cancel_button.setVisible(active or not self.embedded)
        self.generate_button.setText(tr('Add to Layer' if active else 'Generate'))
        self.update_layer_labels(self.layer_types.checkedId())
        self.layerPreviewChanged.emit()

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def set_pallet_editing(self, dimensions=None):
        self.editing_pallet = dimensions is not None
        if self.editing_pallet:
            self.tabs.setCurrentIndex(0)
            self.pallet_generation_ranges = [(field.minimum(), field.maximum())
                                             for field in (self.length, self.width, self.height)]
            for field, value in zip((self.length, self.width, self.height), dimensions):
                field.setRange(min(field.minimum(), round(value)), max(field.maximum(), round(value)))
                field.setValue(round(value))
        else:
            for field, limits in zip((self.length, self.width, self.height), self.pallet_generation_ranges):
                field.setRange(*limits)
        self.tabs.setTabEnabled(1, not self.editing_pallet)
        self.reset_button.setVisible(not self.editing_pallet)
        self.cancel_button.setVisible(self.editing_pallet or not self.embedded)
        self.generate_button.setText(tr('Apply' if self.editing_pallet else 'Generate'))

<<<<<<< HEAD
    def set_layer_editing(self, count=None, *, blocks_per_board=False):
        editing = count is not None
        if editing and not self.editing_layer:
=======
    def set_layer_editing(self, count=None, *, kind=None, blocks_per_board=False):
        editing = count is not None
        if editing and not self.editing_layer:
            self.generation_type = self.layer_types.checkedId()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            self.generation_count = self.layer_blocks.value()
            self.generation_count_max = self.layer_blocks.maximum()
            self.generation_label = self.layer_count_label.text()
            self.generation_note = self.layer_note.text()
        self.editing_layer = editing
<<<<<<< HEAD
        for widget in (*self.layer_types.buttons(), self.layer_length, self.layer_width,
                       self.layer_height, self.layer_orientation, self.layer_orientation_angle, self.layer_placement):
            widget.setEnabled(not editing)
        self.reset_button.setVisible(not editing)
        self.tabs.setTabEnabled(0, not editing)
=======
        type_index = 1 if kind == 'block' else 0
        with QSignalBlocker(self.layer_types):
            self.layer_types.button(type_index if editing else self.generation_type).setChecked(True)
        board = self.layer_types.button(0)
        board_label = tr('Crossboard' if kind == 'crossboard' else 'Board')
        board.setText(board_label)
        board.setAccessibleName(board_label)
        for button in self.layer_types.buttons():
            button.setVisible(not editing or self.layer_types.id(button) == type_index)
            button.setEnabled(not editing)
        for widget in (self.layer_length, self.layer_width,
                       self.layer_height, self.layer_orientation, self.layer_orientation_angle, self.layer_placement):
            widget.setEnabled(not editing)
        self.reset_button.setVisible(not editing)
        self.tabs.setTabVisible(0, not editing)
        self.boundary_toggle.setVisible(not editing)
        self.boundary_controls.setVisible(not editing and self.boundary_toggle.isChecked())
        self.layerPreviewChanged.emit()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.cancel_button.setVisible(editing or not self.embedded)
        self.generate_button.setText(tr('Apply' if editing else 'Generate'))
        with QSignalBlocker(self.layer_blocks):
            if editing:
                self.tabs.setCurrentIndex(1)
                self.layer_blocks.setMaximum(max(30 if blocks_per_board else 900, count))
                self.layer_blocks.setValue(count)
<<<<<<< HEAD
                if not blocks_per_board and self.layer_types.checkedId() == 1:
=======
                if not blocks_per_board and kind == 'block':
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                    self.layer_count_label.setText(tr('Number of Blocks'))
                else:
                    self.layer_count_label.setText(tr('Blocks per Board' if blocks_per_board else 'Number of Boards'))
                self.layer_note.setText(tr('Edit current layer'))
            else:
                self.layer_blocks.setMaximum(self.generation_count_max)
                self.layer_blocks.setValue(self.generation_count)
                self.layer_count_label.setText(self.generation_label)
                self.layer_note.setText(self.generation_note)
        if editing:
            self.layer_blocks.setFocus()
            self.layer_blocks.selectAll()

    def select_component_type(self, component):
        """Show the layer controls for a selected scene component."""
        if not component:
            return
        self.tabs.setCurrentIndex(1)
        type_index = {'board': 0, 'crossboard': 0, 'block': 1, 'stringer': 2}.get(component.get('kind'))
        if type_index is not None:
            self.layer_types.button(type_index).setChecked(True)
        self.sync_component_dimensions(component)

    def sync_component_dimensions(self, component):
        if not component:
            return
        self.set_layer_dimensions(component['length'], component['width'])

    def set_layer_dimensions(self, length, width):
        for field, value in ((self.layer_length, length), (self.layer_width, width)):
            with QSignalBlocker(field):
                field.setValue(value)

    def set_alignment_references(self, references):
        current = self.alignment_reference.currentData()
        with QSignalBlocker(self.alignment_reference):
            self.alignment_reference.clear()
            for direction in ('above', 'below'):
                if direction in references:
                    self.alignment_reference.addItem(direction.title(), direction)
            index = self.alignment_reference.findData(current)
            if index >= 0:
                self.alignment_reference.setCurrentIndex(index)
<<<<<<< HEAD
        self.alignment_reference_row.setVisible(len(references) == 2)
=======
        self.alignment_reference_row.setVisible(not self.adding_to_layer and len(references) == 2)
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self._user_moved = True
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            # The compositor must initiate moves on Wayland; X11 can also use
            # the system operation, with manual movement as a fallback.
            if self.windowHandle() and self.windowHandle().startSystemMove():
                self._drag_offset = None
            event.accept()
            return True
        if event.type() == QEvent.Type.MouseMove and self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return True
        if event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = None
            event.accept()
            return True
        return super().eventFilter(watched, event)

    def showEvent(self, event):
        super().showEvent(event)
        # Some window managers reposition dialogs while showing them, so anchor
        # after the native window has been created as well as on the next event.
        self.position_near_anchor()
        QTimer.singleShot(0, self.position_near_anchor)

    def position_near_anchor(self):
        if self.embedded or self.anchor_widget is None or self._user_moved:
            return
        anchor = self.anchor_widget.mapToGlobal(QPoint(self.anchor_widget.width(), 0))
        screen = QGuiApplication.screenAt(anchor) or self.screen()
        if screen is None:
            return
        available = screen.availableGeometry()
        size = self.size()
        x = max(available.left(), min(anchor.x() - size.width(), available.right() - size.width() + 1))
        y = max(available.top(), min(anchor.y(), available.bottom() - size.height() + 1))
        self.move(x, y)

    def on_layer_type_changed(self, index, checked):
        if not checked:
            return
<<<<<<< HEAD
        self.layer_count_label.setText(tr(('Number of Boards', 'Blocks per Board', 'Number of Stringers')[index]))
        self.layer_note.setText(tr(
            'Places blocks along each board in the reference layer. Placement chooses above or below the selected layer, or uses the outermost layer if nothing is selected.'
            if index == 1 else
            'Adds objects to the selected object’s layer. Without a selection, a new layer is added at the top or bottom.'))
        key = ('top_board', 'block', 'stringer')[index]
        with QSignalBlocker(self.layer_blocks):
            self.layer_blocks.setValue(self.layer_counts[key])
=======
        self.update_layer_labels(index)
        key = ('top_board', 'block', 'stringer')[index]
        with QSignalBlocker(self.layer_blocks):
            self.layer_blocks.setValue(self.layer_counts[key])
        self.update_gap_fields()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        defaults = self.layer_defaults[key]
        self.set_layer_dimensions(defaults['length'], defaults['width'])
        self.sync_horizontal_layer_length()
        deck_height = min(22.0, self.height.value() / 6)
        self.layer_height.setValue(self.height.value() - 3 * deck_height if key == 'block' else deck_height)

<<<<<<< HEAD
=======
    def update_layer_labels(self, index):
        block_label = 'Number of Blocks' if self.adding_to_layer or self.use_boundary.isChecked() else 'Blocks per Board'
        self.layer_count_label.setText(tr(('Number of Boards', block_label, 'Number of Stringers')[index]))
        if not self.adding_to_layer:
            self.layer_note.setText(tr(
                'Places blocks along each board in the reference layer. Placement chooses above or below the selected layer, or uses the outermost layer if nothing is selected.'
                if index == 1 else
                'Adds objects to the selected object’s layer. Without a selection, a new layer is added at the top or bottom.'))

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def remember_layer_count(self, value):
        index = self.layer_types.checkedId()
        if not self.editing_layer and 0 <= index < 3:
            self.layer_counts[('top_board', 'block', 'stringer')[index]] = value

    def sync_horizontal_layer_length(self, *_):
        orientation = self.layer_orientation.currentData()
        if orientation == 'custom':
            orientation = self.layer_orientation_angle.value() % 360
<<<<<<< HEAD
        if orientation == 0 and self.layer_types.checkedId() == 0 and not self.editing_layer:
=======
        if (orientation == 0 and self.layer_types.checkedId() == 0
                and not self.editing_layer and not self.adding_to_layer and not self.use_boundary.isChecked()):
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            self.layer_length.setValue(self.length.value())

    @staticmethod
    def dimension_field():
        field = PanelDoubleSpin()
        field.setRange(0.1, 10000)
        field.setDecimals(1)
        field.setSuffix(' mm')
        field.setGroupSeparatorShown(True)
        field.setKeyboardTracking(False)
        field.setAlignment(Qt.AlignmentFlag.AlignRight)
        return field

    @staticmethod
    def orientation_controls():
        combo = PanelCombo()
<<<<<<< HEAD
        combo.addItem('Horizontal (0°)', 0)
        combo.addItem('Vertical (90°)', 90)
        combo.addItem('Custom', 'custom')
=======
        for label, value in ORIENTATION_OPTIONS:
            combo.addItem(label, value)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        angle = PanelDoubleSpin()
        angle.setRange(-360, 360)
        angle.setDecimals(3)
        angle.setSuffix('°')
        angle.setKeyboardTracking(False)
        row = FieldRow('Orientation angle', 'orientation', angle)
        row.hide()
        combo.currentIndexChanged.connect(lambda: row.setVisible(combo.currentData() == 'custom'))
        return combo, angle, row

    @staticmethod
    def number_field(minimum, maximum, suffix):
        field = PanelSpin()
        field.setRange(minimum, maximum)
        field.setSuffix(suffix)
        field.setGroupSeparatorShown(True)
        field.setKeyboardTracking(False)
        field.setAlignment(Qt.AlignmentFlag.AlignRight)
        return field

    def reset_values(self):
        length, width, height, orientation, _ = self.DEFAULTS
        self.length.setValue(length)
        self.width.setValue(width)
        self.height.setValue(height)
        self.layer_orientation.setCurrentIndex(self.layer_orientation.findData(orientation))
        self.layer_orientation_angle.setValue(orientation)
        self.layer_placement.setCurrentIndex(0)
        self.layer_types.button(1).setChecked(True)
        self.reload_layer_defaults()
<<<<<<< HEAD
=======
        self.symmetric_offsets.setChecked(False)
        for field in self.offset_fields:
            field.setValue(0)
        for field, _ in self.gap_fields:
            field.setValue(0)
        self.distribution.setCurrentIndex(0)
        self.use_boundary.setChecked(False)
        self.boundary_toggle.setChecked(False)
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def reload_layer_defaults(self):
        self.layer_defaults = json.loads(LAYER_DEFAULTS_PATH.read_text(encoding='utf-8'))
        self.layer_counts = {key: max(1, min(30, int(default['count'])))
                             for key, default in self.layer_defaults.items()}
        self.on_layer_type_changed(self.layer_types.checkedId(), True)

<<<<<<< HEAD
    def configuration(self):
        if self.tabs.currentIndex() == 1:
            for field in (self.layer_length, self.layer_width, self.layer_height, self.layer_blocks):
                field.interpretText()
        for field in (self.length, self.width, self.height):
            field.interpretText()
=======
    def configuration(self, *, commit=True):
        if commit and self.tabs.currentIndex() == 1:
            for field in (self.layer_length, self.layer_width, self.layer_height, self.layer_blocks):
                field.interpretText()
        if commit:
            for field in (self.length, self.width, self.height):
                field.interpretText()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        count = self.layer_blocks.value() if self.tabs.currentIndex() == 1 else self.DEFAULTS[4]
        orientation = self.DEFAULTS[3]
        if self.tabs.currentIndex() == 1:
            orientation = self.layer_orientation.currentData()
            if orientation == 'custom':
<<<<<<< HEAD
                self.layer_orientation_angle.interpretText()
=======
                if commit:
                    self.layer_orientation_angle.interpretText()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                orientation = self.layer_orientation_angle.value() % 360
        return (self.length.value(), self.width.value(), self.height.value(), count, orientation)
