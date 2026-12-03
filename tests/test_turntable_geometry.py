"""Presentation mesh winding and normals must remain suitable for lighting."""
import math
import struct
import unittest
from PySide6.QtWidgets import QApplication
from src.rendering.viewer_geometry import TurntableGeometry

class TurntableGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_mesh_has_finite_unit_normals_and_physical_thickness(self):
        mesh=TurntableGeometry()
        vertices=list(struct.iter_unpack('8f',bytes(mesh.vertexData())))
        self.assertGreater(len(vertices),1000)
        self.assertEqual(min(v[1] for v in vertices),-1)
        self.assertEqual(max(v[1] for v in vertices),0)
        for vertex in vertices:
            self.assertTrue(all(math.isfinite(n) for n in vertex))
            self.assertAlmostEqual(sum(n*n for n in vertex[3:6]),1,places=5)

    def test_top_surface_faces_up(self):
        mesh=TurntableGeometry()
        vertices=list(struct.iter_unpack('8f',bytes(mesh.vertexData())))
        upward=0
        for a,b,c in zip(vertices[::3],vertices[1::3],vertices[2::3]):
            if a[1]==b[1]==c[1]==0:
                ux,uz=b[0]-a[0],b[2]-a[2]
                vx,vz=c[0]-a[0],c[2]-a[2]
                cross_y=uz*vx-ux*vz
                self.assertGreaterEqual(cross_y,-1e-7)
                upward+=cross_y>0
        self.assertGreater(upward,0)
