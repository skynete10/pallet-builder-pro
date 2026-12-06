from dataclasses import replace
from pathlib import Path
import struct
import tempfile
import unittest

from PySide6.QtCore import QObject
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.core.nails import Nail
from src.core.xml_pallet import load_pallet_xml, save_pallet_xml
from src.models.pallet import default_pallet
from src.rendering.nail_geometry import NailGeometry, nail_mesh, steel_texture_maps
from src.rendering.viewer_3d import PalletViewer


class NailRenderingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_head_collar_and_tip_keep_their_proportions_when_length_changes(self):
        def vertices(length, head_thickness=1.2):
            mesh, _ = nail_mesh(length, 3, 7, head_thickness, 'flat')
            return list(struct.iter_unpack('<14f', mesh))

        short, long = vertices(45), vertices(74)
        self.assertEqual([v for v in short if v[1] > -10], [v for v in long if v[1] > -10])
        self.assertEqual(min(v[1] for v in short), -45)
        self.assertEqual(min(v[1] for v in long), -74)
        tip_normals = {tuple(round(x, 4) for x in v[3:6]) for v in long if v[1] == -74}
        self.assertEqual(len(tip_normals), 4)
        self.assertNotEqual(vertices(45, 2), short)
        self.assertIs(nail_mesh(45, 3, 7, 1.2, 'flat'), nail_mesh(45, 3, 7, 1.2, 'flat'))
        nail = NailGeometry()
        nail.length = 74
        nail.depth = 60
        self.assertAlmostEqual(nail.boundsMin().y(), -60)
        self.assertGreater(nail.boundsMax().y(), 14)

    def test_visible_head_sits_on_surface_without_changing_shaft_depth(self):
        for style in ('flat', 'round', 'countersunk'):
            mesh, _ = nail_mesh(50, 3, 8, 1.2, style)
            vertices = list(struct.iter_unpack('<14f', mesh))
            self.assertAlmostEqual(min(v[1] for v in vertices), -50)
            self.assertAlmostEqual(max(v[1] for v in vertices), .025 if style == 'countersunk' else 1.2)
            if style == 'flat':
                rim = [v for v in vertices if abs((v[0] ** 2 + v[2] ** 2) ** .5 - 4) < 1e-5]
                self.assertEqual(len({(round(v[0], 5), round(v[2], 5)) for v in rim}), 40)
                self.assertTrue(all(v[1] > 0 for v in rim))
        geometry = NailGeometry()
        geometry.headScale = 1.75
        self.assertAlmostEqual(geometry.boundsMax().x(), 7)
        self.assertAlmostEqual(geometry.boundsMax().y(), 1.2)
        self.assertAlmostEqual(geometry.boundsMin().y(), -50)

    def test_steel_textures_are_shared_and_vary_across_surface(self):
        first = steel_texture_maps()
        self.assertIs(first, steel_texture_maps())
        size, normals, roughness = first
        self.assertEqual(len(normals), size * size * 4)
        self.assertEqual(len(roughness), size * size * 4)
        self.assertGreater(len(set(normals[::4])), 10)
        self.assertGreater(len(set(roughness[::4])), 10)

    def test_head_thickness_xml_roundtrip_and_legacy_default(self):
        parts = default_pallet()
        old = Nail('old', parts[0].id, 0, .5, 0, 0, 1, 0, head_diameter=6, head_thickness=0)
        new = replace(old, id='new', head_thickness=1.8)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'nails.xml'
            save_pallet_xml(path, [part.as_dict() for part in parts], nails=[old, new])
            self.assertEqual(path.read_text(encoding='utf-8').count('head_thickness='), 1)
            _, nails = load_pallet_xml(path, preserve_ids=True, include_nails=True)
            self.assertEqual(nails, [old, new])

    def test_300_matching_nails_use_one_instanced_model(self):
        viewer = PalletViewer()
        self.addCleanup(viewer.deleteLater)
        self.addCleanup(viewer.close)
        part = viewer.controller._parts[0]
        viewer.controller._nails = [Nail(str(i), part.id, i * .003, .5, 0, 0, 1, 0) for i in range(300)]
        viewer.controller.partsChanged.emit()
        QTest.qWait(25)
        root = viewer.view.rootObject()
        batches = root.findChildren(QObject, 'nailInstanceBatch')
        self.assertEqual([batch.property('renderedInstances') for batch in batches], [300])
        self.assertFalse(viewer.view.errors())
