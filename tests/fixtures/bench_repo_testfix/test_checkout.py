import unittest
from decimal import Decimal

from checkout import calculate_total

# The benchmark runs this deliberately red seed with unittest.
__test__ = False


class CheckoutTests(unittest.TestCase):
    def test_ten_percent_discount(self):
        self.assertEqual(calculate_total("100.00", 2, 10), Decimal("180.00"))

    def test_no_discount(self):
        self.assertEqual(calculate_total("100.00", 1, 0), Decimal("100.00"))

    def test_fifty_percent_discount(self):
        self.assertEqual(calculate_total("49.90", 2, 50), Decimal("49.90"))


if __name__ == "__main__":
    unittest.main()
