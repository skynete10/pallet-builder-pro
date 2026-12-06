"""Reusable nail meshes and procedural galvanized steel texture data."""
from functools import lru_cache
from math import cos, hypot, pi, sin
from random import Random
from struct import pack

from PySide6.QtCore import QByteArray, Property, QSize, Signal
from PySide6.QtGui import QVector3D
from PySide6.QtQuick3D import QQuick3DGeometry, QQuick3DTextureData


def nail_head_height(length, diameter, thickness, kind):
    height = thickness or diameter * .45
    return min(height, length * .95) if kind == 'countersunk' else height


@lru_cache(maxsize=96)
def nail_mesh(length, diameter, head_diameter, head_thickness, kind, head_scale=1.):
    sides = 40
    shaft, head = diameter / 2, head_diameter * head_scale / 2
    height = nail_head_height(length, diameter, head_thickness, kind)
    tip = min(1.42 * diameter, (length - height) * .75)
    # The attachment is the wood surface. Seat a flat/round head on the
    # surface while a countersunk head keeps its face flush.
    face_clearance = min(.025, height * .025)
    head_offset = 0 if kind == 'countersunk' else height
    bevel = min(height * .32, head * .13)
    if kind == 'round':
        profile = [(0, 0), (head * .46, 0), (head * .73, -.13 * height),
                   (head * .92, -.36 * height), (head, -.68 * height),
                   (head * .97, -.91 * height), (head - bevel, -height)]
    elif kind == 'countersunk':
        profile = [(0, 0), (head - bevel, 0), (head - bevel * .25, -.23 * bevel),
                   (head, -bevel), (shaft, -height)]
    else:
        profile = [(0, 0), (head - bevel, 0), (head - bevel * .32, -.24 * bevel),
                   (head, -bevel), (head, -height + bevel),
                   (head - bevel * .32, -height + .24 * bevel), (head - bevel, -height)]
    surface_bias = face_clearance if kind == 'countersunk' else 0
    profile = [(radius, y + head_offset + surface_bias) for radius, y in profile]
    shaft_start = head_offset - height
    if kind != 'countersunk':
        profile.append((min(head - bevel, shaft * 1.12), 0))
        profile.append((shaft, shaft_start - face_clearance))
    available = length + shaft_start - tip
    collar = min(diameter * 2.5, available * .72)
    if collar > .01:
        profile.append((shaft, shaft_start - collar * .1 - face_clearance))
        for ring in range(6):
            center = .25 + ring * .117
            for delta, radius in ((-.045, shaft), (-.02, shaft * .955), (.021, shaft * .955), (.042, shaft)):
                profile.append((radius, shaft_start - collar * (center + delta)))
    transition = min(tip * .22, diameter * .22)
    profile.append((shaft, -length + tip))
    vertices, indices = [], []

    def vertex(pos, normal, uv, tangent, binormal):
        vertices.append((*pos, *normal, *uv, *tangent, *binormal))

    def point(i, radius, y, square=False):
        angle = 2 * pi * i / sides
        c, s = cos(angle), sin(angle)
        if square:
            radius /= abs(c) + abs(s)
        return radius * c, y, radius * s

    def normal(a, b):
        dr, dy = b[0] - a[0], b[1] - a[1]
        scale = hypot(dr, dy)
        return (-dy / scale, dr / scale) if scale > 1e-9 else (1, 0)

    for index, (upper, lower) in enumerate(zip(profile, profile[1:])):
        if upper == lower:
            continue
        face_normal = normal(upper, lower)
        start = len(vertices)
        for end, (radius, y) in enumerate((upper, lower)):
            radial, vertical = face_normal
            # Smooth the turned rim while retaining the planar face and grip grooves.
            neighbor = index + 2 if end else index - 1
            if 0 <= neighbor < len(profile) and index <= 5:
                other = normal(lower, profile[neighbor]) if end else normal(profile[neighbor], upper)
                if radial * other[0] + vertical * other[1] > .62:
                    radial, vertical = radial + other[0], vertical + other[1]
                    norm = hypot(radial, vertical)
                    radial, vertical = radial / norm, vertical / norm
            for i in range(sides + 1):
                angle = 2 * pi * i / sides
                c, s = cos(angle), sin(angle)
                pos = point(i, radius, y)
                if upper[1] == lower[1]:
                    vertex(pos, (0, vertical, 0), (.5 + pos[0] / (2 * head), .5 + pos[2] / (2 * head)),
                           (1, 0, 0), (0, 0, 1))
                else:
                    vertex(pos, (radial * c, vertical, radial * s), (i / sides, -y / max(diameter * 3, .01)),
                           (-s, 0, c), (vertical * c, -radial, vertical * s))
        for i in range(sides):
            a, b = start + i, start + i + sides + 1
            indices.extend((a, a + 1, b, a + 1, b + 1, b))

    for i in range(sides):
        a = point(i, shaft, -length + tip)
        b = point(i + 1, shaft, -length + tip)
        c = point(i, shaft, -length + tip - transition, True)
        d = point(i + 1, shaft, -length + tip - transition, True)
        point_end = (0, -length, 0)
        for coords in ((a, b, c), (b, d, c), (c, d, point_end)):
            p, q, r = map(lambda xyz: QVector3D(*xyz), coords)
            tangent = (q - p).normalized()
            n = QVector3D.crossProduct(q - p, r - p).normalized()
            bitangent = QVector3D.crossProduct(n, tangent)
            start = len(vertices)
            for j, pos in enumerate(coords):
                vertex(pos, n.toTuple(), ((i + (.5 if j == 2 else j)) / sides,
                       -pos[1] / max(diameter * 3, .01)), tangent.toTuple(), bitangent.toTuple())
            indices.extend((start, start + 1, start + 2))
    return (b''.join(pack('<14f', *v) for v in vertices), pack(f'<{len(indices)}I', *indices))


class NailGeometry(QQuick3DGeometry):
    """The wood surface is y=0 at full insertion, with the nail pointing down."""
    dimensionsChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._length, self._diameter, self._headDiameter = 50., 3., 8.
        self._depth, self._headThickness, self._headType = 50., 1.2, 'flat'
        self._headScale = 1.
        self._build()

    def _dimension(name, signal, minimum=.01):
        def get(self):
            return getattr(self, '_' + name)

        def set_(self, value):
            value = max(minimum, value)
            if value != getattr(self, '_' + name):
                setattr(self, '_' + name, value)
                self._build()
                self.dimensionsChanged.emit()
        return Property(float, get, set_, notify=signal)

    length = _dimension('length', dimensionsChanged)
    diameter = _dimension('diameter', dimensionsChanged)
    headDiameter = _dimension('headDiameter', dimensionsChanged)
    headThickness = _dimension('headThickness', dimensionsChanged, 0)
    depth = _dimension('depth', dimensionsChanged)
    headScale = _dimension('headScale', dimensionsChanged, 1)

    @Property(str, notify=dimensionsChanged)
    def headType(self):
        return self._headType

    @headType.setter
    def headType(self, value):
        if value != self._headType:
            self._headType = value
            self._build()
            self.dimensionsChanged.emit()

    def _build(self):
        vertices, indices = nail_mesh(self._length, self._diameter, self._headDiameter,
                                      self._headThickness, self._headType, self._headScale)
        offset = self._length - min(self._length, self._depth)
        if offset:
            from struct import unpack_from, pack_into

            vertices = bytearray(vertices)
            for index in range(4, len(vertices), 56):
                pack_into('<f', vertices, index, unpack_from('<f', vertices, index)[0] + offset)
            vertices = bytes(vertices)
        self.clear()
        self.setStride(56)
        self.setVertexData(QByteArray(vertices))
        self.setIndexData(QByteArray(indices))
        attr = QQuick3DGeometry.Attribute
        for field, index in ((attr.Semantic.PositionSemantic, 0), (attr.Semantic.NormalSemantic, 12),
                             (attr.Semantic.TexCoordSemantic, 24), (attr.Semantic.TangentSemantic, 32),
                             (attr.Semantic.BinormalSemantic, 44)):
            self.addAttribute(field, index, attr.ComponentType.F32Type)
        self.addAttribute(attr.Semantic.IndexSemantic, 0, attr.ComponentType.U32Type)
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
        radius = max(self._diameter, self._headDiameter * self._headScale) / 2
        height = nail_head_height(self._length, self._diameter, self._headThickness, self._headType)
        crown = 0 if self._headType == 'countersunk' else height
        self.setBounds(QVector3D(-radius, -self._length + offset, -radius),
                       QVector3D(radius, offset + (crown if crown else min(.025, height * .025)), radius))
        self.update()


@lru_cache(maxsize=1)
def steel_texture_maps():
    size = 128
    rng = Random(149)
    grain = [[rng.uniform(-.13, .13) for _ in range(size)] for _ in range(size)]
    for _ in range(175):
        x, y, length = rng.randrange(size), rng.randrange(size), rng.randrange(4, 35)
        slope, depth = rng.choice((-.21, -.08, .04, .17)), rng.uniform(.06, .32)
        for step in range(length):
            grain[(y + step) % size][int(x + step * slope) % size] -= depth * sin(pi * step / length)
    normal, roughness = bytearray(), bytearray()
    for y, row in enumerate(grain):
        for x, value in enumerate(row):
            dx = row[(x + 1) % size] - row[x - 1]
            dy = grain[(y + 1) % size][x] - grain[y - 1][x]
            magnitude = (1 + dx * dx + dy * dy) ** .5
            normal.extend((*[round(127.5 + 127.5 * component / magnitude) for component in (-dx, -dy, 1)], 255))
            rough = round(230 + value * 55 + 10 * sin(x * 2 * pi / 32) * cos(y * 2 * pi / size))
            roughness.extend((rough, rough, rough, 255))
    return size, bytes(normal), bytes(roughness)


class NailSteelTexture(QQuick3DTextureData):
    roughnessChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._roughness = False
        self._load()

    @Property(bool, notify=roughnessChanged)
    def roughness(self):
        return self._roughness

    @roughness.setter
    def roughness(self, value):
        if self._roughness != value:
            self._roughness = value
            self._load()
            self.roughnessChanged.emit()

    def _load(self):
        size, normal, roughness = steel_texture_maps()
        self.setFormat(QQuick3DTextureData.Format.RGBA8)
        self.setSize(QSize(size, size))
        self.setHasTransparency(False)
        self.setTextureData(QByteArray(roughness if self._roughness else normal))


@lru_cache(maxsize=1)
def register_nail_qml_types():
    from PySide6.QtQml import qmlRegisterType

    qmlRegisterType(NailGeometry, 'PalletGeometry', 1, 0, 'NailGeometry')
    qmlRegisterType(NailSteelTexture, 'PalletGeometry', 1, 0, 'NailSteelTexture')
