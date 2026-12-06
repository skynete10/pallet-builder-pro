"""Qt Quick 3D pallet viewer embedded in the QWidget workspace."""

from src.config.paths import QML_DIR, ASSETS_DIR

from src.config.theme import theme_color, theme_css, PALETTE, METRICS, STANDARD_STYLE, install_theme, DialogContainer
from pathlib import Path
from html import escape

import qtawesome as qta
<<<<<<< HEAD
from PySide6.QtCore import QSize, QUrl, Qt, QTimer, QSignalBlocker, Signal
from PySide6.QtGui import QColor, QKeySequence, QPdfWriter, QShortcut, QTextDocument, QIcon, QCursor, QPixmap
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtQml import qmlRegisterType
from src.rendering.geometry import BeveledBoard, NailGeometry
from src.rendering.viewer_geometry import WireBoxGeometry

qmlRegisterType(BeveledBoard, "PalletGeometry", 1, 0, "BeveledBoard")
qmlRegisterType(NailGeometry, "PalletGeometry", 1, 0, "NailGeometry")
qmlRegisterType(WireBoxGeometry, "PalletGeometry", 1, 0, "WireBoxGeometry")
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget, QDoubleSpinBox, QPushButton, QDialog, QFormLayout, QCheckBox, QFileDialog, QScrollArea, QFrame, QListView, QMenu)
=======
from PySide6.QtCore import QEvent, QSettings, QSize, QUrl, Qt, QTimer, QSignalBlocker, Signal
from PySide6.QtGui import QColor, QKeySequence, QPdfWriter, QShortcut, QTextDocument, QIcon, QCursor, QPixmap
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtQml import qmlRegisterType
from src.rendering.geometry import register_board_qml_type
from src.rendering.nail_geometry import register_nail_qml_types
from src.rendering.viewer_geometry import WireBoxGeometry
from src.geometry.positioning.smart_placement import Bounds, RESIZE_HANDLES, SmartPlacementEngine
from src.geometry.planar import rotate_xz
from src.geometry.cutting import dimensions, local_bounds, vertical_bounds

register_board_qml_type()
register_nail_qml_types()
qmlRegisterType(WireBoxGeometry, "PalletGeometry", 1, 0, "WireBoxGeometry")
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget, QDoubleSpinBox, QPushButton, QDialog, QDialogButtonBox, QFormLayout, QCheckBox, QFileDialog, QScrollArea, QFrame, QListView, QListWidget, QListWidgetItem, QMenu, QWidgetAction)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
from src.controllers.scene_controller import SceneController
from src.ui.specifications import SpecificationsCard
from src.ui.component_editor import ComponentEditor
from src.rendering.viewer_2d import PalletTopView
from src.ui.pallet_templates import PalletTemplates
from src.ui.custom_panel_dialog import CustomPanelDialog
from src.ui.alert_dialog import AlertDialog
from src.ui.viewer_text import ViewerCaptions
from src.ui.viewer_toolbar import ViewerToolbar, ICONS as TOOLBAR_ICONS


from src.config.localization import tr, QComboBox

<<<<<<< HEAD
class PalletViewer(QWidget):
    projectNameChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QApplication
        install_theme(QApplication.instance())
=======
WOOD_LAYOUT_SETTING = 'viewer/woodLayout'

class PalletViewer(QWidget):
    projectNameChanged = Signal(str)

    def __init__(self, parent=None, *, nail_button=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QApplication
        install_theme(QApplication.instance())
        self.settings = QSettings('PalletBuilderPro', 'PalletBuilderPro')
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.setObjectName('viewer')
        self.controller = SceneController(self)
        self.controller.geometryError.connect(lambda message: AlertDialog.warning(self, tr('Pallet geometry'), tr(message)))
        self.controller.alignmentInfo.connect(lambda message: AlertDialog.information(self, tr('Alignment'), tr(message)))
        self.undo_shortcut = QShortcut(QKeySequence.StandardKey.Undo, self)
        self.undo_shortcut.activated.connect(self.controller.undo_stack.undo)
        self.redo_shortcut = QShortcut(QKeySequence.StandardKey.Redo, self)
        self.redo_shortcut.activated.connect(self.controller.undo_stack.redo)
<<<<<<< HEAD
        self.view = QQuickWidget(self)
=======
        self.smart_engine = None
        self.moving_parts = ()
        self.view = QQuickWidget(self)
        self.view.installEventFilter(self)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.view.setClearColor(QColor(theme_color('background')))
        self.view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.view.rootContext().setContextProperty('assetRoot', QUrl.fromLocalFile(str(ASSETS_DIR) + '/').toString())
        self.view.rootContext().setContextProperty('uiTheme', PALETTE)
        self.view.rootContext().setContextProperty('uiMetrics', METRICS)
        self.view.rootContext().setContextProperty('sceneController', self.controller)
        self.viewer_captions = ViewerCaptions(self)
        self.view.rootContext().setContextProperty('viewerStrings', self.viewer_captions)
        self.view.setSource(QUrl.fromLocalFile(str(QML_DIR / 'viewers' / 'PalletViewer.qml')))
        if self.view.rootObject():
            self.view.rootObject().viewerAction.connect(self.handle_viewer_action)
<<<<<<< HEAD
        self._fullscreen_host = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 3, 3, 3)
        layout.setSpacing(6)
        self.toolbar = ViewerToolbar(self)
        for name in ('top_view_button', 'nail_button', 'show_nails', 'rendering',
=======
            self.view.rootObject().objectContextMenuRequested.connect(self.show_layer_context_menu)
            self.view.rootObject().objectSelectionRequested.connect(self.select_viewer_object)
            self.view.rootObject().smartRayRequested.connect(self.update_smart_ray)
            self.view.rootObject().smartDropRequested.connect(self.drop_smart_board)
            self.view.rootObject().smartPointerExited.connect(self.clear_smart_ray)
            self.view.rootObject().existingDragStarted.connect(self.begin_existing_move)
            self.view.rootObject().existingDragSample.connect(self.update_existing_move)
            self.view.rootObject().existingDragEnded.connect(self.finish_existing_move)
            self.view.rootObject().existingFineRotate.connect(self.rotate_existing_move)
            self.view.rootObject().transformHoverChanged.connect(self.set_transform_hover_cursor)
            assets = ASSETS_DIR.resolve()
            saved_layout = (assets / self.settings.value(WOOD_LAYOUT_SETTING, '', type=str)).resolve()
            if (saved_layout.is_relative_to(assets) and saved_layout.is_file()
                    and saved_layout.name.startswith('wood_basecolor')):
                self.set_property('woodBaseColorSource', QUrl.fromLocalFile(str(saved_layout)))
        self._fullscreen_host = None
        self.last_nail_settings = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 3, 3, 3)
        layout.setSpacing(6)
        self.toolbar = ViewerToolbar(self, show_nail_button=nail_button is None)
        self.nail_button = self.toolbar.nail_button if nail_button is None else nail_button
        self.smart_ray = None
        self.rotation_cursor = QCursor(QIcon(str(ASSETS_DIR / 'icons' / 'viewer' / 'rotate.svg')).pixmap(28, 28), 14, 14)
        self.smart_candidates = []
        self.smart_index = 0
        self.smart_rotation = 0
        self.smart_manual = False
        self.smart_preview_timer = QTimer(self)
        self.smart_preview_timer.setSingleShot(True)
        self.smart_preview_timer.setInterval(12)
        self.smart_preview_timer.timeout.connect(self.refresh_smart_placement)
        self.toolbar.drag_board_button.toggled.connect(self.toggle_smart_placement)
        for name in ('top_view_button', 'show_nails', 'rendering',
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                     'table_button', 'open_xml_button', 'save_xml_button'):
            setattr(self, name, getattr(self.toolbar, name))
        self.top_view_button.toggled.connect(self.toggle_top_view)
        self.toolbar.clear_button.clicked.connect(self.controller.clear_all)
        self.nail_button.toggled.connect(self.toggle_nails)
        if self.view.rootObject():
            self.view.rootObject().cancelNails.connect(lambda: self.nail_button.setChecked(False))
            self.view.rootObject().modeChanged.connect(self.sync_rendering_control)
        self.escape_nails = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self.escape_nails.activated.connect(self.escape_viewer)
        self.show_nails.toggled.connect(lambda value: self.set_property('showNails', value))
        self.rendering.currentTextChanged.connect(self.set_rendering_mode)
        self.table_button.toggled.connect(self.toggle_table)
        self.toolbar.environment_button.clicked.connect(self.show_environment_settings)
        self.open_xml_button.clicked.connect(self.open_pallet_xml)
        self.save_xml_button.clicked.connect(self.save_pallet_xml)
        layout.addWidget(self.toolbar)
        workspace = QHBoxLayout()
        workspace.setSpacing(8)
        left = QVBoxLayout()
        left.setSpacing(8)
<<<<<<< HEAD
=======
        self.smart_options = QWidget()
        smart_form = QHBoxLayout(self.smart_options)
        smart_form.setContentsMargins(0, 0, 0, 0)
        snap_label = QLabel(tr('Snap tolerance'))
        self.smart_tolerance = QDoubleSpinBox()
        self.smart_tolerance.setRange(0, 500)
        self.smart_tolerance.setValue(45)
        self.smart_tolerance.setSuffix(' mm')
        self.smart_tolerance.setKeyboardTracking(False)
        snap_label.setBuddy(self.smart_tolerance)
        smart_form.addWidget(snap_label)
        smart_form.addWidget(self.smart_tolerance)
        smart_form.addStretch(1)
        self.smart_options.hide()
        left.addWidget(self.smart_options)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        viewers = QHBoxLayout()
        self.viewers_layout = viewers
        viewers.addWidget(self.view, 3)
        self.top_view = PalletTopView(self.controller, self)
        self.selection_shortcuts = []
        for viewport in (self.view, self.top_view):
            for key, action in ((QKeySequence.StandardKey.SelectAll, self.controller.selectAll),
                                (QKeySequence.StandardKey.Copy, self.controller.copy_selection),
                                (QKeySequence.StandardKey.Paste, self.controller.paste_selection),
                                (QKeySequence(Qt.Key.Key_Delete), self.controller.delete_selection)):
                shortcut = QShortcut(QKeySequence(key), viewport)
                shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
                shortcut.activated.connect(action)
                self.selection_shortcuts.append(shortcut)
        self.top_view.fullscreenRequested.connect(lambda: self.toggle_fullscreen(self.top_view))
        self.top_view.hide()
        viewers.addWidget(self.top_view, 2)
        left.addLayout(viewers, 1)
<<<<<<< HEAD
        self.nail_settings = QWidget()
        nail_form = QHBoxLayout(self.nail_settings)
        nail_form.setContentsMargins(0, 0, 0, 0)
        for label, prop, default in [('Length', 'nailLength', 50), ('Diameter', 'nailDiameter', 3),
                                     ('Head', 'nailHead', 6), ('Depth', 'nailDepth', 50)]:
            nail_form.addWidget(QLabel(tr(label + ' (mm)')))
            field = QDoubleSpinBox()
            field.setRange(0.1, 1000)
            field.setValue(default)
            field.valueChanged.connect(lambda value, name=prop: self.set_property(name, value))
            nail_form.addWidget(field)
        head_type = QComboBox()
        head_type.addItems(['flat', 'round', 'countersunk'])
        head_type.currentTextChanged.connect(lambda value: self.set_property('nailHeadType', value))
        nail_form.addWidget(head_type)
        preview = QCheckBox(tr('Preview'))
        preview.setChecked(True)
        preview.toggled.connect(lambda value: self.set_property('nailPreview', value))
        nail_form.addWidget(preview)
        self.nail_settings.hide()
        left.addWidget(self.nail_settings)
=======
        self.show_nails.toggled.connect(self.top_view.set_nails_visible)
        self.controller.partsChanged.connect(self.refresh_nailing)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        bottom = QHBoxLayout()
        self.templates = PalletTemplates(self.controller, self)
        bottom.addWidget(self.templates, 3)
        self.specifications = SpecificationsCard(self.controller, self)
        self.specifications.hide()  # Kept as the source for PDF report values.
        self.component_editor = ComponentEditor(self.controller, self)
        bottom.addWidget(self.component_editor, 2)
        left.addLayout(bottom)
        workspace.addLayout(left, 1)
        self.edit_layer_target = None
<<<<<<< HEAD
=======
        self.add_layer_target = None
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.custom_panel = CustomPanelDialog(self, embedded=True)
        self.custom_panel.tabs.setCurrentIndex(1)
        self.controller.selectedChanged.connect(self.sync_selected_component_type)
        self.controller.partsChanged.connect(self.sync_selected_component_dimensions)
        self.custom_panel.panelGenerationRequested.connect(self.generate_custom_panel)
        self.custom_panel.layerGenerationRequested.connect(self.add_custom_layer)
        self.custom_panel.layerEditRequested.connect(self.apply_current_layer_edit)
        self.custom_panel.layerEditCanceled.connect(self.finish_current_layer_edit)
<<<<<<< HEAD
=======
        self.custom_panel.layerAdditionCanceled.connect(self.finish_adding_to_current_layer)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.custom_panel.palletEditRequested.connect(self.apply_pallet_edit)
        self.custom_panel.palletEditCanceled.connect(self.finish_pallet_edit)
        self.custom_panel.alignLeftRequested.connect(lambda: self.controller.align_custom_layer('left', self.custom_panel.alignment_reference.currentData()))
        self.custom_panel.alignRightRequested.connect(lambda: self.controller.align_custom_layer('right', self.custom_panel.alignment_reference.currentData()))
        self.custom_panel.alignFrontRequested.connect(lambda: self.controller.align_custom_layer('front', self.custom_panel.alignment_reference.currentData()))
        self.custom_panel.alignBackRequested.connect(lambda: self.controller.align_custom_layer('back', self.custom_panel.alignment_reference.currentData()))
        self.custom_panel.set_alignment_references(self.controller.adjacent_layers())
        self.templates.customRequested.connect(self.configure_custom_pallet)
<<<<<<< HEAD
        self.templates.group.idClicked.connect(
            lambda index: self.projectNameChanged.emit('')
            if self.controller.template_id == self.templates.template_ids[index] else None)
        custom_scroll = QScrollArea()
=======
        self.templates.group.idClicked.connect(self.close_custom_panel_for_preset)
        self.custom_scroll = custom_scroll = QScrollArea()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        custom_scroll.setWidgetResizable(True)
        custom_scroll.setFrameShape(QFrame.Shape.NoFrame)
        custom_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        custom_scroll.setMinimumWidth(344)
        custom_scroll.setMaximumWidth(360)
        custom_scroll.setWidget(self.custom_panel)
        custom_scroll.setStyleSheet(theme_css('QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: 0; }'))
        workspace.addWidget(custom_scroll)
<<<<<<< HEAD
=======
        custom_scroll.hide()
        self.layer_preview_timer = QTimer(self)
        self.layer_preview_timer.setSingleShot(True)
        self.layer_preview_timer.timeout.connect(self.update_layer_preview)
        self.custom_panel.layerPreviewChanged.connect(self.schedule_layer_preview)
        self.custom_panel.layerPreviewChanged.connect(self.refresh_smart_placement)
        self.smart_tolerance.valueChanged.connect(self.refresh_smart_placement)
        self.controller.partsChanged.connect(self.smart_scene_changed)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        layout.addLayout(workspace, 1)
        self.setStyleSheet('#viewer { background: transparent; border: none; }')

    def toggle_table(self, visible):
        self.set_property('tableVisible', visible)
        self.table_button.setToolTip(tr('Hide glass platform' if visible else 'Show glass platform'))
        name = 'visibility-on' if visible else 'visibility-off'
        self.table_button.setIcon(QIcon(str(TOOLBAR_ICONS / f'{name}.svg')))

    def toggle_nails(self, active):
<<<<<<< HEAD
        self.set_property('nailMode', active)
        self.nail_settings.setVisible(active)
        if active:
            self.view.setCursor(QCursor(QPixmap(str(ASSETS_DIR / 'cursors' / 'nail_gun.png')), 49, 53))
        else:
            self.view.unsetCursor()

=======
        if not active:
            self.controller.nailing_settings = None
            self.set_property('nailMode', False)
            self.set_property('nailPlacement', {})
            self.set_property('nailLayers', [])
            self.view.unsetCursor()
            return
        from src.ui.nail_settings import NailPlacementDialog

        dialog = NailPlacementDialog(self.controller, self.last_nail_settings, self, profiles=self.controller.nail_profiles)
        top_view_was_enabled = self.top_view_button.isChecked()
        self.top_view_button.setChecked(True)
        root = self.view.rootObject()
        camera_fields = ('orientation', 'pitch', 'yaw', 'distance', 'panX', 'panY', 'panZ')
        camera = {key: root.property(key) for key in camera_fields} if root else {}
        preview_direction = None

        def show_preview(batch, visible):
            nonlocal preview_direction
            if root and visible and batch.zone and batch.zone[0] != preview_direction:
                preview_direction = batch.zone[0]
                if preview_direction == 'bottom':
                    root.orient('Bottom')
                    root.setProperty('pitch', 58)
                elif root.property('orientation') == 'Bottom':
                    root.orient('ISO')
            self.show_nail_batch_preview(batch, visible)

        dialog.previewChanged.connect(show_preview)
        dialog.refresh_summary()
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        self.set_property('batchNailPreview', {'areas': [], 'nails': [], 'layers': []})
        if preview_direction:
            for key, value in camera.items():
                root.setProperty(key, value)
        self.top_view.set_nail_batch_preview([], [])
        self.top_view_button.setChecked(top_view_was_enabled)
        profiles = dialog.profiles
        if accepted and (dialog.settings_only or not dialog.automatic_placement):
            self.controller.set_nail_profiles(profiles)
        patterns = dialog.result_patterns
        planned = dialog.result_plan
        settings = dialog.result_settings
        automatic_placement = dialog.automatic_placement
        dialog.deleteLater()
        if not accepted or settings is None:
            with QSignalBlocker(self.nail_button):
                self.nail_button.setChecked(False)
            return
        self.finish_existing_move(False)
        self.toolbar.drag_board_button.setChecked(False)
        self.finish_adding_to_current_layer()
        self.finish_current_layer_edit()
        self.last_nail_settings = settings
        root = self.view.rootObject()
        if root and (settings.direction == 'bottom' or root.property('orientation') == 'Bottom'
                     or root.property('pitch') > 0):
            root.orient('Bottom' if settings.direction == 'bottom' else 'Top')
        if automatic_placement:
            self.nail_button.setChecked(False)
            try:
                batch = self.controller.auto_nail_pallet(patterns, profiles=profiles, preview=planned)
            except ValueError as exc:
                AlertDialog.warning(self, tr('Nail Placement Settings'), tr(str(exc)))
                return
            if not batch.nails:
                AlertDialog.information(self, tr('Nail Placement Settings'),
                                        tr('No additional valid nail positions were found for these layers.'))
            return
        self.controller.nailing_settings = settings
        self.set_property('nailLayers', list(settings.layer_ids))
        self.set_property('nailFromBottom', settings.direction == 'bottom')
        self.set_property('nailPreview', settings.preview)
        self.set_property('nailDiameter', settings.diameter)
        self.set_property('nailHead', settings.head)
        self.set_property('nailHeadThickness', settings.head_thickness)
        self.set_property('nailHeadType', settings.head_type)
        self.set_property('nailMode', True)
        self.set_property('nailHint', tr('Aim at the highlighted bottom face.' if settings.direction == 'bottom'
                                        else 'Aim at the highlighted top face.'))
        self.view.setCursor(QCursor(QPixmap(str(ASSETS_DIR / 'cursors' / 'nail_gun.png')), 49, 53))
        self.view.setFocus(Qt.FocusReason.OtherFocusReason)

    def show_nail_batch_preview(self, batch, visible):
        assembly = self.controller.nailing_assembly() if visible else None
        areas = [area.as_dict() for area in batch.intersections] if visible else []
        nails = [nail.as_dict(assembly.parts[nail.parent_id]) for nail in batch.nails
                 if assembly and nail.parent_id in assembly.parts and assembly.parts[nail.parent_id].visible]
        layers = []
        if assembly and batch.zone:
            color = areas[0]['color'] if areas else '#96c4dd'
            for layer in assembly.layers:
                if layer.id in batch.zone[1]:
                    boxes = [assembly.bounds[part.id] for part in layer.parts]
                    layers.append(dict(label=f'L{layer.number}', x=min(b[0][0] for b in boxes),
                                       y=(layer.low + layer.high) / 2, z=max(b[2][1] for b in boxes), color=color))
        self.set_property('batchNailPreview', {'areas': areas, 'nails': nails, 'layers': layers})
        self.top_view.set_nail_batch_preview(areas, nails)

    def refresh_nailing(self):
        settings = self.controller.nailing_settings
        if settings is not None:
            if not self.controller.nailing_assembly().allows(settings):
                self.nail_button.setChecked(False)
            else:
                self.set_property('nailPlacement', {})

    def toggle_smart_placement(self, active):
        if active:
            self.finish_existing_move(False)
        self.set_property('smartPlacementActive', active)
        self.smart_options.setVisible(active)
        self.clear_smart_ray()
        if active:
            self.nail_button.setChecked(False)
            self.finish_current_layer_edit()
            self.finish_pallet_edit()
            self.set_property('smartPlacementHint', tr('Hover over the pallet · R Rotate · Shift Free · Tab Cycle · Esc Cancel'))
            self.smart_engine = SmartPlacementEngine(self.controller._parts)
            self.smart_rotation = 0
            self.smart_manual = False
            self.view.setCursor(Qt.CursorShape.CrossCursor)
            self.view.setFocus(Qt.FocusReason.OtherFocusReason)
            self.set_layer_preview([])
        else:
            self.smart_engine = None
            self.view.unsetCursor()
        self.schedule_layer_preview()

    def clear_smart_ray(self):
        self.smart_preview_timer.stop()
        self.smart_ray = None
        self.smart_candidates = []
        self.smart_index = 0
        self.set_property('smartPlacement', {})

    def update_smart_ray(self, hit_id, origin, direction, hit_point, manual):
        if self.smart_engine is None:
            return
        self.smart_ray = (hit_id, (origin.x(), origin.y(), origin.z()),
                          (direction.x(), direction.y(), direction.z()),
                          (hit_point.x(), hit_point.y(), hit_point.z()) if hit_id else None)
        self.smart_manual = manual
        if not self.view.hasFocus():
            self.view.setFocus(Qt.FocusReason.MouseFocusReason)
        if not self.smart_preview_timer.isActive():
            self.smart_preview_timer.start()

    def smart_scene_changed(self):
        if self.moving_parts:
            self.finish_existing_move(False)
        if self.smart_engine is not None:
            self.smart_engine = SmartPlacementEngine(self.controller._parts)
            self.refresh_smart_placement()

    def refresh_smart_placement(self):
        self.smart_preview_timer.stop()
        if self.moving_parts:
            self.refresh_existing_move()
            return
        if self.smart_engine is None or self.smart_ray is None:
            return
        hit_id, origin, direction, hit_point = self.smart_ray
        panel = self.custom_panel
        angle = panel.layer_orientation.currentData()
        if angle == 'custom':
            angle = panel.layer_orientation_angle.value()
        dimensions = (panel.layer_length.value(), panel.layer_width.value(), panel.layer_height.value())
        settings = panel.boundary_settings()
        self.smart_candidates = self.smart_engine.solve(
            origin, direction, dimensions, (angle + self.smart_rotation) % 360,
            hit_id=hit_id, hit_point=hit_point, target_id=self.add_layer_target,
            offsets=settings[0] if settings is not None else (0, 0, 0, 0),
            tolerance=self.smart_tolerance.value(), snap=not self.smart_manual,
        )
        self.smart_index = 0
        self.show_smart_placement()

    def show_smart_placement(self):
        if not self.smart_candidates:
            self.set_property('smartPlacement', {})
            if self.moving_parts:
                self.set_transform_preview({})
            return
        placement = self.smart_candidates[self.smart_index]
        board, surface = placement.board, placement.surface
        display = placement.objects[0] if len(placement.objects) == 1 else board
        b = surface.bounds
        engine = self.move_engine if self.moving_parts else self.smart_engine
        gaps = engine.nearest_gaps(placement) if placement.valid else ()
        gap_text = ' · '.join(f'{tr(side)} {distance:.1f}' for side, distance in gaps)
        boundary_gaps = ''
        edge_guide = []
        if self.moving_parts:
            footprint = Bounds.of(display)
            distances = (footprint.left - b.left, b.right - footprint.right,
                         footprint.front - b.front, b.back - footprint.back)
            boundary_gaps = tr('Boundary gaps: {gaps} mm', gaps=' · '.join(
                f'{tr(side)} {gap:.1f}' for side, gap in zip(('Left', 'Right', 'Front', 'Back'), distances)))
            if self.move_axis in RESIZE_HANDLES and placement.snapped_axes:
                axis, sign = RESIZE_HANDLES[self.move_axis]
                x_bounds, _, z_bounds = local_bounds(display.cut_data, dimensions(display))
                for end in (-1, 1):
                    x = x_bounds[int((sign if axis == 0 else end) > 0)]
                    z = z_bounds[int((sign if axis == 1 else end) > 0)]
                    dx, dz = rotate_xz(x, z, display.angle)
                    edge_guide.extend((display.x + dx, display.z + dz))
        preview = {part.id: part.as_dict() for part in placement.objects}
        angle = (self.move_rotation + self.move_ring) % 360 if len(placement.objects) > 1 else display.angle
        origin_x, origin_z = self.controller.plan_origin()
        self.set_property('smartPlacement', dict(
            board=board.as_dict(), status=placement.status, reason=tr(placement.reason),
            objects=preview or None,
            supportIds=list(placement.support_ids),
            bounds=[b.left, b.right, b.front, b.back] if surface.reference or self.moving_parts else [],
            axes=list(placement.snapped_axes),
            edgeGuide=edge_guide,
            dimensions=f'{display.length:g} × {display.width:g} × {display.thickness:g} mm   {angle:g}°',
            rotation=f'{angle:g}°',
            coordinates=f'X {display.x - origin_x:.1f}  Y {origin_z - display.z:.1f}  Z {display.y:.1f} mm',
            neighbors=tr('Neighbor gaps: {gaps} mm', gaps=gap_text) if gap_text else '',
            boundaryGaps=boundary_gaps,
        ))
        if self.moving_parts:
            self.set_transform_preview(preview)
            self.view.setCursor(self.move_cursor if placement.valid else QCursor(Qt.CursorShape.ForbiddenCursor))

    def set_transform_preview(self, preview):
        self.top_view.set_transform_preview(preview)
        self.component_editor.set_transform_preview(preview)

    def set_transform_hover_cursor(self, handle):
        if self.moving_parts or self.smart_engine is not None or self.nail_button.isChecked():
            return
        shapes = {'move': Qt.CursorShape.SizeAllCursor, 'ew': Qt.CursorShape.SizeHorCursor,
                  'ns': Qt.CursorShape.SizeVerCursor, 'nwse': Qt.CursorShape.SizeFDiagCursor,
                  'nesw': Qt.CursorShape.SizeBDiagCursor, 'axis': Qt.CursorShape.OpenHandCursor}
        if handle == 'rotate':
            self.view.setCursor(self.rotation_cursor)
        elif handle in shapes:
            self.view.setCursor(shapes[handle])
        else:
            self.view.unsetCursor()

    def begin_existing_move(self, axis='', origin=None, direction=None):
        if not self.moving_parts:
            ids = set(self.controller.selectedIds)
            moving = tuple(p for p in self.controller._parts if p.id in ids)
            if not moving or any(p.kind not in ('board', 'crossboard', 'block', 'stringer') for p in moving):
                return
            self.moving_parts = moving
            floor = min(vertical_bounds(p)[0] for p in self.controller._parts)
            self.move_engine = SmartPlacementEngine([p for p in self.controller._parts if p.id not in ids], floor=floor)
            self.move_dependents = self.move_engine.move_dependents(moving)
            self.move_rotation = 0
            self.move_manual = False
            self.move_ray = None
            self.set_property('movingObjectIds', list(ids))
            self.set_property('existingMoveActive', True)
            self.set_property('smartPlacementHint', tr('Drag to move · R Rotate · Alt Free · Esc Cancel'))
            self.set_layer_preview([])
        self.move_axis = axis
        if axis in ('arc', 'rotate', 'fine', 'quarter'):
            self.move_cursor = self.rotation_cursor
        elif axis in RESIZE_HANDLES:
            cursor = self.view.cursor()
            self.move_cursor = cursor if cursor.shape() in (Qt.CursorShape.SizeHorCursor, Qt.CursorShape.SizeVerCursor,
                                                           Qt.CursorShape.SizeFDiagCursor, Qt.CursorShape.SizeBDiagCursor) else QCursor(
                Qt.CursorShape.SizeHorCursor if axis in ('resize-left', 'resize-right') else Qt.CursorShape.SizeVerCursor)
        else:
            self.move_cursor = QCursor(Qt.CursorShape.ClosedHandCursor)
        self.view.setCursor(self.move_cursor)
        self.move_distance = 0
        self.move_ring = 0
        self.move_rotate_only = origin is None or axis in ('arc', 'rotate', 'fine', 'quarter')
        self.move_grab = (0, 0)
        if origin is not None:
            cx, base, cz = self.move_engine.move_center(self.moving_parts)
            point = self.move_engine.ray_plane(origin.toTuple(), direction.toTuple(), base)
            if point is not None:
                self.move_grab = (point[0] - cx, point[1] - cz)

    def update_existing_move(self, hit_id, origin, direction, hit_point, distance, manual):
        if not self.moving_parts:
            return
        if hit_id not in self.move_engine.by_id:
            hit_id = ''
        self.move_ray = (hit_id, origin.toTuple(), direction.toTuple(), hit_point.toTuple() if hit_id else None)
        self.move_manual = manual
        if self.move_axis == 'arc':
            self.move_ring = distance
        elif self.move_axis in ('rotate', 'fine', 'quarter'):
            step = 5 if self.move_axis == 'fine' else 1
            self.move_ring = round(distance / step) * step
        else:
            self.move_distance = distance
        if not self.smart_preview_timer.isActive():
            self.smart_preview_timer.start()

    def refresh_existing_move(self):
        hit_id, origin, direction, hit_point = self.move_ray or ('', (0, 0, 0), (0, 0, 0), None)
        settings = self.custom_panel.boundary_settings()
        options = dict(offsets=settings[0] if settings else (0, 0, 0, 0),
                       tolerance=self.smart_tolerance.value(), snap=not self.move_manual,
                       dependents=self.move_dependents)
        if self.move_axis in RESIZE_HANDLES:
            self.smart_candidates = self.move_engine.solve_resize(
                self.moving_parts[0], self.move_axis, self.move_distance, **options)
        else:
            rotation = self.move_rotation + self.move_ring
            rotation_aligned = False
            if self.move_axis == 'arc' and not self.move_manual:
                original = self.moving_parts[0].angle
                target = (original + rotation) % 360
                common = (0, 45, 90, 135, 180, 270, 360)
                closest = min(common, key=lambda angle: abs(angle - target))
                if abs(closest - target) <= 5:
                    rotation += closest - target
                    rotation_aligned = True
            self.smart_candidates = self.move_engine.solve_move(
                self.moving_parts, origin, direction, rotation, hit_id=hit_id, hit_point=hit_point,
                grab=self.move_grab, axis=self.move_axis if self.move_axis in ('x', 'y', 'z') else '',
                distance=self.move_distance, rotate_only=self.move_rotate_only, rotation_aligned=rotation_aligned,
                **options)
        self.smart_index = 0
        self.show_smart_placement()

    def rotate_existing_move(self, degrees):
        if not self.moving_parts:
            self.begin_existing_move()
        if self.moving_parts:
            self.move_rotation = (self.move_rotation + degrees) % 360
            self.refresh_smart_placement()

    def finish_existing_move(self, commit):
        if not self.moving_parts:
            return
        if commit and self.smart_preview_timer.isActive():
            self.refresh_smart_placement()
        placement = self.smart_candidates[0] if commit and self.smart_candidates else None
        transform = 'resize' if self.move_axis in RESIZE_HANDLES else 'rotate' if self.move_rotate_only else 'move'
        self.moving_parts = ()
        self.set_property('existingMoveActive', False)
        self.set_property('movingObjectIds', [])
        self.clear_smart_ray()
        self.set_transform_preview({})
        self.view.unsetCursor()
        if placement is not None:
            self.controller.commit_smart_move(placement, transform=transform)
        self.schedule_layer_preview()

    def drop_smart_board(self):
        if self.smart_engine is None:
            return
        if self.smart_preview_timer.isActive():
            self.refresh_smart_placement()
        if self.smart_candidates and self.controller.commit_smart_board(self.smart_candidates[self.smart_index]):
            self.toolbar.drag_board_button.setChecked(False)

    def eventFilter(self, watched, event):
        event_type = event.type()
        if (watched is self.view and self.controller.nailing_settings is not None
                and event_type in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress)
                and event.key() == Qt.Key.Key_Escape):
            event.accept()
            if event_type == QEvent.Type.KeyPress:
                self.nail_button.setChecked(False)
            return True
        if watched is self.view and event_type in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress,
                                                   QEvent.Type.KeyRelease) and self.smart_engine is None:
            root = self.view.rootObject()
            key = event.key()
            rotation = key == Qt.Key.Key_R and root and root.property('directMoveAvailable')
            if rotation or (self.moving_parts and key in (Qt.Key.Key_Escape, Qt.Key.Key_Alt)):
                event.accept()
                if event_type != QEvent.Type.ShortcutOverride:
                    pressed = event_type == QEvent.Type.KeyPress
                    if key == Qt.Key.Key_Alt and self.moving_parts:
                        self.move_manual = pressed
                        self.refresh_smart_placement()
                    elif pressed and not event.isAutoRepeat():
                        if key == Qt.Key.Key_Escape:
                            self.finish_existing_move(False)
                        elif rotation:
                            self.rotate_existing_move(-90 if event.modifiers() & Qt.KeyboardModifier.ControlModifier else 90)
                return True
        if watched is self.view and self.smart_engine is not None and event.type() in (
                QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            key = event.key()
            commands = (Qt.Key.Key_R, Qt.Key.Key_Shift, Qt.Key.Key_Tab, Qt.Key.Key_Escape)
            if key in commands and not event.modifiers() & (Qt.KeyboardModifier.ControlModifier |
                                                            Qt.KeyboardModifier.AltModifier |
                                                            Qt.KeyboardModifier.MetaModifier):
                event.accept()
                if event.type() == QEvent.Type.ShortcutOverride:
                    return True
                pressed = event.type() == QEvent.Type.KeyPress
                if key == Qt.Key.Key_Shift:
                    self.smart_manual = pressed
                    self.refresh_smart_placement()
                elif pressed and not event.isAutoRepeat():
                    if key == Qt.Key.Key_R:
                        self.smart_rotation = (self.smart_rotation + 90) % 360
                        self.refresh_smart_placement()
                    elif key == Qt.Key.Key_Tab:
                        if self.smart_preview_timer.isActive():
                            self.refresh_smart_placement()
                        if self.smart_candidates:
                            self.smart_index = (self.smart_index + 1) % len(self.smart_candidates)
                            self.show_smart_placement()
                    elif key == Qt.Key.Key_Escape:
                        self.toolbar.drag_board_button.setChecked(False)
                return True
        return super().eventFilter(watched, event)

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def toggle_top_view(self, visible):
        self.top_view.setVisible(visible)
        self.top_view_button.setToolTip(tr('Hide 2D top view' if visible else 'Show 2D top view'))

    def configure_custom_pallet(self):
<<<<<<< HEAD
        self.finish_pallet_edit()
        self.finish_current_layer_edit()
        self.custom_panel.tabs.setCurrentIndex(0)
        self.custom_panel.length.setFocus()

    def sync_selected_component_type(self):
        selected = self.controller.selectedPart
=======
        self.finish_adding_to_current_layer()
        self.finish_pallet_edit()
        self.finish_current_layer_edit()
        self.custom_scroll.show()
        self.custom_panel.tabs.setCurrentIndex(0)
        self.custom_panel.length.setFocus()
        self.schedule_layer_preview()

    def select_viewer_object(self, identifier, toggle):
        if toggle:
            self.controller.toggleSelection(identifier)
            if len(self.controller.selectedIds) != 1:
                return
        self.finish_adding_to_current_layer()
        self.finish_current_layer_edit()
        self.finish_pallet_edit()
        self.custom_scroll.hide()
        self.schedule_layer_preview()
        if self._fullscreen_host is not None:
            self._fullscreen_widgets = [(widget, visible and widget is not self.custom_scroll)
                                        for widget, visible in self._fullscreen_widgets]
        if not toggle:
            self.controller.select(identifier)

    def close_custom_panel_for_preset(self, index):
        if self.controller.template_id == self.templates.template_ids[index]:
            self.finish_adding_to_current_layer()
            self.finish_current_layer_edit()
            self.finish_pallet_edit()
            self.custom_scroll.hide()
            self.schedule_layer_preview()
            self.projectNameChanged.emit('')

    def sync_selected_component_type(self):
        if self.moving_parts and set(self.controller.selectedIds) != {p.id for p in self.moving_parts}:
            self.finish_existing_move(False)
        selected = self.controller.selectedPart
        if self.add_layer_target is not None:
            members = self.controller.current_layer_members(self.add_layer_target)
            if not members:
                self.finish_adding_to_current_layer()
            elif set(self.controller.selectedIds) != {p.id for p in members if p.visible}:
                self.controller.select_current_layer(self.add_layer_target)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        if (self.edit_layer_target is not None and
                selected.get('id') not in self.top_view.editing_member_ids):
            self.finish_current_layer_edit()
        self.custom_panel.set_alignment_references(self.controller.adjacent_layers())
<<<<<<< HEAD

    def sync_selected_component_dimensions(self):
        self.custom_panel.set_alignment_references(self.controller.adjacent_layers())
=======
        self.schedule_layer_preview()

    def sync_selected_component_dimensions(self):
        if self.add_layer_target is not None:
            if self.controller.current_layer_members(self.add_layer_target):
                self.controller.select_current_layer(self.add_layer_target)
            else:
                self.finish_adding_to_current_layer()
        self.custom_panel.set_alignment_references(self.controller.adjacent_layers())
        self.schedule_layer_preview()
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def generate_custom_panel(self):
        self.apply_custom_configuration(layer=False)

    def add_custom_layer(self):
        self.apply_custom_configuration(layer=True)

<<<<<<< HEAD
=======
    def layer_generation_options(self):
        panel = self.custom_panel
        return dict(layer_type=('top', 'block', 'stringer')[panel.layer_types.checkedId()],
                    placement=panel.layer_placement.currentData(),
                    object_dimensions=(panel.layer_length.value(), panel.layer_width.value()),
                    object_height=panel.layer_height.value(), target_id=self.add_layer_target,
                    boundary_settings=panel.boundary_settings())

    def schedule_layer_preview(self):
        self.layer_preview_timer.start(0)

    def set_layer_preview(self, parts, message=''):
        self.set_property('layerPreview', parts)
        self.top_view.set_layer_preview(parts)
        self.custom_panel.boundary_result.setText(message)
        self.custom_panel.boundary_result.setVisible(bool(message))

    def update_layer_preview(self):
        from src.core.layers import bounds
        from src.geometry.alignment.automatic_alignment import layer_footprint

        panel = self.custom_panel
        if (self.smart_engine is not None or self.moving_parts or self.custom_scroll.isHidden() or panel.tabs.currentIndex() != 1 or panel.editing_layer
                or not panel.use_boundary.isChecked()):
            self.set_layer_preview([])
            return
        try:
            parts = self.controller.plan_boundary_layer(*panel.configuration(commit=False),
                                                        **self.layer_generation_options())
        except ValueError as exc:
            self.set_layer_preview([], tr(str(exc)))
            return
        def dimensions(objects):
            (left, right), (front, back) = layer_footprint(objects)
            low, high = bounds(objects)
            return ' × '.join(f'{value:.3f}'.rstrip('0').rstrip('.') for value in (right-left, back-front, high-low))
        layer_size = tr('Layer dimensions: {size} mm', size=dimensions(parts))
        overall = tr('Overall dimensions: {size} mm', size=dimensions(self.controller._parts + parts))
        self.set_layer_preview([part.as_dict() for part in parts], f'{layer_size}\n{overall}')

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def apply_custom_configuration(self, *, layer):
        panel = self.custom_panel
        previous_mode = self.templates.custom_mode
        try:
            self.templates.custom_mode = True
            if layer:
<<<<<<< HEAD
                self.controller.add_custom_layer(
                    *panel.configuration(),
                    layer_type=('top', 'block', 'stringer')[panel.layer_types.checkedId()],
                    placement=panel.layer_placement.currentData(),
                    object_dimensions=(panel.layer_length.value(), panel.layer_width.value()),
                    object_height=panel.layer_height.value(),
                )
=======
                self.controller.add_custom_layer(*panel.configuration(), **self.layer_generation_options())
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            else:
                self.controller.generate_custom(*panel.configuration())
        except ValueError as exc:
            self.templates.custom_mode = previous_mode
            AlertDialog.warning(self, tr('Invalid pallet configuration'), tr(str(exc)))
        else:
            self.templates.sync_selection()
<<<<<<< HEAD
=======
            if layer and panel.use_boundary.isChecked():
                self.layer_preview_timer.stop()
                self.set_layer_preview([], panel.boundary_result.text())
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def generate_model(self):
        # Settings are applied live; refresh the scene without replacing edited parts.
        self.controller.partsChanged.emit()
        self.reset_camera()

    def open_pallet_xml(self):
        path, _ = QFileDialog.getOpenFileName(self, tr('Open pallet project'), '', tr('Pallet XML (*.xml)'))
        if not path:
            return
        self.load_pallet_project(path)

    def load_pallet_project(self, path):
        previous_mode = self.templates.custom_mode
        try:
            self.templates.custom_mode = False
            self.controller.load_project(path)
        except ValueError as exc:
            self.templates.custom_mode = previous_mode
            AlertDialog.critical(self, tr('Open pallet failed'), tr(str(exc)))
            return
        self.reset_camera()
        self.projectNameChanged.emit(Path(path).stem)

    def save_pallet_xml(self):
        from src.ui.pallet_library import SaveProjectDialog
<<<<<<< HEAD
        dialog = SaveProjectDialog(self.controller.parts, self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved_path:
            self.projectNameChanged.emit(dialog.saved_path.stem)

=======
        dialog = SaveProjectDialog(self.controller.parts, self, nails=self.controller._nails,
                                   nail_patterns=self.controller.nail_profiles.values())
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved_path:
            self.projectNameChanged.emit(dialog.saved_path.stem)

    def show_wood_layouts(self):
        root = self.view.rootObject()
        if root is None:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Layouts'))
        dialog.resize(650, 370)
        layout = QVBoxLayout(dialog)
        gallery = QListWidget()
        gallery.setViewMode(QListView.ViewMode.IconMode)
        gallery.setMovement(QListView.Movement.Static)
        gallery.setResizeMode(QListView.ResizeMode.Adjust)
        gallery.setWrapping(True)
        gallery.setIconSize(QSize(180, 108))
        gallery.setGridSize(QSize(200, 130))
        layout.addWidget(gallery)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('Cancel'))
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        current = root.property('woodBaseColorSource')
        for path in sorted(ASSETS_DIR.rglob('wood_basecolor*')):
            preview = QPixmap(str(path))
            if preview.isNull():
                continue
            item = QListWidgetItem(QIcon(preview), '', gallery)
            item.setToolTip(path.name)
            item.setData(Qt.ItemDataRole.AccessibleTextRole, path.name)
            source = QUrl.fromLocalFile(str(path))
            item.setData(Qt.ItemDataRole.UserRole, source)
            if source == current:
                gallery.setCurrentItem(item)

        gallery.itemClicked.connect(dialog.accept)
        gallery.itemActivated.connect(dialog.accept)
        if dialog.exec() == QDialog.DialogCode.Accepted and gallery.currentItem() is not None:
            source = gallery.currentItem().data(Qt.ItemDataRole.UserRole)
            self.set_property('woodBaseColorSource', source)
            relative_path = Path(source.toLocalFile()).relative_to(ASSETS_DIR)
            self.settings.setValue(WOOD_LAYOUT_SETTING, relative_path.as_posix())
            self.settings.sync()
            if root.property('mode') == 'CAD':
                self.set_rendering_mode('Realistic')
        dialog.deleteLater()

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def show_pallet_library(self):
        from src.ui.pallet_library import PalletLibraryDialog
        dialog = PalletLibraryDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected_path:
            self.load_pallet_project(dialog.selected_path)

    def export_step(self):
        try:
            import cadquery as cq
        except ImportError:
            AlertDialog.information(self, tr('STEP export'),
                tr('STEP export requires CadQuery. Install it in the project environment with: pip install cadquery'))
            return
        path, _ = QFileDialog.getSaveFileName(self, tr('Export STEP'), 'pallet.step', tr('STEP files (*.step *.stp)'))
        if not path:
            return
        if not Path(path).suffix:
            path += '.step'
        try:
            self.write_step(path)
        except Exception as exc:
            AlertDialog.critical(self, tr('STEP export failed'), tr(str(exc)))

    def write_step(self, path):
        import cadquery as cq
<<<<<<< HEAD
        solids = []
        for part in self.controller.parts:
=======
        from src.geometry.cutting import rotated_solid
        solids = []
        for part in self.controller.parts:
            if part.get('cut_data'):
                shape = rotated_solid(part['cut_data'], (part['length'], part['thickness'], part['width']), part['angle'])
                shape = shape.translate((part['x'], part['y'], part['z']))
                solids.append(shape.transformGeometry(cq.Matrix([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]])))
                continue
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            solid = cq.Workplane('XY').box(part['length'], part['width'], part['thickness'])
            if part['angle']:
                solid = solid.rotate((0, 0, 0), (0, 0, 1), part['angle'])
            solid = solid.translate((part['x'], part['z'], part['y'])).val()
            solids.append(solid)
        if not solids:
            raise ValueError('There are no pallet components to export.')
        cq.exporters.export(cq.Compound.makeCompound(solids), str(path))

    def export_report(self):
        path, _ = QFileDialog.getSaveFileName(self, tr('Export report'), 'pallet-report.pdf', tr('PDF files (*.pdf)'))
        if not path:
            return
        try:
            self.write_report(path)
        except Exception as exc:
            AlertDialog.critical(self, tr('Report export failed'), tr(str(exc)))

    def write_report(self, path):
        rows = ''.join(f'<tr><td>{escape(tr(name))}</td><td>{escape(label.text())}</td></tr>'
                       for name, label in self.specifications.values.items())
        parts = ''.join(f"<tr><td>{escape(tr(p['name']))}</td><td>{p['length']:.1f} × {p['width']:.1f} × {p['thickness']:.1f}</td></tr>"
                        for p in self.controller.parts)
        document = QTextDocument()
        document.setHtml('<h1>Pallet Builder Pro</h1><h2>' + escape(tr('Specifications')) + '</h2><table cellspacing="8">' + rows +
                         '</table><p>' + escape(tr('Estimated weight assumes wood density of 500 kg/m³.')) + '</p>' +
                         '<h2>' + escape(tr('Components (mm)')) + '</h2><table cellspacing="8">' + parts + '</table>')
        writer = QPdfWriter(path)
        document.print_(writer)

    def show_environment_settings(self):
        root = self.view.rootObject()
        if root is None:
            return
        dialog = DialogContainer(self)
        dialog.setObjectName('environmentDialog')
        dialog.setWindowTitle(tr('Environment Settings'))
        dialog.setMinimumWidth(460)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(18)
        hint = QLabel(tr('Shape your workspace. Changes preview instantly.'))
        hint.setObjectName('environmentHint')
        layout.addWidget(hint)

        def section(title):
            card = QFrame()
            card.setObjectName('environmentSection')
            content = QVBoxLayout(card)
            content.setContentsMargins(16, 14, 16, 16)
            content.setSpacing(12)
            heading = QLabel(tr(title))
            heading.setObjectName('sectionTitle')
            content.addWidget(heading)
            form = QFormLayout()
            form.setHorizontalSpacing(20)
            form.setVerticalSpacing(12)
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            content.addLayout(form)
            layout.addWidget(card)
            return form

        scene_form = section('WORKSPACE')
        environment = QComboBox()
        environment.setView(QListView(environment))
        environment.addItems(['Studio Floor', 'Technical Grid', 'Transparent / No Ground'])
        environment.setCurrentText(root.property('environmentType'))
        environment.currentTextChanged.connect(lambda value: self.set_property('environmentType', value))
        scene_form.addRow(tr('Surface'), environment)
        visible = QCheckBox(tr('Show glass platform'))
        visible.setChecked(root.property('tableVisible'))
        visible.toggled.connect(self.table_button.setChecked)
        scene_form.addRow(tr(''), visible)
        platform_form = section('GLASS PLATFORM')
        light_form = section('LIGHT & FINISH')
        for label, prop, minimum, maximum, step in (
            ('Diameter', 'platformDiameter', 100, 15000, 50),
            ('Height', 'platformHeight', 10, 3000, 10),
            ('Shadows', 'shadowIntensity', 0, 100, 5),
            ('Reflections', 'reflectionIntensity', 0, 1, 0.05),
            ('Lighting', 'lightingIntensity', 0, 3, 0.1),
<<<<<<< HEAD
=======
            ('Nail head visibility', 'nailVisibilityScale', 1, 2.5, 0.125),
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        ):
            field = QDoubleSpinBox()
            field.setObjectName(prop)
            field.setRange(minimum, maximum)
            field.setSingleStep(step)
            is_dimension = prop.startswith('platform')
            field.setDecimals(0 if is_dimension or prop == 'shadowIntensity' else 2)
            field.setSuffix(' mm' if is_dimension else ' %' if prop == 'shadowIntensity' else '')
<<<<<<< HEAD
=======
            if prop == 'nailVisibilityScale':
                field.setSuffix('x')
                field.setToolTip(tr('Maximum visual enlargement at a distance. Set to 1x for physical size.'))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            field.setAlignment(Qt.AlignmentFlag.AlignRight)
            field.setKeyboardTracking(False)
            field.setValue(root.property(prop))
            field.valueChanged.connect(lambda value, name=prop: self.set_property(name, value))
            (platform_form if is_dimension else light_form).addRow(tr(label), field)
        actions = QHBoxLayout()
        actions.addStretch()
        close = QPushButton(tr('Done'))
        close.setDefault(True)
        close.setMinimumWidth(110)
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.clicked.connect(dialog.accept)
        actions.addWidget(close)
        layout.addLayout(actions)
        icons = (ASSETS_DIR / 'icons').resolve().as_posix()
        dialog.setStyleSheet(STANDARD_STYLE + 'QDialog { background: transparent; } #environmentHint { color: '+theme_color('muted')+'; } #environmentSection { background: '+theme_color('input')+'; border: 1px solid '+theme_color('white')+'; border-radius: 12px; } #sectionTitle { font-size: 11px; font-weight: 700; }')
        dialog.exec()

    def set_property(self, name, value):
        root = self.view.rootObject()
        if root:
            root.setProperty(name, value)

    def set_view(self, yaw, pitch):
        self.set_property('yaw', yaw)
        self.set_property('pitch', pitch)

    def zoom_in(self):
        root = self.view.rootObject()
        if root:
            root.setProperty('distance', max(300, root.property('distance') * 0.8))

    def zoom_out(self):
        root = self.view.rootObject()
        if root:
            root.setProperty('distance', min(6000, root.property('distance') / 0.8))

    def reset_camera(self):
        root = self.view.rootObject()
        if root:
            root.resetCamera()

    def sync_rendering_control(self):
        root = self.view.rootObject()
        if root:
            with QSignalBlocker(self.rendering):
                self.rendering.setCurrentText(root.property('mode'))

    def set_rendering_mode(self, mode):
        self.set_property('renderStyle', 'Solid' if mode == 'CAD' else 'Textured')
        self.set_property('mode', mode)

    def handle_viewer_action(self, action):
        if action == 'fullscreen':
            self.toggle_fullscreen()
<<<<<<< HEAD
        elif action == 'layer-context-menu':
            self.show_layer_context_menu()

    def show_layer_context_menu(self):
        if not self.controller.parts:
            return
        menu = QMenu(self.view)
        edit = menu.addAction(tr('Edit current layer'))
        edit.setEnabled(bool(self.controller.editable_layer_members()))
        edit_pallet = menu.addAction(tr('Edit pallet'))
        chosen = menu.exec(QCursor.pos())
        menu.deleteLater()
        if chosen == edit:
            self.edit_current_layer()
        elif chosen == edit_pallet:
            self.edit_pallet()
=======

    def show_layer_context_menu(self, identifier):
        if not self.controller.current_layer_members(identifier):
            return
        if self.add_layer_target is None:
            self.controller.select(identifier)
        menu = QMenu(self.view)
        edit = menu.addAction(tr('Edit current layer'))
        edit.setEnabled(bool(self.controller.editable_layer_members(identifier)))
        add = menu.addAction(tr('Add to current layer'))
        cut = menu.addAction(qta.icon('mdi6.content-cut', color=theme_color('text')), tr('Cut Object'))
        edit_pallet = menu.addAction(tr('Edit pallet'))
        edit_nails = menu.addAction(self.nail_button.icon(), tr('Edit Nails'))
        menu.addSeparator()
        delete = QWidgetAction(menu)
        label = tr('Delete current layer')
        delete.setText(label)
        button = QPushButton(qta.icon('mdi6.trash-can-outline', color='white'), label, menu)
        button.setAccessibleName(label)
        button.setStyleSheet(theme_css("""
            QPushButton {
                text-align: left; padding: 6px 12px;
                color: white; border: 1px solid #cf7d8b; border-radius: 6px;
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #bd4d60,stop:.45 @danger,stop:1 @dangerBottom);
            }
            QPushButton:hover, QPushButton:focus { border-color: #ffd0d7; background: #ac3a4d; }
            QPushButton:pressed { background: @dangerBottom; }
        """))
        delete.setDefaultWidget(button)
        menu.addAction(delete)
        delete_requested = False

        def request_delete():
            nonlocal delete_requested
            delete_requested = True
            menu.close()

        delete.triggered.connect(request_delete)
        button.clicked.connect(delete.trigger)

        chosen = menu.exec(QCursor.pos())
        menu.deleteLater()
        if chosen == edit:
            self.finish_adding_to_current_layer()
            self.controller.select(identifier)
            self.edit_current_layer()
        elif chosen == add:
            self.add_to_current_layer(identifier)
        elif chosen == cut:
            self.cut_object(identifier)
        elif chosen == edit_pallet:
            self.edit_pallet()
        elif chosen == edit_nails:
            self.nail_button.setChecked(True)
        elif chosen == delete or delete_requested:
            self.delete_current_layer(identifier)

    def delete_current_layer(self, identifier):
        if self.controller.current_layer_members(identifier):
            self.finish_adding_to_current_layer()
            self.finish_current_layer_edit()
            self.finish_pallet_edit()
            self.controller.delete_current_layer(identifier)

    def cut_object(self, identifier):
        from src.ui.cutting_dialog import CutObjectDialog

        original = next((p for p in self.controller._parts if p.id == identifier and p.visible), None)
        if original is None:
            return
        self.finish_adding_to_current_layer()
        self.finish_current_layer_edit()
        self.finish_pallet_edit()
        dialog = CutObjectDialog(original, self, texture=self.view.rootObject().property('woodBaseColorSource'))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.controller.apply_object_cut(dialog.history[0], dialog.result_part)
        dialog.deleteLater()

    def add_to_current_layer(self, identifier):
        members = self.controller.current_layer_members(identifier)
        if not members:
            return
        if self._fullscreen_host is not None:
            self.toggle_fullscreen()
        self.finish_current_layer_edit()
        self.finish_pallet_edit()
        self.add_layer_target = identifier
        self.controller.select_current_layer(identifier)
        self.custom_panel.set_adding_to_layer(True)
        self.custom_scroll.show()

    def finish_adding_to_current_layer(self):
        if self.add_layer_target is not None:
            self.add_layer_target = None
            self.custom_panel.set_adding_to_layer(False)
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def edit_pallet(self):
        if not self.controller._parts:
            return
        if self._fullscreen_host is not None:
            self.toggle_fullscreen()
<<<<<<< HEAD
=======
        self.finish_adding_to_current_layer()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.finish_current_layer_edit()
        self.finish_pallet_edit()
        parts = self.controller._parts
        dimensions = [max(getattr(p, pos) + getattr(p, size) / 2 for p in parts) -
                      min(getattr(p, pos) - getattr(p, size) / 2 for p in parts)
                      for pos, size in (('x', 'length'), ('z', 'width'), ('y', 'thickness'))]
        self.pallet_edit_initial = tuple(round(value) for value in dimensions)
<<<<<<< HEAD
=======
        self.custom_scroll.show()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.custom_panel.set_pallet_editing(dimensions)

    def apply_pallet_edit(self):
        panel = self.custom_panel
        for field in (panel.length, panel.width, panel.height):
            field.interpretText()
        dimensions = (panel.length.value(), panel.width.value(), panel.height.value())
        if dimensions == self.pallet_edit_initial or self.controller.resize_pallet(*dimensions):
            self.finish_pallet_edit()

    def finish_pallet_edit(self):
        if self.custom_panel.editing_pallet:
            self.custom_panel.set_pallet_editing()

    def edit_current_layer(self):
        self.finish_pallet_edit()
        members = self.controller.editable_layer_members()
        if not members:
            return
        if self._fullscreen_host is not None:
            self.toggle_fullscreen()
        self.edit_layer_target = (members[0].layer, members[0].kind)
        self.set_property('editingLayer', members[0].layer)
        member_ids = [part.id for part in members]
        self.set_property('editingMemberIds', member_ids)
        self.top_view.set_editing_layer(members[0].layer, member_ids)
        count, blocks_per_board = self.controller.layer_edit_count(members)
<<<<<<< HEAD
        self.custom_panel.set_layer_editing(count, blocks_per_board=blocks_per_board)
=======
        self.custom_scroll.show()
        self.custom_panel.set_layer_editing(count, kind=members[0].kind, blocks_per_board=blocks_per_board)
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def apply_current_layer_edit(self):
        if self.edit_layer_target is None:
            return
        try:
            self.controller.edit_layer_count(self.custom_panel.layer_blocks.value())
        except ValueError as exc:
            note = self.custom_panel.layer_note
            note.setText(tr(str(exc)))
            self.custom_panel.tabs.currentWidget().ensureWidgetVisible(note)
        else:
            self.finish_current_layer_edit()

    def finish_current_layer_edit(self):
        if self.edit_layer_target is not None:
            self.edit_layer_target = None
            self.set_property('editingLayer', '')
            self.set_property('editingMemberIds', [])
            self.top_view.set_editing_layer('')
            self.custom_panel.set_layer_editing()

    def escape_viewer(self):
<<<<<<< HEAD
=======
        if self.controller.nailing_settings is not None:
            self.nail_button.setChecked(False)
            return
        if self.moving_parts:
            self.finish_existing_move(False)
            return
        if self.toolbar.drag_board_button.isChecked():
            self.toolbar.drag_board_button.setChecked(False)
            return
        self.finish_adding_to_current_layer()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.controller.select('')
        self.nail_button.setChecked(False)
        self.finish_current_layer_edit()
        self.finish_pallet_edit()
        if self._fullscreen_host:
            self.toggle_fullscreen()

    def toggle_fullscreen(self, viewport=None):
        # Keep the live Quick3D renderer in its original graphics context.
        if self._fullscreen_host is not None:
            window = self._fullscreen_host
            self._fullscreen_host = None
            for widget, visible in self._fullscreen_widgets:
                widget.setVisible(visible)
            self.layout().setContentsMargins(self._fullscreen_margins)
            window.setWindowState(self._fullscreen_state)
            QTimer.singleShot(200, lambda: self.set_property('fitOnResize', True))
            return
        self.set_property('fitOnResize', False)
        window = self.window()
        self._fullscreen_host = window
        self._fullscreen_state = window.windowState()
        self._fullscreen_margins = self.layout().contentsMargins()
        self.layout().setContentsMargins(0, 0, 0, 0)
        self._fullscreen_widgets = []
        child = self.view if viewport is None else viewport
        parent = child.parentWidget()
        while parent is not None:
            for sibling in parent.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly):
                if sibling is not child:
                    self._fullscreen_widgets.append((sibling, not sibling.isHidden()))
                    sibling.hide()
            if parent is window:
                break
            child, parent = parent, parent.parentWidget()
        window.showFullScreen()

    @staticmethod
    def tool_button(icon, tooltip):
        button = QToolButton()
        button.setIcon(qta.icon(icon, color=theme_color('text')))
        button.setIconSize(QSize(25, 25))
        button.setFixedSize(48, 46)
        button.setToolTip(tr(tooltip))
        return button
