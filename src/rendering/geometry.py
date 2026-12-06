"""Dimensioned rounded-box geometry for the Qt Quick 3D pallet scene."""
import math
import struct
<<<<<<< HEAD
=======
from functools import lru_cache
>>>>>>> 033156a (Update nail placement settings and improve UI design)

from PySide6.QtCore import Property, Signal, QByteArray
from PySide6.QtGui import QVector3D
from PySide6.QtQuick3D import QQuick3DGeometry

<<<<<<< HEAD

class BeveledBoard(QQuick3DGeometry):
    dimensionsChanged = Signal()
=======
from src.rendering.nail_geometry import NailGeometry


class BeveledBoard(QQuick3DGeometry):
    dimensionsChanged = Signal()
    cutDataChanged = Signal()
    meshDataChanged = Signal()
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._length, self._width, self._thickness = 100.0, 100.0, 100.0
        self._bevel = 2.0
<<<<<<< HEAD
=======
        self._cut_data = ''
        self._mesh_data = []
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self._build()

    def _property(name, signal):
        def get(self):
            return getattr(self, '_' + name)
        def set_(self, value):
            value = max(0.1, value)
            if getattr(self, '_' + name) != value:
                setattr(self, '_' + name, value)
                self._build()
                self.dimensionsChanged.emit()
        return Property(float, get, set_, notify=signal)

    length = _property('length', dimensionsChanged)
    width = _property('width', dimensionsChanged)
    thickness = _property('thickness', dimensionsChanged)
    bevel = _property('bevel', dimensionsChanged)

<<<<<<< HEAD
    def _build(self):
=======
    @Property(str, notify=cutDataChanged)
    def cutData(self):
        return self._cut_data

    @cutData.setter
    def cutData(self, value):
        if value != self._cut_data:
            self._cut_data = value
            self._build()
            self.cutDataChanged.emit()

    @Property('QVariantList', notify=meshDataChanged)
    def meshData(self):
        return self._mesh_data

    @meshData.setter
    def meshData(self, value):
        if value != self._mesh_data:
            self._mesh_data = value
            self._build()
            self.meshDataChanged.emit()

    def _build(self):
        if self._cut_data or self._mesh_data:
            from src.geometry.cutting import cut_mesh

            points = self._mesh_data or cut_mesh(self._cut_data, (self._length, self._thickness, self._width))
            self._build_cut_mesh(points)
            return
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        half = (self._length / 2, self._thickness / 2, self._width / 2)
        radius = min(self._bevel, min(half) * 0.49)
        inner = tuple(h - radius for h in half)
        vertices, indices = [], []
        # Per-face grids share a planar centre and sample the rounded edges.
        def samples(h):
            return [-h + radius * i / 6 for i in range(7)] + [h - radius] + [h - radius + radius * i / 6 for i in range(1, 7)]
        for axis in range(3):
            a, b = [i for i in range(3) if i != axis]
            for sign in (-1, 1):
                start = len(vertices)
                aa, bb = samples(half[a]), samples(half[b])
                for va in aa:
                    for vb in bb:
                        raw = [0., 0., 0.]
                        raw[axis], raw[a], raw[b] = sign * half[axis], va, vb
                        centre = [max(-inner[i], min(inner[i], raw[i])) for i in range(3)]
                        delta = [raw[i] - centre[i] for i in range(3)]
                        mag = math.sqrt(sum(d*d for d in delta))
                        normal = [d / mag for d in delta]
                        pos = [centre[i] + radius * normal[i] for i in range(3)]
                        # The grain follows the longer horizontal dimension.
                        u = (raw[0] / 1200 + .5) if self._length >= self._width else (raw[2] / 1200 + .5)
                        transverse = raw[2] if self._length >= self._width else raw[0]
                        v = ((transverse if axis == 1 else raw[1]) / 800 + .5)
                        vertices.append((*pos, *normal, u, v))
                count = len(bb)
                for i in range(len(aa)-1):
                    for j in range(count-1):
                        p = start+i*count+j
                        q, r, t = p+count, p+count+1, p+1
                        # Axis permutation determines the outward winding.
                        flip = (axis == 1) != (sign < 0)
                        indices.extend((p, r, q, p, t, r) if flip else (p, q, r, p, r, t))
<<<<<<< HEAD
=======
        self._publish(vertices, indices, tuple(-v for v in half), half)

    def _build_cut_mesh(self, points):
        vertices = []
        for i in range(0, len(points), 3):
            a, b, c = (QVector3D(*point) for point in points[i:i + 3])
            normal = QVector3D.crossProduct(b - a, c - a).normalized()
            if normal.lengthSquared() == 0:
                continue
            for x, y, z in points[i:i + 3]:
                along, across = (x, z) if self._length >= self._width else (z, x)
                u = along / 1200 + .5
                v = (across if abs(normal.y()) > .5 else y) / 800 + .5
                vertices.append((x, y, z, normal.x(), normal.y(), normal.z(), u, v))
        if not vertices:
            self.clear()
            self.update()
            return
        lower = tuple(min(vertex[axis] for vertex in vertices) for axis in range(3))
        upper = tuple(max(vertex[axis] for vertex in vertices) for axis in range(3))
        self._publish(vertices, range(len(vertices)), lower, upper)

    def _publish(self, vertices, indices, lower, upper):
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.clear()
        self.setStride(32)
        self.setVertexData(QByteArray(b''.join(struct.pack('<8f', *v) for v in vertices)))
        self.setIndexData(QByteArray(struct.pack('<%dI' % len(indices), *indices)))
        attr = QQuick3DGeometry.Attribute
        self.addAttribute(attr.Semantic.PositionSemantic, 0, attr.ComponentType.F32Type)
        self.addAttribute(attr.Semantic.NormalSemantic, 12, attr.ComponentType.F32Type)
        self.addAttribute(attr.Semantic.TexCoordSemantic, 24, attr.ComponentType.F32Type)
        self.addAttribute(attr.Semantic.IndexSemantic, 0, attr.ComponentType.U32Type)
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
<<<<<<< HEAD
        self.setBounds(QVector3D(*(-v for v in half)), QVector3D(*half))
        self.update()


class NailGeometry(QQuick3DGeometry):
    """A turned steel nail, with its head face at y=0 and point at y=-length.

    The insertion depth offsets the whole nail along its axis: at full depth
    the top of the head is flush with the picked face.
    """
    dimensionsChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._length, self._diameter, self._headDiameter = 50.0, 3.0, 6.0
        self._depth, self._headType = 50.0, 'flat'
        self._build()

    def _dimension(name, signal):
        def get(self): return getattr(self, '_' + name)
        def set_(self, value):
            value = max(0.01, value)
            if value != getattr(self, '_' + name):
                setattr(self, '_' + name, value)
                self._build()
                self.dimensionsChanged.emit()
        return Property(float, get, set_, notify=signal)

    length = _dimension('length', dimensionsChanged)
    diameter = _dimension('diameter', dimensionsChanged)
    headDiameter = _dimension('headDiameter', dimensionsChanged)
    depth = _dimension('depth', dimensionsChanged)

    @Property(str, notify=dimensionsChanged)
    def headType(self): return self._headType

    @headType.setter
    def headType(self, value):
        if value != self._headType:
            self._headType = value
            self._build()
            self.dimensionsChanged.emit()

    def _build(self):
        shaft = self._diameter / 2
        head = self._headDiameter / 2
        head_height = min(self._diameter * .4, self._length * .12)
        bevel = min(head_height * .3, head * .15)
        tip_height = min(self._diameter * 1.5, self._length * .3)
        offset = self._length - self._depth
        # Profile runs from the head centre to the point. Separate segments
        # preserve crisp edges while interpolating normals around each ring.
        if self._headType == 'round':
            profile = [(0, 0), (head * .55, -head_height * .1),
                       (head * .85, -head_height * .3), (head, -head_height * .65),
                       (head - bevel, -head_height), (shaft, -head_height)]
        elif self._headType == 'countersunk':
            profile = [(0, 0), (head-bevel, 0), (head, -bevel),
                       (shaft, -head_height * 1.5)]
        else:
            profile = [(0, 0), (head-bevel, 0), (head, -bevel),
                       (head, -head_height+bevel), (head-bevel, -head_height),
                       (shaft, -head_height)]
        profile += [(shaft, -self._length + tip_height), (0, -self._length)]
        vertices, indices = [], []
        sides = 24
        for (r1, y1), (r2, y2) in zip(profile, profile[1:]):
            dr, dy = r2-r1, y2-y1
            magnitude = math.hypot(dr, dy)
            if magnitude < 1e-9:
                continue
            # Outward normal to the downward-travelling profile.
            radial, vertical = -dy / magnitude, dr / magnitude
            start = len(vertices)
            for r, y in ((r1, y1), (r2, y2)):
                for i in range(sides + 1):
                    angle = 2 * math.pi * i / sides
                    c, s = math.cos(angle), math.sin(angle)
                    vertices.append((r*c, y+offset, r*s, radial*c, vertical, radial*s))
            for i in range(sides):
                a, b = start+i, start+i+sides+1
                indices.extend((a, a+1, b, a+1, b+1, b))
        self.clear()
        self.setStride(24)
        self.setVertexData(QByteArray(b''.join(struct.pack('<6f', *v) for v in vertices)))
        self.setIndexData(QByteArray(struct.pack('<%dI' % len(indices), *indices)))
        attr = QQuick3DGeometry.Attribute
        self.addAttribute(attr.Semantic.PositionSemantic, 0, attr.ComponentType.F32Type)
        self.addAttribute(attr.Semantic.NormalSemantic, 12, attr.ComponentType.F32Type)
        self.addAttribute(attr.Semantic.IndexSemantic, 0, attr.ComponentType.U32Type)
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
        radius = max(head, shaft)
        self.setBounds(QVector3D(-radius, -self._length+offset, -radius),
                       QVector3D(radius, offset, radius))
        self.update()
=======
        self.setBounds(QVector3D(*lower), QVector3D(*upper))
        self.update()


@lru_cache(maxsize=1)
def register_board_qml_type():
    from PySide6.QtQml import qmlRegisterType

    qmlRegisterType(BeveledBoard, 'PalletGeometry', 1, 0, 'BeveledBoard')
>>>>>>> 033156a (Update nail placement settings and improve UI design)
