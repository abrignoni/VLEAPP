"""Ford SYNC Windows CE log positions: no derived value where the side of zero is lost."""
import os
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO_ROOT)

from scripts.artifacts.ford_sync_wince import _gps_decimal  # noqa: E402  pylint: disable=wrong-import-position


class GpsDecimalTest(unittest.TestCase):

    def test_both_sides_of_zero(self):
        self.assertEqual(_gps_decimal('91', '30', '0', 89), 2.5)
        self.assertEqual(_gps_decimal('87', '30', '0', 89), -2.5)
        self.assertEqual(_gps_decimal('90', '30', '0', 89), 1.5)
        self.assertEqual(_gps_decimal('178', '30', '0', 179), -1.5)

    def test_within_one_degree_is_blank(self):
        self.assertEqual(_gps_decimal('89', '30', '0', 89), '')
        self.assertEqual(_gps_decimal('179', '7', '5000', 179), '')

    def test_minutes_that_do_not_fit_are_blank(self):
        self.assertEqual(_gps_decimal('91', '60', '0', 89), '')


if __name__ == '__main__':
    unittest.main()
