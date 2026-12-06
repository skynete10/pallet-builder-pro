import tempfile
import unittest
from pathlib import Path

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.core.xml_pallet import load_pallet_xml, save_pallet_xml
from src.geometry.alignment.automatic_alignment import layer_footprint
from src.models.pallet import Component
from src.rendering.viewer_3d import PalletViewer


class BoundaryOffsetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.viewer = PalletViewer()
        self.addCleanup(self.viewer.deleteLater)
        self.addCleanup(self.viewer.close)
        self.controller = self.viewer.controller
        self.controller._parts = [
            Component('front', 'Front board', 'board', 2930, 75, 17, 1465, 8.5, 37.5, layer='deck'),
            Component('back', 'Back board', 'board', 2930, 75, 17, 1465, 8.5, 1044.5, layer='deck'),
        ]
        self.controller.partsChanged.emit()
        self.controller.select('front')

    def test_drawing_preview_generation_undo_and_xml(self):
        viewer = self.viewer
        panel = viewer.custom_panel
        viewer.templates.custom_button.click()
        panel.tabs.setCurrentIndex(1)
        panel.boundary_toggle.click()
        panel.layer_types.button(0).setChecked(True)
        panel.layer_orientation.setCurrentIndex(panel.layer_orientation.findData(90))
        panel.layer_length.setValue(1082)
        panel.layer_width.setValue(75)
        panel.layer_height.setValue(17)
        panel.layer_blocks.setValue(4)
        panel.symmetric_offsets.setChecked(True)
        panel.offset_fields[0].setValue(17)
        self.assertEqual(panel.offset_fields[1].value(), 17)
        panel.distribution.setCurrentIndex(panel.distribution.findData('gaps'))
        self.assertEqual(sum(not row.isHidden() for _, row in panel.gap_fields), 3)
        for (field, _), gap in zip(panel.gap_fields, (852, 960, 852)):
            field.setValue(gap)
        QTest.qWait(20)
        preview = viewer.top_view.layer_preview
        self.assertEqual(len(preview), 4, panel.boundary_result.text())
        self.assertIn('2964 × 1082 × 17', panel.boundary_result.text())
        qml_preview = viewer.view.rootObject().property('layerPreview')
        self.assertEqual(len(qml_preview.toVariant() if hasattr(qml_preview, 'toVariant') else qml_preview), 4)
        for part, expected in zip(preview, (-17, 910, 1945, 2872)):
            self.assertAlmostEqual(part['x'] - 37.5, expected)
        before = self.controller.parts
        panel.generate_button.click()
        after = self.controller.parts
        self.assertEqual(after[:2], before)
        for actual, proposed in zip(after[2:], preview):
            for key in ('x', 'y', 'z', 'length', 'width', 'thickness', 'angle'):
                self.assertAlmostEqual(actual[key], proposed[key])
        self.assertEqual(len(after), 6)
        self.controller.undo_stack.undo()
        self.assertEqual(self.controller.parts, before)
        self.controller.undo_stack.redo()
        self.assertEqual(self.controller.parts, after)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'boundary.xml'
            save_pallet_xml(path, after)
            loaded = load_pallet_xml(path)
        self.assertEqual([part.layer for part in loaded], [part['layer'] for part in after])
        self.assertAlmostEqual(loaded[-1].x - loaded[2].x + 75, 2964)
        panel.reset_button.click()
        self.assertEqual([field.value() for field in panel.offset_fields], [0, 0, 0, 0])

    def test_below_and_add_to_current_preserve_existing_parts(self):
        c = self.controller
        for kind, orientation, placement, target in (
                ('stringer', 0, 'bottom', None), ('block', 90, 'top', 'front'),
                ('top', 90, 'top', 'front')):
            with self.subTest(kind=kind):
                before = c.parts
                c.add_custom_layer(2930, 1082, 144, 2, orientation, layer_type=kind, placement=placement,
                                   object_dimensions=(1082 if kind == 'top' else 100, 75),
                                   object_height=17, target_id=target,
                                   boundary_settings=((-10.5, 20.25, 0, 0), 'supports', ()))
                self.assertEqual(c.parts[:2], before)
                expected_kind = 'board' if kind == 'top' else kind
                self.assertTrue(all(p.kind == expected_kind for p in c._parts[-2:]))
                expected_y = {'stringer': -8.5, 'block': 8.5, 'top': 25.5}[kind]
                self.assertEqual([p.y for p in c._parts[-2:]], [expected_y, expected_y])
                c.undo_stack.undo()
                self.assertEqual(c.parts, before)

    def test_offsets_use_rotated_reference_bounds_and_validate_gaps(self):
        c = self.controller
        c._parts[0].angle = 20
        reference = layer_footprint(c._parts)
        options = dict(layer_type='top', placement='top', object_dimensions=(1082, 75),
                       object_height=17, target_id=None)
        offsets = (-10.5, 20.25, 5.25, 12.75)
        parts = c.plan_boundary_layer(2930, 1082, 144, 3, 90, **options,
                                      boundary_settings=(offsets, 'equal', ()))
        actual = layer_footprint(parts)
        for (lo, hi), (target_lo, target_hi), (near, far) in zip(
                actual, reference, (offsets[:2], offsets[2:])):
            self.assertAlmostEqual(lo, target_lo - near)
            self.assertAlmostEqual(hi, target_hi + far)
        with self.assertRaisesRegex(ValueError, 'custom gaps must exactly span'):
            c.plan_boundary_layer(2930, 1082, 144, 3, 90, **options,
                                  boundary_settings=(offsets, 'gaps', (10, 10)))
