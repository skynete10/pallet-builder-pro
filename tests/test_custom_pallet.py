import unittest
from src.models.pallet import custom_pallet
from src.core.layers import bounds, grouped_layers
from src.geometry.planar import rotate_xz


class CustomPalletTests(unittest.TestCase):
    def test_counts_symmetry_and_connected_layers(self):
        for count in range(1, 31):
            for orientation in (0, 90):
                with self.subTest(count=count, orientation=orientation):
                    parts = custom_pallet(1200, 800, 144, count, orientation)
                    blocks = [p for p in parts if p.layer == 'blocks']
                    self.assertEqual(len(blocks), count)
                    self.assertAlmostEqual(sum(p.x for p in blocks), 0)
                    self.assertAlmostEqual(sum(p.z for p in blocks), 0)
                    layers = grouped_layers(parts)
                    for lower, upper in zip(layers, layers[1:]):
                        self.assertAlmostEqual(bounds(lower)[1], bounds(upper)[0])
                    expected = (1200, 800) if orientation == 0 else (800, 1200)
                    xsize = max(p.x+p.length/2 for p in parts)-min(p.x-p.length/2 for p in parts)
                    zsize = max(p.z+p.width/2 for p in parts)-min(p.z-p.width/2 for p in parts)
                    self.assertAlmostEqual(xsize, expected[0])
                    self.assertAlmostEqual(zsize, expected[1])
                    self.assertAlmostEqual(bounds(layers[-1])[1] - bounds(layers[0])[0], 144)

    def test_custom_angle_rotates_the_assembly_without_resizing_components(self):
        original = custom_pallet(1200, 800, 144, 9)
        rotated = custom_pallet(1200, 800, 144, 9, 37.5)
        for before, after in zip(original, rotated):
            self.assertEqual((after.length, after.width, after.thickness),
                             (before.length, before.width, before.thickness))
            self.assertEqual(after.y, before.y)
            self.assertEqual(after.angle, 37.5)
            self.assertEqual((after.x, after.z), rotate_xz(before.x, before.z, 37.5))

    def test_invalid_configuration_rejected(self):
<<<<<<< HEAD
        for args in ((299,800,144,9,0), (1200,800,79,9,0), (1200,800,144,0,0), (1200,800,144,9,float('nan'))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                custom_pallet(*args)

=======
        for args in ((299,800,144,9,0), (1200,800,0,9,0), (1200,800,144,0,0), (1200,800,144,9,float('nan'))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                custom_pallet(*args)

    def test_shallow_pallet_has_positive_connected_layers(self):
        for height in (1, 40, 79):
            with self.subTest(height=height):
                parts = custom_pallet(1200, 800, height, 9)
                self.assertTrue(all(part.thickness > 0 for part in parts))
                low, high = bounds(parts)
                self.assertAlmostEqual(high - low, height)
                layers = grouped_layers(parts)
                for lower, upper in zip(layers, layers[1:]):
                    self.assertAlmostEqual(bounds(lower)[1], bounds(upper)[0])

>>>>>>> 033156a (Update nail placement settings and improve UI design)

if __name__ == '__main__':
    unittest.main()
