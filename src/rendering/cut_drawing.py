"""Orthographic cut-solid silhouettes shared by the pallet and cutting editor."""

from functools import lru_cache

from PySide6.QtCore import QPointF
from PySide6.QtGui import QPainterPath, QPolygonF

from src.geometry.cutting import FACES, cut_mesh, dot


@lru_cache(maxsize=80)
def cut_paths(data, sizes, face):
    axis_x, axis_y, normal = FACES[face]
    mesh = cut_mesh(data, sizes)
    triangles = []
    for index in range(0, len(mesh), 3):
        vertices = mesh[index:index + 3]
        plane = [(dot(p, axis_x), -dot(p, axis_y)) for p in vertices]
        a, b, c = plane
        area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if area < -1e-8:
            triangles.append((max(dot(p, normal) for p in vertices), QPolygonF([QPointF(*point) for point in plane])))
    all_faces, top_faces = QPainterPath(), QPainterPath()
    from PySide6.QtCore import Qt

    all_faces.setFillRule(Qt.FillRule.WindingFill)
    top_faces.setFillRule(Qt.FillRule.WindingFill)
    highest = max((depth for depth, _ in triangles), default=0)
    for depth, polygon in triangles:
        all_faces.addPolygon(polygon)
        all_faces.closeSubpath()
        if depth >= highest - 1e-5:
            top_faces.addPolygon(polygon)
            top_faces.closeSubpath()
    silhouette = all_faces.simplified()
    return silhouette, silhouette.subtracted(top_faces.simplified())
