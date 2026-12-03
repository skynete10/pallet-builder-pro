"""Qt Quick 3D pallet viewer embedded in the QWidget workspace."""

from theme import theme_color, theme_css, PALETTE, METRICS, STANDARD_STYLE, install_theme, DialogContainer
from pathlib import Path
from html import escape

import qtawesome as qta
from PySide6.QtCore import QSize, QUrl, Qt, QTimer, QSignalBlocker, Signal
from PySide6.QtGui import QColor, QKeySequence, QPdfWriter, QShortcut, QTextDocument, QIcon, QCursor, QPixmap
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtQml import qmlRegisterType
from core.geometry import BeveledBoard, NailGeometry
from core.viewer_geometry import WireBoxGeometry

qmlRegisterType(BeveledBoard, "PalletGeometry", 1, 0, "BeveledBoard")
qmlRegisterType(NailGeometry, "PalletGeometry", 1, 0, "NailGeometry")
qmlRegisterType(WireBoxGeometry, "PalletGeometry", 1, 0, "WireBoxGeometry")
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget, QDoubleSpinBox, QPushButton, QDialog, QFormLayout, QCheckBox, QFileDialog, QScrollArea, QFrame, QListView, QMenu)
from core.scene_controller import SceneController
from specifications import SpecificationsCard
from component_editor import ComponentEditor
from view_2d import PalletTopView
from pallet_templates import PalletTemplates
from custom_panel_dialog import CustomPanelDialog
from alert_dialog import AlertDialog
from viewer_text import ViewerCaptions
from viewer_toolbar import ViewerToolbar, ICONS as TOOLBAR_ICONS


from localization import tr, QComboBox

class PalletViewer(QWidget):
    projectNameChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QApplication
        install_theme(QApplication.instance())
        self.setObjectName('viewer')
        self.controller = SceneController(self)
        self.controller.geometryError.connect(lambda message: AlertDialog.warning(self, tr('Pallet geometry'), tr(message)))
        self.controller.alignmentInfo.connect(lambda message: AlertDialog.information(self, tr('Alignment'), tr(message)))
        self.undo_shortcut = QShortcut(QKeySequence.StandardKey.Undo, self)
        self.undo_shortcut.activated.connect(self.controller.undo_stack.undo)
        self.redo_shortcut = QShortcut(QKeySequence.StandardKey.Redo, self)
        self.redo_shortcut.activated.connect(self.controller.undo_stack.redo)
        self.view = QQuickWidget(self)
        self.view.setClearColor(QColor(theme_color('background')))
        self.view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.view.rootContext().setContextProperty('uiTheme', PALETTE)
        self.view.rootContext().setContextProperty('uiMetrics', METRICS)
        self.view.rootContext().setContextProperty('sceneController', self.controller)
        self.viewer_captions = ViewerCaptions(self)
        self.view.rootContext().setContextProperty('viewerStrings', self.viewer_captions)
        self.view.setSource(QUrl.fromLocalFile(str(Path(__file__).parent / 'qml' / 'PalletViewer.qml')))
        if self.view.rootObject():
            self.view.rootObject().viewerAction.connect(self.handle_viewer_action)
        self._fullscreen_host = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 3, 3, 3)
        layout.setSpacing(6)
        self.toolbar = ViewerToolbar(self)
        for name in ('top_view_button', 'nail_button', 'show_nails', 'rendering',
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
        self.custom_panel = CustomPanelDialog(self, embedded=True)
        self.custom_panel.tabs.setCurrentIndex(1)
        self.controller.selectedChanged.connect(self.sync_selected_component_type)
        self.controller.partsChanged.connect(self.sync_selected_component_dimensions)
        self.custom_panel.panelGenerationRequested.connect(self.generate_custom_panel)
        self.custom_panel.layerGenerationRequested.connect(self.add_custom_layer)
        self.custom_panel.layerEditRequested.connect(self.apply_current_layer_edit)
        self.custom_panel.layerEditCanceled.connect(self.finish_current_layer_edit)
        self.custom_panel.palletEditRequested.connect(self.apply_pallet_edit)
        self.custom_panel.palletEditCanceled.connect(self.finish_pallet_edit)
        self.custom_panel.alignLeftRequested.connect(lambda: self.controller.align_custom_layer('left', self.custom_panel.alignment_reference.currentData()))
        self.custom_panel.alignRightRequested.connect(lambda: self.controller.align_custom_layer('right', self.custom_panel.alignment_reference.currentData()))
        self.custom_panel.alignFrontRequested.connect(lambda: self.controller.align_custom_layer('front', self.custom_panel.alignment_reference.currentData()))
        self.custom_panel.alignBackRequested.connect(lambda: self.controller.align_custom_layer('back', self.custom_panel.alignment_reference.currentData()))
        self.custom_panel.set_alignment_references(self.controller.adjacent_layers())
        self.templates.customRequested.connect(self.configure_custom_pallet)
        self.templates.group.idClicked.connect(
            lambda index: self.projectNameChanged.emit('')
            if self.controller.template_id == self.templates.template_ids[index] else None)
        custom_scroll = QScrollArea()
        custom_scroll.setWidgetResizable(True)
        custom_scroll.setFrameShape(QFrame.Shape.NoFrame)
        custom_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        custom_scroll.setMinimumWidth(344)
        custom_scroll.setMaximumWidth(360)
        custom_scroll.setWidget(self.custom_panel)
        custom_scroll.setStyleSheet(theme_css('QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: 0; }'))
        workspace.addWidget(custom_scroll)
        layout.addLayout(workspace, 1)
        self.setStyleSheet('#viewer { background: transparent; border: none; }')

    def toggle_table(self, visible):
        self.set_property('tableVisible', visible)
        self.table_button.setToolTip(tr('Hide glass platform' if visible else 'Show glass platform'))
        name = 'visibility-on' if visible else 'visibility-off'
        self.table_button.setIcon(QIcon(str(TOOLBAR_ICONS / f'{name}.svg')))

    def toggle_nails(self, active):
        self.set_property('nailMode', active)
        self.nail_settings.setVisible(active)
        if active:
            self.view.setCursor(QCursor(QPixmap(str(Path(__file__).parent / 'assets/cursors/nail_gun.png')), 49, 53))
        else:
            self.view.unsetCursor()

    def toggle_top_view(self, visible):
        self.top_view.setVisible(visible)
        self.top_view_button.setToolTip(tr('Hide 2D top view' if visible else 'Show 2D top view'))

    def configure_custom_pallet(self):
        self.finish_pallet_edit()
        self.finish_current_layer_edit()
        self.custom_panel.tabs.setCurrentIndex(0)
        self.custom_panel.length.setFocus()

    def sync_selected_component_type(self):
        selected = self.controller.selectedPart
        if (self.edit_layer_target is not None and
                selected.get('id') not in self.top_view.editing_member_ids):
            self.finish_current_layer_edit()
        self.custom_panel.set_alignment_references(self.controller.adjacent_layers())

    def sync_selected_component_dimensions(self):
        self.custom_panel.set_alignment_references(self.controller.adjacent_layers())

    def generate_custom_panel(self):
        self.apply_custom_configuration(layer=False)

    def add_custom_layer(self):
        self.apply_custom_configuration(layer=True)

    def apply_custom_configuration(self, *, layer):
        panel = self.custom_panel
        previous_mode = self.templates.custom_mode
        try:
            self.templates.custom_mode = True
            if layer:
                self.controller.add_custom_layer(
                    *panel.configuration(),
                    layer_type=('top', 'block', 'stringer')[panel.layer_types.checkedId()],
                    placement=panel.layer_placement.currentData(),
                    object_dimensions=(panel.layer_length.value(), panel.layer_width.value()),
                    object_height=panel.layer_height.value(),
                )
            else:
                self.controller.generate_custom(*panel.configuration())
        except ValueError as exc:
            self.templates.custom_mode = previous_mode
            AlertDialog.warning(self, tr('Invalid pallet configuration'), tr(str(exc)))
        else:
            self.templates.sync_selection()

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
        from pallet_library import SaveProjectDialog
        dialog = SaveProjectDialog(self.controller.parts, self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved_path:
            self.projectNameChanged.emit(dialog.saved_path.stem)

    def show_pallet_library(self):
        from pallet_library import PalletLibraryDialog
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
        solids = []
        for part in self.controller.parts:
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
        ):
            field = QDoubleSpinBox()
            field.setObjectName(prop)
            field.setRange(minimum, maximum)
            field.setSingleStep(step)
            is_dimension = prop.startswith('platform')
            field.setDecimals(0 if is_dimension or prop == 'shadowIntensity' else 2)
            field.setSuffix(' mm' if is_dimension else ' %' if prop == 'shadowIntensity' else '')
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
        icons = (Path(__file__).parent / 'assets/icons').resolve().as_posix()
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

    def edit_pallet(self):
        if not self.controller._parts:
            return
        if self._fullscreen_host is not None:
            self.toggle_fullscreen()
        self.finish_current_layer_edit()
        self.finish_pallet_edit()
        parts = self.controller._parts
        dimensions = [max(getattr(p, pos) + getattr(p, size) / 2 for p in parts) -
                      min(getattr(p, pos) - getattr(p, size) / 2 for p in parts)
                      for pos, size in (('x', 'length'), ('z', 'width'), ('y', 'thickness'))]
        self.pallet_edit_initial = tuple(round(value) for value in dimensions)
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
        self.custom_panel.set_layer_editing(count, blocks_per_board=blocks_per_board)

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
