import tempfile
import unittest
from pathlib import Path

from src.controllers.scene_controller import SceneController
from src.core.xml_pallet import load_pallet_xml, save_pallet_xml

ROOT = Path(__file__).resolve().parent.parent


class XmlTemplateTests(unittest.TestCase):
    def test_default_layouts_have_correct_components_and_coordinates(self):
        four = load_pallet_xml(ROOT / 'templates' / 'pallets' / 'four_way.xml')
        two = load_pallet_xml(ROOT / 'templates' / 'pallets' / 'two_way.xml')
        self.assertEqual(len(four), 20)
        self.assertEqual(len(two), 13)
        self.assertEqual(sum(p.kind == 'block' for p in four), 9)
        self.assertEqual(sum(p.kind == 'block' for p in two), 0)
        self.assertEqual(sum(p.kind == 'stringer' for p in two), 3)
        for parts, expected_width, expected_first in ((four, 800, (0, 11, -327.5)),
                                                       (two, 1000, (-550, 11, 0))):
            self.assertAlmostEqual(max(p.x+p.length/2 for p in parts)-min(p.x-p.length/2 for p in parts), 1200)
            self.assertAlmostEqual(max(p.z+p.width/2 for p in parts)-min(p.z-p.width/2 for p in parts), expected_width)
            self.assertAlmostEqual(max(p.y+p.thickness/2 for p in parts)-min(p.y-p.thickness/2 for p in parts), 144)
            first = next(p for p in parts if p.name == 'Bottom board 1')
            self.assertEqual((first.x, first.y, first.z), expected_first)
            self.assertEqual(first.material, 'pine')

    def test_template_replacement_is_undoable(self):
        c = SceneController()
        before = c.parts
        c.select(before[0]['id'])
        c.load_template('two_way')
        self.assertEqual(c.template_id, 'two_way')
        self.assertEqual(len(c.parts), 13)
        self.assertEqual(c.selectedId, '')
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        self.assertEqual(c.template_id, 'four_way')
        self.assertEqual(c.selectedId, before[0]['id'])
        c.undo_stack.redo()
        self.assertEqual(c.template_id, 'two_way')

    def test_perimeter_loads_xml_and_supports_undo(self):
        c = SceneController()
        before = c.parts
        c.load_template('perimeter')
        self.assertEqual(c.template_id, 'perimeter')
        expected = load_pallet_xml(ROOT / 'templates' / 'pallets' / 'perimiter.xml')
        self.assertEqual(len(c.parts), 13)
        for actual, source in zip(c.parts, expected):
            for field in ('name', 'kind', 'length', 'width', 'thickness', 'x', 'y', 'z'):
                self.assertEqual(actual[field], getattr(source, field))
        c.undo_stack.undo()
        self.assertEqual(c.parts, before)
        c.undo_stack.redo()
        self.assertEqual(c.template_id, 'perimeter')
        self.assertEqual(len(c.parts), 13)

    def test_custom_angle_round_trips_through_xml(self):
        c = SceneController()
        c.clear_all()
        c.add_custom_layer(1200, 800, 144, 2, 37.5, layer_type='top', object_dimensions=(800, 100))
        before = c.parts
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'angled.xml'
            save_pallet_xml(path, before)
            loaded = load_pallet_xml(path)
        for part, original in zip(loaded, before):
            for field in ('angle', 'length', 'width', 'thickness', 'x', 'y', 'z'):
                self.assertAlmostEqual(getattr(part, field), original[field])

    def test_invalid_xml_does_not_replace_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'invalid.xml'
            path.write_text('<pallet units="mm" verticalAxis="Z" origin="bottom-left"><dimensions length="1200" width="800" height="144"/><layers><layer id="top" type="top"><object id="T1" x="0" y="0" z="0" length="10" width="10" height="10" rotation="nan"/></layer></layers></pallet>')
            with self.assertRaisesRegex(ValueError, 'Invalid geometry'):
                load_pallet_xml(path)


if __name__ == '__main__':
    unittest.main()
