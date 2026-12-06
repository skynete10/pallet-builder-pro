"""Object-local drawing and staged editing of a wooden solid."""

from dataclasses import replace
from math import atan2, ceil, cos, degrees, floor, hypot, log10, radians, sin

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QSignalBlocker, QTimer, QUrl
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPainterPath, QPen, QPolygonF, QTransform, QVector3D
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFormLayout, QFrame,
                               QHBoxLayout, QLabel, QPushButton, QSplitter, QVBoxLayout, QWidget)

from src.config.localization import tr
from src.config.paths import ASSETS_DIR, QML_DIR
from src.config.theme import STANDARD_STYLE, theme_css
from src.geometry.cutting import FACES, dimensions, face_bounds, local_bounds, mesh, outline, preview_cut, volume
from src.rendering.cut_drawing import cut_paths


TOOLS = (('rectangle', 'Rectangle Cut'), ('circle', 'Circle Cut'), ('polygon', 'Polygon Cut'),
         ('freehand', 'Freehand Cut'), ('straight', 'Straight Cut'), ('angled', 'Angled Cut'),
         ('corner', 'Corner Cut'), ('notch', 'Notch Cut'))


class CuttingDrawing(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.setMinimumSize(350, 280)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setAccessibleName(tr('Interactive cutting drawing'))
        self.zoom = 1.0
        self.pan = QPointF()
        self.drag = ''
        self.points = []
        self.pointer = None
        self.from_preview = False

    def mapping(self):
        (left, right), (bottom, top), _ = self.editor.drawing_bounds()
        space = self.area()
        scale = min(space.width() * .82 / max(1, right - left), space.height() * .78 / max(1, top - bottom)) * self.zoom
        origin = space.center() + self.pan - QPointF((left + right) / 2 * scale, -(bottom + top) / 2 * scale)
        return origin, max(scale, 1e-8)

    def area(self):
        return QRectF(53, 27, max(1, self.width() - 66), max(1, self.height() - 42))

    def scene_point(self, point, snap=True):
        origin, scale = self.mapping()
        x, y = (point.x() - origin.x()) / scale, (origin.y() - point.y()) / scale
        if not snap:
            return x, y
        (left, right), (bottom, top), _ = self.editor.drawing_bounds()

        def magnetic(value, lo, hi):
            target = min((lo, (lo + hi) / 2, hi), key=lambda candidate: abs(candidate - value))
            return target if abs(target - value) * scale <= 9 else value

        return magnetic(x, left, right), magnetic(y, bottom, top)

    def screen_point(self, point):
        origin, scale = self.mapping()
        return origin + QPointF(point[0] * scale, -point[1] * scale)

    def fit(self):
        self.pan, self.zoom = QPointF(), 1.0
        self.update()

    def change_zoom(self, multiplier):
        self.zoom = max(.2, min(12, self.zoom * multiplier))
        self.update()

    def tool_changed(self):
        self.points = []
        self.drag = ''
        self.update()

    def _profile(self):
        return outline(self.editor.specification(), self.editor.drawing_bounds()) if self.editor.ready else []

    def _handles(self):
        editor = self.editor
        if not editor.ready or editor.mode in ('straight', 'angled', 'corner'):
            return {}
        spec = editor.specification()
        cx, cy = spec['x'], spec['y']
        half_x = (spec['diameter'] if editor.mode == 'circle' else spec['length']) / 2
        half_y = (spec['diameter'] if editor.mode == 'circle' else spec['width']) / 2
        angle = radians(spec['angle'])

        def at(x, y):
            return self.screen_point((cx + x*cos(angle) - y*sin(angle), cy + x*sin(angle) + y*cos(angle)))

        return {'size': at(half_x, -half_y), 'rotate': at(0, half_y + 20 / self.mapping()[1])}

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor('#091c30'))
        origin, scale = self.mapping()
        area = self.area()
        unit = 10 ** floor(log10(50 / scale))
        step = next(unit * factor for factor in (1, 2, 5, 10) if unit * factor * scale >= 40)
        for vertical, lo, hi, fixed in (
                (True, (area.left() - origin.x()) / scale, (area.right() - origin.x()) / scale, area.top()),
                (False, (origin.y() - area.bottom()) / scale, (origin.y() - area.top()) / scale, area.left())):
            for i in range(ceil(lo / step), floor(hi / step) + 1):
                value = i * step
                pixel = origin.x() + value * scale if vertical else origin.y() - value * scale
                painter.setPen(QPen(QColor('#204564'), 1))
                if vertical:
                    painter.drawLine(QPointF(pixel, fixed - 4), QPointF(pixel, area.bottom()))
                else:
                    painter.drawLine(QPointF(fixed - 4, pixel), QPointF(area.right(), pixel))
                painter.setPen(QColor('#a1c7e5'))
                label = f'{value:g}'
                if vertical:
                    painter.drawText(QPointF(pixel - painter.fontMetrics().horizontalAdvance(label) / 2, fixed - 7), label)
                else:
                    painter.drawText(QRectF(1, pixel - 8, fixed - 8, 16), Qt.AlignmentFlag.AlignRight, label)
        painter.setPen(QColor('#4b7290'))
        painter.drawRect(area)
        painter.setPen(QColor('#c7e7ff'))
        painter.drawText(QPointF(9, 17), 'mm')
        painter.setClipRect(area)

        part = self.editor.current
        transform = QTransform(scale, 0, 0, scale, origin.x(), origin.y())
        if part.cut_data:
            base, pocket = cut_paths(part.cut_data, dimensions(part), self.editor.face)
            base, pocket = transform.map(base), transform.map(pocket)
        else:
            (left, right), (bottom, top), _ = self.editor.drawing_bounds()
            base, pocket = QPainterPath(), QPainterPath()
            base.addRect(QRectF(self.screen_point((left, top)), self.screen_point((right, bottom))).normalized())
        painter.fillPath(base, QColor('#c99a62'))
        painter.fillPath(pocket, QColor('#815c38'))
        painter.setPen(QPen(QColor('#f7d79e'), 1.2))
        painter.drawPath(base)
        if profile := self._profile():
            polygon = QPolygonF([self.screen_point(point) for point in profile])
            shape = QPainterPath()
            shape.addPolygon(polygon)
            shape.closeSubpath()
            painter.fillPath(shape.intersected(base), QColor(255, 63, 87, 125))
            painter.setPen(QPen(QColor('#ff738a'), 1.4, Qt.PenStyle.DashLine))
            painter.drawPath(shape)
            spec = self.editor.specification()
            if self.editor.mode == 'circle':
                text = f"⌀ {spec['diameter']:g} mm"
            elif self.editor.mode in ('straight', 'angled'):
                text = f"{spec['angle']:g}°   {spec['width']:g} mm"
            else:
                text = f"{spec['length']:g} × {spec['width']:g} mm"
            anchor = self.screen_point((spec['x'], spec['y']))
            width = painter.fontMetrics().horizontalAdvance(text) + 12
            badge = QRectF(max(area.left(), min(area.right() - width, anchor.x() - width / 2)),
                           max(area.top(), min(area.bottom() - 19, anchor.y() + 12)), width, 19)
            painter.fillRect(badge, QColor('#102943'))
            painter.setPen(QColor('#ffe1e7'))
            painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, text)
            for point in self._handles().values():
                painter.fillRect(QRectF(point.x() - 4, point.y() - 4, 8, 8), QColor('#72eaff'))
        if self.points:
            points = [self.screen_point(point) for point in self.points]
            if self.pointer is not None and self.editor.is_polygon:
                points.append(self.screen_point(self.pointer))
            painter.setPen(QPen(QColor('#ff8091'), 1.5))
            painter.drawPolyline(QPolygonF(points))
            for point in points[:-1]:
                painter.drawEllipse(point, 2, 2)

    def mousePressEvent(self, event):
        if event.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton):
            self.drag, self.last = 'pan', event.position()
            return
        if event.button() != Qt.MouseButton.LeftButton or (not self.from_preview and not self.area().contains(event.position())):
            return
        point = self.scene_point(event.position(), not event.modifiers() & Qt.KeyboardModifier.AltModifier)
        for mode, handle in self._handles().items():
            if (handle - event.position()).manhattanLength() <= 11:
                self.drag = mode
                return
        if self.editor.ready:
            polygon = QPolygonF([self.screen_point(p) for p in self._profile()])
            if polygon.containsPoint(event.position(), Qt.FillRule.OddEvenFill):
                spec = self.editor.specification()
                self.offset = (point[0] - spec['x'], point[1] - spec['y'])
                self.drag = 'move'
                return
        if self.editor.is_polygon:
            if not self.points:
                self.editor.ready = False
                self.editor.schedule_preview()
            if len(self.points) < 256 and (not self.points or self.points[-1] != point):
                self.points.append(point)
            self.update()
        elif self.editor.mode == 'freehand':
            self.points = [point]
            self.editor.ready = False
            self.editor.schedule_preview()
            self.drag = 'freehand'
        else:
            self.drag, self.start = 'draw', point

    def mouseMoveEvent(self, event):
        if self.drag == 'pan':
            self.pan += event.position() - self.last
            self.last = event.position()
            self.update()
            return
        point = self.scene_point(event.position(), not event.modifiers() & Qt.KeyboardModifier.AltModifier)
        self.pointer = point
        editor = self.editor
        spec = editor.specification()
        if self.drag == 'draw':
            editor.draw_shape(self.start, point)
        elif self.drag == 'freehand':
            if len(self.points) < 256 and hypot(point[0] - self.points[-1][0], point[1] - self.points[-1][1]) * self.mapping()[1] >= 3:
                self.points.append(point)
        elif self.drag == 'move':
            editor.set_fields(x=point[0] - self.offset[0], y=point[1] - self.offset[1])
        elif self.drag in ('size', 'rotate'):
            dx, dy = point[0] - spec['x'], point[1] - spec['y']
            if self.drag == 'rotate':
                editor.set_fields(angle=degrees(atan2(dy, dx)) - 90)
            else:
                angle = radians(spec['angle'])
                editor.set_fields(length=2 * abs(dx*cos(angle) + dy*sin(angle)),
                                  width=2 * abs(-dx*sin(angle) + dy*cos(angle)), diameter=2 * hypot(dx, dy))
        self.update()

    def mouseReleaseEvent(self, event):
        if self.drag == 'freehand':
            self.finish_profile()
        self.drag = ''

    def mouseDoubleClickEvent(self, event):
        if self.editor.is_polygon and event.button() == Qt.MouseButton.LeftButton:
            self.finish_profile()

    def finish_profile(self):
        self.editor.set_profile(self.points)
        self.points = []
        self.update()

    def wheelEvent(self, event):
        self.change_zoom(1.2 if event.angleDelta().y() > 0 else 1 / 1.2)

    def preview_input(self, phase, x, y, manual):
        handlers = {'press': (QEvent.Type.MouseButtonPress, self.mousePressEvent),
                    'move': (QEvent.Type.MouseMove, self.mouseMoveEvent),
                    'release': (QEvent.Type.MouseButtonRelease, self.mouseReleaseEvent),
                    'double': (QEvent.Type.MouseButtonDblClick, self.mouseDoubleClickEvent)}
        kind, handler = handlers[phase]
        point = self.screen_point((x, y))
        button = Qt.MouseButton.NoButton if phase == 'move' else Qt.MouseButton.LeftButton
        buttons = Qt.MouseButton.NoButton if phase == 'release' else button
        modifiers = Qt.KeyboardModifier.AltModifier if manual else Qt.KeyboardModifier.NoModifier
        event = QMouseEvent(kind, point, point, button, buttons, modifiers)
        self.from_preview = True
        try:
            handler(event)
        finally:
            self.from_preview = False


class CutObjectDialog(QDialog):
    def __init__(self, part, parent=None, *, texture=None):
        super().__init__(parent)
        self.setWindowTitle(tr('Object Cutting Editor'))
        self.resize(1220, 690)
        self.history = [replace(part)]
        self.index = 0
        self.result_part = None
        self.draft_result = None
        self.face = 'Top'
        self.mode = 'rectangle'
        self.ready = False
        self.points = []
        self.corner = (1, 1)
        self.setStyleSheet(STANDARD_STYLE + theme_css('QDialog { background: @background; } #cutStatus { color: @cyan; }'))
        layout = QVBoxLayout(self)
        tools = QHBoxLayout()
        self.tool_group = QButtonGroup(self)
        for index, (mode, caption) in enumerate(TOOLS):
            button = QPushButton(tr(caption))
            button.setCheckable(True)
            self.tool_group.addButton(button, index)
            tools.addWidget(button)
        self.tool_group.button(0).setChecked(True)
        self.tool_group.idClicked.connect(lambda index: self.choose_tool(TOOLS[index][0]))
        layout.addLayout(tools)

        navigation = QHBoxLayout()
        navigation.addWidget(QLabel(tr('Cutting face')))
        self.face_mode = QComboBox()
        for direction in FACES:
            self.face_mode.addItem(tr(direction), direction)
        self.face_mode.currentIndexChanged.connect(self.change_face)
        navigation.addWidget(self.face_mode)
        navigation.addWidget(QLabel(tr('3D View')))
        self.view_mode = QComboBox()
        for direction in (*FACES, 'ISO'):
            self.view_mode.addItem(tr(direction), direction)
        self.view_mode.setCurrentIndex(self.view_mode.findData('ISO'))
        self.view_mode.currentIndexChanged.connect(self.change_view)
        navigation.addWidget(self.view_mode)
        self.draw_in_3d = QCheckBox(tr('Draw in 3D'))
        self.draw_in_3d.setToolTip(tr('Hold Shift and drag to orbit while drawing in 3D.'))
        self.draw_in_3d.toggled.connect(self.toggle_3d_drawing)
        navigation.addWidget(self.draw_in_3d)
        for label, action in (('Zoom in', lambda: self.zoom(1.2)), ('Zoom out', lambda: self.zoom(1 / 1.2)),
                              ('Fit model to viewport', self.fit)):
            button = QPushButton(tr(label))
            button.clicked.connect(action)
            navigation.addWidget(button)
        navigation.addStretch()
        layout.addLayout(navigation)

        split = QSplitter(Qt.Orientation.Horizontal)
        self.drawing = CuttingDrawing(self)
        split.addWidget(self.drawing)
        self.preview = QQuickWidget(self)
        self.preview.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.preview.setMinimumWidth(300)
        self.preview.setToolTip(tr('Drag to orbit. Middle or right drag to pan. Scroll to zoom.'))
        self.preview.setSource(QUrl.fromLocalFile(str(QML_DIR / 'viewers' / 'CutPreview.qml')))
        if self.preview.rootObject():
            default_texture = ASSETS_DIR / 'materials' / 'pine' / 'wood_basecolor_realistic.png'
            self.preview.rootObject().setProperty('woodTexture', texture or QUrl.fromLocalFile(str(default_texture)))
            self.preview.rootObject().sketch.connect(self.drawing.preview_input)
        split.addWidget(self.preview)
        parameters = QFrame()
        parameters.setMinimumWidth(240)
        parameter_layout = QVBoxLayout(parameters)
        form = QFormLayout()
        parameter_layout.addLayout(form)
        self.fields = {}
        for name, caption in (('x', 'Position X'), ('y', 'Position Y'), ('length', 'Cut length'),
                              ('width', 'Cut width'), ('depth', 'Cut depth'), ('angle', 'Cutting angle'),
                              ('diameter', 'Circle diameter')):
            field = QDoubleSpinBox()
            field.setDecimals(2)
            field.setRange(-360 if name == 'angle' else -1_000_000 if name in ('x', 'y') else .01,
                           360 if name == 'angle' else 1_000_000)
            field.setSuffix('°' if name == 'angle' else ' mm')
            field.setKeyboardTracking(True)
            field.valueChanged.connect(self.parameter_edited)
            self.fields[name] = field
            form.addRow(tr(caption), field)
        self.parameter_form = form
        self.through = QCheckBox(tr('Through Cut'))
        self.through.setChecked(True)
        self.through.toggled.connect(self.update_parameters)
        form.addRow(self.through)
        self.side = QComboBox()
        for caption, value in (('Keep both pieces (kerf)', 'both'), ('Remove left side', 'left'), ('Remove right side', 'right')):
            self.side.addItem(tr(caption), value)
        self.side.currentIndexChanged.connect(self.schedule_preview)
        form.addRow(tr('Straight cut result'), self.side)
        self.custom_notch = QCheckBox(tr('Custom notch'))
        self.custom_notch.toggled.connect(self.reset_tool)
        form.addRow(self.custom_notch)
        self.status = QLabel()
        self.status.setObjectName('cutStatus')
        self.status.setWordWrap(True)
        parameter_layout.addWidget(self.status)
        self.instructions = QLabel()
        self.instructions.setWordWrap(True)
        parameter_layout.addWidget(self.instructions)
        parameter_layout.addStretch()
        split.addWidget(parameters)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 3)
        split.setStretchFactor(2, 1)
        layout.addWidget(split, 1)

        actions = QHBoxLayout()
        self.buttons = {}
        for label, action in (('Undo', lambda: self.step(-1)), ('Redo', lambda: self.step(1)),
                              ('Reset', self.reset), ('Add Cut', self.add_cut), ('Cancel', self.reject),
                              ('Apply Cut', self.apply_cut)):
            button = QPushButton(tr(label))
            button.setAutoDefault(False)
            button.clicked.connect(action)
            self.buttons[label] = button
            actions.addWidget(button)
        layout.addLayout(actions)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(85)
        self.timer.timeout.connect(self.update_preview)
        self.reset_tool()
        self.fit()
        self.change_view()
        self.update_preview()

    @property
    def current(self):
        return self.history[self.index]

    @property
    def is_polygon(self):
        return self.mode == 'polygon' or self.mode == 'notch' and self.custom_notch.isChecked()

    def drawing_bounds(self):
        return face_bounds(local_bounds(self.current.cut_data, dimensions(self.current)), self.face)

    def choose_tool(self, mode):
        self.mode = mode
        self.reset_tool()

    def reset_tool(self):
        (left, right), (bottom, top), (back, front) = self.drawing_bounds()
        self.ready = False
        self.points = []
        self.drawing.tool_changed()
        self.set_fields(x=(left + right) / 2, y=(bottom + top) / 2, length=max(1, (right - left) / 4),
                        width=2 if self.mode in ('straight', 'angled') else max(1, (top - bottom) / 4),
                        depth=max(.01, (front - back) / 2), angle=0, diameter=max(1, min(right-left, top-bottom) / 4),
                        activate=False)
        self.update_parameters()

    def update_parameters(self):
        self.fields['depth'].setEnabled(not self.through.isChecked())
        for name in ('length', 'width'):
            self.parameter_form.setRowVisible(self.fields[name], self.mode != 'circle')
        self.parameter_form.setRowVisible(self.fields['diameter'], self.mode == 'circle')
        self.parameter_form.setRowVisible(self.side, self.mode in ('straight', 'angled'))
        self.custom_notch.setVisible(self.mode == 'notch')
        self.instructions.setText(tr('Click to add points. Double-click to close the cut.' if self.is_polygon else
                                     'Draw on the technical view. Drag a cut to move it or use its cyan handles.'))
        self.schedule_preview()

    def set_fields(self, *, activate=True, **values):
        for name, value in values.items():
            with QSignalBlocker(self.fields[name]):
                self.fields[name].setValue(value)
        if activate:
            self.ready = True
        self.schedule_preview()

    def parameter_edited(self):
        if not self.is_polygon and self.mode != 'freehand':
            self.ready = True
        self.schedule_preview()

    def specification(self):
        return dict(**{name: field.value() for name, field in self.fields.items()}, face=self.face, mode=self.mode,
                    through=self.through.isChecked(), side=self.side.currentData(), points=self.points,
                    sx=self.corner[0], sy=self.corner[1])

    def draw_shape(self, start, end):
        ax, ay = start
        bx, by = end
        x, y = (ax + bx) / 2, (ay + by) / 2
        if self.mode in ('straight', 'angled'):
            self.set_fields(x=x, y=y, angle=degrees(atan2(by - ay, bx - ax)), length=hypot(bx - ax, by - ay))
        elif self.mode == 'circle':
            self.set_fields(x=ax, y=ay, diameter=2 * hypot(bx - ax, by - ay))
        elif self.mode == 'corner':
            (left, right), (bottom, top), _ = self.drawing_bounds()
            x, y = min((left, right), key=lambda v: abs(v - ax)), min((bottom, top), key=lambda v: abs(v - ay))
            self.corner = (1 if x == left else -1, 1 if y == bottom else -1)
            self.set_fields(x=x, y=y, length=abs(bx - x), width=abs(by - y))
        else:
            if self.mode == 'notch':
                (left, right), (bottom, top), _ = self.drawing_bounds()
                edges = [(abs(v - ax), 'x', v) for v in (left, right)]
                edges.extend((abs(v - ay), 'y', v) for v in (bottom, top))
                _, axis, edge = min(edges)
                x, y = (edge, y) if axis == 'x' else (x, edge)
            self.set_fields(x=x, y=y, length=abs(bx - ax), width=abs(by - ay))

    def set_profile(self, points):
        if len(points) > 1 and points[0] == points[-1]:
            points = points[:-1]
        if len(points) < 3:
            self.ready = False
            self.timer.stop()
            self.update_preview()
            self.status.setText(tr('A cutting polygon needs at least three distinct points.'))
            return
        xs, ys = zip(*points)
        length, width = max(max(xs)-min(xs), .01), max(max(ys)-min(ys), .01)
        x, y = (max(xs)+min(xs))/2, (max(ys)+min(ys))/2
        self.points = [((a-x)/length, (b-y)/width) for a, b in points]
        self.set_fields(x=x, y=y, length=length, width=width, angle=0)

    def change_view(self):
        if self.preview.rootObject():
            self.preview.rootObject().orient(self.view_mode.currentData())

    def change_face(self):
        self.face = self.face_mode.currentData()
        self.reset_tool()
        self.drawing.fit()

    def toggle_3d_drawing(self, active):
        if root := self.preview.rootObject():
            root.setProperty('drawMode', active)

    def zoom(self, multiplier):
        self.drawing.change_zoom(multiplier)
        if root := self.preview.rootObject():
            root.setProperty('distance', max(5, min(70000, root.property('distance') / multiplier)))

    def fit(self):
        self.drawing.fit()
        if root := self.preview.rootObject():
            bounds = local_bounds(self.current.cut_data, dimensions(self.current))
            root.setProperty('target', QVector3D(*(sum(pair)/2 for pair in bounds)))
            root.setProperty('pan', QVector3D())
            root.setProperty('distance', max(20, hypot(*dimensions(self.current)) * 1.8))

    def schedule_preview(self):
        self.drawing.update()
        self.timer.start()

    def update_preview(self):
        self.timer.stop()
        self.draft_result = None
        removed = []
        if self.ready:
            try:
                self.draft_result, removed_solid = preview_cut(self.current, self.specification())
                removed = [list(point) for point in mesh(removed_solid)]
            except ValueError as exc:
                self.status.setText(tr(str(exc)))
        shown = self.draft_result or self.current
        if not self.ready or self.draft_result is not None:
            self.status.setText(tr('Remaining volume: {volume} cm³', volume=f'{volume(shown.cut_data, dimensions(shown))/1000:,.2f}'))
        if root := self.preview.rootObject():
            root.setProperty('part', shown.as_dict())
            root.setProperty('removed', removed)
            for name, vector in zip(('planeX', 'planeY', 'planeNormal'), FACES[self.face]):
                root.setProperty(name, QVector3D(*vector))
            root.setProperty('planeHeight', self.drawing_bounds()[2][1])
        self.buttons['Undo'].setEnabled(self.index > 0)
        self.buttons['Redo'].setEnabled(self.index + 1 < len(self.history))
        self.buttons['Add Cut'].setEnabled(self.draft_result is not None)
        self.buttons['Apply Cut'].setEnabled(self.draft_result is not None or not self.ready and self.index > 0)
        self.drawing.update()

    def add_cut(self):
        self.update_preview()
        if self.draft_result is None:
            return
        del self.history[self.index + 1:]
        self.history.append(self.draft_result)
        self.index += 1
        self.reset_tool()
        self.update_preview()

    def step(self, delta):
        self.index = max(0, min(len(self.history) - 1, self.index + delta))
        self.reset_tool()
        self.update_preview()

    def reset(self):
        self.history = self.history[:1]
        self.index = 0
        self.reset_tool()
        self.fit()
        self.update_preview()

    def apply_cut(self):
        self.update_preview()
        self.result_part = self.draft_result if self.ready else self.current if self.index else None
        if self.result_part is not None:
            self.accept()
