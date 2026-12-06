"""Geometry-driven selection of the layer sequence for the nail pistol."""

from dataclasses import replace

import qtawesome as qta

from PySide6.QtCore import QEvent, QPointF, QRectF, QSignalBlocker, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout,
                               QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QSizePolicy, QSpinBox, QStyle, QStyledItemDelegate, QToolButton, QVBoxLayout, QWidget)

from src.config.localization import tr
from src.config.paths import ASSETS_DIR
from src.config.theme import DialogContainer
from src.core.nails import NailSettings, combinations
from src.core.nail_patterns import NailBatch, NailPattern, normalized_pattern, zone_color
from src.ui.nailing_previews import NailProfilePreview, NailingPlanPreview


def ui_icon(name, color='#a6eaff'):
    return qta.icon(f'mdi6.{name}', color=color)


class ZoneCardDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        rect = QRectF(option.rect).adjusted(1, 2, -1, -2)
        accent = index.data(Qt.ItemDataRole.ForegroundRole).color()
        checked = index.data(Qt.ItemDataRole.CheckStateRole) == Qt.CheckState.Checked.value
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        fill = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        fill.setColorAt(0, QColor('#103b27' if selected and checked and index.row() == 0 else
                                  '#0b415a' if selected or hovered else '#08273c'))
        fill.setColorAt(1, QColor('#062219' if selected and checked and index.row() == 0 else '#03182b'))
        painter.setBrush(fill)
        border = QColor(accent)
        border.setAlpha(200 if selected else 68)
        painter.setPen(QPen(border, 1.1))
        painter.drawRoundedRect(rect, 9, 9)
        box = QRectF(rect.left() + 14, rect.center().y() - 10, 20, 20)
        painter.setPen(QPen(accent if checked else QColor('#5797b4'), 1.1))
        painter.setBrush(accent if checked else QColor('#0a2b42'))
        painter.drawRoundedRect(box, 4, 4)
        if checked:
            painter.setPen(QPen(QColor('#f0fffa'), 2))
            painter.drawLine(box.topLeft() + QPointF(4, 10), box.topLeft() + QPointF(8, 14))
            painter.drawLine(box.topLeft() + QPointF(8, 14), box.topLeft() + QPointF(16, 6))
        icon = index.data(Qt.ItemDataRole.DecorationRole)
        if icon:
            icon.paint(painter, QRectF(rect.left() + 49, rect.center().y() - 21, 65, 42).toRect())
        count = index.data(Qt.ItemDataRole.UserRole)
        badge = QRectF(rect.right() - 84, rect.center().y() - 13, 72, 26)
        painter.setPen(QPen(accent, .8))
        painter.setBrush(QColor('#073f33' if count == 2 else '#06344e'))
        painter.drawRoundedRect(badge, 13, 13)
        font = QFont(option.font)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(accent)
        painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, tr('{count} Layers', count=count))
        text = QRectF(rect.left() + 123, rect.top(), max(1, rect.width() - 215), rect.height())
        prefix, separator, tail = index.data().partition(' — ')
        painter.drawText(text, Qt.AlignmentFlag.AlignVCenter, prefix)
        text.setLeft(text.left() + painter.fontMetrics().horizontalAdvance(prefix))
        painter.setPen(QColor('#f1f8fc'))
        caption = painter.fontMetrics().elidedText(separator + tail, Qt.TextElideMode.ElideRight, max(1, int(text.width())))
        painter.drawText(text, Qt.AlignmentFlag.AlignVCenter, caption)
        painter.restore()

class ZoneListWidget(QListWidget):
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.position().toPoint())
            if item is not None:
                rect = self.visualItemRect(item)
                box = QRectF(rect.left() + 10, rect.center().y() - 14, 29, 28)
                if box.contains(event.position()):
                    self.setCurrentItem(item)
                    state = Qt.CheckState.Unchecked if item.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked
                    item.setCheckState(state)
                    event.accept()
                    return
        super().mouseReleaseEvent(event)


def section_title(text, icon_name):
    header = QWidget()
    header.setObjectName('nailSectionTitle')
    row = QHBoxLayout(header)
    row.setContentsMargins(10, 4, 8, 4)
    icon = QLabel()
    icon.setPixmap(ui_icon(icon_name).pixmap(24, 24))
    row.addWidget(icon)
    label = QLabel(tr(text))
    label.setObjectName('nailSectionLabel')
    row.addWidget(label, 1)
    return header, row


def field_label(text, icon_name):
    label = QWidget()
    row = QHBoxLayout(label)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(7)
    icon = QLabel()
    icon.setPixmap(ui_icon(icon_name).pixmap(19, 19))
    row.addWidget(icon)
    row.addWidget(QLabel(tr(text)), 1)
    return label


class PatternPicker(QWidget):
    currentIndexChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.keys = ('vertical', 'horizontal', 'triangle')
        self.buttons = QButtonGroup(self)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        for index, key in enumerate(self.keys):
            button = QToolButton()
            button.setAutoRaise(False)
            button.setCheckable(True)
            button.setText(tr(key.title()))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setIconSize(QSize(44, 32))
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.setMinimumHeight(68)
            image = QPixmap(44, 32)
            image.fill(Qt.GlobalColor.transparent)
            painter = QPainter(image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(QColor('#91aab9'), .75))
            painter.setBrush(QColor('#edf6fa'))
            for x, y in normalized_pattern(3, key):
                painter.drawEllipse(QPointF(22 + x * 27, 16 + y * 21), 3, 3)
            painter.end()
            button.setIcon(QIcon(image))
            self.buttons.addButton(button, index)
            layout.addWidget(button, 1)
        self.buttons.idToggled.connect(self.selection_changed)
        self.setCurrentIndex(0)

    def selection_changed(self, index, checked):
        if checked:
            self.currentIndexChanged.emit(index)

    def currentData(self):
        return self.keys[self.buttons.checkedId()]

    def findData(self, key):
        return self.keys.index(key) if key in self.keys else -1

    def setCurrentIndex(self, index):
        if 0 <= index < len(self.keys):
            self.buttons.button(index).setChecked(True)


class NailPlacementDialog(DialogContainer):
    previewChanged = Signal(object, bool)

    def __init__(self, controller, previous=None, parent=None, *, profiles=None):
        super().__init__(parent, header=False)
        self.setObjectName('nailPlacementSettings')
        self.controller = controller
        self.result_settings = None
        self.result_patterns = ()
        self.result_plan = None
        self.automatic_placement = True
        self.settings_only = False
        self.selection = None
        self.previous = previous
        self.profiles = dict(profiles or {})
        self.zone_counts = {}
        self.zone_invalid = {}
        self.zone_orientations = {}
        self.hover_zone = None
        self.setWindowTitle(tr('Nail Placement Settings'))
        nail_icon = QIcon(str(ASSETS_DIR / 'icons' / 'nail.png'))
        self.setWindowIcon(nail_icon)
        self.setStyleSheet(self.styleSheet() + """
            QLabel#nailDialogTitle { font-size: 25px; font-weight: 750; color: #f5fbff; }
            QLabel#nailSubtitle { font-size: 14px; color: #b8eaff; }
            QLabel#nailSectionLabel { font-size: 17px; font-weight: 750; color: #f2f9ff; }
            QWidget#nailSectionTitle { border-radius: 9px; background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 #11567a, stop:.47 #073551, stop:1 #062238); }
            QGroupBox { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #071d30,stop:1 #08283d);
                        border: 1px solid #2689ad; border-radius: 13px; margin: 0; padding: 3px; }
            QListWidget { background: #041a2b; border: 1px solid #215a75; border-radius: 9px; padding: 3px; }
            QToolButton, QPushButton, QComboBox, QSpinBox, QDoubleSpinBox {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #125172,stop:.47 #0a3550,stop:1 #052437);
                border: 1px solid #327a9a; border-radius: 8px; color: #eefaff; }
            QToolButton:hover, QPushButton:hover { border-color: #83e4ff; background: #134b68; }
            QToolButton:checked { border: 2px solid #77eaff; background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 #148fc7, stop:1 #073657); }
            QToolButton { padding: 5px; }
            QPushButton { padding: 6px 10px; }
            QPushButton#generateNails { font-weight: bold; border: 1px solid #6ef1ff;
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #00c9f2,stop:.45 #087aaf,stop:1 #07496f); }
            QPushButton#generateNails:disabled { background: #163247; border-color: #365568; }
            QLabel#nailSummary { padding: 7px; }
        """)
        available = self.screen().availableGeometry()
        self.resize(min(1536, available.width() - 18), min(1024, available.height() - 18))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 7, 13, 12)
        layout.setSpacing(8)
        header = QWidget()
        title_row = QHBoxLayout(header)
        title_row.setContentsMargins(9, 0, 5, 1)
        emblem = QLabel()
        emblem.setPixmap(ui_icon('hammer').pixmap(39, 39))
        emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        emblem.setFixedSize(58, 58)
        emblem.setStyleSheet('background: #09527a; border: 1px solid #58b9d9; border-radius: 29px;')
        title_row.addWidget(emblem)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        title = QLabel(self.windowTitle())
        title.setObjectName('nailDialogTitle')
        subtitle = QLabel(tr('Configure nailing zones, nail parameters and placement pattern.'))
        subtitle.setObjectName('nailSubtitle')
        titles.addWidget(title)
        titles.addWidget(subtitle)
        title_row.addLayout(titles, 1)
        close = QToolButton()
        close.setIcon(ui_icon('close'))
        close.setAccessibleName(tr('Close'))
        close.setFixedSize(36, 36)
        close.clicked.connect(self.reject)
        title_row.addWidget(close)
        for drag_surface in (header, title, subtitle, emblem):
            drag_surface.installEventFilter(self)
        layout.addWidget(header)
        sections = QHBoxLayout()
        self.lists = {}
        self.rows = {}
        for direction, title in (('top', 'Nailing From Top'), ('bottom', 'Nailing From Bottom')):
            group = QGroupBox()
            column = QVBoxLayout(group)
            column.setContentsMargins(5, 4, 5, 4)
            column.setSpacing(3)
            heading, _ = section_title(title, 'arrow-collapse-down' if direction == 'top' else 'arrow-collapse-up')
            column.addWidget(heading)
            choices = ZoneListWidget()
            choices.setItemDelegate(ZoneCardDelegate(choices))
            choices.setWordWrap(True)
            choices.setMouseTracking(True)
            choices.viewport().installEventFilter(self)
            choices.itemEntered.connect(lambda item, side=direction: self.hover_row(side, item))
            choices.viewportEntered.connect(self.clear_hover)
            choices.setIconSize(QSize(70, 52))
            choices.currentRowChanged.connect(lambda row, side=direction: self.choose(side, row))
            choices.itemChanged.connect(lambda item, side=direction: self.enable_row(side, item))
            group.setMinimumWidth(315)
            group.setMaximumHeight(180)
            choices.setMinimumHeight(110)
            column.addWidget(choices)
            sections.addWidget(group, 1)
            self.lists[direction] = choices
        layout.addLayout(sections)

        settings = QFormLayout()
        settings.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.settings_group = QGroupBox()
        config_layout = QVBoxLayout(self.settings_group)
        heading, _ = section_title('Nail Configuration', 'cog')
        config_layout.addWidget(heading)
        settings.setContentsMargins(8, 0, 8, 0)
        settings.setVerticalSpacing(4)
        config_layout.addLayout(settings)
        config_layout.addStretch()
        self.settings_group.setMaximumWidth(435)
        self.count = QSpinBox()
        self.count.setRange(1, 100)
        self.count.setKeyboardTracking(False)
        self.count.valueChanged.connect(self.settings_changed)
        settings.addRow(field_label('Nails per intersection', 'format-list-bulleted'), self.count)
        self.arrangement = PatternPicker()
        self.arrangement.currentIndexChanged.connect(self.settings_changed)
        pattern_settings = QFormLayout()
        pattern_settings.addRow(self.arrangement)
        self.triangle_options = QWidget()
        orientations = QHBoxLayout(self.triangle_options)
        orientations.setContentsMargins(0, 0, 0, 0)
        self.triangle_group = QButtonGroup(self)
        for orientation in (1, 2):
            button = QToolButton()
            button.setCheckable(True)
            button.setText(tr('Orientation {number}', number=orientation))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setIcon(QIcon(self.triangle_icon(orientation)))
            button.setIconSize(QSize(67, 48))
            button.setToolTip(tr('One nail at the top, two at the bottom.' if orientation == 1
                                 else 'Two nails at the top, one at the bottom.'))
            self.triangle_group.addButton(button, orientation)
            orientations.addWidget(button)
        self.triangle_group.button(1).setChecked(True)
        self.triangle_group.idClicked.connect(self.triangle_chosen)
        pattern_settings.addRow(tr('Triangle Orientation'), self.triangle_options)
        self.reverse_triangle = QCheckBox(tr('Reverse Triangle on Opposite Side'))
        self.reverse_triangle.setChecked(True)
        self.reverse_triangle.setToolTip(tr('Matching opposite intersections mirror the most recently chosen triangle in its local axes.'))
        self.reverse_triangle.toggled.connect(self.settings_changed)
        pattern_settings.addRow(self.reverse_triangle)
        self.triangle_hint = QLabel()
        self.triangle_hint.setWordWrap(True)
        pattern_settings.addRow(self.triangle_hint)
        self.settings_form = pattern_settings
        self.update_triangle_controls()

        self.margin = QDoubleSpinBox()
        self.margin.setRange(0, 10000)
        self.margin.setKeyboardTracking(False)
        self.margin.setValue(4)
        self.margin.valueChanged.connect(self.settings_changed)
        self.margin.setToolTip(tr('Minimum clear wood between the nail head rim and the intersection edge.'))
        settings.addRow(field_label('Edge Margin (mm)', 'arrow-expand-horizontal'), self.margin)
        self.spacing = QDoubleSpinBox()
        self.spacing.setRange(0, 10000)
        self.spacing.setKeyboardTracking(False)
        self.spacing.valueChanged.connect(self.settings_changed)
        self.spacing.setToolTip(tr('Center-to-center spacing. The head and shaft sizes also set a minimum.'))
        settings.addRow(field_label('Minimum Nail Spacing (mm)', 'arrow-expand-horizontal'), self.spacing)
        self.fields = {}
        for key, label, default, glyph in (('length', 'Nail Length (mm)', 50, 'ruler'),
                                          ('diameter', 'Nail Diameter (mm)', 3, 'diameter'),
                                          ('head', 'Nail Head Diameter (mm)', 8, 'circle-outline'),
                                          ('head_thickness', 'Nail Head Thickness (mm)', 1.2, 'database-outline'),
                                          ('final_depth', 'Final-layer Penetration (mm)', 8, 'arrow-collapse-down')):
            field = QDoubleSpinBox()
            field.setDecimals(2)
            field.setRange(0 if key == 'head_thickness' else .01, 100000)
            if key == 'head_thickness':
                field.setSpecialValueText(tr('Automatic'))
            field.setKeyboardTracking(False)
            field.setValue(getattr(previous, key) if previous else default)
            field.valueChanged.connect(self.settings_changed)
            self.fields[key] = field
            settings.addRow(field_label(label, glyph), field)
        self.fields['final_depth'].setToolTip(tr('Minimum penetration when using a manual nail length.'))
        self.automatic = QCheckBox(tr('Automatic nail length calculation'))
        self.automatic.setChecked(previous.automatic if previous else True)
        self.automatic.toggled.connect(self.settings_changed)
        settings.addRow(self.automatic)
        self.preview = QCheckBox(tr('Show nail preview'))
        self.preview.setChecked(previous.preview if previous else True)
        self.preview.toggled.connect(self.settings_changed)
        settings.addRow(self.preview)
        self.head_type = QComboBox()
        for label, identifier in (('Flat', 'flat'), ('Round', 'round'), ('Countersunk', 'countersunk')):
            self.head_type.addItem(tr(label), identifier)
        if previous:
            self.head_type.setCurrentIndex(self.head_type.findData(previous.head_type))
        self.head_type.currentIndexChanged.connect(self.settings_changed)
        settings.addRow(field_label('Head Type', 'circle-outline'), self.head_type)
        editor = QHBoxLayout()
        editor.addWidget(self.settings_group)
        self.pattern_preview = QLabel()
        self.pattern_preview.setAccessibleName(tr('Nail pattern preview'))
        center = QVBoxLayout()
        center.setSpacing(7)
        profile_box = QGroupBox()
        previews = QVBoxLayout(profile_box)
        heading, _ = section_title('Nail Profile', 'hammer')
        previews.addWidget(heading)
        center.addWidget(profile_box)
        pattern_box = QGroupBox()
        patterns = QVBoxLayout(pattern_box)
        heading, _ = section_title('Nailing Pattern', 'layers')
        patterns.addWidget(heading)
        center.addWidget(pattern_box, 1)
        self.nail_preview = NailProfilePreview(self)
        self.nail_preview.setAccessibleName(tr('2D nail profile'))
        self.nail_preview.setMinimumSize(250, 130)
        self.nail_preview.setMaximumHeight(160)
        previews.addWidget(self.nail_preview)
        patterns.addLayout(pattern_settings)
        patterns.addWidget(self.pattern_preview, 0, Qt.AlignmentFlag.AlignHCenter)
        patterns.addStretch()
        editor.addLayout(center, 1)
        preview_box = QGroupBox()
        pallet_previews = QVBoxLayout(preview_box)
        heading, preview_controls = section_title('Pallet Preview', 'cube-outline')
        for label, icon, action in (('Zoom in', 'magnify-plus-outline', lambda: self.pallet_preview.zoom_by(1.25)),
                                    ('Zoom out', 'magnify-minus-outline', lambda: self.pallet_preview.zoom_by(.8)),
                                    ('Expand preview', 'fullscreen', self.expand_pallet_preview),
                                    ('Fit', None, lambda: self.pallet_preview.reset_view())):
            button = QToolButton()
            if icon:
                button.setIcon(ui_icon(icon))
            else:
                button.setText(tr(label))
            button.setAccessibleName(tr(label))
            button.clicked.connect(action)
            preview_controls.addWidget(button)
        pallet_previews.addWidget(heading)
        self.pallet_preview = NailingPlanPreview(self)
        self.pallet_preview.setAccessibleName(tr('2D preview of nail positions on the pallet'))
        self.pallet_preview.setMinimumSize(315, 250)
        pallet_previews.addWidget(self.pallet_preview, 1)
        metrics = QWidget()
        metrics.setStyleSheet('QWidget#nailMetrics { background: #092e47; border-radius: 8px; }')
        metrics.setObjectName('nailMetrics')
        metrics_row = QHBoxLayout(metrics)
        metrics_row.setContentsMargins(7, 4, 7, 4)
        metrics_row.setSpacing(8)
        self.preview_counts = []
        for glyph, color in (('hammer', '#9feaff'), ('check-circle', '#33e47a'), ('close-circle', '#fd684f'),
                             ('cube-outline', '#aacfe8'), ('plus-circle', '#39eb74')):
            icon = QLabel()
            icon.setPixmap(ui_icon(glyph, color).pixmap(17, 17))
            metrics_row.addWidget(icon)
            count = QLabel()
            metrics_row.addWidget(count, 1)
            self.preview_counts.append(count)
        pallet_previews.addWidget(metrics)
        self.pallet_preview_status = QLabel()
        self.pallet_preview_status.setWordWrap(True)
        pallet_previews.addWidget(self.pallet_preview_status)
        editor.addWidget(preview_box, 2)
        layout.addLayout(editor, 1)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        self.summary.setObjectName('nailSummary')
        summary_panel = QGroupBox()
        summary_layout = QVBoxLayout(summary_panel)
        summary_layout.setContentsMargins(4, 4, 4, 4)
        summary_layout.setSpacing(2)
        summary_layout.addWidget(self.summary)
        self.warning_details = QLabel()
        self.warning_details.setWordWrap(True)
        self.warning_details.setTextFormat(Qt.TextFormat.PlainText)
        self.warning_details.setContentsMargins(8, 0, 8, 3)
        self.warning_details.setVisible(False)
        summary_layout.addWidget(self.warning_details)
        layout.addWidget(summary_panel)
        footer = QGroupBox()
        buttons = QHBoxLayout(footer)
        buttons.setContentsMargins(7, 4, 7, 4)
        self.debug_zones = QCheckBox(tr('Geometry debug'))
        self.debug_zones.toggled.connect(lambda _: self.refresh_summary())
        buttons.addWidget(self.debug_zones)
        self.debug_button = QPushButton(tr('Geometry details'))
        self.debug_button.setVisible(False)
        self.debug_zones.toggled.connect(self.debug_button.setVisible)
        self.debug_button.clicked.connect(self.show_geometry_details)
        self.debug_dialog = None
        buttons.addWidget(self.debug_button)
        buttons.addStretch()
        cancel = QPushButton(ui_icon('close'), tr('Cancel'))
        cancel.clicked.connect(self.reject)
        self.start_button = QPushButton(ui_icon('lightning-bolt'), tr('Generate Nails'))
        self.start_button.setObjectName('generateNails')
        self.start_button.clicked.connect(lambda: self.start())
        self.manual_layers = QComboBox()
        self.manual_layers.setToolTip(tr('Layer combination for manual nail placement only'))
        self.manual_layers.currentIndexChanged.connect(lambda _: self.detail_timer.start())
        buttons.addWidget(self.manual_layers)
        self.manual_button = QPushButton(ui_icon('hammer'), tr('Place Manually'))
        self.manual_button.clicked.connect(lambda: self.start(automatic=False))
        buttons.addWidget(cancel)
        self.save_settings_button = QPushButton(ui_icon('content-save-outline'), tr('Save Nail Settings'))
        self.save_settings_button.clicked.connect(self.save_settings)
        buttons.addWidget(self.save_settings_button)
        buttons.addWidget(self.manual_button)
        buttons.addWidget(self.start_button)
        layout.addWidget(footer)
        self.detail_timer = QTimer(self)
        self.detail_timer.setInterval(50)
        self.detail_timer.setSingleShot(True)
        self.detail_timer.timeout.connect(self.refresh_summary)
        self.refresh_layers()
        controller.partsChanged.connect(self.refresh_layers)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        background = QLinearGradient(0, 0, self.width(), self.height())
        background.setColorAt(0, QColor('#091929'))
        background.setColorAt(1, QColor('#102b42'))
        painter.setBrush(background)
        painter.setPen(QPen(QColor('#3f8197'), 1))
        shell = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        painter.drawRoundedRect(shell, 16, 16)
        clip = QPainterPath()
        clip.addRoundedRect(shell, 16, 16)
        painter.setClipPath(clip)
        ribbon = QPainterPath(QPointF(0, 0))
        ribbon.lineTo(self.width(), 0)
        ribbon.cubicTo(self.width() * .83, 0, self.width() * .81, 89, self.width() * .62, 48)
        ribbon.cubicTo(self.width() * .44, 7, self.width() * .31, 25, 0, 40)
        ribbon.closeSubpath()
        glow = QLinearGradient(0, 0, self.width() * .75, 55)
        glow.setColorAt(0, QColor('#09253d'))
        glow.setColorAt(.6, QColor('#0b4b73'))
        glow.setColorAt(1, QColor('#07a9e5'))
        painter.fillPath(ribbon, glow)

    def expand_pallet_preview(self):
        dialog = DialogContainer(self)
        dialog.setWindowTitle(tr('Pallet Preview'))
        dialog.resize(880, 640)
        layout = QVBoxLayout(dialog)
        preview = NailingPlanPreview(dialog)
        preview.set_pallet(self.pallet_preview.pallet)
        preview.set_plan(self.pallet_preview.areas, self.pallet_preview.nails, self.pallet_preview.underside)
        layout.addWidget(preview)
        dialog.exec()
        dialog.deleteLater()

    def make_settings(self, direction, layers):
        return NailSettings(direction, tuple(layer.id for layer in layers),
                            **{key: field.value() for key, field in self.fields.items()},
                            automatic=self.automatic.isChecked(), preview=self.preview.isChecked(),
                            head_type=self.head_type.currentData())

    @staticmethod
    def key(direction, layers):
        return direction, tuple(layer.id for layer in layers)

    def current_patterns(self):
        return tuple(self.profiles[self.key(direction, layers)] for direction, rows in self.rows.items()
                     for layers in rows)

    def enabled_patterns(self):
        return tuple(pattern for pattern in self.current_patterns() if pattern.enabled)

    @staticmethod
    def span(layers):
        return max(layer.high for layer in layers) - min(layer.low for layer in layers)

    @staticmethod
    def nominal(layers, settings):
        previous = layers[0]
        final = layers[-1]
        reach = previous.high - final.high if settings.direction == 'top' else final.low - previous.low
        return reach + settings.final_depth

    def refresh_layers(self):
        preferred = None
        if self.selection:
            preferred = (self.selection[0], tuple(layer.id for layer in self.selection[1]))
        elif self.previous:
            preferred = (self.previous.direction, self.previous.layer_ids)
        self.assembly = self.controller.nailing_assembly()
        self.update_pallet_geometry()
        self.rows = {side: combinations(self.assembly.layers, side)[:2] for side in self.lists}
        self.hover_zone = None
        enable_default = not self.profiles
        for side, rows in self.rows.items():
            for index, layers in enumerate(rows):
                key = self.key(side, layers)
                if key not in self.profiles:
                    self.profiles[key] = NailPattern(NailSettings(*key), enabled=enable_default and side == 'top' and index == 0)
        self.fill_rows()
        selected = None
        if preferred:
            side, ids = preferred
            selected = next(((side, idx) for idx, row in enumerate(self.rows[side])
                             if tuple(layer.id for layer in row) == ids[:3]), None)
        self.selection = None
        self.manual_layers.hide()
        if self.rows['top']:
            side, index = selected or ('top', 0)
            with QSignalBlocker(self.lists[side]):
                self.lists[side].setCurrentRow(index)
            self.choose(side, index)
            if preferred and len(preferred[1]) > 3:
                manual_index = self.manual_layers.findData(preferred[1])
                if manual_index >= 0:
                    self.manual_layers.setCurrentIndex(manual_index)
        else:
            self.refresh_summary()

    def fill_rows(self):
        for side, widget in self.lists.items():
            current = widget.currentRow()
            with QSignalBlocker(widget):
                while widget.count() > len(self.rows[side]):
                    widget.takeItem(widget.count() - 1)
                for index, layers in enumerate(self.rows[side]):
                    profile = self.profiles[self.key(side, layers)]
                    settings = profile.settings
                    names = ' + '.join(tr('Layer {number} · {name} ({thickness} mm)', number=layer.number,
                                          name=tr(layer.name), thickness=f'{layer.thickness:g}') for layer in layers)
                    range_text = tr('Stack: {span} mm · Approx. nail: {length} mm',
                                    span=f'{self.span(layers):.2f}', length=f'{self.nominal(layers, settings):.2f}')
                    pattern_text = tr('{count} nails · {pattern} · {diameter:g} mm diameter · {margin:g} mm margin · {length}',
                                      count=profile.count, pattern=tr(profile.arrangement.title()), diameter=settings.diameter,
                                      margin=profile.margin, length=tr('Auto length') if settings.automatic else f'{settings.length:g} mm')
                    count, nails = self.zone_counts.get(self.key(side, layers), (0, 0))
                    totals = tr('{count} detected intersections / {nails} new nails', count=count, nails=nails)
                    if profile.enabled:
                        invalid = self.zone_invalid.get(self.key(side, layers), 0)
                        totals = tr('{count} detected / {valid} valid / {invalid} invalid / {nails} new nails',
                                    count=count, valid=count - invalid, invalid=invalid, nails=nails)
                    else:
                        totals += ' / ' + tr('Disabled')
                    title = self.zone_title(layers)
                    item = widget.item(index)
                    if item is None:
                        item = QListWidgetItem(widget)
                    effective = self.zone_orientations.get(self.key(side, layers), set())
                    display = (replace(profile, triangle_orientation=next(iter(effective)))
                               if len(effective) == 1 else profile)
                    item.setIcon(QIcon(self.pattern_image(display, QSize(70, 52))))
                    item.setText(title)
                    item.setForeground(QColor(zone_color(len(layers))))
                    item.setCheckState(Qt.CheckState.Checked if profile.enabled else Qt.CheckState.Unchecked)
                    item.setToolTip(f'{names}\n{range_text}\n{pattern_text}\n{totals}')
                    item.setData(Qt.ItemDataRole.UserRole, len(layers))
                    item.setSizeHint(QSize(0, 49))
                if current < widget.count():
                    widget.setCurrentRow(current)

    def choose(self, direction, row):
        if row < 0:
            return
        other = self.lists['bottom' if direction == 'top' else 'top']
        with QSignalBlocker(other):
            other.setCurrentRow(-1)
        self.selection = direction, self.rows[direction][row]
        self.hover_zone = None
        layers = self.selection[1]
        self.settings_group.setAccessibleName(self.zone_title(layers))
        with QSignalBlocker(self.manual_layers):
            self.manual_layers.clear()
            for run in combinations(self.assembly.layers, direction):
                text = ' + '.join(f'L{layer.number}' for layer in run)
                self.manual_layers.addItem(tr('Manual: {layers}', layers=text), self.key(direction, run)[1])
            self.manual_layers.setCurrentIndex(row)
        self.manual_layers.setVisible(self.manual_layers.count() > len(self.rows[direction]))
        profile = self.profiles[self.key(*self.selection)]
        settings = profile.settings
        for widget, value in [(field, getattr(settings, name)) for name, field in self.fields.items()] + [
                (self.count, profile.count), (self.margin, profile.margin), (self.spacing, profile.spacing)]:
            with QSignalBlocker(widget):
                widget.setValue(value)
        self.triangle_group.button(profile.triangle_orientation).setChecked(True)
        for widget, value in ((self.automatic, settings.automatic), (self.preview, settings.preview),
                              (self.reverse_triangle, profile.reverse_triangle)):
            with QSignalBlocker(widget):
                widget.setChecked(value)
        for widget, key in ((self.arrangement, profile.arrangement), (self.head_type, settings.head_type)):
            with QSignalBlocker(widget):
                widget.setCurrentIndex(widget.findData(key))
        self.fields['length'].setEnabled(not self.automatic.isChecked())
        self.update_nail_preview()
        self.update_triangle_controls()
        self.detail_timer.start()

    @staticmethod
    def zone_title(layers):
        names = ' + '.join(f'L{layer.number}' for layer in layers)
        return tr('Zone A — {layers} only', layers=names) if len(layers) == 2 else tr('Zone B — {layers}', layers=names)

    def hover_row(self, side, item):
        row = self.lists[side].row(item)
        if 0 <= row < len(self.rows[side]):
            key = self.key(side, self.rows[side][row])
            if key != self.hover_zone:
                self.hover_zone = key
                self.detail_timer.start()

    def clear_hover(self):
        if self.hover_zone is not None:
            self.hover_zone = None
            self.detail_timer.start()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Leave and any(obj is widget.viewport() for widget in self.lists.values()):
            self.clear_hover()
        return super().eventFilter(obj, event)

    def update_triangle_controls(self):
        visible = self.count.value() == 3 and self.arrangement.currentData() == 'triangle'
        for widget in (self.triangle_options, self.reverse_triangle, self.triangle_hint):
            self.settings_form.setRowVisible(widget, visible)

    def triangle_chosen(self, _orientation):
        if self.selection:
            key = self.key(*self.selection)
            precedence = max((profile.triangle_precedence for profile in self.profiles.values()), default=0) + 1
            self.profiles[key] = replace(self.profiles[key], triangle_precedence=precedence)
        self.settings_changed()

    def settings_changed(self):
        self.fields['length'].setEnabled(not self.automatic.isChecked())
        if hasattr(self, 'detail_timer'):
            self.update_triangle_controls()
            self.update_nail_preview()
            if self.selection:
                key = self.key(*self.selection)
                self.profiles[key] = replace(self.profiles[key],
                                             settings=self.make_settings(*self.selection), count=self.count.value(),
                                             arrangement=self.arrangement.currentData(), margin=self.margin.value(),
                                             spacing=self.spacing.value(),
                                             triangle_orientation=self.triangle_group.checkedId(),
                                             reverse_triangle=self.reverse_triangle.isChecked())
                self.draw_pattern(self.profiles[key])
            self.detail_timer.start()

    @staticmethod
    def triangle_icon(orientation):
        image = QPixmap(67, 48)
        image.fill(QColor('#0a2237'))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for u, v in normalized_pattern(3, 'triangle', orientation):
            x, y = 33.5 + u * 42, 24 + v * 28
            metal = QRadialGradient(QPointF(x - 1.7, y - 2.1), 8)
            metal.setColorAt(0, QColor('#f5fafb'))
            metal.setColorAt(.56, QColor('#acbbc3'))
            metal.setColorAt(1, QColor('#566673'))
            painter.setBrush(metal)
            painter.setPen(QPen(QColor('#202f3d'), .85))
            painter.drawEllipse(QPointF(x, y), 6, 6)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(245, 252, 255, 66), .6))
            painter.drawEllipse(QPointF(x, y), 4.7, 4.7)
        painter.end()
        return image

    def enable_row(self, side, item):
        row = self.lists[side].row(item)
        if row >= 0:
            key = self.key(side, self.rows[side][row])
            self.profiles[key] = replace(self.profiles[key], enabled=item.checkState() == Qt.CheckState.Checked)
            self.detail_timer.start()

    def update_nail_preview(self):
        self.nail_preview.set_specification(
            *(self.fields[field].value() for field in ('length', 'diameter', 'head', 'head_thickness')),
            self.head_type.currentData(),
        )

    @staticmethod
    def pattern_image(profile, size):
        image = QPixmap(size)
        image.fill(QColor('#0a2237'))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(image.rect()).adjusted(8, 8, -8, -8)
        color = QColor(zone_color(len(profile.settings.layer_ids)))
        painter.setPen(QPen(color, 1))
        painter.drawRoundedRect(box, 5, 5)
        if profile.arrangement != 'triangle' or profile.count >= 3:
            painter.setBrush(color)
            radius = 2 if size.width() < 100 else 3
            for x, y in normalized_pattern(profile.count, profile.arrangement, profile.triangle_orientation):
                painter.drawEllipse(QPointF(box.center().x() + x * box.width() * .78,
                                            box.center().y() + y * box.height() * .75), radius, radius)
        painter.end()
        return image

    def draw_pattern(self, profile):
        self.pattern_preview.setPixmap(self.pattern_image(profile, QSize(192, 110)))

    def update_pallet_geometry(self):
        self.pallet_preview.set_pallet(self.controller.parts)

    def update_pallet_preview(self, areas, nails, key):
        enabled = self.preview.isChecked()
        direction = key[0] if key else 'top'
        self.pallet_preview.set_plan(
            [area.as_dict() for area in areas if self.debug_zones.isChecked() or not area.warning] if enabled else [],
            [nail.as_dict(self.assembly.parts[nail.parent_id]) for nail in nails] if enabled else [],
            direction == 'bottom',
        )
        if not key:
            self.pallet_preview_status.setText(tr('Select a layer combination to preview nail positions.'))
            self.pallet_preview_status.show()
            for label in self.preview_counts:
                label.clear()
            return
        if not enabled:
            message = tr('Nail preview is hidden.')
        elif not areas:
            message = tr('No exclusive intersections for this combination.')
            if len(key[1]) == 2 and len(self.assembly.layers) >= 3:
                message += ' ' + tr('Areas that also contain the next layer belong to the longer combination.')
        elif not nails:
            warning = next((area.warning for area in areas if area.warning), '')
            message = tr(warning) if warning else tr('No additional nails for this combination.')
        elif not self.profiles[key].enabled:
            message = tr('{count} preview nails. Enable this combination to include them when generating.',
                         count=len(nails))
        else:
            message = tr('{count} planned nails for this combination', count=len(nails))
        if enabled and areas:
            valid = sum(not area.warning for area in areas)
            message += '\n' + tr('{detected} detected / {valid} valid / {invalid} invalid / {existing} already placed',
                                  detected=len(areas), valid=valid, invalid=len(areas) - valid,
                                  existing=sum(area.existing_count for area in areas))
        self.pallet_preview_status.setText(message)
        self.pallet_preview_status.setVisible(not enabled or not nails or not self.profiles[key].enabled)
        self.pallet_preview.setToolTip(message + '\n' + tr('Scroll to zoom. Drag to pan. Double-click to fit.'))
        valid = sum(not area.warning for area in areas)
        existing = sum(area.existing_count for area in areas)
        for label, wording, number in zip(self.preview_counts, ('Planned', 'Valid', 'Invalid', 'Existing', 'New'),
                                          (len(nails) + existing, valid, len(areas) - valid, existing, len(nails))):
            label.setText(f'{number} {tr(wording)}')

    @staticmethod
    def preview_zone(batch, key):
        return NailBatch(
            [nail for nail in batch.nails if ('top' if nail.ny > 0 else 'bottom', nail.connected_layers) == key],
            [area for area in batch.intersections if area.zone == key],
            key,
        )

    def refresh_summary(self):
        self.detail_timer.stop()
        patterns = self.current_patterns()
        batch = self.controller.plan_nail_batch(patterns, include_disabled=True)
        self.current_plan = (self.controller.nail_plan_state(), batch)
        self.zone_counts = {}
        self.zone_invalid = {}
        self.zone_orientations = {}
        for area in batch.intersections:
            count, nails = self.zone_counts.get(area.zone, (0, 0))
            self.zone_counts[area.zone] = count + 1, nails + area.nail_count
            if area.warning:
                self.zone_invalid[area.zone] = self.zone_invalid.get(area.zone, 0) + 1
            if area.triangle_orientation:
                self.zone_orientations.setdefault(area.zone, set()).add(area.triangle_orientation)
        self.fill_rows()
        self.start_button.setEnabled(bool(batch.nails))
        self.save_settings_button.setEnabled(bool(patterns))
        key = self.hover_zone or (self.key(*self.selection) if self.selection else ())
        selected = self.preview_zone(batch, key)
        if key and self.preview.isChecked() and selected.intersections and not self.profiles[key].enabled:
            profile = self.profiles[key]
            hypothetical = self.controller.plan_nail_batch(
                replace(pattern, enabled=True) if pattern is profile else pattern for pattern in patterns
            )
            selected = self.preview_zone(hypothetical, key)
        self.update_pallet_preview(selected.intersections, selected.nails, key)
        show_debug = self.debug_zones.isChecked()
        zones = selected.intersections if show_debug else [area for area in selected.intersections if not area.warning]
        self.previewChanged.emit(NailBatch(selected.nails, zones, selected.zone), self.preview.isChecked())
        self.debug_intersections = [area for area in batch.intersections if area.zone != key] + list(selected.intersections)
        if self.debug_dialog is not None and self.debug_dialog.isVisible():
            self.debug_text.setPlainText(self.geometry_details())
        if not self.selection:
            self.manual_button.setEnabled(False)
            self.summary.setText(tr('At least two wooden layers are needed to start nailing.'))
            self.warning_details.hide()
            return
        direction, layers = self.selection
        current_key = self.key(direction, layers)
        profile = self.profiles[current_key]
        settings = profile.settings
        current = selected if key == current_key else self.preview_zone(batch, current_key)
        effective = {area.triangle_orientation for area in current.intersections if area.triangle_orientation}
        if len(effective) == 1:
            orientation = next(iter(effective))
            self.draw_pattern(replace(profile, triangle_orientation=orientation))
        else:
            orientation = profile.triangle_orientation
            self.draw_pattern(profile)
        if len(effective) > 1:
            hint = tr('Triangle orientation varies with the matching opposite zone.')
        elif any(area.triangle_mirrored for area in current.intersections):
            hint = tr('Mirrored from the opposite zone. Preview uses Orientation {number}.', number=orientation)
        else:
            hint = ''
        self.triangle_hint.setText(hint)
        self.triangle_hint.setVisible(profile.is_three_nail_triangle and bool(hint))
        if settings.automatic:
            lengths = [nail.length for nail in current.nails]
            field = self.fields['length']
            with QSignalBlocker(field):
                field.setValue(min(lengths) if lengths else max(.01, self.nominal(layers, settings)))
            field.setToolTip(tr('Calculated independently at each nail position.'))
        else:
            self.fields['length'].setToolTip('')
        self.update_nail_preview()
        manual_ids = self.manual_layers.currentData() or settings.layer_ids
        manual_final = next(layer for layer in self.assembly.layers if layer.id == manual_ids[-1])
        self.manual_button.setEnabled(settings.head >= settings.diameter
                                      and settings.final_depth <= manual_final.thickness + 1e-5)
        active = [area for area in batch.intersections if area.enabled]
        warnings = [' + '.join(area.names) + ' / ' + tr(area.warning) for area in active if area.warning]
        valid = sum(not area.warning for area in active)
        summary = tr('{detected} detected / {valid} valid / {invalid} invalid / {planned} planned / '
                     '{existing} existing / {new} new nails / {warnings} warnings',
                     detected=len(batch.intersections), valid=valid, invalid=len(active) - valid,
                     planned=len(batch.nails) + sum(area.existing_count for area in active),
                     existing=len(self.controller.nails), new=len(batch.nails), warnings=len(warnings))
        if not self.enabled_patterns():
            summary += '\n' + tr('Enable a layer combination to generate nails.')
        elif not any(area.enabled for area in batch.intersections):
            summary += '\n' + tr('The enabled combinations have no exclusive intersections.')
        self.warning_details.setText('\n'.join('\u2022  ' + warning for warning in warnings[:3]))
        self.warning_details.setVisible(bool(warnings))
        self.summary.setStyleSheet('background: #30271c; color: #ffdf85; border: 1px solid #a87938; border-radius: 9px;'
                                   if warnings else 'background: #07253b; color: #bfe8fa; border: 1px solid #2b7193; border-radius: 9px;')
        self.summary.setText(summary)
        self.summary.setToolTip('\n'.join(warnings))

    def geometry_details(self):
        lines = []
        for index, area in enumerate(self.debug_intersections, 1):
            direction, layers = area.zone
            zone = 'A' if len(layers) == 2 else 'B'
            lines.append(f'{index}. {direction.upper()} / Zone {zone} / {area.area_mm2:.2f} mm\u00b2')
            lines.append(f'   Layers: {", ".join(layers)}')
            lines.append(f'   Objects: {", ".join(area.object_ids)}')
            lines.append(f'   Polygon loops (X, Z mm): {len(area.outlines)}')
            for ring in area.outlines:
                lines.append('     ' + ' '.join(f'({x:.3f}, {z:.3f})' for x, z in ring))
            if area.warning:
                lines.append(f'   Rejected: {area.warning}')
            elif not area.enabled:
                lines.append('   Disabled')
            elif area.existing_count:
                lines.append(f'   Matches existing nails: {area.existing_count}')
            for x, y, z in area.nail_positions:
                lines.append(f'   Nail entry (X, Y, Z model mm): ({x:.3f}, {y:.3f}, {z:.3f})')
            lines.append('')
        return '\n'.join(lines) or tr('No physical intersections were detected.')

    def show_geometry_details(self):
        if self.debug_dialog is None:
            self.debug_dialog = QDialog(self)
            self.debug_dialog.setWindowTitle(tr('Nailing Geometry Debug'))
            self.debug_dialog.resize(760, 490)
            layout = QVBoxLayout(self.debug_dialog)
            self.debug_text = QPlainTextEdit()
            self.debug_text.setReadOnly(True)
            layout.addWidget(self.debug_text)
        self.debug_text.setPlainText(self.geometry_details())
        self.debug_dialog.show()

    def save_settings(self):
        self.settings_only = True
        self.accept()

    def start(self, *, automatic=True):
        if (self.detail_timer.isActive() or not hasattr(self, 'current_plan')
                or self.current_plan[0] != self.controller.nail_plan_state()):
            self.refresh_summary()
        button = self.start_button if automatic else self.manual_button
        if self.selection and button.isEnabled():
            self.result_patterns = self.enabled_patterns() if automatic else ()
            self.result_plan = self.current_plan if automatic else None
            self.result_settings = (self.result_patterns[0].settings if automatic
                                    else replace(self.profiles[self.key(*self.selection)].settings,
                                                 layer_ids=self.manual_layers.currentData()
                                                 or self.key(*self.selection)[1]))
            self.automatic_placement = automatic
            self.accept()
