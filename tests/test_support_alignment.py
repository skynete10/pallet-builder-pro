import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.models.pallet import Component
from src.controllers.scene_controller import SceneController
from src.core.xml_pallet import load_pallet_xml, save_pallet_xml


def overlap(a, b, center, size):
    return min(a[center]+a[size]/2, b[center]+b[size]/2) - max(a[center]-a[size]/2, b[center]-b[size]/2)


class SupportAlignmentTests(unittest.TestCase):
    def build_irregular_support(self, orientation, centers):
        c = SceneController()
        c.clear_all()
        for across in centers:
            for along in (-280, 0, 280):
                x, z = (along, across) if orientation == 0 else (across, along)
                identifier = f'{x},{z}'
                c._parts.append(Component(identifier, identifier, 'block', 84, 72, 70,
                                          x, 35, z, layer='blocks'))
        return c

    def test_boards_follow_every_irregular_group_in_both_orientations(self):
        for orientation in (0, 90):
            for count in (2, 3, 4, 5, 7):
                with self.subTest(orientation=orientation, count=count):
                    centers = [-480, -350, -160, -60, 130, 230, 480][:count]
                    c = self.build_irregular_support(orientation, centers)
                    before = c.parts
                    if count == 4:
                        c.select(before[0]['id'])
                    c.add_custom_layer(1200, 800, 144, count, orientation, layer_type='top',
                                       object_dimensions=(800, 64), object_height=19)
                    self.assertEqual(c.parts[:len(before)], before)
                    axis = 'z' if orientation == 0 else 'x'
                    boards = c.parts[len(before):]
                    self.assertEqual(sorted(p[axis] for p in boards), centers)
                    expected = (800, 64) if orientation == 0 else (64, 800)
                    self.assertTrue(all((p['length'], p['width']) == expected for p in boards))
                    self.assertTrue(all(p['thickness'] == 19 for p in boards))
                    self.assert_supported(c, orientation)
                    if count == 4:
                        with TemporaryDirectory() as directory:
                            path = Path(directory) / 'aligned.xml'
                            save_pallet_xml(path, c.parts)
                            loaded = load_pallet_xml(path)
                        block_centers = sorted({getattr(p, axis) for p in loaded if p.kind == 'block'})
                        board_centers = sorted(getattr(p, axis) for p in loaded if p.kind == 'board')
                        self.assertEqual(board_centers, block_centers)
                    c.undo_stack.undo()
                    self.assertEqual(c.parts, before)

    def test_fewer_boards_use_actual_support_centers(self):
        centers = [-480, -340, -80, 150, 480]
        c = self.build_irregular_support(90, centers)
        c.add_custom_layer(1200, 800, 144, 3, 90, layer_type='top', object_dimensions=(800, 60))
        self.assertEqual(sorted(p['x'] for p in c.parts if p['kind'] == 'board'), [-480, -80, 480])
        self.assert_supported(c, 90)

    def build(self, orientation):
        c=SceneController()
        c.clear_all()
        c.add_custom_layer(1200,800,144,9,orientation,layer_type='block')
        c.add_custom_layer(1200,800,144,5,orientation,layer_type='top')
        return c

    def assert_supported(self, c, orientation):
        blocks = [p for p in c.parts if p['kind']=='block']
        boards = [p for p in c.parts if p['support_layer']]
        axis, dim = ('z','width') if orientation==0 else ('x','length')
        boards.sort(key=lambda p: p[axis])
        for board in boards:
            self.assertTrue(any(overlap(board,b,'x','length') >= .25*min(board['length'],b['length'])-1e-6 and
                                overlap(board,b,'z','width') >= .25*min(board['width'],b['width'])-1e-6 for b in blocks))
            self.assertAlmostEqual(board['y']-board['thickness']/2, max(b['y']+b['thickness']/2 for b in blocks))
        for a,b in zip(boards,boards[1:]):
            self.assertGreaterEqual(b[axis]-b[dim]/2-(a[axis]+a[dim]/2), -1e-6)

    def test_both_orientations_and_symmetric_default(self):
        for orientation in (0,90):
            c=self.build(orientation); self.assert_supported(c,orientation)
            axis = 'z' if orientation==0 else 'x'
            centers=sorted(p[axis] for p in c.parts if p['support_layer'])
            for a,b in zip(centers,reversed(centers)):
                self.assertAlmostEqual(a,-b)

    def test_resize_move_and_undo(self):
        c=self.build(0); c.synchronize_layers=False
        block=next(p for p in c.parts if p['kind']=='block')
        before=c.parts
        self.assertTrue(c.resize_layer_dimension(block['id'],'width',130))
        self.assert_supported(c,0)
        after=c.parts
        c.undo_stack.undo(); self.assertEqual(c.parts,before)
        c.undo_stack.redo(); self.assertEqual(c.parts,after)
        self.assertTrue(c.move_horizontal(block['id'],block['x']+10,block['z']))
        self.assert_supported(c,0)

    def test_impossible_generation_does_not_modify_model(self):
        c=SceneController(); c.clear_all(); c.add_custom_layer(1200,800,144,1,0,layer_type='block')
        before=c.parts
        with self.assertRaisesRegex(ValueError, 'Reduce'):
            c.add_custom_layer(1200,800,144,30,0,layer_type='top')
        self.assertEqual(c.parts,before)

    def test_removing_last_support_is_rejected(self):
        c=self.build(0)
        board=next(p for p in c.parts if p['support_layer'])
        support_id=board['support_layer']
        errors=[]; c.geometryError.connect(errors.append)
        for p in [x for x in c.parts if x['layer']==support_id]:
            c.remove(p['id'])
        self.assertTrue(errors)
        self.assert_supported(c,0)


if __name__=='__main__':
    unittest.main()
