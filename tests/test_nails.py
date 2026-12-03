import unittest
from src.models.pallet import Component
from src.core.nails import Nail, validate


class NailTests(unittest.TestCase):
    def setUp(self):
        self.part = Component('p', 'Board', 'board', 100, 100, 30, 0, 15, 0)
        self.args = ([self.part], [], 'p', (0, 30, 0), (0, 1, 0), 20, 3, 6, 20)

    def test_valid_and_edge_and_protrusion(self):
        self.assertEqual(validate(*self.args), '')
        args = list(self.args); args[3] = (49, 30, 0)
        self.assertIn('edge', validate(*args))
        args = list(self.args); args[-1] = 40
        self.assertTrue(validate(*args))

    def test_attachment_and_duplicate(self):
        nail = Nail('n', 'p', 0, .5, 0, 0, 1, 0)
        args = list(self.args); args[1] = [nail]
        self.assertIn('already', validate(*args))
        self.part.y = 25
        self.assertEqual(nail.as_dict(self.part)['y'], 40)

if __name__ == '__main__':
    unittest.main()
