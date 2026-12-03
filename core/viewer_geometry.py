"""Presentation-only geometry for the 3D viewport (never stored in the pallet)."""
import math
import struct
from PySide6.QtCore import Property, Signal, QByteArray
from PySide6.QtGui import QVector3D
from PySide6.QtQuick3D import QQuick3DGeometry


class RingGeometry(QQuick3DGeometry):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._radius, self._width = 900., 3.
        self.build()

    def get_radius(self): return self._radius
    def set_radius(self, value):
        if value != self._radius:
            self._radius = max(1., value); self.build(); self.changed.emit()
    radius = Property(float, get_radius, set_radius, notify=changed)

    def get_width(self): return self._width
    def set_width(self, value):
        if value != self._width:
            self._width = max(.1, value); self.build(); self.changed.emit()
    width = Property(float, get_width, set_width, notify=changed)

    def build(self):
        vertices = []
        for i in range(192):
            a, b = i*math.tau/192, (i+1)*math.tau/192
            inner, outer = self._radius-self._width/2, self._radius+self._width/2
            for angle, radius in ((a,inner),(b,inner),(a,outer),(a,outer),(b,inner),(b,outer)):
                vertices.extend((math.cos(angle)*radius,0,math.sin(angle)*radius))
        self.clear()
        self.setStride(12)
        self.setVertexData(QByteArray(struct.pack(f'{len(vertices)}f', *vertices)))
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
        self.addAttribute(QQuick3DGeometry.Attribute.Semantic.PositionSemantic, 0, QQuick3DGeometry.Attribute.ComponentType.F32Type)
        r = self._radius+self._width
        self.setBounds(QVector3D(-r,-.1,-r), QVector3D(r,.1,r))
        self.update()


class WireBoxGeometry(QQuick3DGeometry):
    def __init__(self, parent=None):
        super().__init__(parent)
        vertices = []
        corners = [(x,y,z) for x in (-.5,.5) for y in (-.5,.5) for z in (-.5,.5)]
        for i,a in enumerate(corners):
            for b in corners[i+1:]:
                if sum(x!=y for x,y in zip(a,b))==1:
                    vertices.extend(a+b)
        self.setStride(12)
        self.setVertexData(QByteArray(struct.pack(f'{len(vertices)}f',*vertices)))
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Lines)
        self.addAttribute(QQuick3DGeometry.Attribute.Semantic.PositionSemantic,0,QQuick3DGeometry.Attribute.ComponentType.F32Type)
        self.setBounds(QVector3D(-.5,-.5,-.5),QVector3D(.5,.5,.5))


class TurntableGeometry(QQuick3DGeometry):
    """Unit-radius beveled turntable, top at 0 and bottom at -1; presentation only."""
    def __init__(self, parent=None):
        super().__init__(parent)
        profile = [(0., 0.), (.977, 0.), (.99, -.06), (.998, -.18),
                   (1., -.32), (1., -.76), (.995, -.9), (.98, -1.), (0., -1.)]
        vertices = []
        segments = 192
        for (r0,y0),(r1,y1) in zip(profile,profile[1:]):
            dr,dy=r1-r0,y1-y0
            length=math.hypot(dr,dy)
            nr,ny=-dy/length,dr/length
            for i in range(segments):
                a,b=i*math.tau/segments,(i+1)*math.tau/segments
                for angle,r,y in ((a,r0,y0),(b,r0,y0),(a,r1,y1),
                                  (a,r1,y1),(b,r0,y0),(b,r1,y1)):
                    c,s=math.cos(angle),math.sin(angle)
                    vertices.extend((r*c,y,r*s,nr*c,ny,nr*s,.5+r*c*.5,.5+r*s*.5))
        self.setStride(32)
        self.setVertexData(QByteArray(struct.pack(f'{len(vertices)}f',*vertices)))
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
        attr=QQuick3DGeometry.Attribute
        for semantic,offset in ((attr.Semantic.PositionSemantic,0),
                                (attr.Semantic.NormalSemantic,12),
                                (attr.Semantic.TexCoordSemantic,24)):
            self.addAttribute(semantic,offset,attr.ComponentType.F32Type)
        self.setBounds(QVector3D(-1,-1,-1),QVector3D(1,0,1))
