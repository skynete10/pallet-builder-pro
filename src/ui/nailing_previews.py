"""Dimensioned 2D nail and pallet previews for the placement dialog."""

from random import Random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient, QTransform
from PySide6.QtWidgets import QWidget

from src.config.localization import tr
from src.config.paths import ASSETS_DIR
from src.geometry.planar import projected_size
from src.rendering.cut_drawing import cut_paths
from src.rendering.nail_geometry import nail_head_height


def preview_painter(widget):
    painter = QPainter(widget)
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    painter.fillRect(widget.rect(), QColor('#0a2237'))
    return painter


class NailProfilePreview(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.specification = (50, 3, 8, 1.2, 'flat')
        rng = Random(149)
        self.scratches = [(rng.random(), rng.random(), rng.uniform(.004, .07)) for _ in range(170)]

    def set_specification(self, length, diameter, head, thickness, style):
        self.specification = length, diameter, head, thickness, style
        self.update()

    def paintEvent(self, event):
        painter = preview_painter(self)
        length, diameter, head, thickness, style = self.specification
        head_height = nail_head_height(length, diameter, thickness, style)
        start = 0 if style == 'countersunk' else -head_height
        neck = start + head_height
        extent = length - start
        scale = min((self.width() - 48) / max(extent, .01), (self.height() - 58) / max(head, diameter, .01))
        left = (self.width() - extent * scale) / 2 - start * scale
        baseline = (self.height() - 24) / 2
        painter.save()
        painter.translate(left, baseline)
        painter.scale(scale, scale)
        shaft, radius = diameter / 2, head / 2
        tip = min(1.42 * diameter, (length - neck) * .75)
        bevel = min(head_height * .32, radius * .13)
        shape = QPainterPath()
        if style == 'round':
            shape.moveTo(start, 0)
            shape.cubicTo(start, -radius * .73, start + head_height * .35, -radius, neck - bevel, -radius)
            shape.quadTo(neck, -radius, neck, -radius + bevel)
        else:
            shape.moveTo(start, -radius + bevel)
            shape.quadTo(start, -radius, start + bevel, -radius)
            if style == 'countersunk':
                shape.lineTo(neck, -shaft)
            else:
                shape.lineTo(neck - bevel, -radius)
                shape.quadTo(neck, -radius, neck, -radius + bevel)
        shape.lineTo(neck, -shaft)
        shape.lineTo(length - tip, -shaft)
        shape.lineTo(length, 0)
        shape.lineTo(length - tip, shaft)
        shape.lineTo(neck, shaft)
        if style == 'countersunk':
            shape.lineTo(start + bevel, radius)
            shape.quadTo(start, radius, start, radius - bevel)
        else:
            shape.lineTo(neck, radius - bevel)
            shape.quadTo(neck, radius, neck - bevel, radius)
            if style == 'round':
                shape.cubicTo(start + head_height * .35, radius, start, radius * .73, start, 0)
            else:
                shape.lineTo(start + bevel, radius)
                shape.quadTo(start, radius, start, radius - bevel)
        shape.closeSubpath()

        def steel(y):
            gradient = QLinearGradient(0, -y, 0, y)
            for position, color in ((0, '#52606a'), (.18, '#a5b0b6'), (.35, '#f1f5f5'),
                                    (.49, '#b4c0c5'), (.70, '#687783'), (1, '#39434c')):
                gradient.setColorAt(position, QColor(color))
            return gradient

        painter.save()
        painter.setClipPath(shape)
        painter.fillPath(shape, steel(radius))
        painter.fillRect(QRectF(neck, -shaft, length, diameter), steel(shaft))

        facet = QPainterPath()
        facet.moveTo(length - tip, 0)
        facet.lineTo(length, 0)
        facet.lineTo(length - tip, shaft)
        facet.closeSubpath()
        painter.fillPath(facet, QColor(31, 42, 52, 104))
        collar = min(diameter * 2.5, (length - neck - tip) * .72)
        for ring in range(6):
            x = neck + collar * (.25 + ring * .117)
            groove = QPainterPath(QPointF(x, -shaft))
            groove.quadTo(x + diameter * .14, 0, x, shaft)
            painter.setPen(QPen(QColor(29, 39, 46, 145), max(.55 / scale, diameter * .038)))
            painter.drawPath(groove)
        painter.setPen(QPen(QColor(238, 249, 254, 44), .55 / scale))
        for x, y, size in self.scratches:
            painter.drawLine(QPointF(start + x * extent, (y * 2 - 1) * radius),
                             QPointF(start + (x + size) * extent, (y * 2 - 1) * radius + diameter * .035))
        painter.restore()
        painter.setPen(QPen(QColor('#adb9c1'), .65 / scale))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(shape)
        painter.restore()
        y = self.height() - 33
        painter.setPen(QPen(QColor('#7baec4'), 1))
        right = left + length * scale
        painter.drawLine(QPointF(left, y), QPointF(right, y))
        for x in (left, right):
            painter.drawLine(QPointF(x, y - 4), QPointF(x, y + 4))
        font = painter.font()
        font.setPixelSize(13)
        painter.setFont(font)
        painter.drawText(QRectF(0, y + 2, self.width(), 15), Qt.AlignmentFlag.AlignHCenter, f'{length:g} mm')
        painter.setPen(QColor('#a5c6d7'))
        painter.drawText(QRectF(0, y + 16, self.width(), 17), Qt.AlignmentFlag.AlignHCenter,
                         tr('Shaft {shaft} mm / Head {head} mm', shaft=f'{diameter:g}', head=f'{head:g}'))


class NailingPlanPreview(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.pallet = []
        self.extent = QRectF()
        self.areas = []
        self.nails = []
        self.underside = False
        self.zoom = 1.
        self.pan = QPointF()
        self.drag_position = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip(tr('Scroll to zoom. Drag to pan. Double-click to fit.'))
        self.wood = QPixmap(str(ASSETS_DIR / 'materials' / 'pine' / 'wood_basecolor_realistic.png'))

    def set_pallet(self, parts):
        self.pallet = parts
        self.extent = QRectF()
        for part in parts:
            l, w = projected_size(part['length'], part['width'], part['angle'])
            bounds = part.get('cutBounds', ((-l / 2, l / 2), (), (-w / 2, w / 2)))
            (left, right), _, (front, back) = bounds
            self.extent = self.extent.united(QRectF(part['x'] + left, part['z'] + front, right - left, back - front))
        self.update()

    def set_plan(self, areas, nails, underside):
        if underside != self.underside:
            self.pan.setY(-self.pan.y())
        self.areas, self.nails, self.underside = areas, nails, underside
        self.update()

    def zoom_by(self, factor, anchor=None):
        old_zoom = self.zoom
        self.zoom = max(.75, min(8., old_zoom * factor))
        if anchor is not None:
            delta = anchor - QPointF(self.rect().center()) - self.pan
            self.pan += delta * (1 - self.zoom / old_zoom)
        self.update()

    def reset_view(self):
        self.zoom, self.pan = 1., QPointF()
        self.update()

    def wheelEvent(self, event):
        self.zoom_by(1.15 ** (event.angleDelta().y() / 120), event.position())
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_position is not None:
            self.pan += event.position() - self.drag_position
            self.drag_position = event.position()
            self.update()

    def mouseReleaseEvent(self, event):
        self.drag_position = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseDoubleClickEvent(self, event):
        self.reset_view()
        event.accept()

    def paintEvent(self, event):
        painter = preview_painter(self)
        if self.extent.isEmpty():
            return
        scale = min((self.width() - 24) / self.extent.width(), (self.height() - 24) / self.extent.height()) * self.zoom
        direction = -1 if self.underside else 1
        transform = QTransform()
        transform.translate(self.width() / 2 + self.pan.x(), self.height() / 2 + self.pan.y())
        transform.scale(scale, scale * direction)
        transform.translate(-self.extent.center().x(), -self.extent.center().y())
        face = 'Bottom' if self.underside else 'Top'

        for part in sorted(self.pallet, key=lambda p: direction * p['y'] + p['thickness'] / 2):
            painter.save()
            local = QTransform()
            local.translate(part['x'], part['z'])
            local.rotate(part['angle'])
            painter.setWorldTransform(local * transform)
            length, width = part['length'], part['width']
            rect = QRectF(-length / 2, -width / 2, length, width)
            if part.get('cut_data'):
                shape, recess = cut_paths(part['cut_data'], (length, part['thickness'], width), face)
                if self.underside:
                    mirror = QTransform.fromScale(1, -1)
                    shape, recess = mirror.map(shape), mirror.map(recess)
            else:
                shape, recess = QPainterPath(), QPainterPath()
                shape.addRect(rect)
            painter.save()
            painter.setClipPath(shape)
            if self.wood.isNull() or part.get('material') == 'solid':
                painter.fillRect(rect, QColor(part.get('color') or '#c39a70'))
            else:
                painter.drawPixmap(rect, self.wood, QRectF(self.wood.rect()))
            painter.fillPath(recess, QColor(31, 21, 17, 104))
            painter.restore()
            painter.strokePath(shape, QPen(QColor('#693f28'), .8 / scale))
            painter.restore()

        for area in self.areas:
            shape = QPainterPath()
            for ring in area['outlines']:
                if not ring:
                    continue
                shape.moveTo(*ring[0])
                for point in ring[1:]:
                    shape.lineTo(*point)
                shape.closeSubpath()
            color = QColor(area['color'])
            edge = QPen(color, 1)
            if not area['valid']:
                edge.setStyle(Qt.PenStyle.DashLine)
            color.setAlpha(66)
            path = transform.map(shape)
            painter.fillPath(path, color)
            painter.strokePath(path, edge)

        for nail in self.nails:
            p = transform.map(QPointF(nail['x'], nail['z']))
            radius = max(5, min(8, nail['head_diameter'] * scale / 2))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(17, 24, 31, 60))
            painter.drawEllipse(p + QPointF(.55, .7), radius + .45, radius + .45)
            gradient = QRadialGradient(p, radius * 1.32, p - QPointF(radius * .3, radius * .43))
            gradient.setColorAt(0, QColor('#fffefe'))
            gradient.setColorAt(.63, QColor('#c0c5cc'))
            gradient.setColorAt(1, QColor('#717b87'))
            painter.setPen(QPen(QColor('#818c99'), .65))
            painter.setBrush(gradient)
            painter.drawEllipse(p, radius, radius)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(245, 252, 255, 120), .5))
            painter.drawArc(QRectF(p.x() - radius + .65, p.y() - radius + .65,
                                   2 * radius - 1.3, 2 * radius - 1.3), 35 * 16, 140 * 16)
