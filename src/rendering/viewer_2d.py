"""Interactive, dimensioned top-down projection of the live pallet model."""

from src.config.paths import ASSETS_DIR

<<<<<<< HEAD
from math import ceil
=======
from math import ceil, floor, log10
>>>>>>> 033156a (Update nail placement settings and improve UI design)
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (QColor, QFont, QIcon, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QSizePolicy, QToolButton, QWidget

from src.config.localization import tr
from src.geometry.planar import projected_size
from src.config.theme import theme_color, theme_css
<<<<<<< HEAD
=======
from src.rendering.cut_drawing import cut_paths
>>>>>>> 033156a (Update nail placement settings and improve UI design)


ASSETS = ASSETS_DIR
ICONS = ASSETS / 'icons'


def block_gaps(parts, axis, size):
    """Return the clear spans between distinct block columns or rows."""
    spans = [(p[axis], projected_size(p['length'], p['width'], p.get('angle', 0))[
        0 if size == 'length' else 1]) for p in parts if p['kind'] == 'block']
    intervals = sorted({(round(center - span / 2, 6), round(center + span / 2, 6))
                        for center, span in spans})
    merged = []
    for low, high in intervals:
        if merged and low <= merged[-1][1] + 1e-6:
            merged[-1] = (merged[-1][0], max(high, merged[-1][1]))
        else:
            merged.append((low, high))
    return [(a[1], b[0]) for a, b in zip(merged, merged[1:]) if b[0] > a[1]]


class PalletTopView(QWidget):
    fullscreenRequested = Signal()

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.editing_layer = ''
        self.editing_member_ids = set()
        self.zoom = 1.0
        self.pan = QPointF()
        self.drag_position = None
        self.press_position = None
        self.dragged = False
        self.hit_paths = []
<<<<<<< HEAD
=======
        self.layer_preview = []
        self.nails_visible = True
        self.nail_zone_areas = []
        self.nail_zone_nails = []
        self.transform_preview = {}
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(248, 190)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAccessibleName(tr('2D top view with dimensions and block spacing'))
        self.wood = QPixmap(str(ASSETS / 'materials' / 'pine' / 'wood_basecolor_realistic.png'))
        self.vertical_wood = self.wood.transformed(QTransform().rotate(90))
        self.header_icon = QIcon(str(ICONS / 'panel' / 'header.svg'))
        self.info_icon = QIcon(str(ICONS / 'sidebar' / 'info.svg'))

        self.header = QWidget(self)
        header = QHBoxLayout(self.header)
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(5)
        for icon, caption, action in (
            ('viewer/zoom-in', 'Zoom in', lambda: self.change_zoom(1.25)),
            ('viewer/zoom-out', 'Zoom out', lambda: self.change_zoom(.8)),
            ('viewer/fit', 'Fit model to viewport', self.fit),
        ):
            header.addWidget(self.tool(icon, caption, action))
        self.grid = self.tool('top_view/grid', 'Show grid', self.update, checked=True)
        self.blocks = self.tool('sidebar/builder', 'Show block outlines', self.update, checked=True)
        header.addWidget(self.grid)
        header.addWidget(self.blocks)

        self.mode_bar = QWidget(self)
        self.mode_bar.setObjectName('planModeBar')
        modes = QHBoxLayout(self.mode_bar)
        modes.setContentsMargins(5, 4, 5, 4)
        modes.setSpacing(4)
<<<<<<< HEAD
        axes = QLabel('X ↔ Z ↓')
=======
        axes = QLabel('X → Y ↑')
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        axes.setObjectName('planAxisHint')
        modes.addWidget(axes)
        self.mode_group = QButtonGroup(self)
        self.solid = self.tool('viewer/cube', 'Textured', self.update, checked=True)
        wire = self.tool('top_view/wire', 'Wireframe', self.update, checked=False)
        for button in (self.solid, wire):
            self.mode_group.addButton(button)
            modes.addWidget(button)
        modes.addWidget(self.tool('viewer/fullscreen', 'Toggle full screen', self.fullscreenRequested.emit))
        self.setStyleSheet(theme_css("""
            QWidget#planModeBar {
                border: 1px solid @bevel; border-radius: 19px;
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @highlight,stop:1 @background);
            }
            QToolButton {
                border: 1px solid @bevel; border-radius: 8px;
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @buttonTop,stop:1 @background);
            }
            QToolButton:checked { border-color: @cyan; background: @activeTop; }
            QWidget#planModeBar QToolButton:checked {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @activeTop,stop:1 @activeBottom);
            }
            #planAxisHint { border-right: 1px solid @border; padding: 0 8px 0 3px; }
            QToolButton:hover, QToolButton:focus { border-color: @cyan; }
            QToolButton:pressed { background: @blue; }
        """))
        controller.partsChanged.connect(self.update)
        controller.selectedChanged.connect(self.update)

    def tool(self, icon, caption, action, *, checked=None):
        button = QToolButton(self)
        button.setIcon(QIcon(str(ICONS / f'{icon}.svg')))
        button.setToolTip(tr(caption))
        button.setAccessibleName(tr(caption))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        if checked is None:
            button.clicked.connect(action)
        else:
            button.setCheckable(True)
            button.setChecked(checked)
            button.toggled.connect(action)
        return button

    def resizeEvent(self, event):
        wide = self.width() >= 400
        extent = 27 if self.height() < 300 else 38 if wide else 30
        for bar in (self.header, self.mode_bar):
            for button in bar.findChildren(QToolButton):
                button.setFixedSize(extent, extent)
                button.setIconSize(QSize(extent - 10, extent - 10))
            bar.adjustSize()
        self.header.move(self.width() - self.header.width() - 12, 12 if wide else 43)
        self.mode_bar.move((self.width() - self.mode_bar.width()) // 2,
                           self.height() - self.mode_bar.height() - self.footer_inset() - 5)
        super().resizeEvent(event)

    def fit(self):
        self.zoom = 1.0
        self.pan = QPointF()
        self.update()

    def set_editing_layer(self, layer_id, member_ids=()):
        self.editing_layer = layer_id
        self.editing_member_ids = set(member_ids)
        self.update()

<<<<<<< HEAD
=======
    def set_layer_preview(self, parts):
        self.layer_preview = parts
        self.update()

    def set_nails_visible(self, visible):
        self.nails_visible = visible
        self.update()

    def set_transform_preview(self, parts):
        self.transform_preview = parts
        self.update()

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def change_zoom(self, factor):
        self.zoom = min(8.0, max(.25, self.zoom * factor))
        self.update()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta:
            self.change_zoom(1.25 ** (delta / 120))
            event.accept()
        else:
            super().wheelEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.plan_area().contains(event.position()):
            self.drag_position = event.position()
            self.press_position = event.position()
            self.dragged = False
            self.setFocus()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_position is not None:
            if not self.dragged and (event.position() - self.press_position).manhattanLength() < 4:
                return
            self.dragged = True
            self.pan += event.position() - self.drag_position
            self.drag_position = event.position()
            self.update()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.drag_position is not None:
            if not self.dragged:
                identifier = next((identifier for identifier, path in reversed(self.hit_paths)
                                   if path.contains(event.position())), '')
                if identifier and event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                    self.controller.toggleSelection(identifier)
                else:
                    self.controller.select(identifier)
            self.drag_position = None
            self.unsetCursor()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def plan_area(self):
        top = 76 if self.width() >= 400 else self.header.geometry().bottom() + 7
        return QRectF(4, top, self.width() - 8, max(1, self.height() - top - self.footer_inset()))

    def footer_inset(self):
        return 45 if self.height() < 300 else 56

<<<<<<< HEAD
=======
    def set_nail_batch_preview(self, areas, nails):
        self.nail_zone_areas = areas
        self.nail_zone_nails = nails
        self.update()

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def paintEvent(self, event):
        self.hit_paths = []
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        area = self.plan_area()
        self.paint_shell(painter, area)
<<<<<<< HEAD
        parts = [part for part in self.controller.parts if part['visible']]
        scene = area.adjusted(10, 4, -10, -self.mode_bar.height() - 6)
        painter.save()
        painter.setClipRect(scene)
        if not parts:
=======
        parts = [self.transform_preview.get(part['id'], part) for part in self.controller.parts if part['visible']]
        scene = area.adjusted(10, 4, -10, -self.mode_bar.height() - 6)
        painter.save()
        painter.setClipRect(scene)
        if not parts and not self.layer_preview:
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            painter.setPen(QColor(theme_color('muted')))
            painter.drawText(scene, Qt.AlignmentFlag.AlignCenter, tr('No components'))
        elif scene.height() > 20:
            self.paint_plan(painter, scene, parts)
        painter.restore()
<<<<<<< HEAD
        if scene.height() > 65:
            self.paint_axes(painter, QPointF(scene.left() + 16, scene.bottom() - 8))
=======
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.paint_footer(painter, parts)

    def paint_shell(self, painter, area):
        box = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        background = QLinearGradient(box.topLeft(), box.bottomRight())
        background.setColorAt(0, QColor('#092b43'))
        background.setColorAt(1, QColor('#031927'))
        painter.setPen(QPen(QColor(theme_color('cyan')), 1))
        painter.setBrush(background)
        painter.drawRoundedRect(box, 16, 16)

        header_width = min(210, self.width() - self.header.width() - 8) if self.width() >= 400 else 190
        tab = QPainterPath()
        tab.moveTo(3, 42)
        tab.lineTo(3, 19)
        tab.quadTo(3, 3, 20, 3)
        tab.lineTo(header_width, 3)
        tab.cubicTo(header_width - 30, 3, header_width - 24, 42, header_width - 55, 42)
        tab.closeSubpath()
        shine = QLinearGradient(30, 44, header_width, 0)
        shine.setColorAt(0, QColor('#082639'))
        shine.setColorAt(1, QColor('#00547a'))
        painter.setBrush(shine)
        painter.setPen(QPen(QColor('#116689'), .8))
        painter.drawPath(tab)
        self.header_icon.paint(painter, 14, 10, 27, 27)
        font = QFont(self.font())
        font.setPixelSize(18)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(theme_color('text')))
        title = painter.fontMetrics().elidedText(tr('Top View'), Qt.TextElideMode.ElideRight, header_width - 51)
        painter.drawText(QRectF(49, 7, header_width - 45, 31), Qt.AlignmentFlag.AlignVCenter, title)
        font.setBold(False)
        font.setPixelSize(11)
        painter.setFont(font)
        painter.setPen(QColor(theme_color('muted')))
        painter.drawText(QRectF(14, 43, self.width() - self.header.width() - 24 if self.width() < 400
                               else self.width() - 24, 23),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, tr('PLAN  /  mm'))

        surface = QPainterPath()
        surface.addRoundedRect(area, 13, 13)
        glow = QRadialGradient(area.center(), max(area.width(), area.height()) * .64)
        glow.setColorAt(0, QColor('#0a3049'))
        glow.setColorAt(1, QColor('#041c2d'))
        painter.fillPath(surface, glow)
        if self.grid.isChecked():
            painter.save()
            painter.setClipPath(surface)
            painter.setPen(QPen(QColor('#16405a'), .65))
            step = max(14, min(43, self.width() / 19))
            for col in range(1, ceil(area.width() / step)):
                x = area.left() + col * step
                painter.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
            for row in range(1, ceil(area.height() / step)):
                y = area.top() + row * step
                painter.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            painter.restore()
        painter.strokePath(surface, QPen(QColor('#146487'), 1))

    def paint_plan(self, painter, scene, parts):
<<<<<<< HEAD
        extents = [(p, *projected_size(p['length'], p['width'], p.get('angle', 0))) for p in parts]
        xmin = min(p['x'] - length / 2 for p, length, _ in extents)
        xmax = max(p['x'] + length / 2 for p, length, _ in extents)
        zmin = min(p['z'] - width / 2 for p, _, width in extents)
        zmax = max(p['z'] + width / 2 for p, _, width in extents)
=======
        extents = []
        for p in parts + self.layer_preview:
            l, w = projected_size(p['length'], p['width'], p.get('angle', 0))
            bounds = p.get('cutBounds', ((-l/2, l/2), (), (-w/2, w/2)))
            extents.append((p['x'] + bounds[0][0], p['x'] + bounds[0][1], p['z'] + bounds[2][0], p['z'] + bounds[2][1]))
        xmin = min(box[0] for box in extents)
        xmax = max(box[1] for box in extents)
        zmin = min(box[2] for box in extents)
        zmax = max(box[3] for box in extents)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        length, width = xmax - xmin, zmax - zmin
        compact = scene.height() < 125
        scale = min(max(1, scene.width() * .79 - 14) / max(length, 1),
                    max(1, scene.height() - (24 if compact else 48)) / max(width, 1)) * self.zoom
        size_x, size_z = length * scale, width * scale
<<<<<<< HEAD
        center = scene.center() + self.pan - QPointF(13, 7 if compact else 13)
        footprint = QRectF(center.x() - size_x / 2, center.y() - size_z / 2, size_x, size_z)

        def part_rect(part):
            painter.save()
            painter.translate(footprint.left() + (part['x'] - xmin) * scale,
                              footprint.top() + (part['z'] - zmin) * scale)
=======
        center = scene.center() + self.pan + QPointF(13, -7 if compact else -13)
        footprint = QRectF(center.x() - size_x / 2, center.y() - size_z / 2, size_x, size_z)

        def project(x, z):
            return QPointF(footprint.left() + (x - xmin) * scale, footprint.top() + (z - zmin) * scale)

        def part_rect(part):
            painter.save()
            painter.translate(project(part['x'], part['z']))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            painter.rotate(part.get('angle', 0))
            return QRectF(-part['length'] * scale / 2, -part['width'] * scale / 2,
                          part['length'] * scale, part['width'] * scale)

        for index, part in enumerate(sorted(parts, key=lambda part: part['y'] + part['thickness'] / 2)):
            rect = part_rect(part)
<<<<<<< HEAD
            path = QPainterPath()
            path.addRect(rect)
=======
            cut = part.get('cut_data')
            if cut:
                silhouette, recess = cut_paths(cut, (part['length'], part['thickness'], part['width']), 'Top')
                transform = QTransform.fromScale(scale, scale)
                path, recess = transform.map(silhouette), transform.map(recess)
                rect = path.boundingRect()
            else:
                path = QPainterPath()
                path.addRect(rect)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            self.hit_paths.append((part['id'], painter.transform().map(path)))
            selected = (part['id'] in self.editing_member_ids if self.editing_layer
                        else part['id'] in self.controller.selectedIds)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            if self.solid.isChecked():
<<<<<<< HEAD
=======
                painter.save()
                if cut:
                    painter.setClipPath(path, Qt.ClipOperation.IntersectClip)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                wood = self.wood if rect.width() >= rect.height() else self.vertical_wood
                if part.get('material') == 'solid':
                    painter.fillRect(rect, QColor(part.get('color') or '#dfbd8d'))
                elif wood.isNull():
                    painter.fillRect(rect, QColor(theme_color('woodTop')))
                else:
                    source_width = min(wood.width(), wood.height() * rect.width() / max(rect.height(), .01))
                    source_height = min(wood.height(), wood.width() * rect.height() / max(rect.width(), .01))
                    offset = ((index * 37) % 100) / 100
                    sample = QRectF((wood.width() - source_width) * offset,
                                    (wood.height() - source_height) * offset,
                                    source_width, source_height)
                    painter.drawPixmap(rect, wood, sample)
                if part['kind'] == 'block':
                    painter.fillRect(rect, QColor(64, 30, 0, 35))
<<<<<<< HEAD
=======
                if cut:
                    painter.fillPath(recess, QColor(40, 20, 8, 95))
                painter.restore()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                edge = QColor('#f7cf8e')
            else:
                edge = QColor(theme_color('bevel'))
            painter.setPen(QPen(QColor(theme_color('cyan')) if selected else edge, 1.7 if selected else .7))
<<<<<<< HEAD
            painter.drawRoundedRect(rect, 1.5, 1.5)
=======
            if cut:
                painter.drawPath(path)
            else:
                painter.drawRoundedRect(rect, 1.5, 1.5)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            painter.restore()
        if self.blocks.isChecked():
            painter.setPen(QPen(QColor(theme_color('cyan')), 1.5, Qt.PenStyle.DashLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for part in parts:
<<<<<<< HEAD
                if part['kind'] == 'block':
                    painter.drawRoundedRect(part_rect(part), 2, 2)
                    painter.restore()
        self.paint_dimensions(painter, footprint, length, width, compact)

    def paint_dimensions(self, painter, box, length, width, compact):
        left, right, top, bottom = box.left(), box.right(), box.top(), box.bottom()
        painter.setPen(QPen(QColor(theme_color('text')), 1.2))
        y = bottom + (6 if compact else 12)
        x = right + 12
=======
                if part['kind'] == 'block' and not part.get('cut_data'):
                    painter.drawRoundedRect(part_rect(part), 2, 2)
                    painter.restore()
        if self.layer_preview:
            painter.setPen(QPen(QColor('#83ecf1'), 1.5, Qt.PenStyle.DashLine))
            painter.setBrush(QColor(131, 236, 241, 80))
            for part in self.layer_preview:
                painter.drawRoundedRect(part_rect(part), 1.5, 1.5)
                painter.restore()
        if self.nails_visible:
            for nail in self.controller.nails:
                if nail['visible']:
                    point = project(nail['x'], nail['z'])
                    painter.setPen(QPen(QColor('#102439'), 1))
                    painter.setBrush(QColor('#79d9f4' if nail['ny'] < -.9 else '#edf4fa'))
                    radius = max(2.2, min(5, nail['head_diameter'] * scale / 2))
                    painter.drawEllipse(point, radius, radius)
        for area in self.nail_zone_areas:
            path = QPainterPath()
            for outline in area['outlines']:
                if not outline:
                    continue
                path.moveTo(project(*outline[0]))
                for point in outline[1:]:
                    path.lineTo(project(*point))
                path.closeSubpath()
            color = QColor(area['color'])
            color.setAlpha(60 if area['enabled'] else 26)
            painter.setBrush(color)
            pen = QPen(QColor(area['color']), 1.4)
            if not area['valid'] or not area['enabled']:
                pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawPath(path)
        for nail in self.nail_zone_nails:
            painter.setPen(QPen(QColor('#102439'), 1))
            painter.setBrush(QColor('#76f4ab'))
            painter.drawEllipse(project(nail['x'], nail['z']), 2.7, 2.7)
        origin_x, origin_z = self.controller.plan_origin() if parts or self.controller.parts else (xmin, zmax)
        self.paint_dimensions(painter, scene, footprint, xmin - origin_x, zmin - origin_z, scale, compact)
        origin = project(origin_x, origin_z)
        if scene.contains(origin):
            self.paint_axes(painter, origin)

    def paint_dimensions(self, painter, scene, box, xmin, zmin, scale, compact):
        left, right, top, bottom = box.left(), box.right(), box.top(), box.bottom()
        length, width = box.width() / scale, box.height() / scale
        painter.setPen(QPen(QColor(theme_color('text')), 1.2))
        y = bottom + (6 if compact else 12)
        x = left - 12
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        painter.drawLine(QPointF(left, y), QPointF(right, y))
        painter.drawLine(QPointF(x, top), QPointF(x, bottom))
        for end, direction in ((left, 1), (right, -1)):
            painter.drawLine(QPointF(end, y - 5), QPointF(end, y + 5))
            for offset in (-3, 3):
                painter.drawLine(QPointF(end, y), QPointF(end + direction * 5, y + offset))
        for end, direction in ((top, 1), (bottom, -1)):
            painter.drawLine(QPointF(x - 5, end), QPointF(x + 5, end))
            for offset in (-3, 3):
                painter.drawLine(QPointF(x, end), QPointF(x + offset, end + direction * 5))

        font = QFont(self.font())
<<<<<<< HEAD
=======
        font.setPixelSize(10)
        painter.setFont(font)
        self.paint_coordinate_ticks(painter, scene, left, y, xmin, length, scale, horizontal=True)
        self.paint_coordinate_ticks(painter, scene, top, x, zmin, width, scale, horizontal=False)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        font.setPixelSize(10 if compact else 12)
        painter.setFont(font)
        self.dimension_badge(painter, QPointF(box.center().x(), y + (10 if compact else 13)), f'{length:g} mm')
        painter.save()
<<<<<<< HEAD
        painter.translate(x + 13, box.center().y())
=======
        painter.translate(x - 13, box.center().y())
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        painter.rotate(-90)
        self.dimension_badge(painter, QPointF(), f'{width:g} mm')
        painter.restore()

    @staticmethod
<<<<<<< HEAD
=======
    def paint_coordinate_ticks(painter, scene, start, fixed, minimum, span, scale, *, horizontal):
        target_step = (55 if horizontal else 28) / scale
        magnitude = 10 ** floor(log10(target_step))
        step = next(multiplier * magnitude for multiplier in (1, 2, 5, 10)
                    if multiplier * magnitude >= target_step)
        edge_start, edge_end = ((scene.left(), scene.right()) if horizontal else
                                (scene.top(), scene.bottom()))
        low = max(minimum, minimum + (edge_start - start) / scale)
        high = min(minimum + span, minimum + (edge_end - start) / scale)
        for index in range(ceil(low / step), floor(high / step) + 1):
            value = index * step
            pixel = start + (value - minimum) * scale
            # Model +Z points down the screen, while CAD +Y points up.
            coordinate = value if horizontal else -value + 0.0
            label = f'{coordinate:g}'
            label_width = painter.fontMetrics().horizontalAdvance(label)
            if horizontal:
                origin, tip = QPointF(pixel, fixed), QPointF(pixel, fixed - 4)
                text = QRectF(pixel - label_width / 2 - 1, fixed - 17, label_width + 2, 12)
            else:
                origin, tip = QPointF(fixed, pixel), QPointF(fixed + 4, pixel)
                text = QRectF(fixed + 4, pixel - 6, label_width + 2, 12)
            painter.drawLine(origin, tip)
            if scene.contains(text):
                painter.fillRect(text, QColor('#05243a'))
                painter.drawText(text, Qt.AlignmentFlag.AlignCenter, label)

    @staticmethod
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def dimension_badge(painter, center, text):
        width = painter.fontMetrics().horizontalAdvance(text) + 14
        rect = QRectF(center.x() - width / 2, center.y() - 9, width, 18)
        painter.setBrush(QColor('#05243a'))
        painter.setPen(QPen(QColor('#1681ac'), 1))
        painter.drawRoundedRect(rect, 6, 6)
        painter.setPen(QColor(theme_color('text')))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

    def paint_axes(self, painter, origin):
        font = QFont(self.font())
        font.setPixelSize(11)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QPen(QColor(theme_color('success')), 2))
        painter.drawLine(origin, origin + QPointF(0, -24))
        painter.drawLine(origin + QPointF(0, -24), origin + QPointF(-3, -19))
        painter.drawLine(origin + QPointF(0, -24), origin + QPointF(3, -19))
<<<<<<< HEAD
        painter.drawText(origin + QPointF(6, -20), 'Z')
=======
        painter.drawText(origin + QPointF(6, -20), 'Y')
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        painter.setPen(QPen(QColor('#ff5151'), 2))
        painter.drawLine(origin, origin + QPointF(24, 0))
        painter.drawLine(origin + QPointF(24, 0), origin + QPointF(19, -3))
        painter.drawLine(origin + QPointF(24, 0), origin + QPointF(19, 3))
        painter.drawText(origin + QPointF(28, 4), 'X')
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme_color('text')))
        painter.drawEllipse(origin, 2.5, 2.5)
<<<<<<< HEAD
=======
        label = '(0,0)'
        label_box = QRectF(origin.x() + 5, origin.y() - 17,
                           painter.fontMetrics().horizontalAdvance(label) + 6, 14)
        painter.fillRect(label_box, QColor('#05243a'))
        painter.setPen(QColor(theme_color('text')))
        painter.drawText(label_box, Qt.AlignmentFlag.AlignCenter, label)
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def paint_footer(self, painter, parts):
        def format_gaps(axis, size):
            return ', '.join(f'{end - start:g}' for start, end in block_gaps(parts, axis, size)) or '—'

        rect = QRectF(12, self.height() - self.footer_inset() + 5, self.width() - 24,
                      self.footer_inset() - 15)
        gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        gradient.setColorAt(0, QColor('#123c58'))
        gradient.setColorAt(1, QColor('#06263c'))
        painter.setBrush(gradient)
        painter.setPen(QPen(QColor(theme_color('bevel')), 1))
        painter.drawRoundedRect(rect, 8, 8)
        font = QFont(self.font())
        font.setPixelSize(11)
        painter.setFont(font)
        text = f"X: {format_gaps('x', 'length')}  ·  Z: {format_gaps('z', 'width')} mm"
        caption = tr('Block gaps')
        title_font = QFont(font)
        title_font.setBold(True)
        painter.setFont(title_font)
        caption_width = painter.fontMetrics().horizontalAdvance(caption) + 3
        wide = self.width() >= 400
        caption_rect = QRectF(rect.left() + 30, rect.top() if wide else rect.top(),
                              caption_width, rect.height() if wide else 16)
        self.info_icon.paint(painter, int(rect.left() + 9), int(rect.center().y() - 8 if wide else rect.top()), 16, 16)
        painter.setPen(QColor(theme_color('text')))
        painter.drawText(caption_rect, Qt.AlignmentFlag.AlignVCenter, caption)
        if wide:
            separator = caption_rect.right() + 9
            painter.setPen(QColor(theme_color('border')))
            painter.drawLine(QPointF(separator, rect.top() + 8), QPointF(separator, rect.bottom() - 8))
            values = QRectF(separator + 12, rect.top(), rect.right() - separator - 22, rect.height())
        else:
            values = rect.adjusted(30, 14, -8, 0)
        painter.setFont(font)
        painter.setPen(QColor(theme_color('text')))
        painter.drawText(values, Qt.AlignmentFlag.AlignVCenter,
                         painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, int(values.width())))
